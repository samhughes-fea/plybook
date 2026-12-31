"""Ply groups and their drop schedule, handed to the geometry kernel as layer extents.

A :class:`PlyGroup` is ``n_start`` plies of one book ply laid from ``z_start``,
dropped one at a time at evenly spaced span positions until ``n_end`` remain,
which run to ``z_end``. The spacing fills the window unless ``drop_spacing`` sets it. Inside the group the inner plies drop first, so the
outermost ply runs longest and each drop is on the inner face. A
:class:`PlyStack` is groups in the kernel's order, inside first.

:meth:`PlyStack.extents` turns the stack into kernel
:class:`~implicit_geometry_kernel.structure.LayerExtent` objects on the hosts
the caller names. Every ply is one extent with its own layer key,
``"<ply>#<n>"``, numbered from 1 within the stack, so stacked plies of one
material never overlap themselves on a host. :class:`~plybook.PlyBook` reads
such a key as its ply ``<ply>``. The kernel places the extents and, when they
are passed to its partition mesher as ``sub_partitions``, puts a mesh station
at every span end (:func:`drop_stations`), so no element straddles a ply drop.

Across the wall, a :class:`~plybook.drops.DropRule` passed to
:meth:`PlyStack.extents` staggers the plies: each ply's edges are given in
metres from the host's edges (kernel ``Inset``), tightened where the host is
too narrow (read from the kernel's ``host_width``). The kernel places them
(rule 15).
"""

from __future__ import annotations

import math
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from typing import Any

from plybook.book import PlyBook
from plybook.drops import (
    _SAME_Z,
    DropRule,
    Stagger,
    StaggerRow,
    _covers,
    _ramps,
    _stations,
    _warn_joints,
    _warn_short,
    _warn_steep,
    _width_law,
    staggered_t_range,
)

#: Separator between a ply's book name and its number in a layer key.
KEY_SEPARATOR = "#"


def layer_key(ply: str, number: int) -> str:
    """The layer key of the ``number``-th ply (from 1) named ``ply`` in a stack."""
    return f"{ply}{KEY_SEPARATOR}{int(number)}"


def _new_key(book: PlyBook, ply: str, number: int) -> str:
    """:func:`layer_key`, refused where the book has a ply of that very name, which the key would be read as."""
    key = layer_key(ply, number)
    if key in tuple(book):
        raise ValueError(f"ply {number} of {ply!r} has the layer key {key!r}, which is also the name of a ply in the book: "
                         "rename that ply")
    return key


def ply_name(key: str) -> str:
    """The book ply a layer key names: ``"uc#3"`` is ``"uc"``; a key without a number is itself."""
    head, sep, tail = key.rpartition(KEY_SEPARATOR)
    return head if sep and head and tail.isdigit() else key


@dataclass(frozen=True)
class PlyGroup:
    """``n_start`` plies of book ply ``ply`` from ``z_start``, dropping evenly to ``n_end`` at ``z_end``.

    Attributes
    ----------
    ply:
        Name of the ply in the book.
    n_start:
        Plies at ``z_start``.
    z_start, z_end:
        Span window in metres, ``z_start < z_end``.
    n_end:
        Plies that run on to ``z_end``; default ``n_start`` (no drops). The
        ``n_start - n_end`` drops are evenly spaced strictly inside the window.
    thickness:
        Thickness of one ply in metres; default the book's ``ply_thickness``.
    drop_spacing:
        Metres from ``z_start`` to the first drop and from each drop to the next.
        Default ``(z_end - z_start) / (drops + 1)``, which fills the window. Every
        drop must lie before ``z_end``.
    """

    ply: str
    n_start: int
    z_start: float
    z_end: float
    n_end: int | None = None
    thickness: float | None = None
    drop_spacing: float | None = None

    def __post_init__(self) -> None:
        if not self.ply:
            raise ValueError("a ply group needs a ply name")
        if self.n_start < 1:
            raise ValueError(f"group {self.ply!r}: n_start must be at least 1")
        n_end = self.n_start if self.n_end is None else self.n_end
        if not 0 <= n_end <= self.n_start:
            raise ValueError(f"group {self.ply!r}: n_end must be within [0, n_start]")
        if not (math.isfinite(self.z_start) and math.isfinite(self.z_end) and self.z_start < self.z_end):
            raise ValueError(f"group {self.ply!r}: needs finite z_start < z_end")
        if self.thickness is not None and not (math.isfinite(self.thickness) and self.thickness > 0.0):
            raise ValueError(f"group {self.ply!r}: thickness must be positive and finite")
        if self.drop_spacing is not None:
            if not (math.isfinite(self.drop_spacing) and self.drop_spacing > 0.0):
                raise ValueError(f"group {self.ply!r}: drop_spacing must be positive and finite")
            if not self.drops:
                raise ValueError(f"group {self.ply!r}: drop_spacing given but no ply drops (n_end = n_start)")
            if self.z_start + self.drops * self.drop_spacing >= self.z_end:
                raise ValueError(f"group {self.ply!r}: {self.drops} drops {self.drop_spacing:g} m apart from "
                                 f"{self.z_start:g} m do not fit before z_end = {self.z_end:g} m")

    @property
    def drops(self) -> int:
        """Number of plies dropped inside the window."""
        return self.n_start - (self.n_start if self.n_end is None else self.n_end)

    @property
    def spacing(self) -> float:
        """Metres between drops: ``drop_spacing``, else the even spacing that fills the window."""
        if self.drop_spacing is not None:
            return float(self.drop_spacing)
        return (self.z_end - self.z_start) / (self.drops + 1)

    def windows(self) -> tuple[tuple[float, float], ...]:
        """Span window of each ply, inside first: the inner plies end first."""
        n = self.drops
        step = self.spacing
        ends = [self.z_start + step * (k + 1) for k in range(n)]
        ends += [self.z_end] * (self.n_start - n)
        return tuple((float(self.z_start), float(e)) for e in sorted(ends))

    def ply_thickness(self, book: PlyBook) -> float:
        """Thickness of one ply in metres: the group's own, else the book's."""
        if self.thickness is not None:
            return float(self.thickness)
        t = book[self.ply].ply_thickness
        if t is None:
            raise ValueError(f"group {self.ply!r}: no thickness and the book's ply has no ply_thickness")
        return float(t)


@dataclass(frozen=True)
class PlyRow:
    """One ply of a stack: its layer key, book ply, thickness and span window."""

    key: str
    ply: str
    thickness: float
    z_range: tuple[float, float]


class PlyStack:
    """Ply groups in the kernel's order, inside first."""

    def __init__(self, groups: Iterable[PlyGroup], name: str = "") -> None:
        self.name = name
        self.groups = tuple(groups)
        if not self.groups:
            raise ValueError("a ply stack needs at least one group")

    def rows(self, book: PlyBook) -> tuple[PlyRow, ...]:
        """Every ply, inside first, with a layer key unique in the stack.

        Raises where a key is also the name of another ply in the book, or a group's ply is not in it.
        """
        count: dict[str, int] = {}
        out = []
        for g in self.groups:
            if g.ply not in book:
                raise KeyError(f"group ply {g.ply!r} is not in the book; plies: {', '.join(book)}")
            t = g.ply_thickness(book)
            for window in g.windows():
                count[g.ply] = count.get(g.ply, 0) + 1
                out.append(PlyRow(_new_key(book, g.ply, count[g.ply]), g.ply, t, window))
        return tuple(out)

    def drop_stations(self, z_min: float = -math.inf, z_max: float = math.inf) -> tuple[float, ...]:
        """Sorted span positions where a ply of the stack starts or stops, strictly inside ``(z_min, z_max)``."""
        return _stations((z for g in self.groups for w in g.windows() for z in w), z_min, z_max)

    def keys_at(self, book: PlyBook, z: float) -> tuple[tuple[str, ...], tuple[float, ...]]:
        """Layer keys and thicknesses present at span ``z`` (each window half-open, ``z0 <= z < z1``), inside first.

        A ply is left out at its own end, also at the end of the wall it lies on (the blade's tip, or where a
        web, cap or skin bay stops): the stack does not know where a wall ends. For the plies that reach
        a wall's end, ask just inside it, such as ``z - 1e-6``.

        Positions within 1e-9 m are one, so where one group ends and the next starts at one
        station but for round-off, the next one is there and the first is not.
        """
        rows = [r for r in self.rows(book) if r.z_range[0] <= z + _SAME_Z and z < r.z_range[1] - _SAME_Z]
        return tuple(r.key for r in rows), tuple(r.thickness for r in rows)

    def extents(self, book: PlyBook, hosts: Sequence[str], t_range: tuple[Any, Any] = (0.0, 1.0),
                position: float = 0.0, rule: DropRule | None = None, geo: Any = None,
                zs: Sequence[float] | None = None) -> tuple[Any, ...]:
        """Kernel layer extents of the stack on each host.

        Each ply is one extent per host, named ``"<host>:<key>"``, with the
        ply's thickness, span window and layer key, and stack position
        ``position + k`` for the ``k``-th ply from the inside. ``t_range`` is
        the arc window on the host (numbers or kernel span laws). Give the
        same stack on every host it covers (a skin ply on the cap host too);
        start a stack laid over another at ``position`` past the other's plies.

        With a ``rule``, the plies are staggered across the wall
        (:mod:`plybook.drops`): each ramped end of ``t_range`` becomes a
        kernel ``Inset`` in metres, and the extents take the rule's
        ``mesh_lines``. With ``geo`` (the kernel blade) the stagger tightens
        where a host is too narrow for the rule, sampled at ``zs`` (default
        the drop stations, the midpoints between them and the blade's
        stations). The ramp is steeper than the rule's there, and a
        ``UserWarning`` names the steepest one on each host;
        :meth:`ramp_report` with the same arguments lists them all.

        Each host is staggered on its own, so plies that run on from one host to the
        next are ramped down at the joint between them: give those without a ``rule``.
        With ``geo`` a ``UserWarning`` says where that happens. Another one says where
        plies on the widest side stop before the others, which then stay too narrow.
        """
        from implicit_geometry_kernel.structure import LayerExtent

        if not hosts:
            raise ValueError("give at least one host")
        rows = self.rows(book)
        if rule is None:
            return tuple(
                LayerExtent(f"{host}:{r.key}", host, t_range, r.thickness, r.z_range,
                            position=float(position) + k, layer=r.key, **book[r.ply]._extent_options())
                for host in hosts for k, r in enumerate(rows))
        stagger = Stagger(rows, rule)
        samples = self.samples(book, geo) if zs is None else tuple(float(z) for z in zs)
        out = []
        ramps: list[StaggerRow] = []
        for host in hosts:
            width = _width_law(geo, host)
            for k, r in enumerate(rows):
                inside = [z for z in samples if _covers(r.z_range, z)] or list(r.z_range)
                out.append(LayerExtent(f"{host}:{r.key}", host,
                                       staggered_t_range(stagger, k, t_range, inside, width),
                                       r.thickness, r.z_range, position=float(position) + k,
                                       layer=r.key, mesh_lines=rule.mesh_lines,
                                       **book[r.ply]._extent_options()))
            ramps += _ramps(stagger, host, samples, width)
        _warn_steep(ramps, "PlyStack.ramp_report lists the ramp along the span.")
        _warn_short(stagger, ", ".join(map(repr, hosts)))
        if any(stagger.step):
            window = (min(r.z_range[0] for r in rows), max(r.z_range[1] for r in rows))
            _warn_joints(geo, [(host, t_range, window) for host in hosts], samples, rule)
        return tuple(out)

    def ramp_report(self, book: PlyBook, hosts: Sequence[str], t_range: tuple[Any, Any] = (0.0, 1.0),
                    position: float = 0.0, rule: DropRule | None = None, geo: Any = None,
                    zs: Sequence[float] | None = None) -> tuple[StaggerRow, ...]:
        """The ramp the stagger reaches on each host at the span samples of :meth:`extents`.

        Takes the arguments of :meth:`extents`, so one call can be copied into the
        other; ``t_range`` and ``position`` do not change the ramp. A sample is left out
        where no ply stops short of the host's edge, and where the host is not on the
        blade. ``row.steeper`` is true where the ramp is steeper than the rule's. Empty
        without a ``rule``.
        """
        if not hosts:
            raise ValueError("give at least one host")
        if rule is None:
            return ()
        stagger = Stagger(self.rows(book), rule)
        samples = self.samples(book, geo) if zs is None else tuple(float(z) for z in zs)
        return tuple(row for host in hosts for row in _ramps(stagger, host, samples, _width_law(geo, host)))

    def samples(self, book: PlyBook, geo: Any = None) -> tuple[float, ...]:
        """Span samples for a stagger law: every ply's window ends, the midpoints between them and ``geo``'s stations."""
        ends = _stations(z for r in self.rows(book) for z in r.z_range)
        mids = [0.5 * (a + b) for a, b in zip(ends, ends[1:])]
        stations = [float(s.z) for s in getattr(geo, "stations", ())] if geo is not None else []
        lo, hi = ends[0], ends[-1]
        zs = [*ends, *mids, *(z for z in stations if lo < z < hi)]
        return _stations(zs)


def drop_stations(stacks: Iterable[PlyStack], z_min: float = -math.inf,
                  z_max: float = math.inf) -> tuple[float, ...]:
    """Sorted span positions where any ply of ``stacks`` starts or stops, strictly inside ``(z_min, z_max)``."""
    return _stations((z for s in stacks for z in s.drop_stations(z_min, z_max)), z_min, z_max)


__all__ = ["KEY_SEPARATOR", "PlyGroup", "PlyRow", "PlyStack", "drop_stations", "layer_key", "ply_name"]
