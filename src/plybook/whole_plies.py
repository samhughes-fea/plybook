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

from plybook.book import PlyBook
from plybook.drops import DropRule, Stagger, StaggerRow, _ramps, _warn_steep, _width_law, staggered_t_range
from plybook.groups import PlyRow, layer_key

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
        (0 for a continuous layer). At most ``t_ply / 2`` by construction.
    thickness_ratio:
        Span integral of the whole-ply thickness over that of the file's, summed over
        hosts: the change in the layer's material per unit arc width (1 for a
        continuous layer).
    vanishes:
        True where the file's thickness is positive but under half a ply somewhere,
        so the layer has no ply there.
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
class WholePlies:
    """The whole-ply extents and their reports (:func:`whole_ply_extents`).

    Attributes
    ----------
    extents:
        The kernel layer extents.
    report:
        How each layer was turned into whole plies, one row per layer.
    ramps:
        With a drop rule, the ramp each layer's stagger reaches on each host at its span
        samples; ``row.steeper`` is true where it is steeper than the rule's.
    """

    extents: tuple[Any, ...]
    report: tuple[WholePlyRow, ...]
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


def _ply_windows(z: np.ndarray, c: np.ndarray) -> tuple[int, dict[int, list[tuple[float, float]]], np.ndarray, np.ndarray]:
    """Span windows of each ply ``k`` (from 1) where ``round(c) >= k``, with the refined grid and counts."""
    kmax = int(np.floor(float(c.max()) + 0.5)) if c.size else 0
    levels = np.arange(1, kmax + 1) - 0.5
    grid = np.unique(np.concatenate([z, _crossings(z, c, levels)]))
    cg = np.interp(grid, z, c)
    mids = 0.5 * (grid[1:] + grid[:-1])
    cm = np.interp(mids, z, c)
    windows: dict[int, list[tuple[float, float]]] = {}
    for k in range(1, kmax + 1):
        on = cm >= k - 0.5
        runs: list[tuple[float, float]] = []
        for j in (int(i) for i in np.flatnonzero(on)):
            a, b = float(grid[j]), float(grid[j + 1])
            if runs and math.isclose(runs[-1][1], a, rel_tol=0.0, abs_tol=1e-12):
                runs[-1] = (runs[-1][0], b)
            else:
                runs.append((a, b))
        windows[k] = [r for r in runs if r[1] - r[0] > 1e-12]
    return kmax, windows, grid, cg


def _stepped(e: Any, tp: float, grid: np.ndarray, z: np.ndarray, c: np.ndarray, fibre: dict[str, Any]) -> list[Any]:
    """``e`` with the thickness ``n(z) t_ply``: one extent per span run that has a ply.

    A step is two knots of a table law one floating-point step apart, so the count on
    either side of a drop is exact; at the drop itself it is the count before it.
    """
    from implicit_geometry_kernel.structure import TableLaw

    n = np.floor(np.interp(0.5 * (grid[1:] + grid[:-1]), z, c) + 0.5)
    runs: list[tuple[list[float], list[float]]] = []
    for a, b, count in zip(grid[:-1], grid[1:], n):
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

    Parameters
    ----------
    extents:
        The kernel's layer extents of a windIO table (``blade.layer_extents_from_windio``),
        each keyed by its layer's name, which must name a ply of ``book``.
    book:
        The ply book, normally ``book_from_windio`` of the same table; a ply's
        ``ply_thickness`` (windIO ``ply_t``) sets the count.
    rule:
        A drop rule: staggers each layer's plies across the wall as
        :meth:`PlyStack.extents` does, the extents taking the rule's ``mesh_lines``.
        Without one, every ply keeps the band's full arc window.
    geo:
        The kernel blade, for a ``rule`` to tighten its stagger where a host is too
        narrow (``blade.host_width``). The ramp is steeper than the rule's there, and a
        ``UserWarning`` names the steepest one on each host.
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
        continuous layers' extents unchanged; the report, one row per layer; and with a
        ``rule`` the ramps it reaches.

    Raises
    ------
    KeyError
        A layer key the book does not define.
    ValueError
        An extent with no span window, a thickness that varies across its band, or a
        ``rule`` with ``per_ply=False`` (a stagger gives each ply its own band).
    """
    from implicit_geometry_kernel.structure import LayerExtent

    if rule is not None and not per_ply:
        raise ValueError("a drop rule staggers the plies of a layer: it needs per_ply=True")
    out: list[Any] = []
    ramps: list[StaggerRow] = []
    stats: dict[str, dict[str, Any]] = {}
    for e in extents:
        d = book[e.layer]
        st = stats.setdefault(e.layer, {"t": d.ply_thickness, "k": 0, "diff": 0.0, "file": 0.0, "ply": 0.0,
                                        "vanish": False})
        if d.ply_thickness is None:
            out.append(e if d.fibre is None else replace(e, fibre=d.fibre))
            continue
        if e.z_range is None:
            raise ValueError(f"layer extent {e.name!r}: needs a span window to count its plies along")
        z, t = _thickness_samples(e, zs)
        tp = float(d.ply_thickness)
        kmax, windows, grid, cg = _ply_windows(z, t / tp)
        whole = np.floor(cg + 0.5) * tp
        st["k"] = max(st["k"], kmax)
        st["diff"] = max(st["diff"], float(np.max(np.abs(whole - cg * tp))))
        st["file"] += float(np.sum(0.5 * (t[1:] + t[:-1]) * np.diff(z)))
        st["ply"] += tp * sum(b - a for runs in windows.values() for a, b in runs)
        st["vanish"] = st["vanish"] or bool(np.any((cg > 0.0) & (cg < 0.5)))
        if not per_ply:
            out.extend(_stepped(e, tp, grid, z, t / tp, d._extent_options()))
            continue
        # Inside first: the plies that drop first (highest k) are innermost.
        plies = [(k, j, w) for k in range(kmax, 0, -1) for j, w in enumerate(windows[k])]
        rows = [PlyRow(layer_key(e.layer, k), e.layer, tp, w) for k, _, w in plies]
        stagger = Stagger(rows, rule) if rule is not None and rows else None
        width = _width_law(geo, e.host) if stagger is not None else None
        if stagger is not None:
            ramps += _ramps(stagger, e.host, [float(v) for v in grid], width, e.layer)
        for i, ((k, j, w), r) in enumerate(zip(plies, rows)):
            t_range = e.t_range
            if stagger is not None:
                inside = [float(v) for v in grid if w[0] <= v <= w[1]] or list(w)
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
    return WholePlies(tuple(out), report, tuple(ramps))


__all__ = ["DEFAULT_SAMPLES", "WholePlies", "WholePlyRow", "whole_ply_extents"]
