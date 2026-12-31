"""Drop rules: the stagger across the wall, its tightening and the span-drop check."""

import json
import warnings
from pathlib import Path

import numpy as np
import pytest
from laminate_constitutive_model import create_default_library

from implicit_geometry_kernel.structure import LayerExtent, TableLaw
from plybook import (DropRule, PlyBook, PlyDefinition, PlyGroup, PlyStack, Stagger, span_drop_report, stagger_report,
                     whole_ply_extents)
from plybook.drops import staggered_t_range

GOLDEN = json.loads((Path(__file__).parent / "golden" / "wall_stagger.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def book():
    lib = create_default_library()
    return PlyBook([
        PlyDefinition("triax", lib.get("E-glass/epoxy"), 0.0, ply_thickness=0.0012),
        PlyDefinition("uc", lib.get("T300/5208"), 0.0, ply_thickness=0.001),
    ])


def _cap():
    return PlyStack([PlyGroup("uc", 10, 0.0, 6.0, n_end=4)])


@pytest.mark.parametrize("case", sorted(GOLDEN["cases"]))
def test_the_stagger_matches_the_orchestrators_wall_laminate(book, case):
    # The orchestrator staggers a partition's own plies k * s in from each edge,
    # counted from the base (outer) side, s = min(ramp * t, half_width / (n + 1))
    # with n the own-ply count made continuous between drops.
    spec = GOLDEN["cases"][case]
    (a, b) = spec["half_width"]
    width = lambda z: 2.0 * float(np.interp(z, [0.0, 6.0], [a, b]))  # noqa: E731
    rows = _cap().rows(book)
    st = Stagger(rows, DropRule(ramp_ratio=20.0))
    for g in spec["rows"]:
        z = g["z"]
        assert st.stagger(z, width(z)) == pytest.approx(g["stagger"], rel=1e-12)
        for k_outer, want in enumerate(g["insets_outer_first"]):
            k = len(rows) - 1 - k_outer  # rows are inside first
            if want is None:
                assert not rows[k].z_range[0] <= z < rows[k].z_range[1]
            else:
                assert st.inset(k, z, width(z)) == pytest.approx(want, rel=1e-12, abs=1e-15)
    rep = stagger_report(st, "cap", [g["z"] for g in spec["rows"]], width)
    assert [r.effective_ratio for r in rep] == pytest.approx([g["effective_ratio"] for g in spec["rows"]], rel=1e-12)
    assert any(r.steeper for r in rep)


def test_steps_plies_per_step_and_the_widest_face(book):
    rows = PlyStack([PlyGroup("uc", 6, 0.0, 2.0)]).rows(book)
    out = Stagger(rows, DropRule())
    assert out.step == (5, 4, 3, 2, 1, 0)  # outermost widest
    assert Stagger(rows, DropRule(widest="inside")).step == (0, 1, 2, 3, 4, 5)
    two = Stagger(rows, DropRule(plies_per_step=2))
    assert two.step == (2, 2, 1, 1, 0, 0)
    # A step of two plies drops twice the thickness, so it ramps twice as long.
    assert two.nominal(1.0) == pytest.approx(2 * out.nominal(1.0)) == pytest.approx(0.04)
    assert out.inset(0, 1.0) == pytest.approx(5 * 0.02)


def test_min_width_and_one_edge_tightening(book):
    rows = PlyStack([PlyGroup("uc", 6, 0.0, 2.0)]).rows(book)
    w = 0.2
    both = Stagger(rows, DropRule(min_width=0.05))
    s = both.stagger(1.0, w)
    assert s == pytest.approx((w - 0.05) / (2 * 7))
    assert w - 2 * both.inset(0, 1.0, w) >= 0.05  # the narrowest ply keeps min_width
    one = Stagger(rows, DropRule(edges="start"))
    assert one.stagger(1.0, w) == pytest.approx(min(0.02, w / 7))
    assert Stagger(rows, DropRule()).stagger(1.0, 10.0) == pytest.approx(0.02)  # wide: nominal


def test_bad_rules_raise():
    for bad in (dict(ramp_ratio=0.0), dict(plies_per_step=0), dict(plies_per_step=1.5), dict(edges="left"),
                dict(widest="middle"), dict(min_width=-1.0), dict(mesh_lines="none")):
        with pytest.raises(ValueError):
            DropRule(**bad)


def test_span_drop_report_flags_ramps_that_overlap(book):
    rows = PlyStack([PlyGroup("uc", 5, 0.0, 0.1, n_end=1)]).rows(book)  # drops 0.02 m apart
    rep = span_drop_report(rows, DropRule(ramp_ratio=30.0))
    assert len(rep) == 3 and all(r.spacing == pytest.approx(0.02) and r.required == pytest.approx(0.03) for r in rep)
    assert span_drop_report(rows, DropRule(ramp_ratio=10.0)) == []


def _off(z, steps):
    """``z`` moved by a few floating-point steps, up or down."""
    for _ in range(abs(steps)):
        z = np.nextafter(z, np.inf if steps > 0 else -np.inf)
    return float(z)


def test_a_stagger_takes_ends_at_one_station_but_for_round_off_as_one(book):
    # bug log PB-015. By hand, (R4.12): the deepest step is 7 up to 0.3 m and falls on a line to 1 at 0.6 m, so it is
    # 7 - 6 (0.05 / 0.3) = 6 at 0.35 m, more than the count of steps there, 8 - 6 (0.2 / 0.45) = 5.3. The 0.1 m host is
    # shared into 6 + 1 parts on each side.
    for end in (0.3, 0.1 + 0.2, _off(0.3, -3)):
        rows = PlyStack([PlyGroup("uc", 3, 0.0, 0.3), PlyGroup("uc", 3, 0.0, end), PlyGroup("uc", 2, 0.0, 0.9)]).rows(book)
        assert Stagger(rows, DropRule(20.0)).stagger(0.35, 0.1) == pytest.approx(0.1 / 14)


def test_round_off_in_the_stations_does_not_move_a_stagger(book):
    # 200 made-up stacks whose groups share stations, against the same stacks with every number a few steps off
    rng = np.random.default_rng(15)
    for _ in range(200):
        at = np.sort(rng.choice(np.arange(1, 60), 5, replace=False)) * 0.1
        pairs = [sorted(rng.choice(5, 2, replace=False)) for _ in range(4)]
        sizes = rng.integers(1, 5, 4)
        exact, moved = (
            Stagger(PlyStack([PlyGroup("uc", int(n), _off(at[i], s * int(rng.integers(-3, 4))),
                                       _off(at[j], s * int(rng.integers(-3, 4))))
                              for n, (i, j) in zip(sizes, pairs)]).rows(book), DropRule(20.0)) for s in (0, 1))
        assert exact.step == moved.step
        lo, hi = min(at[i] for i, _ in pairs), max(at[j] for _, j in pairs)
        for z in [*(z for z in at if lo <= z <= hi), *rng.uniform(lo, hi, 8)]:
            assert moved.stagger(z, 0.05) == pytest.approx(exact.stagger(z, 0.05), rel=1e-9)


def test_span_drops_at_one_station_but_for_round_off_are_one(book):
    # bug log PB-015: one ply stops at 0.29 m and the others at the stack's last station, so no pair overlaps
    for end in (0.1 + 0.2, _off(0.3, -3)):
        rows = PlyStack([PlyGroup("uc", 1, 0.0, z) for z in (0.29, 0.3, end)]).rows(book)
        assert span_drop_report(rows, DropRule(20.0)) == []
    # two plies that stop together inside the stack need the ramp of both
    rows = PlyStack([PlyGroup("uc", 1, 0.0, z) for z in (0.27, 0.3, 0.1 + 0.2, 0.9)]).rows(book)
    (row,) = span_drop_report(rows, DropRule(20.0))
    assert row.keys == ("uc#2", "uc#3") and row.required == pytest.approx(0.04) and row.spacing == pytest.approx(0.03)


def test_staggered_windows_become_kernel_insets(book):
    from implicit_geometry_kernel.structure import Inset, TableLaw

    rows = PlyStack([PlyGroup("uc", 3, 0.0, 2.0)]).rows(book)
    st = Stagger(rows, DropRule())
    assert staggered_t_range(st, 2, (0.0, 1.0), [0.0, 2.0]) == (0.0, 1.0)  # outermost: whole host
    lo, hi = staggered_t_range(st, 0, (0.0, 1.0), [0.0, 2.0])
    assert lo == Inset("start", 0.04) and hi == Inset("end", 0.04)
    lo, hi = staggered_t_range(Stagger(rows, DropRule(edges="end")), 1, (0.2, 0.8), [0.0, 2.0])
    assert lo == 0.2 and hi.edge == 0.8 and hi.metres == pytest.approx(-0.02)
    width = lambda z: 0.1 + 0.1 * z  # noqa: E731 - narrow at the root: tightens there only
    lo, _ = staggered_t_range(st, 0, (0.0, 1.0), [0.0, 1.0, 2.0], width)
    assert isinstance(lo.metres, TableLaw)
    assert lo.metres(np.array([0.0, 2.0])) == pytest.approx([2 * 0.1 / 8, 0.04])


@pytest.fixture(scope="module")
def geo():
    from implicit_geometry_kernel import Airfoil, BladeGeometry, Station

    stations = [
        Station(0.0, 1.0, Airfoil.naca4("2424"), twist=0.0, pitch_axis=0.3),
        Station(5.0, 0.6, Airfoil.naca4("2418"), twist=0.0, pitch_axis=0.3),
    ]
    return BladeGeometry(stations, "2D-F-LC-0R", 0.004, spar_cap_thickness=0.02,
                         shear_web_thickness=0.004, pitch_axis=0.3, trailing_edge="pinch")


def test_a_staggered_cap_meshes_and_keeps_its_plies_volume(book, geo):
    from implicit_geometry_kernel.blade import host_width
    from implicit_geometry_kernel.mesh import assign_layer_extents, shell_mesh

    host = "spar_cap_suction_surface"
    stack = PlyStack([PlyGroup("uc", 12, 0.0, 4.5, n_end=4)])
    rule = DropRule(ramp_ratio=20.0)
    ex = stack.extents(book, [host], rule=rule, geo=geo)
    assert all(e.mesh_lines == "span" for e in ex)
    mesh = shell_mesh(geo, h=0.3, method="partition", sub_partitions=ex)
    for z in stack.drop_stations(0.0, 5.0):
        assert min(abs(np.asarray(mesh.stations) - z)) < 1e-9
    a = assign_layer_extents(mesh, geo, ex)
    assert not a.straddles.any()
    assert any(s < 1.0 for row in a.layer_shares for s in row)
    # Ply volume on the mesh against the rule's own widths along the span.
    nodes = np.asarray(mesh.nodes)
    vol = 0.0
    for i, ts in enumerate(a.layer_thicknesses):
        if ts:
            p = nodes[list(mesh.elements[i])]
            area = 0.5 * (np.linalg.norm(np.cross(p[2] - p[0], p[1] - p[0]))
                          + np.linalg.norm(np.cross(p[3] - p[0], p[2] - p[0])))
            vol += area * sum(ts)
    rows = stack.rows(book)
    st = Stagger(rows, rule)
    zs = np.linspace(0.0, 4.5, 451)
    w = host_width(geo, host, zs)
    per_z = np.array([sum(r.thickness * (wz - 2 * st.inset(k, z, wz)) for k, r in enumerate(rows)
                          if r.z_range[0] <= z < r.z_range[1]) for z, wz in zip(zs, w)])
    exact = float(np.sum(0.5 * (per_z[1:] + per_z[:-1]) * np.diff(zs)))
    assert vol == pytest.approx(exact, rel=2e-3)


def test_a_stagger_tightens_to_a_cap_that_a_web_splits(book, split_cap_blade):
    """PB-001: the kernel's ``host_width`` is NaN for a cap in pieces; the stagger tightens to their summed width."""
    from implicit_geometry_kernel.blade import host_width

    blade = split_cap_blade
    host = "spar_cap_suction_surface_0"
    pieces = [r.name for r in blade.section_at(8.0).shell_graph().loop if r.name.startswith(host + ":")]
    assert len(pieces) == 2 and np.isnan(host_width(blade, host, 8.0))
    width = sum(float(host_width(blade, name, 8.0)) for name in pieces)

    stack = PlyStack([PlyGroup("uc", 6, 4.0, 9.0, n_end=6)])
    rule = DropRule(20.0)
    lo, hi = stack.extents(book, [host], rule=rule, geo=blade, zs=(6.0, 8.0, 9.0))[0].t_range
    want = Stagger(stack.rows(book), rule).inset(0, 8.0, width)
    assert want < 0.5 * width < 0.1  # tightened; the full ramp is 0.1 m
    assert lo.metres(8.0) == pytest.approx(want) and hi.metres(8.0) == pytest.approx(want)


def test_a_stagger_leaves_out_samples_where_the_host_is_absent(book):
    st = Stagger(PlyStack([PlyGroup("uc", 3, 0.0, 2.0)]).rows(book), DropRule())
    width = lambda z: np.nan if z > 1.5 else 0.1 + 0.1 * z  # noqa: E731
    lo, _ = staggered_t_range(st, 0, (0.0, 1.0), [0.0, 0.5, 2.0], width)
    assert list(lo.metres.z) == [0.0, 0.5]
    with pytest.raises(ValueError, match="no width at any span sample"):
        staggered_t_range(st, 0, (0.0, 1.0), [1.6, 2.0], width)
    with pytest.raises(ValueError, match="no width at z = 1"):
        st.stagger(1.0, np.nan)


# ------------------------------------------------------------------ a ramp steeper than asked for
def _split_cap_stack():
    return PlyStack([PlyGroup("uc", 6, 4.0, 9.0, n_end=6)])


def test_extents_warn_once_per_host_of_the_steepest_ramp(book, split_cap_blade):
    hosts = ["spar_cap_suction_surface_0", "spar_cap_pressure_surface_0"]
    args = dict(rule=DropRule(20.0), geo=split_cap_blade, zs=(6.0, 8.0))
    with pytest.warns(UserWarning, match="steeper than asked for") as caught:
        ex = _split_cap_stack().extents(book, hosts, **args)
    assert len(caught) == len(hosts) and all(w.filename == __file__ for w in caught)
    report = _split_cap_stack().ramp_report(book, hosts, **args)
    assert [(r.host, r.z) for r in report] == [(h, z) for h in hosts for z in (6.0, 8.0)]
    for host, w in zip(hosts, caught):
        worst = min((r for r in report if r.host == host), key=lambda r: r.effective_ratio)
        assert worst.steeper and repr(host) in str(w.message)
        assert f"1:{worst.effective_ratio:.3g} at z = {worst.z:g} m" in str(w.message)
    # The ramp reported is the one in the extents: the second ply stops one step of 1 mm in from the edge.
    for r in report:
        inset = next(e for e in ex if e.name == f"{r.host}:uc#5").t_range[0].metres
        assert r.effective_ratio == pytest.approx(inset(r.z) / 0.001)


def test_a_ramp_that_fits_gives_no_warning(book, split_cap_blade, recwarn):
    host = "spar_cap_suction_surface_0"
    stack, one = _split_cap_stack(), PlyStack([PlyGroup("uc", 1, 4.0, 9.0)])
    zs = (6.0, 8.0)
    stack.extents(book, [host], rule=DropRule(4.0), geo=split_cap_blade, zs=zs)
    stack.extents(book, [host], rule=DropRule(20.0))  # no blade: never tightened
    one.extents(book, [host], rule=DropRule(500.0), geo=split_cap_blade, zs=zs)  # no ply stops short of the edge
    assert not recwarn.list
    assert not any(r.steeper for r in stack.ramp_report(book, [host], rule=DropRule(4.0), geo=split_cap_blade, zs=zs))
    assert one.ramp_report(book, [host], rule=DropRule(500.0), geo=split_cap_blade, zs=zs) == ()
    assert stack.ramp_report(book, [host]) == ()
    with pytest.raises(ValueError, match="at least one host"):
        stack.ramp_report(book, [], rule=DropRule())


# ------------------------------------------------------------------ several plies that stop at one station
def _narrowest(stagger, width):
    """The least width any ply is left with, over its window's ends and a fine grid."""
    zs = np.unique([z for r in stagger.rows for z in (*r.z_range, *np.linspace(*r.z_range, 101))])
    return min(width - stagger.rule.sides * stagger.inset(k, float(z), width)
               for z in zs for k, r in enumerate(stagger.rows) if r.z_range[0] <= z <= r.z_range[1])


def test_plies_that_stop_together_keep_the_minimum_width(book):
    """PB-005: three of six plies stop at 8 m, 1 m before the others; the count is 3.6 there and the deepest step 5."""
    rows = PlyStack([PlyGroup("uc", 3, 4.0, 8.0, n_end=3), PlyGroup("uc", 3, 4.0, 9.0, n_end=3)]).rows(book)
    st = Stagger(rows, DropRule(20.0, min_width=0.02))
    assert st.stagger(8.0, 0.0708) == pytest.approx((0.0708 - 0.02) / (2 * 6))
    # After the station the deepest step falls linearly, from 5 at 8 m to 2 at 8.5 m, and the count takes over.
    assert st.stagger(8.1, 0.0708) == pytest.approx((0.0708 - 0.02) / (2 * (5 - 3 * 0.1 / 0.5 + 1)))
    assert st.stagger(8.4, 0.0708) == pytest.approx((0.0708 - 0.02) / (2 * (6 - 3 * 2.4 / 2.5 + 1)))


@pytest.mark.parametrize("edges", ["both", "end"])
@pytest.mark.parametrize("widest", ["outside", "inside"])
def test_every_ply_keeps_the_minimum_width(book, widest, edges):
    rng = np.random.default_rng(93)
    tightened = 0
    for _ in range(40):
        groups = [PlyGroup("uc", int(rng.integers(1, 6)), float(rng.integers(0, 4)), float(rng.integers(5, 10)))
                  for _ in range(int(rng.integers(1, 5)))]
        rule = DropRule(20.0, plies_per_step=int(rng.integers(1, 3)), widest=widest, edges=edges, min_width=0.02)
        st = Stagger(PlyStack(groups).rows(book), rule)
        assert _narrowest(st, 0.07) > 0.02, groups
        tightened += st.stagger(5.0, 0.07) < st.nominal(5.0)
    assert tightened > 10


def _warnings(make):
    """The messages of the warnings ``make`` gives, without those on steep ramps."""
    with warnings.catch_warnings(record=True) as seen:
        warnings.simplefilter("always")
        made = make()
    return made, [str(w.message) for w in seen if "steeper than asked for" not in str(w.message)]


def test_plies_left_narrow_after_the_widest_ones_stop_are_named(book):
    # bug log PB-020. By hand: ten plies drop to four from the inside, ply k at k m up to 6 m, so ply k has its step at
    # k / 2 m. With the innermost widest, ply 2 reaches the edge (ply 1 stops at 1 m, its middle), and ply 3 does not
    # (ply 2 is there at 1.5 m): from 2 m on no ply reaches it. The other way round every ply that stops is the narrowest.
    stack = PlyStack([PlyGroup("uc", 10, 0.0, 7.0, n_end=4)])
    assert Stagger(stack.rows(book), DropRule()).short == ()
    assert Stagger(stack.rows(book), DropRule(widest="inside")).short == ((2.0, 7.0),)
    outer_first = PlyStack([PlyGroup("uc", 3, 0.0, 9.0), PlyGroup("uc", 3, 0.0, 5.0)])
    assert Stagger(outer_first.rows(book), DropRule()).short == ((5.0, 9.0),)
    layer = LayerExtent("uc@cap", "cap", (0.0, 1.0), TableLaw([0.0, 7.0], [0.004, 0.001]), (0.0, 7.0), layer="uc")
    for rule, n in ((DropRule(), 0), (DropRule(widest="inside"), 1)):
        extents, said = _warnings(lambda: stack.extents(book, ["cap"], rule=rule))
        assert len(extents) == 10 and len(said) == n
        _, said_whole = _warnings(lambda: whole_ply_extents([layer], book, rule=rule))
        assert len(said_whole) == n
    assert "at z = 2 to 7 m: plies nearer the widest side (inside) are not there" in said[0]
    assert "plies of layer 'uc' on 'cap'" in said_whole[0]


def test_plies_ramped_at_a_joint_they_run_across_are_named(book, split_cap_blade):
    # bug log PB-019: the panels and the caps of the section share their corners, so a skin on all has a joint at each
    loop = [run.name for run in split_cap_blade.section_at(1.0).shell_graph().loop]
    caps = [name for name in loop if name.startswith("spar_cap")]
    assert len(loop) > len(caps) >= 2
    skin, one = (PlyStack([PlyGroup("uc", n, 0.5, 1.5)]) for n in (3, 1))
    rule = DropRule(1.0)

    def said(stack, hosts, **how):
        return _warnings(lambda: stack.extents(book, hosts, rule=rule, zs=(0.5, 1.0, 1.5), **how))[1]

    joints = said(skin, loop, geo=split_cap_blade)
    assert len(joints) == 1 and "which meet at z = 0.5 m" in joints[0] and "drop rule ramps them down at the joint" in joints[0]
    assert said(one, loop, geo=split_cap_blade) == []  # one ply is not ramped
    assert said(skin, loop) == []  # no blade to see the joints on
    assert said(skin, loop, geo=split_cap_blade, t_range=(0.1, 0.9)) == []  # the plies stop short of every joint
    layers = [LayerExtent(f"uc@{h}", h, (0.0, 1.0), 0.003, (0.5, 1.5), layer="uc") for h in loop]
    whole = _warnings(lambda: whole_ply_extents(layers, book, rule=rule, geo=split_cap_blade))[1]
    assert len(whole) == 1 and "plies of layer 'uc' run on from" in whole[0]
    alone = [e for e in layers if e.host == caps[0]]
    assert _warnings(lambda: whole_ply_extents(alone, book, rule=rule, geo=split_cap_blade))[1] == []


@pytest.fixture(scope="module")
def waisted_blade():
    """A blade whose cap is half as wide at 1 m and 2 m as at its ends, 0 m and 3 m."""
    from implicit_geometry_kernel import Airfoil, BladeGeometry, Station

    foil = Airfoil.naca4("2420")
    stations = [Station(z, chord, foil, pitch_axis=0.3) for z, chord in ((0.0, 1.0), (1.0, 0.5), (2.0, 0.45), (3.0, 1.0))]
    return BladeGeometry(stations, "2D-F-LC-0R", 0.004, spar_cap_thickness=0.02, shear_web_thickness=0.004,
                         pitch_axis=0.3, trailing_edge="pinch")


CAP = "spar_cap_suction_surface"


def _narrowest_placed(extents, blade, z):
    """The narrowest ply at ``z`` in metres, as the kernel places it at the blade's stations."""
    from implicit_geometry_kernel.blade import host_width, resolve_insets

    ends = [e.t_window(z) for e in resolve_insets(extents, blade, (0.0, 1.0, 2.0, 3.0))]
    return min(float(b - a) for a, b in ends) * float(host_width(blade, CAP, z))


@pytest.mark.parametrize("band", [(0.4, 0.7), "laws", "inset"])
def test_a_stagger_tightens_to_the_band_the_plies_lie_on(book, waisted_blade, band):
    # bug log PB-017. By hand, (R4.7): six plies on a band of w metres keep w - 5 (w - 0.04) / 7 at the narrowest.
    from implicit_geometry_kernel.blade import host_width
    from implicit_geometry_kernel.structure import Inset

    width = float(host_width(waisted_blade, CAP, 1.0))
    rule, w = DropRule(12.0, min_width=0.04), 0.3 * width
    if band == "laws":
        band = (TableLaw([0.0, 1.0, 3.0], [0.3, 0.4, 0.5]), TableLaw([0.0, 1.0, 3.0], [0.5, 0.7, 0.95]))
    elif band == "inset":  # flush at an edge given in metres, ramped at the other
        rule, band, w = DropRule(12.0, edges="start", min_width=0.04), (0.4, Inset("end", 0.03)), 0.6 * width - 0.03
    want = w - 5 * (w - 0.04) / 7
    stack = PlyStack([PlyGroup("uc", 6, 0.0, 3.0)])
    with pytest.warns(UserWarning, match="steeper than asked for"):
        extents = stack.extents(book, [CAP], t_range=band, rule=rule, geo=waisted_blade)
    assert _narrowest_placed(extents, waisted_blade, 1.0) == pytest.approx(want, rel=1e-9)
    row = next(r for r in stack.ramp_report(book, [CAP], t_range=band, rule=rule, geo=waisted_blade) if r.z == 1.0)
    assert row.width == pytest.approx(w, rel=1e-9) and row.steeper
    layer = LayerExtent("uc@cap", CAP, band, TableLaw([0.0, 1.0, 3.0], [0.006] * 3), (0.0, 3.0), layer="uc")
    whole = _warnings(lambda: whole_ply_extents([layer], book, rule=rule, geo=waisted_blade))[0]
    assert _narrowest_placed(whole.extents, waisted_blade, 1.0) == pytest.approx(want, rel=1e-9)


def test_whole_plies_tighten_where_the_host_narrows_between_a_layers_ends(book, waisted_blade):
    # bug log PB-018: a constant thickness has no knots, and only 0 m and 3 m were read
    rule = DropRule(12.0, min_width=0.08)
    layer = LayerExtent("uc@cap", CAP, (0.0, 1.0), 0.006, (0.0, 3.0), layer="uc")
    whole = _warnings(lambda: whole_ply_extents([layer], book, rule=rule, geo=waisted_blade))[0]
    stack = _warnings(lambda: PlyStack([PlyGroup("uc", 6, 0.0, 3.0)]).extents(book, [CAP], rule=rule, geo=waisted_blade))[0]
    for z in (0.0, 1.0, 1.5, 2.0, 3.0):
        got = _narrowest_placed(whole.extents, waisted_blade, z)
        assert got == pytest.approx(_narrowest_placed(stack, waisted_blade, z), rel=1e-12)
        assert got >= 0.08
    assert {1.0, 2.0} <= {r.z for r in whole.ramps if r.steeper}
