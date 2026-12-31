"""The design-variable map: how a ply group's parameters move each layer (plan P10).

Design moves ply-group parameters: where a group starts and ends, how far apart its
plies drop, its fibre angle and its size (decisions 0004 choice 4 and 0005). A section
or shell tool differentiates its result by one ply of one element's laminate.
:class:`DesignMap` is the link: for each :class:`DesignVariable` it gives

* the rate of every layer's thickness and angle in each element or wall segment, from
  the layer keys and shares the geometry kernel reports (:meth:`DesignMap.layer_rates`),
  named as the section model names its layup parameters (``"L4.p2.thickness"``);
* the rate of every drop station along the span, with the layer keys that start or stop
  there (:meth:`DesignMap.station_rates`). A span end is a mesh station, so a section at
  a fixed ``z`` holds a ply or does not: a start, an end or a drop spacing changes no
  layer there, it moves the station;
* the rate of a staggered ply's edge across the wall, in metres
  (:meth:`DesignMap.inset_rate`).

A group's size is its thickness at its start, ``n_start * t`` with ``t`` the thickness of
one ply, made continuous by letting ``t`` vary with the ply count held.
:func:`round_to_whole_plies` turns a finished design back into whole plies of the book
and reports the difference. Derivation: R6; evidence: V6.

How the share of a layer in a segment changes as an edge moves across the wall is
geometry (rule 16), which the kernel does not report yet. :meth:`DesignMap.layer_rates`
refuses a variable that moves an edge through a partly covered layer instead of leaving
that term out.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass, replace
from typing import Any

import numpy as np

from plybook.book import PlyBook, PlyDefinition
from plybook.drops import _SAME_Z, DropRule, Stagger, _band_width
from plybook.groups import PlyGroup, PlyStack
from plybook.whole_plies import _interchangeable, _nearest, _share

#: What a :class:`DesignVariable` may move.
DESIGN_KINDS = ("start", "end", "drop_spacing", "angle", "thickness")
#: Shares above this are a layer that covers its whole segment.
_WHOLE_SHARE = 1.0 - 1e-9
#: Edge rates below this, relative to the unit of the variable, are no movement.
_NO_RATE = 1e-14


@dataclass(frozen=True)
class DesignVariable:
    """One parameter of one ply group of a stack.

    Attributes
    ----------
    group:
        Index of the group in ``PlyStack.groups`` (0-based, inside first).
    kind:
        ``"start"``: ``z_start`` in metres. ``"end"``: ``z_end`` in metres.
        ``"drop_spacing"``: metres between drops, on a group that sets
        ``drop_spacing``. ``"angle"``: the fibre angle of the group's book ply in
        degrees; it belongs to the book, so it turns every layer of that ply.
        ``"thickness"``: the group's size, ``n_start`` times the thickness of one
        ply, in metres.
    """

    group: int
    kind: str

    def __post_init__(self) -> None:
        if self.kind not in DESIGN_KINDS:
            raise ValueError(f"kind must be one of {DESIGN_KINDS}, got {self.kind!r}")
        if int(self.group) != self.group or self.group < 0:
            raise ValueError(f"group must be a whole number from 0, got {self.group!r}")

    @property
    def label(self) -> str:
        """``"g<n>.<kind>"``, with ``n`` the group's index."""
        return f"g{self.group}.{self.kind}"


@dataclass(frozen=True)
class LayupRate:
    """Rate of one layer of one element's laminate with respect to a design variable.

    ``laminate_id`` is the tool's laminate id where :meth:`DesignMap.layer_rates` was
    given them, else the element's or segment's index; ``ply`` is the layer's index
    (both 0-based, layers inside first); ``kind`` is ``"thickness"`` (``rate`` in
    metres per unit of the variable) or ``"angle"`` (degrees per unit). These are
    the fields of the section model's ``LayupParameter``.
    """

    laminate_id: int
    ply: int
    kind: str
    rate: float

    @property
    def label(self) -> str:
        """The section model's name for the parameter: ``"L<laminate_id>.p<ply + 1>.<kind>"``."""
        return f"L{self.laminate_id}.p{self.ply + 1}.{self.kind}"


@dataclass(frozen=True)
class StationRate:
    """A span position where plies start or stop, and how fast it moves.

    ``rate`` is in metres per unit of the variable; ``started`` and ``stopped`` are
    the layer keys that start and stop there and move at this rate. For a span
    integral of ``f``, a station adds ``rate * (f(root side) - f(tip side))``.
    """

    z: float
    rate: float
    started: tuple[str, ...]
    stopped: tuple[str, ...]


@dataclass(frozen=True)
class _RowRates:
    """Rates of every row's thickness and span window ends, in the order of ``PlyStack.rows``."""

    thickness: np.ndarray
    start: np.ndarray
    end: np.ndarray


def _window_rates(group: PlyGroup, kind: str) -> tuple[float, np.ndarray]:
    """``(d start, d ends)`` of the group's windows, inside first (R6.2 to R6.4)."""
    n = group.drops
    j = np.arange(1, n + 1, dtype=float)
    keep = np.ones(group.n_start - n)
    even = group.drop_spacing is None
    if kind == "start":
        return 1.0, np.concatenate([1.0 - j / (n + 1) if even else np.ones(n), 0.0 * keep])
    if kind == "end":
        return 0.0, np.concatenate([j / (n + 1) if even else np.zeros(n), keep])
    if kind == "drop_spacing":
        return 0.0, np.concatenate([j, 0.0 * keep])
    return 0.0, np.zeros(group.n_start)


def _by_laminate(rates: Sequence[LayupRate], ids: Sequence[int] | None,
                 variable: DesignVariable) -> tuple[LayupRate, ...]:
    """Element rates under the tool's laminate ids, each laminate once."""
    if ids is None:
        return tuple(rates)
    of: dict[int, list[LayupRate]] = {i: [] for i in range(len(ids))}
    for r in rates:
        of[r.laminate_id].append(r)
    found: dict[int, list[LayupRate]] = {}
    for i, lid in enumerate(ids):
        mine = [replace(r, laminate_id=int(lid)) for r in of[i]]
        first = found.setdefault(int(lid), mine)
        if [(r.ply, r.kind) for r in mine] != [(r.ply, r.kind) for r in first] or any(
                not math.isclose(a.rate, b.rate, rel_tol=1e-9) for a, b in zip(mine, first)):
            raise ValueError(f"{variable.label} changes laminate {lid} differently in different elements: "
                             "give them laminates of their own")
    return tuple(r for lid in sorted(found) for r in found[lid])


class DesignMap:
    """The rates of a stack's layers with respect to its ply-group parameters.

    Parameters
    ----------
    stack, book:
        The stack at the current design, and its book.
    rule:
        The drop rule its extents were made with, if any.
    geo:
        The kernel blade, when the stagger was tightened to it
        (``PlyStack.extents(rule=, geo=)``).
    t_range:
        The arc window its extents were made with (``PlyStack.extents(t_range=)``), to whose
        width the stagger was tightened.
    """

    def __init__(self, stack: PlyStack, book: PlyBook, rule: DropRule | None = None, geo: Any = None,
                 t_range: tuple[Any, Any] = (0.0, 1.0)) -> None:
        self.stack = stack
        self.book = book
        self.rule = rule
        self.geo = geo
        self.t_range = t_range
        self.rows = stack.rows(book)
        self._index = {r.key: k for k, r in enumerate(self.rows)}
        self._stagger = None if rule is None else Stagger(self.rows, rule)

    @property
    def variables(self) -> tuple[DesignVariable, ...]:
        """Every variable of the stack: group by group, each book ply's angle once.

        A group has a ``"drop_spacing"`` when it sets one; otherwise its drops
        fill the window and follow its start and end. An angle that is a law of
        span has no single value and is left out.
        """
        out, turned = [], set()
        for i, g in enumerate(self.stack.groups):
            out += [DesignVariable(i, "start"), DesignVariable(i, "end")]
            if g.drop_spacing is not None:
                out.append(DesignVariable(i, "drop_spacing"))
            if g.ply not in turned and not callable(self.book[g.ply].angle):
                turned.add(g.ply)
                out.append(DesignVariable(i, "angle"))
            out.append(DesignVariable(i, "thickness"))
        return tuple(out)

    def _group(self, variable: DesignVariable) -> PlyGroup:
        if variable.group >= len(self.stack.groups):
            raise ValueError(f"{variable.label}: the stack has {len(self.stack.groups)} groups")
        g = self.stack.groups[variable.group]
        if variable.kind == "drop_spacing" and g.drop_spacing is None:
            raise ValueError(f"{variable.label}: the group sets no drop_spacing, so its drops follow its start and end")
        if variable.kind == "angle" and callable(self.book[g.ply].angle):
            raise ValueError(f"{variable.label}: the angle of ply {g.ply!r} is a law of span, not one value")
        return g

    def value(self, variable: DesignVariable) -> float:
        """The variable's value at the current design (metres or degrees)."""
        g = self._group(variable)
        if variable.kind == "start":
            return float(g.z_start)
        if variable.kind == "end":
            return float(g.z_end)
        if variable.kind == "drop_spacing":
            return g.spacing
        if variable.kind == "angle":
            return self.book[g.ply].angle_at(0.0)
        return g.n_start * g.ply_thickness(self.book)

    def moved(self, variable: DesignVariable, value: float) -> DesignMap:
        """The map of the design with ``variable`` at ``value`` and the ply counts held."""
        g = self._group(variable)
        value = float(value)
        if variable.kind == "angle":
            book = PlyBook((replace(d, angle=value) if name == g.ply else d for name, d in self.book.items()),
                           self.book.name)
            return DesignMap(self.stack, book, self.rule, self.geo, self.t_range)
        if variable.kind == "thickness":
            new = replace(g, thickness=value / g.n_start)
        else:
            field = {"start": "z_start", "end": "z_end", "drop_spacing": "drop_spacing"}[variable.kind]
            new = replace(g, **{field: value})  # type: ignore[arg-type]
        groups = list(self.stack.groups)
        groups[variable.group] = new
        return DesignMap(PlyStack(groups, self.stack.name), self.book, self.rule, self.geo, self.t_range)

    def _row_rates(self, variable: DesignVariable) -> _RowRates:
        g = self._group(variable)
        first = sum(h.n_start for h in self.stack.groups[:variable.group])
        rows = slice(first, first + g.n_start)
        out = _RowRates(*(np.zeros(len(self.rows)) for _ in range(3)))
        out.start[rows], out.end[rows] = _window_rates(g, variable.kind)
        if variable.kind == "thickness":
            out.thickness[rows] = 1.0 / g.n_start
        return out

    def station_rates(self, variable: DesignVariable) -> tuple[StationRate, ...]:
        """The span positions that move with ``variable``, sorted, with the layer keys that start or stop there.

        Plies at one position that move at different rates are listed apart.
        Empty for an angle or a thickness. A position at the end of the blade is
        listed too: whether a blade goes on past it is the caller's to know.
        """
        r = self._row_rates(variable)
        found: dict[tuple[float, float], tuple[float, float, list[str], list[str]]] = {}
        for row, start, end in zip(self.rows, r.start, r.end):
            for side, (z, rate) in enumerate(((row.z_range[0], start), (row.z_range[1], end))):
                if rate != 0.0:
                    at = found.setdefault((round(z, 12), round(float(rate), 12)), (z, float(rate), [], []))
                    at[2 + side].append(row.key)  # type: ignore[union-attr]
        return tuple(StationRate(z, rate, tuple(started), tuple(stopped))
                     for _, (z, rate, started, stopped) in sorted(found.items()))

    def inset_rate(self, variable: DesignVariable, key: str, z: float, width: float | None = None) -> float:
        """Rate of the distance at which ply ``key`` stops in from each ramped edge (metres per unit).

        At fixed span ``z`` on a band ``width`` metres wide (``None``: never
        tightened); zero without a drop rule. It is the rate of the rule itself
        (R4.9), which the extents carry exactly at their span samples ``zs``.
        """
        if key not in self._index:
            raise KeyError(f"no layer {key!r} in the stack")
        r = self._row_rates(variable)
        return self._inset_rate(r, self._index[key], float(z), width)

    def _inset_rate(self, r: _RowRates, k: int, z: float, width: float | None) -> float:
        if self._stagger is None:
            return 0.0
        return self._stagger.inset_rate(k, z, width, thickness=r.thickness, start=r.start, end=r.end)

    def layer_rates(self, variable: DesignVariable, layers: Sequence[Sequence[str]],
                    layer_shares: Sequence[Sequence[float]], z: float | Sequence[float], *,
                    hosts: Sequence[str] | None = None, on: Sequence[str] | None = None,
                    angles: Sequence[Sequence[float]] | None = None,
                    laminate_ids: Sequence[int] | None = None) -> tuple[LayupRate, ...]:
        """Rate of every layer's thickness and angle, element by element; zero rates are left out.

        Parameters
        ----------
        variable:
            The design variable.
        layers, layer_shares:
            Per element or segment, the layer keys and the share of its width each
            layer covers, inside first, as the kernel reports them
            (``CutLayerAssignment``, ``LayerAssignment``). The thickness the rate is
            of is the kernel's ``layer_thicknesses``: the ply's thickness times the
            share.
        z:
            Span position of the cut, or one per element.
        hosts:
            Per element, the kernel run it lies on (``CutLayerAssignment.hosts``,
            ``ShellMesh.partition``). Needed with ``on``, and with a ``rule`` and ``geo``.
        on:
            The hosts this stack lies on. Give it where another stack uses the same
            layer keys on other hosts; by default every element's keys are read as
            this stack's. A region takes in its pieces (``"<region>:<piece>"``, a spar
            cap where a web splits it). An angle turns every layer of its ply whatever
            its host.
        angles:
            The fibre angles the kernel reports (``ShellMesh.layer_angles``), as
            :meth:`PlyBook.laminate` takes them: a layer with a finite one takes its
            angle from its fibre rule, so the ply's angle does not turn it.
        laminate_ids:
            Per element, the id of its laminate in the tool that differentiates it. A
            tool that keeps one laminate for equal stacks (the section model's
            ``from_layered_cut``: ``section.geometry.walls[i].laminate_id``) counts every
            element of a laminate in one derivative, so each id is then listed once.
            Default the element's index.

        Raises
        ------
        ValueError
            Lengths that do not match, missing ``hosts``, or elements of one laminate
            whose rates differ (equal stacks of which only some lie on ``on``): they
            need laminates of their own.
        NotImplementedError
            The variable moves an edge of a staggered ply across the wall and the ply
            covers part of an element. The rate of that share is the kernel's to
            report, which it does not do yet (plan P10).
        """
        n = len(layers)
        for name, per in (("layer_shares", layer_shares), ("hosts", hosts), ("angles", angles),
                          ("laminate_ids", laminate_ids)):
            if per is not None and len(per) != n:
                raise ValueError(f"{len(per)} {name} for {n} elements")
        if on is not None and hosts is None:
            raise ValueError("on= names hosts: give each element's host as hosts=")
        ply = self._group(variable).ply
        if variable.kind == "angle":
            return _by_laminate(self._angle_rates(ply, layers, angles), laminate_ids, variable)
        r = self._row_rates(variable)
        zs = np.broadcast_to(np.asarray(z, float), (n,))
        widths: dict[tuple[str, float], float] = {}
        out = []
        for i, (keys, shares) in enumerate(zip(layers, layer_shares)):
            if len(keys) != len(shares):
                raise ValueError(f"element {i}: {len(keys)} layer keys but {len(shares)} shares")
            places = _places(hosts[i], on) if hosts is not None else ()
            if hosts is not None and not places:
                continue
            for p, (key, share) in enumerate(zip(keys, shares)):
                k = self._index.get(key)
                if k is None:
                    continue
                if self._stagger is not None and share < _WHOLE_SHARE and self._stagger.step[k]:
                    at = float(zs[i])
                    if any(abs(self._inset_rate(r, k, at, w)) > _NO_RATE for w in self._widths(places, at, widths)):
                        raise NotImplementedError(
                            f"{variable.label} moves the edge of layer {key!r} across element {i}: the rate of its "
                            "share is not reported by the geometry kernel yet (plan P10)")
                rate = float(share) * float(r.thickness[k])
                if rate != 0.0:
                    out.append(LayupRate(i, p, "thickness", rate))
        return _by_laminate(out, laminate_ids, variable)

    def _angle_rates(self, ply: str, layers: Sequence[Sequence[str]],
                     angles: Sequence[Sequence[float]] | None) -> list[LayupRate]:
        out: list[LayupRate] = []
        for i, keys in enumerate(layers):
            given = [math.nan] * len(keys) if angles is None else angles[i]
            if len(given) != len(keys):
                raise ValueError(f"element {i}: {len(keys)} layer keys but {len(given)} angles")
            out += [LayupRate(i, p, "angle", 1.0) for p, (key, a) in enumerate(zip(keys, given))
                    if key in self.book and self.book[key].name == ply and math.isnan(float(a))]
        return out

    def _widths(self, places: Sequence[str], z: float, known: dict[tuple[str, float], float]) -> list[float | None]:
        """Width at ``z`` of each host the stack may lie on there (``None``: the stagger is not tightened)."""
        if self.geo is None:
            return [None]
        if not places:
            raise ValueError("a stagger tightened to the blade needs each element's host: give hosts=")
        for host in places:
            if (host, z) not in known:
                known[host, z] = _band_width(self.geo, host, z, self.t_range)
        return [known[host, z] for host in places]


def _places(host: str, on: Sequence[str] | None) -> tuple[str, ...]:
    """The hosts a stack may lie on where an element's host is ``host``; empty where it is on none of ``on``.

    The kernel names the pieces of a region ``<region>:<piece>``, and a layer
    hosted on the region covers them. A piece named in ``on`` itself comes before
    its region; without ``on`` it may be either.
    """
    names = tuple(dict.fromkeys((host, host.split(":", 1)[0])))
    return names if on is None else tuple(n for n in names if n in on)[:1]


@dataclass(frozen=True)
class RoundedGroup:
    """How one ply group was rounded to whole plies of its book ply.

    Attributes
    ----------
    group:
        Index of the group in the design's stack.
    ply:
        Its book ply.
    ply_thickness:
        The book ply's ``ply_thickness`` in metres, or ``None`` when the group was
        kept as it is because its ply has none.
    n_start, n_end:
        Whole plies at the start of the window and at its end.
    max_difference:
        Largest difference in thickness between the rounded group and the design,
        anywhere along the span, in metres.
    thickness_ratio:
        Span integral of the rounded thickness over that of the design.
    vanishes:
        True where the design has thickness somewhere and the rounded group has no ply.
    """

    group: int
    ply: str
    ply_thickness: float | None
    n_start: int
    n_end: int
    max_difference: float
    thickness_ratio: float
    vanishes: bool

    @property
    def continuous(self) -> bool:
        """True for a group kept at its design thickness (its ply has no ``ply_thickness``)."""
        return self.ply_thickness is None


@dataclass(frozen=True)
class RoundedStack:
    """The whole-ply stack and its report, one row per group (:func:`round_to_whole_plies`)."""

    stack: PlyStack
    report: tuple[RoundedGroup, ...]


def _profile(group: PlyGroup, t: float, z: np.ndarray) -> np.ndarray:
    """The group's thickness at each of ``z``."""
    return t * np.sum([(a <= z) & (z < b) for a, b in group.windows()], axis=0)


def _alike(a: PlyDefinition, b: PlyDefinition) -> bool:
    """True for two plies that can stand for each other: one ply, or the same card, thickness, angle and role."""
    return a is b or (_interchangeable(a, b) and a.angle == b.angle)


def _spans(a: PlyGroup, b: PlyGroup) -> bool:
    """True where ``a`` lies over the whole span window of ``b``."""
    return a.z_start <= b.z_start + _SAME_Z and a.z_end >= b.z_end - _SAME_Z


def _whole_counts(stack: PlyStack, book: PlyBook) -> dict[int, tuple[int, int]]:
    """Whole plies at the start and the end of each group whose book ply has a ``ply_thickness`` (R6.9, R6.10)."""
    kinds: list[list[int]] = []
    for i, g in enumerate(stack.groups):
        if book[g.ply].ply_thickness is None:
            continue
        for kind in kinds:
            if _alike(book[stack.groups[kind[0]].ply], book[g.ply]):
                kind.append(i)
                break
        else:
            kinds.append([i])
    out: dict[int, tuple[int, int]] = {}
    for kind in kinds:
        # The groups of one window together, the longest window first, and in it the outermost group.
        windows: list[list[int]] = []
        for i in sorted(kind, key=lambda i: (stack.groups[i].z_start - stack.groups[i].z_end, -i)):
            for w in windows:
                if _spans(stack.groups[w[0]], stack.groups[i]) and _spans(stack.groups[i], stack.groups[w[0]]):
                    w.append(i)
                    break
            else:
                windows.append([i])
        for k, w in enumerate(windows):
            members = sorted(w, reverse=True)
            over = [i for wide in windows[:k] for i in wide if _spans(stack.groups[wide[0]], stack.groups[w[0]])]
            most: list[int] | None = None
            ends = []
            for last in (False, True):
                c = [_plies_at_end(stack.groups[i], book, last) for i in members]
                if len(members) == 1 and not over:
                    most = [int(_nearest(c[0]))]
                else:
                    z = stack.groups[w[0]].z_end if last else stack.groups[w[0]].z_start
                    design = sum(_present(stack.groups[i], z, last) * stack.groups[i].ply_thickness(book)
                                 / float(book[stack.groups[i].ply].ply_thickness or 1.0) for i in over)
                    rounded = [_whole_group(stack.groups[i], *out[i]) for i in over]
                    whole = sum(_present(r, z, last) for r in rounded if r is not None)
                    total = max(0, int(_nearest(sum(c) + design)) - whole)
                    most = [min(total, most[0]) if most else total] if len(c) == 1 else _share(total, c, most)
                ends.append(most)
            out.update({i: (start, end) for i, start, end in zip(members, *ends)})
    return out


def _plies_at_end(g: PlyGroup, book: PlyBook, last: bool) -> float:
    """The group's thickness at the start of its window, or at its end, in plies of the book."""
    n = g.n_start - g.drops if last else g.n_start
    return n * g.ply_thickness(book) / float(book[g.ply].ply_thickness or 1.0)


def _present(g: PlyGroup, z: float, before: bool) -> int:
    """Plies of the group just after ``z``, or just ``before`` it."""
    if before:
        return sum(1 for a, b in g.windows() if a < z - _SAME_Z and z <= b + _SAME_Z)
    return sum(1 for a, b in g.windows() if a <= z + _SAME_Z and z < b - _SAME_Z)


def _whole_group(g: PlyGroup, whole: int, whole_end: int) -> PlyGroup | None:
    """The group with ``whole`` plies of the book dropping to ``whole_end``, or ``None`` with no ply."""
    if not whole:
        return None
    drops = whole - whole_end
    spacing = None
    if g.drop_spacing is not None and g.drops and drops:
        spacing = g.drops * g.drop_spacing / drops
    return PlyGroup(g.ply, whole, g.z_start, g.z_end, n_end=whole_end, drop_spacing=spacing)


def round_to_whole_plies(stack: PlyStack, book: PlyBook) -> RoundedStack:
    """A design's stack with every group made of whole plies of the book (decision 0005).

    The group's thickness at its start and at its end each become the nearest whole
    number of the book ply's ``ply_thickness``, by the rule of
    :func:`~plybook.whole_ply_extents` (R5.1). The plies drop evenly over the same
    window; a group with its own ``drop_spacing`` keeps the length its drops take. A
    group whose book ply has no ``ply_thickness`` is kept as it is, and a group
    left with no ply at its start is left out. The report has a row for each.

    Groups of one ply (the same card, ply thickness, angle and role) share their rounding, as
    the layers of a wall do (R6.10). Over one span window their total at each end is the nearest
    whole number, an odd ply between equal groups going to the outer one. A group inside a
    longer one's window takes what the longer one leaves of the rounded total.

    Raises
    ------
    ValueError
        No group is left.
    """
    groups, report = [], []
    counts = _whole_counts(stack, book)
    for i, g in enumerate(stack.groups):
        tp = book[g.ply].ply_thickness
        if tp is None:
            groups.append(g)
            report.append(RoundedGroup(i, g.ply, None, g.n_start, g.n_start - g.drops, 0.0, 1.0, False))
            continue
        t = g.ply_thickness(book)
        whole, whole_end = counts[i]
        new = _whole_group(g, whole, whole_end)
        if new is not None:
            groups.append(new)
        knots = np.unique([v for h in (g, new) if h is not None for w in h.windows() for v in w])
        mid, length = 0.5 * (knots[1:] + knots[:-1]), np.diff(knots)
        design = _profile(g, t, mid)
        rounded = np.zeros_like(design) if new is None else _profile(new, tp, mid)
        report.append(RoundedGroup(i, g.ply, float(tp), whole, whole_end, float(np.max(np.abs(rounded - design))),
                                   float(rounded @ length) / float(design @ length),
                                   bool(np.any((design > 0.0) & (rounded == 0.0)))))
    if not groups:
        raise ValueError("the groups of the stack come to less than half a ply: nothing is left after rounding")
    return RoundedStack(PlyStack(groups, stack.name), tuple(report))


__all__ = ["DESIGN_KINDS", "DesignMap", "DesignVariable", "LayupRate", "RoundedGroup", "RoundedStack", "StationRate",
           "round_to_whole_plies"]
