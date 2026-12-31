"""Drop rules: how a stack's plies are staggered across a wall and spaced along the span.

A :class:`DropRule` says how plies that end are laid so the laminate tapers at
a given slope instead of stepping:

* **Across the wall.** The plies of a stack are counted from the face that
  keeps the widest ply (``widest``), in steps of ``plies_per_step``. Step ``i``
  stops ``ramp_ratio`` times the thickness of the steps before it short of each
  ramped edge (``edges``): a ``1:ramp_ratio`` slope on the laminate surface.
  Where the wall is too narrow for that, the stagger tightens to share out the
  width left after ``min_width`` evenly, ``(W - min_width) / (2 (n + 1))``
  per step with both edges ramped and ``(W - min_width) / (n + 1)`` with one,
  where ``W`` is the width of the band the plies lie on (the host's, where they cover it all) and ``n`` the number of steps present (made
  continuous between drops, so a drop never widens the plies that remain). Where
  several plies stop together it counts them all up to the station where they stop. The
  narrowest ply then keeps at least ``min_width``. The functions that make the
  extents warn of the steeper slope, and :meth:`plybook.PlyStack.ramp_report`
  lists it.
* **Along the span.** Two drops of one stack closer than ``ramp_ratio`` times
  the dropped thickness overlap their ramps; :func:`span_drop_report` lists
  them.

The rule gives each ply's edges in metres from the host's edges
(:class:`~implicit_geometry_kernel.structure.Inset`); the geometry kernel
places them on the blade and reads the host's width (decision 0001). With
``mesh_lines="span"`` (the default) the kernel puts no mesh line at each ply
edge but spreads a ply its edge crosses over the element at its covered share.
"""

from __future__ import annotations

import math
import warnings
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from typing import Any

import numpy as np
from numpy.typing import ArrayLike

#: Ramped edges a :class:`DropRule` may name.
EDGES = ("both", "start", "end")
#: Faces that may keep the widest ply.
WIDEST = ("outside", "inside")

#: Metres within which two span positions are one, as in the kernel's cuts.
_SAME_Z = 1e-9
#: Part of a host's width within which a band reaches the host's edge.
_JOINT = 0.01


def _one_station(zs: Iterable[float]) -> dict[float, float]:
    """Each span position with the first of those within 1e-9 m that it is one station with."""
    out: dict[float, float] = {}
    at = -math.inf
    for z in sorted({float(v) for v in zs}):
        if z - at > _SAME_Z:
            at = z
        out[z] = at
    return out


def _stations(zs: Iterable[float], z_min: float = -math.inf, z_max: float = math.inf) -> tuple[float, ...]:
    """The span stations among ``zs``, sorted, each listed once, strictly inside ``(z_min, z_max)``."""
    return tuple(z for z in dict.fromkeys(_one_station(zs).values()) if z_min + _SAME_Z < z < z_max - _SAME_Z)


def _samples(ends: Iterable[float], geo: Any = None) -> tuple[float, ...]:
    """Span samples for a stagger law: the plies' window ends, the midpoints between them and ``geo``'s stations."""
    at = _stations(ends)
    stations = [float(s.z) for s in getattr(geo, "stations", ())]
    return _stations([*at, *(0.5 * (a + b) for a, b in zip(at, at[1:])), *(z for z in stations if at[0] < z < at[-1])])


def _covers(window: tuple[float, float], z: float) -> bool:
    """Whether ``z`` is in the span window, both ends included."""
    return window[0] - _SAME_Z <= z <= window[1] + _SAME_Z


@dataclass(frozen=True)
class DropRule:
    """How plies are staggered across a wall and spaced along the span.

    Attributes
    ----------
    ramp_ratio:
        Ramp length over the thickness it drops (20 is a 1:20 ply-drop ramp).
    plies_per_step:
        Plies that stop together at one step of the stagger.
    edges:
        ``"both"`` ramps both edges of the host (a cap tapering to each side),
        ``"start"`` or ``"end"`` only that edge (the other is flush).
    widest:
        The face that keeps the widest ply: ``"outside"`` (the default, plies
        laid on the skin and narrowing inwards) or ``"inside"``.
    min_width:
        Metres the narrowest ply keeps where the stagger has to tighten.
    mesh_lines:
        Passed to the kernel's layer extents: ``"span"`` (default) puts mesh
        stations at the drops only and spreads a ply over the element its edge
        crosses; ``"all"`` also puts a mesh line at every ply edge.
    """

    ramp_ratio: float = 20.0
    plies_per_step: int = 1
    edges: str = "both"
    widest: str = "outside"
    min_width: float = 0.0
    mesh_lines: str = "span"

    def __post_init__(self) -> None:
        if not (math.isfinite(self.ramp_ratio) and self.ramp_ratio > 0.0):
            raise ValueError("ramp_ratio must be positive and finite")
        if int(self.plies_per_step) != self.plies_per_step or self.plies_per_step < 1:
            raise ValueError("plies_per_step must be a whole number of at least 1")
        if self.edges not in EDGES:
            raise ValueError(f"edges must be one of {EDGES}, got {self.edges!r}")
        if self.widest not in WIDEST:
            raise ValueError(f"widest must be one of {WIDEST}, got {self.widest!r}")
        if not (math.isfinite(self.min_width) and self.min_width >= 0.0):
            raise ValueError("min_width must be zero or positive")
        if self.mesh_lines not in ("span", "all"):
            raise ValueError(f'mesh_lines must be "span" or "all", got {self.mesh_lines!r}')

    @property
    def sides(self) -> int:
        """Ramped edges: 2 for ``"both"``, else 1."""
        return 2 if self.edges == "both" else 1


@dataclass(frozen=True)
class StaggerRow:
    """The stagger at one span station: its steps, the host width and the slope it reaches.

    Attributes
    ----------
    z:
        Span position in metres.
    host:
        The host.
    steps:
        Number of steps of the stagger there (R4, continuous between drops).
    width:
        Width in metres of the band the plies lie on, the host's where they cover it all; infinite where none was given.
    nominal_ratio:
        The ramp the rule asks for: ramp length over the thickness it drops.
    effective_ratio:
        The ramp the stagger reaches. A smaller number is a steeper ramp.
    layer:
        The layer whose plies these are, for whole plies of a windIO layer; else empty.
    """

    z: float
    host: str
    steps: float
    width: float
    nominal_ratio: float
    effective_ratio: float
    layer: str = ""

    @property
    def steeper(self) -> bool:
        """True where the stagger had to tighten below the rule's ramp ratio."""
        return self.effective_ratio < self.nominal_ratio * (1.0 - 1e-9)


@dataclass(frozen=True)
class SpanDropRow:
    """Two neighbouring span drops of one stack closer than the rule's ramp allows."""

    z: float
    keys: tuple[str, ...]
    spacing: float
    required: float


class Stagger:
    """A rule applied to a stack's rows: each ply's step and the stagger along the span.

    Parameters
    ----------
    rows:
        The stack's rows, inside first (:meth:`plybook.PlyStack.rows`).
    rule:
        The drop rule.

    Attributes
    ----------
    short:
        Span intervals where plies nearer the widest side have stopped, or not started, before the
        plies that are there. Those keep the step they have at the middle of their window (R4.4), so
        they are narrower than the rule asks for. Empty for a schedule whose plies stop from the
        narrow side on.
    """

    def __init__(self, rows: Sequence[Any], rule: DropRule) -> None:
        self.rows = tuple(rows)
        self.rule = rule
        order = list(range(len(self.rows)))
        if rule.widest == "outside":
            order.reverse()
        # A ply's rank counts the plies on the widest side of it that are
        # present over its span window (a drop schedule ends inner plies first,
        # so the plies outside it run past it and the rank holds along the span).
        rank = [0] * len(self.rows)
        for pos, k in enumerate(order):
            mid = 0.5 * sum(self.rows[k].z_range)
            rank[k] = sum(1 for j in order[:pos]
                          if self.rows[j].z_range[0] <= mid + _SAME_Z and mid < self.rows[j].z_range[1] - _SAME_Z)
        self.step = tuple(r // rule.plies_per_step for r in rank)
        # Ends at one station but for round-off are one knot, or a sliver between them would count as an interval.
        at = _one_station(z for r in self.rows for z in r.z_range)
        starts = np.array([at[float(r.z_range[0])] for r in self.rows], float)
        ends = np.array([at[float(r.z_range[1])] for r in self.rows], float)
        self._start, self._end = starts, ends
        self._t = np.array([r.thickness for r in self.rows], float)
        knots = np.unique(np.concatenate([starts, ends]))
        mids = 0.5 * (knots[1:] + knots[:-1]) if knots.size > 1 else knots
        self._n_z = mids
        self._n_val = np.array([self._steps_present(z) for z in mids], float)
        # The span intervals where a step is missing below the deepest one there (bug log PB-020).
        there = [{s for s, a in zip(self.step, self._active(z)) if a} for z in mids] if knots.size > 1 else []
        short: list[tuple[float, float]] = []
        for a, b, on in zip(knots.tolist(), knots[1:].tolist(), there):
            if on and len(on) <= max(on):
                short = [*short[:-1], (short[-1][0], b)] if short and short[-1][1] == a else [*short, (a, b)]
        self.short = tuple(short)
        # The deepest step present, continuous too: held up to the station where it stops (from the
        # one where it starts), and linear from there to the midpoint of the interval without it.
        deep = np.array([max((s for s, a in zip(self.step, self._active(z)) if a), default=0) for z in mids], float)
        inner = knots[1:-1]
        self._deep_z = np.empty(mids.size + inner.size)
        self._deep_z[::2], self._deep_z[1::2] = mids, inner
        self._deep_val = np.empty(self._deep_z.size)
        self._deep_val[::2], self._deep_val[1::2] = deep, np.maximum(deep[1:], deep[:-1])

    def _active(self, z: float) -> np.ndarray:
        return (self._start <= z) & (z < self._end)

    def _steps_present(self, z: float) -> float:
        on = self._active(z)
        return float(len({s for s, a in zip(self.step, on) if a}))

    def steps(self, z: Any) -> np.ndarray:
        """Number of steps present, continuous along the span (linear between drop-interval midpoints)."""
        return np.interp(np.asarray(z, float), self._n_z, self._n_val)

    def _gaps(self, z: float) -> float:
        """Parts the room on one edge is shared into (R4.7): ``n + 1``, and one more than the deepest step present if that is more."""
        return max(float(self.steps(z)), float(np.interp(z, self._deep_z, self._deep_val))) + 1.0

    def step_thickness(self, z: float) -> float:
        """Mean thickness of one step of the plies present at ``z`` (metres; windows closed, so a ply counts at its own end)."""
        on = (self._start <= z + _SAME_Z) & (z - _SAME_Z <= self._end)
        n = int(on.sum())
        return float(self._t[on].mean()) * self.rule.plies_per_step if n else 0.0

    def nominal(self, z: float) -> float:
        """The stagger in metres at the rule's ramp ratio."""
        return self.rule.ramp_ratio * self.step_thickness(z)

    def stagger(self, z: float, width: float | None = None) -> float:
        """The stagger in metres at ``z`` on a host ``width`` metres wide (``None``: never tightened).

        Raises
        ------
        ValueError
            ``width`` is NaN: the host is not there at ``z``.
        """
        s = self.nominal(z)
        if width is None:
            return s
        if math.isnan(width):
            raise ValueError(f"the host has no width at z = {z:g} m to tighten the stagger to")
        room = (float(width) - self.rule.min_width) / (self.rule.sides * self._gaps(z))
        return min(s, max(room, 0.0))

    def inset(self, k: int, z: float, width: float | None = None) -> float:
        """Metres from each ramped edge at which ply ``k`` (index in ``rows``) stops."""
        return self.step[k] * self.stagger(z, width)

    def _gaps_rate(self, z: float, start: np.ndarray, end: np.ndarray) -> float:
        """Rate of :meth:`_gaps` at fixed ``z`` as the window ends move at ``start`` and ``end`` (R6.8)."""
        z_ends = np.concatenate([self._start, self._end])
        rates = np.concatenate([start, end])
        knots, inverse = np.unique(z_ends, return_inverse=True)
        i = int(np.searchsorted(self._n_z, z, side="right")) - 1  # z lies between midpoints i and i + 1
        inside = 0 <= i < self._n_z.size - 1
        used = range(max(i, 0), min(i + 3, knots.size))
        moved = {q: rates[inverse == q] for q in used}
        if any(np.ptp(r) > 1e-12 for r in moved.values()):
            at = ", ".join(f"{knots[q]:g}" for q, r in moved.items() if np.ptp(r) > 1e-12)
            raise ValueError(f"the stagger at z = {z:g} m has no derivative: plies that start or stop together at "
                             f"{at} m would move apart, and a new span interval changes the tightened stagger at once")
        if not inside:
            return 0.0
        a, b, c = (float(moved[q][0]) for q in used)
        ends = (0.5 * (a + b), 0.5 * (b + c))  # of the midpoints
        if self._gaps(z) == float(self.steps(z)) + 1.0:
            return _knot_rate(z, self._n_z[i:i + 2], self._n_val[i:i + 2], ends)
        j = 2 * i if z < self._deep_z[2 * i + 1] else 2 * i + 1
        return _knot_rate(z, self._deep_z[j:j + 2], self._deep_val[j:j + 2], (ends[0], b) if j == 2 * i else (b, ends[1]))

    def inset_rate(self, k: int, z: float, width: float | None = None, *, thickness: ArrayLike,
                   start: ArrayLike, end: ArrayLike) -> float:
        """Rate of :meth:`inset` at fixed ``z`` and ``width``, as the rows change at the given rates.

        ``thickness``, ``start`` and ``end`` are the rates of every row's thickness
        and span window ends, in the order of ``rows``. The rate is that of the
        branch in force: the rule's ramp, or the stagger tightened to the host.

        Raises
        ------
        ValueError
            The stagger is tightened and plies that start or stop at one span
            position near ``z`` move at different rates, where it has no derivative.
        """
        if self.step[k] == 0:
            return 0.0
        z = float(z)
        s = self.nominal(z)
        if width is None or self.stagger(z, width) >= s:
            on = (self._start <= z + _SAME_Z) & (z - _SAME_Z <= self._end)
            mean = float(np.asarray(thickness, float)[on].mean()) if on.any() else 0.0
            return self.step[k] * self.rule.ramp_ratio * self.rule.plies_per_step * mean
        room = float(width) - self.rule.min_width
        if room <= 0.0:
            return 0.0
        dn = self._gaps_rate(z, np.asarray(start, float), np.asarray(end, float))
        return self.step[k] * -room * dn / (self.rule.sides * self._gaps(z) ** 2)


def _knot_rate(z: float, at: np.ndarray, value: np.ndarray, moved: tuple[float, float]) -> float:
    """Rate at fixed ``z`` of the line through two knots whose positions ``at`` move at the rates ``moved``."""
    span = at[1] - at[0]
    slope = (value[1] - value[0]) / span
    return float(-slope * (moved[0] + (z - at[0]) * (moved[1] - moved[0]) / span))


def _region_width(geo: Any, host: str, z: float) -> float:
    """Width in metres of ``host`` at ``z``, over all its pieces; NaN where the blade has no such host.

    The kernel's ``host_width`` knows a partition by its full name, and gives NaN for
    a cap that a web's foot splits into pieces (``<cap>:<piece>``) there.
    """
    from implicit_geometry_kernel.blade import host_width

    whole = float(host_width(geo, host, z))
    if not math.isnan(whole):
        return whole
    names = [run.name for run in geo.section_at(float(z)).shell_graph().loop if run.name.startswith(f"{host}:")]
    return sum(float(host_width(geo, name, z)) for name in names) if names else math.nan


def _band_width(geo: Any, host: str, z: float, t_range: tuple[Any, Any] = (0.0, 1.0)) -> float:
    """Width in metres at ``z`` of the band ``t_range`` of ``host``; NaN where the blade has no such host."""
    whole = _region_width(geo, host, z)

    def at(end: Any) -> float:
        if hasattr(end, "t_at"):  # a kernel Inset, in metres from an edge
            return float(end.t_at(z, whole))
        return float(end(z)) if callable(end) else float(end)

    lo, hi = (at(end) for end in t_range)
    return max(hi - lo, 0.0) * whole


def _width_law(geo: Any, host: str, t_range: tuple[Any, Any] = (0.0, 1.0)) -> Callable[[float], float] | None:
    """:func:`_band_width` as a function of ``z`` that measures each section once; ``None`` without a blade."""
    if geo is None:
        return None
    known: dict[float, float] = {}

    def width(z: float) -> float:
        if z not in known:
            known[z] = _band_width(geo, host, z, t_range)
        return known[z]

    return width


def _ramps(stagger: Stagger, host: str, zs: Sequence[float], width: Callable[[float], float] | None,
           layer: str = "") -> list[StaggerRow]:
    """The slope at each of ``zs`` where a ply stops short of the host's edge; samples without the host are left out."""
    out = []
    for z in sorted({float(v) for v in zs}):
        if not any(step and _covers(r.z_range, z) for step, r in zip(stagger.step, stagger.rows)):
            continue
        w = math.inf if width is None else float(width(z))
        if math.isnan(w):
            continue
        out.append(StaggerRow(z, host, float(stagger.steps(z)), w, stagger.rule.ramp_ratio,
                              stagger.stagger(z, w) / stagger.step_thickness(z), layer))
    return out


def _warn_steep(rows: Sequence[StaggerRow], see: str) -> None:
    """One warning per host whose ramp is steeper than its rule asks for, at the steepest sample."""
    worst: dict[str, StaggerRow] = {}
    for r in rows:
        if r.steeper and (r.host not in worst or r.effective_ratio < worst[r.host].effective_ratio):
            worst[r.host] = r
    for r in worst.values():
        of = f" of layer {r.layer!r}" if r.layer else ""
        warnings.warn(f"the ply drops{of} on {r.host!r} are steeper than asked for: the ramp is 1:{r.effective_ratio:.3g} "
                      f"at z = {r.z:g} m, where the host is {r.width:.3g} m wide under them, not 1:{r.nominal_ratio:g}. {see}",
                      UserWarning, stacklevel=3)


def _warn_short(stagger: Stagger, on: str, layer: str = "") -> None:
    """A warning where the plies left keep the ramp of plies on their widest side that are not there."""
    if stagger.short:
        of = f" of layer {layer!r}" if layer else ""
        spans = ", ".join(f"{a:g} to {b:g} m" for a, b in stagger.short[:3]) + (", ..." if len(stagger.short) > 3 else "")
        warnings.warn(f"the plies{of} on {on} are narrower than the drop rule asks for at z = {spans}: plies nearer the widest "
                      f"side ({stagger.rule.widest}) are not there, and the others keep their place in the ramp "
                      "(R4, section 6)", UserWarning, stacklevel=3)


def _joints(geo: Any, bands: Sequence[tuple[str, tuple[Any, Any]]], z: float, edges: str) -> list[tuple[str, str]]:
    """Pairs of hosts that meet at ``z`` where bands ``(host, t_range)`` on both reach the joint and one is ramped there."""
    def reached(host: str, end: int) -> bool:
        for name, t_range in bands:
            t = t_range[end]
            if name == host and (callable(t) or isinstance(t, (int, float))):
                if abs(float(t(z) if callable(t) else t) - end) <= _JOINT:
                    return True
        return False

    def owner(run: str) -> str | None:
        return next((h for h, _ in bands if run == h or run.startswith(f"{h}:")), None)

    ramped = {"both": (0, 1), "start": (0,), "end": (1,)}[edges]
    ends = []
    for run in geo.section_at(float(z)).shell_graph().loop:
        host = owner(run.name)
        points = np.asarray(run.points, float)[:, :2]
        if host is not None and len(points) > 1:
            ends += [(host, end, points[-end]) for end in (0, 1) if reached(host, end)]
    size = max((float(np.ptp(p)) for p in np.transpose([p for _, _, p in ends])), default=0.0)
    return [(a, b) for i, (a, end_a, p) in enumerate(ends) for b, end_b, q in ends[i + 1:]
            if a != b and (end_a in ramped or end_b in ramped) and float(np.linalg.norm(p - q)) <= 1e-6 * size]


def _warn_joints(geo: Any, bands: Sequence[tuple[str, tuple[Any, Any], tuple[float, float]]], zs: Iterable[float],
                 rule: DropRule, layer: str = "") -> None:
    """A warning where plies that run on from one host to the next are ramped at the joint between them."""
    if geo is None or len({host for host, _, _ in bands}) < 2:
        return
    found: dict[tuple[str, str], float] = {}
    for z in _stations(zs):
        for pair in _joints(geo, [(h, t) for h, t, w in bands if _covers(w, z)], z, rule.edges):
            found.setdefault(pair, z)
    if found:
        (a, b), z = next(iter(found.items()))
        of = f" of layer {layer!r}" if layer else ""
        more = f" (and at {len(found) - 1} more joints)" if len(found) > 1 else ""
        warnings.warn(f"the plies{of} run on from {a!r} to {b!r}, which meet at z = {z:g} m{more}, and the drop rule ramps them "
                      "down at the joint, on each host by itself. Give plies that run across a joint without a rule "
                      "(R4, section 6)", UserWarning, stacklevel=3)


def _table(zs: Sequence[float], values: Sequence[float]) -> Any:
    from implicit_geometry_kernel.structure import TableLaw

    v = [float(x) for x in values]
    return v[0] if np.allclose(v, v[0], rtol=0.0, atol=1e-15) else TableLaw(list(zs), v)


def staggered_t_range(stagger: Stagger, k: int, t_range: tuple[Any, Any], zs: Sequence[float],
                      width: Callable[[float], float] | None = None) -> tuple[Any, Any]:
    """The ``t`` window of ply ``k`` with the rule's insets, as kernel ``Inset`` ends.

    ``t_range`` is the band the stack covers on its host (``(0, 1)`` for the
    whole host); each ramped end becomes ``Inset(end, metres)`` with the
    metres sampled at ``zs`` (a table law where they change). ``width`` gives
    the band's width at ``z`` (metres) for the stagger to tighten; ``None``
    leaves it at the rule's ramp ratio. Samples where the width is NaN (the host
    is not there) are left out, as the kernel leaves them out of an ``Inset``.

    Raises
    ------
    ValueError
        The host has no width at any of ``zs``.
    """
    from implicit_geometry_kernel.structure import Inset

    if stagger.step[k] == 0:
        return t_range
    rule = stagger.rule
    z = [float(v) for v in zs]
    widths = [None if width is None else float(width(zi)) for zi in z]
    at = [(zi, w) for zi, w in zip(z, widths) if w is None or not math.isnan(w)]
    if not at:
        raise ValueError(f"ply {stagger.rows[k].key!r}: the host has no width at any span sample "
                         f"({', '.join(f'{zi:g}' for zi in z)} m) to tighten the stagger to")
    d = _table([zi for zi, _ in at], [stagger.inset(k, zi, w) for zi, w in at])
    lo, hi = t_range
    if rule.edges in ("both", "start"):
        lo = Inset("start", d) if lo == 0.0 else Inset(lo, d)
    if rule.edges in ("both", "end"):
        hi = Inset("end", d) if hi == 1.0 else Inset(hi, -1.0 * d)
    return lo, hi


def stagger_report(stagger: Stagger, host: str, zs: Sequence[float],
                   width: Callable[[float], float]) -> list[StaggerRow]:
    """The stagger at each of ``zs`` on ``host``: steps, width and the slope it reaches."""
    rows = []
    for z in zs:
        st = stagger.step_thickness(float(z))
        if st <= 0.0:
            continue
        w = float(width(float(z)))
        s = stagger.stagger(float(z), w)
        rows.append(StaggerRow(float(z), host, float(stagger.steps(float(z))), w,
                               stagger.rule.ramp_ratio, s / st))
    return rows


def span_drop_report(rows: Sequence[Any], rule: DropRule) -> list[SpanDropRow]:
    """Neighbouring span drops closer than ``ramp_ratio`` times the thickness they drop.

    Plies that end at one span position drop together; the gap to the next
    drop must hold a ramp of the dropped thickness at the rule's ratio.
    """
    by_end: dict[float, list[Any]] = {}
    at = _one_station(r.z_range[1] for r in rows)
    z_tip = max(at.values())
    for r in rows:
        if at[float(r.z_range[1])] < z_tip:
            by_end.setdefault(at[float(r.z_range[1])], []).append(r)
    ends = sorted(by_end)
    out = []
    for a, b in zip(ends, ends[1:]):
        need = rule.ramp_ratio * sum(r.thickness for r in by_end[b])
        if b - a < need * (1.0 - 1e-12):
            out.append(SpanDropRow(b, tuple(r.key for r in by_end[b]), b - a, need))
    return out


__all__ = ["DropRule", "EDGES", "SpanDropRow", "Stagger", "StaggerRow", "WIDEST", "span_drop_report",
           "stagger_report", "staggered_t_range"]
