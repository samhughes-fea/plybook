"""Whole-ply rounding keeps the design's thickness, on many made-up layouts (V5 and V6; kind: numerics).

Each layout is drawn from a seeded generator. The reference is the design itself, read here from the numbers the
layout was made of: its thickness at a point is the sum of the layers (or groups) there. plybook's own counts,
reports and helpers are never the reference.
"""

import math

import numpy as np
import pytest
from laminate_constitutive_model import create_default_library

from implicit_geometry_kernel.structure import LayerExtent, TableLaw, check_layer_extents
from plybook import (DropRule, PlyBook, PlyDefinition, PlyGroup, PlyStack, round_to_whole_plies, whole_ply_extents)

TP = 0.001  # every ply is 1 mm thick
HALF = 0.5 + 1e-9  # half a ply, and round-off on a sum of a few layers
KNOTS = np.arange(7.0)  # layers start, stop and have their knots here, so several often stop at one station
#: Bands on the host. Any two are the same, side by side, or one well inside the other: R5 shares the rounding of
#: every pair that lies on one point. Bands that overlap otherwise are rounded one by one (R5, section 5).
BANDS = ((0.0, 1.0), (0.0, 1.0), (0.1, 0.9), (0.1, 0.9), (0.1, 0.45), (0.55, 0.9), (0.2, 0.35))
ACROSS = (0.05, 0.15, 0.25, 0.4, 0.5, 0.7, 0.95)  # one point on each stretch the bands' edges make
SAME, OTHER = [f"s{i}" for i in range(5)], [f"o{i}" for i in range(2)]


@pytest.fixture(scope="module")
def book():
    glass = create_default_library().get("E-glass/epoxy")
    return PlyBook([*(PlyDefinition(n, glass, 45.0, ply_thickness=TP) for n in SAME),
                    *(PlyDefinition(n, glass, 0.0, ply_thickness=TP) for n in OTHER),
                    PlyDefinition("foam", glass, 0.0)])


# ------------------------------------------------------------------ layers of a wall
def _law(rng, n):
    """Thickness in plies at ``n`` knots: level, a taper to nothing, whole and half plies, or anything."""
    c = [lambda: np.full(n, rng.uniform(0.2, 5.0)), lambda: np.linspace(rng.uniform(0.5, 6.0), 0.0, n),
         lambda: rng.integers(0, 9, n) / 2.0, lambda: rng.uniform(0.0, 5.0, n)][rng.integers(4)]()
    return c if c.any() else c + 1.0


def _wall(rng):
    """Up to five layers of one ply, up to two of another and a core, in any order through the wall."""
    names = SAME[:rng.integers(1, 6)] + OTHER[:rng.integers(0, 3)] + ["foam"]
    out = []
    for name, position in zip(names, rng.permutation(len(names))):
        a, b = sorted(rng.choice(len(KNOTS), 2, replace=False))
        z = KNOTS[a:b + 1]
        band = BANDS[rng.integers(len(BANDS))]
        out.append(LayerExtent(f"{name}@wall", "wall", band, TableLaw(list(z), list(TP * _law(rng, len(z)))),
                               (z[0], z[-1]), position=float(position), layer=name))
    return out


def _on(e, t, z):
    return e.z_range[0] < z < e.z_range[1] and e.t_range[0] < t < e.t_range[1]


def _design(layers, t, z):
    """Each layer's thickness in plies at a point, interpolated between its own knots."""
    return {e.layer: float(np.interp(z, e.thickness.z, [float(e.thickness(v)) for v in e.thickness.z])) / TP
            if _on(e, t, z) else 0.0 for e in layers if e.layer != "foam"}


def _found(extents, t, z):
    """Each layer's plies at a point; a ply that lies there twice is an error."""
    keys = [e.layer for e in extents if e.layer != "foam" and _on(e, t, z)]
    assert len(keys) == len(set(keys)), f"a ply lies twice at t = {t}, z = {z}: {keys}"
    names = [k.split("#")[0] for k in keys]
    return {n: names.count(n) for n in SAME + OTHER}


def _points(rng):
    return [(t, float(z)) for z in rng.uniform(KNOTS[0], KNOTS[-1], 25) for t in ACROSS]


@pytest.mark.parametrize("seed", range(4))
def test_the_plies_of_a_wall_add_up_to_the_design(book, seed):
    """Within half a ply in all at every point; and each layer that is not its own nearest count is reported."""
    rng = np.random.default_rng([97, seed])
    shared = 0
    for case in range(50):
        layers = _wall(rng)
        out = whole_ply_extents(layers, book)
        assert not check_layer_extents(out.extents)
        assert [e for e in out.extents if e.layer == "foam"] == [e for e in layers if e.layer == "foam"]
        for t, z in _points(rng):
            design, plies = _design(layers, t, z), _found(out.extents, t, z)
            where = f"case {case}, t = {t}, z = {z}: {design} plies became {plies}"
            for kind in (SAME, OTHER):
                assert abs(sum(plies[n] for n in kind) - sum(design.get(n, 0.0) for n in kind)) <= HALF, where
            for name, c in design.items():
                n = plies[name]
                assert abs(n - c) < 1.0 + 1e-9, where
                row = out.row(name)
                assert n <= row.max_plies and abs(n - c) * TP <= row.max_difference + 1e-12, where
                rows = {s.plies[s.layers.index(name)] for s in out.splits
                        if name in s.layers and s.z_range[0] <= z < s.z_range[1] and _on_band(layers, s, t)}
                assert rows <= {n}, where
                if n != math.floor(c + 0.5):  # gained or lost a ply to the wall's total
                    assert rows == {n}, where
                    shared += 1
                if c > 0.0 and n == 0:
                    assert row.vanishes, where
    assert shared > 100  # the layouts do make layers share their rounding


def _on_band(layers, split, t):
    """True where every layer of a split row lies at ``t``."""
    return all(e.t_range[0] < t < e.t_range[1] for e in layers if e.layer in split.layers)


def test_the_order_of_a_walls_layers_does_not_change_its_total(book):
    """Neither the order they are listed in nor which of them is the outer one, equal layers or not."""
    rng = np.random.default_rng(98)
    for case in range(60):
        layers = _wall(rng)
        if len(layers) > 2:  # make two of them equal but for their place
            a, b = layers[:2]
            layers[1] = LayerExtent(b.name, b.host, a.t_range, a.thickness, a.z_range, position=b.position, layer=b.layer)
        places = rng.permutation([e.position for e in layers])
        moved = [LayerExtent(e.name, e.host, e.t_range, e.thickness, e.z_range, position=float(p), layer=e.layer)
                 for e, p in zip(layers, places)]
        others = [moved, [layers[i] for i in rng.permutation(len(layers))]]
        first = whole_ply_extents(layers, book).extents
        seconds = [whole_ply_extents(o, book).extents for o in others]
        for t, z in _points(rng):
            for kind in (SAME, OTHER):
                total = sum(_found(first, t, z)[n] for n in kind)
                assert [sum(_found(e, t, z)[n] for n in kind) for e in seconds] == [total] * 2, f"case {case}, t = {t}, z = {z}"


@pytest.mark.filterwarnings("ignore:the ply drops:UserWarning")
def test_a_cap_that_a_web_splits_keeps_every_ply(book, split_cap_blade):
    """A drop rule on a cap in two pieces loses no ply: the same windows as without it, and no ply without width."""
    from implicit_geometry_kernel.blade import host_width

    host, rng = "spar_cap_suction_surface_0", np.random.default_rng(99)
    pieces = [r.name for r in split_cap_blade.section_at(8.0).shell_graph().loop if r.name.startswith(host + ":")]
    width = sum(float(host_width(split_cap_blade, name, 8.0)) for name in pieces)
    assert len(pieces) == 2
    met = 0
    for _ in range(2):
        z = [7.8, 7.9, 8.0, 8.1]
        layers = [LayerExtent(f"{n}@cap", host, (0.0, 1.0), TableLaw(z, list(TP * _law(rng, 4))), (z[0], z[-1]),
                              position=float(i), layer=n) for i, n in enumerate(SAME[:2])]
        plain = whole_ply_extents(layers, book)
        out = whole_ply_extents(layers, book, rule=DropRule(20.0), geo=split_cap_blade)
        assert [(e.layer, e.z_range, e.thickness) for e in out.extents] == [
            (e.layer, e.z_range, e.thickness) for e in plain.extents]
        for e in out.extents:
            if e.z_range[0] <= 8.0 <= e.z_range[1] and e.has_insets:
                met += 1
                inset = [abs(float(m(8.0) if callable(m) else m)) for m in (t.metres for t in e.t_range)]
                assert sum(inset) < width
    assert met >= 4


def test_layers_under_two_overlapping_ones_take_what_they_leave(book):
    """PB-009: 1.5 + 1.5 + 1 + 1 = 5 plies. The two wide layers take 2 each, so the narrow band gets 1 in all, not 2."""
    bands, plies = ((0.0, 0.6), (0.4, 1.0), (0.45, 0.55), (0.45, 0.55)), (1.5, 1.5, 1.0, 1.0)
    layers = [LayerExtent(n, "wall", band, c * TP, (0.0, 1.0), position=3.0 - i, layer=n)
              for i, (n, band, c) in enumerate(zip(SAME, bands, plies))]
    out = whole_ply_extents(layers, book)
    assert [_found(out.extents, 0.5, 0.5)[n] for n in SAME[:4]] == [2, 2, 1, 0]
    assert out.row("s3").vanishes and out.splits[-1].without_ply == ("s3",)


# ------------------------------------------------------------------ ply groups of a design
#: Windows of which any two are the same, one inside the other, or apart.
WINDOWS = ((0.0, 12.0), (0.0, 12.0), (1.0, 11.0), (2.0, 6.0), (2.0, 6.0), (7.0, 10.0))


def _groups(rng):
    """Up to four groups of one ply, each 0.2 to 2 mm a ply, level or dropping, some at a spacing of their own."""
    out = []
    for _ in range(rng.integers(1, 5)):
        a, b = WINDOWS[rng.integers(len(WINDOWS))]
        n = int(rng.integers(1, 8))
        n_end = int(rng.integers(0, n + 1))
        spacing = (b - a) / (n - n_end + 1) * rng.uniform(0.3, 0.99) if n > n_end and rng.random() < 0.4 else None
        out.append(PlyGroup("s0", n, a, b, n_end=n_end, thickness=TP * rng.uniform(0.2, 2.0), drop_spacing=spacing))
    return out


def _thick(group, z):
    """A group's thickness at ``z`` in 1 mm plies, from its own numbers: (R4.1), (R4.2)."""
    if not group.z_start < z < group.z_end:
        return 0.0
    drops = group.n_start - group.n_end
    spacing = group.drop_spacing or (group.z_end - group.z_start) / (drops + 1)
    gone = sum(z > group.z_start + spacing * (j + 1) for j in range(drops))
    return (group.n_start - gone) * (group.thickness or TP) / TP


def _outermost(groups):
    """The windows that no longer one lies over."""
    windows = {(g.z_start, g.z_end) for g in groups}
    return [w for w in windows if not any(v != w and v[0] <= w[0] and v[1] >= w[1] for v in windows)]


@pytest.mark.parametrize("seed", range(2))
def test_a_designs_groups_add_up_at_the_ends_of_their_window(book, seed):
    """Within half a ply in all just inside both ends of a window (R6.10), and each group's report is right everywhere."""
    rng = np.random.default_rng([101, seed])
    for case in range(300):
        groups = _groups(rng)
        ends = [z for a, b in _outermost(groups) for z in (a + 1e-6, b - 1e-6)]
        design = [sum(_thick(g, z) for g in groups) for z in ends]
        try:
            out = round_to_whole_plies(PlyStack(groups), book)
        except ValueError:
            assert all(c < 0.5 for c in design[::2])  # nothing left: under half a ply at the start of every window
            continue
        where = f"case {case}: {groups}"
        for z, c in zip(ends, design):
            assert abs(sum(_thick(g, z) for g in out.stack.groups) - c) <= HALF, f"{where} at z = {z}"
        kept = iter(out.stack.groups)
        rounded = [next(kept) if row.n_start else None for row in out.report]
        assert next(kept, None) is None  # as many groups as the report says are left
        for z in rng.uniform(0.0, 12.0, 20):
            for g, new, row in zip(groups, rounded, out.report):
                n, c = 0.0 if new is None else _thick(new, z), _thick(g, z)
                assert abs(n - c) * TP <= row.max_difference + 1e-12, where
                assert row.vanishes or not (c > 0.0 and n == 0.0), where


def test_groups_inside_a_longer_ones_window_take_all_it_leaves(book):
    """PB-009: 8.8 plies at 2 m are 9; the longer group has 4 there, so the two short ones share 5 and not 4."""
    groups = [PlyGroup("s0", 1, 2.0, 6.0, n_end=1, thickness=0.0008), PlyGroup("s0", 2, 2.0, 6.0, n_end=2, thickness=0.0013),
              PlyGroup("s0", 3, 0.0, 12.0, n_end=0, thickness=0.0018)]
    short, middle, longer = round_to_whole_plies(PlyStack(groups), book).stack.groups
    assert _thick(longer, 2.001) == 4 and (short.n_start, middle.n_start) == (2, 3)


def test_groups_on_one_window_have_the_nearest_total_at_its_start(book):
    """PB-009: at the start of every window, the nearest whole number, or the longer groups' plies if they are more."""
    rng, inside = np.random.default_rng(109), 0
    for case in range(1500):
        groups = _groups(rng)
        try:
            out = round_to_whole_plies(PlyStack(groups), book)
        except ValueError:
            continue
        for a, b in {(g.z_start, g.z_end) for g in groups}:
            z = a + 1e-6
            design = sum(_thick(g, z) for g in groups)
            longer = sum(_thick(g, z) for g in out.stack.groups if (g.z_start, g.z_end) != (a, b))
            total = sum(_thick(g, z) for g in out.stack.groups)
            inside += longer > 0
            assert total == max(math.floor(design + HALF), longer), f"case {case}, window {a} to {b} m: {groups}"
    assert inside > 500


def test_the_order_of_a_designs_equal_groups_does_not_change_its_total(book):
    """Any order of groups that differ only in their place gives the same plies in all along the span."""
    rng = np.random.default_rng(102)
    for case in range(100):
        groups = _groups(rng)
        groups += [groups[0]] * int(rng.integers(1, 3)) + [PlyGroup("s0", 2, 0.0, 12.0)]
        stacks = [round_to_whole_plies(PlyStack([groups[i] for i in order]), book).stack.groups
                  for order in (range(len(groups)), rng.permutation(len(groups)))]
        for z in rng.uniform(0.0, 12.0, 25):
            totals = [sum(_thick(g, z) for g in s) for s in stacks]
            assert totals[0] == pytest.approx(totals[1], abs=1e-9), f"case {case}, z = {z}: {groups}"
