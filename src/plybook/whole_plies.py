"""windIO layer thickness as whole plies (plan P11, decision 0005).

The geometry kernel places each layer of a windIO table as layer extents
(``blade.layer_extents_from_windio``): a band on a host, a span window, a stack position,
the layer's key and the file's thickness, a continuous law of span. Decision 0005 says
every thickness comes from the ply book. :func:`whole_ply_extents` turns each extent
whose book ply has a ``ply_thickness`` into one extent per whole ply:

* the ply count at span ``z`` is the nearest whole number of plies,
  ``n(z) = round(T(z) / t_ply)``;
* ply ``k`` lies where ``n(z) >= k``, that is where ``T(z) >= (k - 1/2) t_ply``. Its
  span ends are the crossings of that level, found exactly on the file's piecewise
  linear thickness, and become drop stations on the kernel's mesh;
* every ply keeps the kernel's band (host, arc window) and the layer's place in the
  stack. Inside the layer, ply 1 runs longest and lies outermost, so the shorter plies
  drop on the inner face, as in a :class:`~plybook.PlyGroup`;
* with a :class:`~plybook.DropRule`, the plies are also staggered across the wall.

With ``per_ply=False`` the same plies are handed over layer by layer: each layer keeps its
own key and its thickness is the step law ``n(z) t_ply``. A stack of many thin plies then
gives an element one key per layer, and only the layer's own ends are drop stations.

Where the table splits one material into two layers of a wall (the two faces of a web, the
outer and inner skin), the layers share their rounding: the wall is the nearest whole number of plies, and an odd
ply between two equal faces goes to the outer one. :attr:`WholePlies.splits` lists where
that gives a layer a ply more or fewer than its own thickness would, or none.

A layer whose book ply has no ``ply_thickness`` (a core, a bond line) keeps the file's
continuous thickness. :attr:`WholePlies.report` lists, layer by layer, how far the whole
plies are from the file's thickness, and which layers were kept continuous. Derivation:
R5; evidence: V5.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass, replace
from typing import Any

import numpy as np

from plybook.book import PlyBook, PlyDefinition
from plybook.drops import (DropRule, Stagger, StaggerRow, _covers, _ramps, _samples, _stations, _warn_joints, _warn_short, _warn_steep, _width_law,
                           staggered_t_range)
from plybook.groups import PlyRow, _new_key
from plybook.windio import key_by_surface

#: Span samples taken across an extent whose thickness is a law without knots.
DEFAULT_SAMPLES = 65


@dataclass(frozen=True)
class WholePlyRow:
    """How one windIO layer was turned into whole plies, over every host it lies on.

    Attributes
    ----------
    layer:
        The layer's key (its windIO name), as the kernel placed it.
    ply_thickness:
        The book ply's ``ply_thickness`` in metres, or ``None`` when the layer was
        kept continuous.
    max_plies:
        The most plies the layer has anywhere (0 for a continuous layer).
    max_difference:
        Largest ``|n(z) t_ply - T(z)|`` in metres over the samples and level crossings
        (0 for a continuous layer). At most ``t_ply / 2`` for a layer rounded on its own;
        a layer that shares its rounding (:class:`SplitLayerRow`) can be up to one ply off.
    thickness_ratio:
        Span integral of the whole-ply thickness over that of the file's, summed over
        hosts: the change in the layer's material per unit arc width (1 for a
        continuous layer).
    vanishes:
        True where the file's thickness is positive and the layer has no ply somewhere:
        it is under half a ply there, or under one ply and shares its rounding.
    """

    layer: str
    ply_thickness: float | None
    max_plies: int
    max_difference: float
    thickness_ratio: float
    vanishes: bool

    @property
    def continuous(self) -> bool:
        """True for a layer kept at the file's thickness (its ply has no ``ply_thickness``)."""
        return self.ply_thickness is None


@dataclass(frozen=True)
class SplitLayerRow:
    """A span where layers of one ply share a wall's total and are uneven for it, or one has no ply.

    A row is made where a layer has a ply more or fewer than its own thickness would give,
    and where a layer has no ply and another has (:attr:`without_ply`).

    With two faces of equal thickness these are the spans where the wall's total is an odd
    number of plies: the outer face has one ply more than the inner one.

    Attributes
    ----------
    host:
        The wall, as the kernel names it.
    layers:
        The keys of the layers that share the total, outermost first; a layer on a wider
        band than the others comes before them.
    z_range:
        The span, in metres.
    plies:
        The plies of each of ``layers`` there.
    """

    host: str
    layers: tuple[str, ...]
    z_range: tuple[float, float]
    plies: tuple[int, ...]

    @property
    def without_ply(self) -> tuple[str, ...]:
        """The layers with no ply there, such as the one face of a web whose two faces come to one ply.

        The wall is one-sided there: its bending stiffness is far below the file's, so do not
        use it for web buckling or local bending (R5, section 5).
        """
        return tuple(k for k, n in zip(self.layers, self.plies) if n == 0)


@dataclass(frozen=True)
class WholePlies:
    """The whole-ply extents and their reports (:func:`whole_ply_extents`).

    Attributes
    ----------
    extents:
        The kernel layer extents.
    report:
        How each layer was turned into whole plies, one row per layer.
    splits:
        Where layers of the same ply in one wall share their rounding and one has a ply
        more or fewer than its own thickness would give, or has no ply while another has.
    ramps:
        With a drop rule, the ramp each layer's stagger reaches on each host at its span
        samples; ``row.steeper`` is true where it is steeper than the rule's.
    """

    extents: tuple[Any, ...]
    report: tuple[WholePlyRow, ...]
    splits: tuple[SplitLayerRow, ...] = ()
    ramps: tuple[StaggerRow, ...] = ()

    def row(self, layer: str) -> WholePlyRow:
        """The report row of ``layer``."""
        for r in self.report:
            if r.layer == layer:
                return r
        raise KeyError(f"no layer {layer!r} in the report")


def _thickness_samples(extent: Any, zs: Sequence[float] | None) -> tuple[np.ndarray, np.ndarray]:
    """The extent's thickness at span samples: a table law's own knots, else ``zs`` or an even grid."""
    from implicit_geometry_kernel.structure import TableLaw, ThicknessField

    z0, z1 = (float(v) for v in extent.z_range)
    th = extent.thickness
    if isinstance(th, ThicknessField):
        raise ValueError(f"layer extent {extent.name!r}: a thickness that varies across the band (ThicknessField) "
                         "cannot be counted in whole plies")
    if isinstance(th, TableLaw):
        inner = [float(z) for z in th.z if z0 < float(z) < z1]
    elif zs is not None:
        inner = [float(z) for z in zs if z0 < float(z) < z1]
    elif callable(th):
        inner = list(np.linspace(z0, z1, DEFAULT_SAMPLES)[1:-1])
    else:
        inner = []
    z = np.array([z0, *inner, z1], float)
    t = np.full(z.shape, float(th)) if not callable(th) else np.asarray(th(z), float).reshape(z.shape)
    return z, t


def _crossings(z: np.ndarray, c: np.ndarray, levels: np.ndarray) -> np.ndarray:
    """Span positions where the piecewise linear ``c(z)`` crosses any of ``levels``."""
    out = []
    for i in range(len(z) - 1):
        a, b = c[i], c[i + 1]
        if a == b:
            continue
        mask = (levels > min(a, b)) & (levels < max(a, b))
        for h in levels[np.flatnonzero(mask)]:
            out.append(z[i] + (h - a) / (b - a) * (z[i + 1] - z[i]))
    return np.array(out, float)


@dataclass(frozen=True)
class _Counts:
    """A layer's ply count: ``n[i]`` plies between ``grid[i]`` and ``grid[i + 1]``, at most ``kmax``."""

    grid: np.ndarray
    n: np.ndarray
    kmax: int

    def windows(self) -> dict[int, list[tuple[float, float]]]:
        """Span windows of each ply ``k`` (from 1), where the count is at least ``k``."""
        out: dict[int, list[tuple[float, float]]] = {}
        for k in range(1, self.kmax + 1):
            runs: list[tuple[float, float]] = []
            for j in (int(i) for i in np.flatnonzero(self.n >= k)):
                a, b = float(self.grid[j]), float(self.grid[j + 1])
                if runs and math.isclose(runs[-1][1], a, rel_tol=0.0, abs_tol=1e-12):
                    runs[-1] = (runs[-1][0], b)
                else:
                    runs.append((a, b))
            out[k] = [r for r in runs if r[1] - r[0] > 1e-12]
        return out


#: Plies by which a thickness may miss a half or a whole number through round-off.
_ROUND_OFF = 1e-9


def _nearest(c: Any) -> np.ndarray:
    """The nearest whole number, a half rounding up, also one that round-off left just below it (R5.1)."""
    return np.floor(np.asarray(c, float) + 0.5 + _ROUND_OFF)


def _own_counts(z: np.ndarray, c: np.ndarray) -> _Counts:
    """The ply count of a layer rounded on its own: ``round(c)`` on the piecewise linear ``c(z)``."""
    kmax = int(_nearest(c.max())) if c.size else 0
    grid = np.unique(np.concatenate([z, _crossings(z, c, np.arange(1, kmax + 1) - 0.5)]))
    return _Counts(grid, _nearest(np.interp(0.5 * (grid[1:] + grid[:-1]), z, c)), kmax)


#: A layer covers another's band where it falls short of either edge by at most this part of
#: the host's width, and at most :data:`BAND_SLACK` of that band's own width.
BAND_TOLERANCE = 0.01
#: The most of a narrow band's own width that may stick out at either edge of the layer over it.
BAND_SLACK = 0.1


@dataclass(frozen=True)
class _Layer:
    """One extent of a wall with its ply and its thickness ``c`` in plies at the samples ``z``."""

    index: int
    extent: Any
    ply: PlyDefinition
    z: np.ndarray
    c: np.ndarray

    def plies(self, z: Any) -> np.ndarray:
        """The thickness at ``z``, in plies."""
        return np.asarray(np.interp(z, self.z, self.c))

    def present(self, z: float) -> bool:
        return bool(self.z[0] < z < self.z[-1])

    def band(self, z: Any) -> tuple[np.ndarray, np.ndarray]:
        """The band's edges; one with an edge in metres is known only once the kernel places it."""
        if self.extent.has_insets:
            nan = np.full(np.shape(z), math.nan)
            return nan, nan
        t0, t1 = self.extent.t_window(z)
        return np.asarray(t0, float), np.asarray(t1, float)

    def covers(self, other: _Layer, z: float) -> bool:
        """True where this layer lies over the whole band of ``other`` at ``z``, in the same ply."""
        a, b = self.ply, other.ply
        if not (self.present(z) and (a.fibre is not None or math.isclose(a.angle_at(z), b.angle_at(z), abs_tol=1e-9))):
            return False
        if self.extent.t_range == other.extent.t_range:
            return True
        return bool(np.all([m >= 0.0 for m in self.margins(other, z)]))

    def margins(self, other: _Layer, z: Any) -> list[np.ndarray]:
        """What is left of each slack at each edge of ``other``'s band: none is negative where this layer covers it."""
        (a0, a1), (b0, b1) = self.band(z), other.band(z)
        return [gap + slack for gap in (b0 - a0, a1 - b1) for slack in (BAND_TOLERANCE, BAND_SLACK * (b1 - b0))]


def _interchangeable(a: PlyDefinition, b: PlyDefinition) -> bool:
    """True for two plies of one material card, ply thickness, role and fibre rule."""
    return (a.ply_thickness == b.ply_thickness and a.structural == b.structural and a.fibre == b.fibre
            and (a.material is b.material or a.material == b.material))


def _span_knots(e: Any) -> list[float]:
    """The knots of a band's edges and its span ends."""
    return [float(v) for t in e.t_range for v in getattr(t, "z", ())] + [float(v) for v in e.z_range]


@dataclass(frozen=True)
class _Band:
    """Layers of one band at one span position (outermost first) and the wider ones over it, counted before."""

    layers: tuple[_Layer, ...]
    wider: tuple[_Layer, ...]


def _bands(layers: Sequence[_Layer], z: float) -> list[_Band]:
    """The bands of the layers present at ``z``, the widest first."""
    def order(a: _Layer) -> tuple[float, float, int]:
        t0, t1 = a.band(z)
        width = float(t1 - t0)
        return 0.0 if math.isnan(width) else -round(width, 9), -a.extent.position, -a.index

    here = sorted((a for a in layers if a.present(z)), key=order)
    bands: list[list[_Layer]] = []
    for b in here:
        for band in bands:
            if all(a.covers(b, z) and b.covers(a, z) for a in band):
                band.append(b)
                break
        else:
            bands.append([b])
    return [_Band(tuple(sorted(band, key=lambda a: (-a.extent.position, -a.index))),
                  tuple(a for wide in bands[:i] for a in wide if a.covers(band[0], z)))
            for i, band in enumerate(bands)]


def _share(total: int, c: Sequence[float], most: Sequence[int] | None = None) -> list[int]:
    """``total`` plies over layers ``c`` plies thick: whole parts first, then the largest remainders, outermost first.

    Where wider layers or longer groups leave more than one ply for each, the rounds go on; where they leave less
    than the whole parts, plies come off the smallest remainders, innermost first. No layer gets more than its
    ``most``, where that is given; what it leaves goes on to the next.
    """
    n = [math.floor(v + _ROUND_OFF) for v in c]
    by_remainder = sorted(range(len(c)), key=lambda i: (-round(c[i] - n[i], 9), i))
    while sum(n) < total and (room := [i for i in by_remainder if most is None or n[i] < most[i]]):
        for i in room[:total - sum(n)]:
            n[i] += 1
    while (over := sum(n) - total) > 0:
        for i in [i for i in reversed(by_remainder) if n[i]][:over]:
            n[i] -= 1
    return n


def _shared_counts(layers: Sequence[_Layer]) -> tuple[dict[int, _Counts], list[SplitLayerRow]]:
    """Counts of the layers of one ply in one wall that share their rounding, by extent index (R5.6, R5.7).

    A layer that shares its band with no other is left out: it is rounded on its own.
    """
    knots = [v for a in layers for v in (*a.z, *_span_knots(a.extent))]
    base = np.unique(np.array(knots, float))
    # Where one band comes to cover another between samples.
    for a in layers:
        for b in layers:
            if a is not b:
                for margin in a.margins(b, base):
                    if np.all(np.isfinite(margin)):
                        knots.extend(_crossings(base, margin, np.array([0.0])))
    base = np.unique(np.array(knots, float))
    cells = [(a, b, _bands(layers, 0.5 * (a + b))) for a, b in zip(base[:-1].tolist(), base[1:].tolist())]
    shared = {a.index: a for _, _, bands in cells for band in bands if len(band.layers) > 1 or band.wider
              for a in band.layers}
    grids: dict[int, list[float]] = {i: [] for i in shared}
    counts: dict[int, list[int]] = {i: [] for i in shared}
    rows: list[SplitLayerRow] = []
    for lo, hi, bands in cells:
        grid = np.unique(np.concatenate([_switches(lo, hi, band) for band in bands] + [np.array([lo, hi])])).tolist()
        for start, end in zip(grid[:-1], grid[1:]):
            mid = 0.5 * (start + end)
            n: dict[int, int] = {}
            for band in bands:
                c = [float(a.plies(mid)) for a in band.layers]
                alone = [int(_nearest(v)) for v in c]
                found = alone
                if len(c) > 1 or band.wider:
                    total = int(_nearest(sum(c) + sum(float(a.plies(mid)) for a in band.wider)))
                    total = max(0, total - sum(n[a.index] for a in band.wider))
                    found = _share(total, c) if len(c) > 1 else [total]
                n.update(zip((a.index for a in band.layers), found))
                together = (*band.wider, *band.layers)
                one_sided = any(n[a.index] for a in together) and 0 in found
                if found != alone or (len(together) > 1 and one_sided):
                    _extend(rows, SplitLayerRow(together[0].extent.host, tuple(a.extent.layer for a in together),
                                                (start, end), tuple(n[a.index] for a in together)))
            for i in n.keys() & shared.keys():
                grids[i] += [end] if grids[i] else [start, end]
                counts[i].append(n[i])
    return {i: _Counts(np.array(grids[i]), np.array(counts[i], float), max(counts[i])) for i in shared}, rows


def _switches(lo: float, hi: float, band: _Band) -> np.ndarray:
    """Where the counts of a band's layers may change between ``lo`` and ``hi``."""
    ends = np.array([lo, hi])
    c = [a.plies(ends) for a in band.layers]
    total = np.sum([*c, *(a.plies(ends) for a in band.wider)], axis=0)
    laws = [(total, 0.5), *((v, 0.5) for v in c)]
    if len(c) > 1:  # the whole parts, and the order of the remainders
        laws += [(v, 0.0) for v in c] + [(u - v, 0.0) for i, u in enumerate(c) for v in c[i + 1:]]
    return np.concatenate([_crossings(ends, v, np.arange(math.floor(v.min()), math.ceil(v.max()) + 1) + shift)
                           for v, shift in laws])


def _extend(rows: list[SplitLayerRow], new: SplitLayerRow) -> None:
    """Add ``new`` to ``rows``, joined to the row it carries on from."""
    for i, r in enumerate(rows):
        if r.z_range[1] == new.z_range[0] and replace(r, z_range=new.z_range) == new:
            rows[i] = replace(r, z_range=(r.z_range[0], new.z_range[1]))
            return
    rows.append(new)


def _counted(extents: Sequence[Any], book: PlyBook, zs: Sequence[float] | None,
             ) -> tuple[dict[int, tuple[np.ndarray, np.ndarray, _Counts]], list[SplitLayerRow]]:
    """Thickness samples and ply counts of each extent made of whole plies, by its index, and the split layers."""
    walls: dict[str, list[list[_Layer]]] = {}
    for i, e in enumerate(extents):
        d = book[e.layer]
        if d.ply_thickness is None:
            continue
        if e.z_range is None:
            raise ValueError(f"layer extent {e.name!r}: needs a span window to count its plies along")
        z, t = _thickness_samples(e, zs)
        layer = _Layer(i, e, d, z, t / float(d.ply_thickness))
        groups = walls.setdefault(e.host, [])
        for g in groups:
            if _interchangeable(g[0].ply, d):
                g.append(layer)
                break
        else:
            groups.append([layer])
    out: dict[int, tuple[np.ndarray, np.ndarray, _Counts]] = {}
    splits: list[SplitLayerRow] = []
    for g in (g for groups in walls.values() for g in groups):
        shared, rows = _shared_counts(g) if len(g) > 1 else ({}, [])
        splits += rows
        for a in g:
            out[a.index] = a.z, a.c, shared.get(a.index) or _own_counts(a.z, a.c)
    return out, splits


def _stepped(e: Any, tp: float, counts: _Counts, fibre: dict[str, Any]) -> list[Any]:
    """``e`` with the thickness ``n(z) t_ply``: one extent per span run that has a ply.

    A step is two knots of a table law one floating-point step apart, so the count on
    either side of a drop is exact; at the drop itself it is the count before it.
    """
    from implicit_geometry_kernel.structure import TableLaw

    runs: list[tuple[list[float], list[float]]] = []
    for a, b, count in zip(counts.grid[:-1], counts.grid[1:], counts.n):
        if count < 1:
            continue
        if runs and runs[-1][0][-1] == a:
            knots, values = runs[-1]
            if values[-1] == count * tp:  # no drop here: move the end on
                knots[-1] = float(b)
                continue
            start = float(np.nextafter(a, np.inf))
            if start >= b:
                continue
            knots += [start, float(b)]
            values += [count * tp] * 2
        else:
            runs.append(([float(a), float(b)], [count * tp] * 2))
    return [replace(e, name=e.name + (f".{j}" if j else ""), thickness=TableLaw(knots, values),
                    z_range=(knots[0], knots[-1]), **fibre)
            for j, (knots, values) in enumerate(runs)]


def whole_ply_extents(extents: Sequence[Any], book: PlyBook, *, rule: DropRule | None = None, geo: Any = None,
                      zs: Sequence[float] | None = None, per_ply: bool = True) -> WholePlies:
    """The whole plies of each windIO layer extent, as kernel layer extents (plan P11, decision 0005).

    Layers of one ply (the same card, ply thickness, angle and role) on one host share their
    rounding. On one band, their total is the nearest whole number of plies, and what is over
    the whole plies of each goes to the largest remainders, the outermost first. Where one is
    wider and lies over the whole band of the other, it is rounded on its own and the narrower
    one takes the rest of the total. A layer that shares its band with no other is rounded on
    its own.

    Parameters
    ----------
    extents:
        The kernel's layer extents of a windIO table (``blade.layer_extents_from_windio``),
        each keyed by its layer's name, which must name a ply of ``book``. An off-axis layer
        takes the key of its side of the blade (:func:`~plybook.key_by_surface`), and
        is reported by side.
    book:
        The ply book, normally ``book_from_windio`` of the same table; a ply's
        ``ply_thickness`` (windIO ``ply_t``) sets the count.
    rule:
        A drop rule: staggers each layer's plies across the wall as
        :meth:`PlyStack.extents` does, the extents taking the rule's ``mesh_lines``.
        Without one, every ply keeps the band's full arc window.
    geo:
        The kernel blade, for a ``rule`` to tighten its stagger where a layer's band on a host is too
        narrow (``blade.host_width``), read at the layer's thickness knots and at the samples of
        :meth:`PlyStack.extents`. The ramp is steeper than the rule's there, and a
        ``UserWarning`` names the steepest one on each host. Another one says where a layer runs
        on from one host to the next and the rule ramps it at the joint.
    zs:
        Span samples for a thickness law that has no knots of its own; default an
        even grid of :data:`DEFAULT_SAMPLES` per extent.
    per_ply:
        ``True`` (default): one extent per ply. ``False``: one extent per layer (and per
        span run, where the layer stops and starts again) under the layer's own key, its
        thickness the step law ``n(z) t_ply``. The plies and the report are the same.

    Returns
    -------
    WholePlies
        The extents, with each ply's key ``"<layer>#<k>"`` (``k`` from 1, ply 1 the
        longest and outermost of its layer), the ply's thickness and span window,
        the band of the extent it came from and a stack position inside the layer's;
        continuous layers' extents unchanged; the report, one row per layer; the spans
        where a layer has a ply more or fewer because it shares its wall's total, or none;
        and with a ``rule`` the ramps it reaches.

    Raises
    ------
    KeyError
        A layer key the book does not define.
    ValueError
        An extent with no span window, a thickness that varies across its band, or a
        ``rule`` with ``per_ply=False`` (a stagger gives each ply its own band). A ply's key
        that is also the name of another ply in the book.
    """
    from implicit_geometry_kernel.structure import LayerExtent

    if rule is not None and not per_ply:
        raise ValueError("a drop rule staggers the plies of a layer: it needs per_ply=True")
    out: list[Any] = []
    ramps: list[StaggerRow] = []
    bands: dict[str, list[tuple[str, tuple[Any, Any], tuple[float, float]]]] = {}
    stats: dict[str, dict[str, Any]] = {}
    named = [e.layer for e in extents]  # a layer has one name on both sides of the blade
    extents = key_by_surface(extents, book)
    counted, splits = _counted(extents, book, zs)
    for index, e in enumerate(extents):
        d = book[e.layer]
        st = stats.setdefault(e.layer, {"t": d.ply_thickness, "k": 0, "diff": 0.0, "file": 0.0, "ply": 0.0,
                                        "vanish": False})
        if d.ply_thickness is None:
            out.append(e if d.fibre is None else replace(e, fibre=d.fibre))
            continue
        z, c, counts = counted[index]
        tp = float(d.ply_thickness)
        kmax, windows, grid = counts.kmax, counts.windows(), counts.grid
        cg = np.interp(grid, z, c)
        between = np.maximum(np.abs(counts.n - cg[:-1]), np.abs(counts.n - cg[1:]))  # either side of a drop
        st["k"] = max(st["k"], kmax)
        st["diff"] = max(st["diff"], tp * float(np.max(between)))
        st["file"] += tp * float(np.sum(0.5 * (c[1:] + c[:-1]) * np.diff(z)))
        st["ply"] += tp * sum(b - a for runs in windows.values() for a, b in runs)
        gone = (counts.n < 1) & (cg[:-1] + cg[1:] > 0.0) & (np.diff(grid) > 1e-12)
        st["vanish"] = st["vanish"] or bool(np.any(gone))
        if not per_ply:
            out.extend(_stepped(e, tp, counts, d._extent_options()))
            continue
        # Inside first: the plies that drop first (highest k) are innermost.
        plies = [(k, j, w) for k in range(kmax, 0, -1) for j, w in enumerate(windows[k])]
        rows = [PlyRow(_new_key(book, e.layer, k), e.layer, tp, w) for k, _, w in plies]
        stagger = Stagger(rows, rule) if rule is not None and rows else None
        width = _width_law(geo, e.host, e.t_range) if stagger is not None else None
        # Without a blade the inset is one number. With one it follows the band's width, sampled as in PlyStack.extents too.
        at = [float(v) for v in grid]
        if width is not None:
            at = list(_stations([*at, *_samples((z for r in rows for z in r.z_range), geo)]))
        if stagger is not None:
            ramps += _ramps(stagger, e.host, at, width, e.layer)
            _warn_short(stagger, repr(e.host), e.layer)
            if any(stagger.step):
                bands.setdefault(named[index], []).append((e.host, e.t_range, (float(grid[0]), float(grid[-1]))))
        for i, ((k, j, w), r) in enumerate(zip(plies, rows)):
            t_range = e.t_range
            if stagger is not None:
                inside = [v for v in at if _covers(w, v)] or list(w)
                t_range = staggered_t_range(stagger, i, e.t_range, inside, width)
            out.append(LayerExtent(
                f"{e.name}#{k}" + (f".{j}" if j else ""), e.host, t_range, tp, w,
                position=e.position + 0.5 * (kmax - k) / kmax, layer=r.key,
                mesh_lines=rule.mesh_lines if rule is not None else e.mesh_lines, **d._extent_options()))
    report = tuple(
        WholePlyRow(layer, s["t"], s["k"], s["diff"], (s["ply"] / s["file"]) if s["t"] is not None and s["file"] > 0
                    else 1.0, s["vanish"])
        for layer, s in stats.items())
    _warn_steep(ramps, "WholePlies.ramps lists the ramp along the span.")
    if rule is not None:
        stations = [float(s.z) for s in getattr(geo, "stations", ())]
        for layer, on in bands.items():
            _warn_joints(geo, on, [*(z for _, _, w in on for z in w), *stations], rule, layer)
    return WholePlies(tuple(out), report, tuple(splits), tuple(ramps))


__all__ = ["BAND_SLACK", "BAND_TOLERANCE", "DEFAULT_SAMPLES", "SplitLayerRow", "WholePlies", "WholePlyRow", "whole_ply_extents"]
