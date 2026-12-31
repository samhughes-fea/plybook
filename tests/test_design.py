"""P10: the design-variable map against differences of the kernel's reports and of the laminates (V6)."""

import numpy as np
import pytest
from laminate_constitutive_model import create_default_library, integrate_abd

from implicit_geometry_kernel import Airfoil, BladeGeometry, Station
from implicit_geometry_kernel.blade import BladeField, host_width, probe
from plybook import (DesignMap, DesignVariable, DropRule, LayupRate, PlyBook, PlyDefinition, PlyGroup, PlyStack,
                     round_to_whole_plies)

HOST = "spar_cap_suction_surface"


@pytest.fixture(scope="module")
def book():
    lib = create_default_library()
    return PlyBook([PlyDefinition("uc", lib.get("T300/5208"), 5.0, ply_thickness=0.001),
                    PlyDefinition("bx", lib.get("E-glass/epoxy"), 45.0, ply_thickness=0.0008),
                    PlyDefinition("core", lib.get("E-glass/epoxy"), 0.0),
                    PlyDefinition("tw", lib.get("T300/5208"), lambda z: 5.0 * z, ply_thickness=0.001)])


@pytest.fixture(scope="module")
def stack():
    return PlyStack([PlyGroup("bx", 2, 0.2, 2.6, n_end=1), PlyGroup("uc", 4, 0.0, 2.4, n_end=1, drop_spacing=0.5)])


@pytest.fixture(scope="module")
def geo():
    stations = [Station(0.0, 1.0, Airfoil.naca4("2424"), pitch_axis=0.3),
                Station(3.0, 0.7, Airfoil.naca4("2418"), pitch_axis=0.3)]
    return BladeGeometry(stations, "2D-F-LC-0R", 0.004, spar_cap_thickness=0.02, shear_web_thickness=0.004,
                         pitch_axis=0.3, trailing_edge="pinch")


@pytest.fixture(scope="module")
def jet(geo):
    return probe(BladeField(geo, refine=False), 0.7)  # straight axis: s = z


def _v(label):
    group, kind = label[1:].split(".")
    return DesignVariable(int(group), kind)


# ------------------------------------------------------------------ drop spacing
def test_a_group_may_set_its_drop_spacing():
    g = PlyGroup("uc", 4, 1.0, 5.0, n_end=1, drop_spacing=0.5)
    assert [e for _, e in g.windows()] == pytest.approx([1.5, 2.0, 2.5, 5.0])
    even = PlyGroup("uc", 4, 1.0, 5.0, n_end=1)
    assert even.spacing == pytest.approx(1.0)
    assert PlyGroup("uc", 4, 1.0, 5.0, n_end=1, drop_spacing=1.0).windows() == even.windows()
    with pytest.raises(ValueError, match="do not fit"):
        PlyGroup("uc", 4, 1.0, 5.0, n_end=1, drop_spacing=4.0 / 3.0)
    with pytest.raises(ValueError, match="no ply drops"):
        PlyGroup("uc", 4, 1.0, 5.0, drop_spacing=0.5)
    with pytest.raises(ValueError, match="positive"):
        PlyGroup("uc", 4, 1.0, 5.0, n_end=1, drop_spacing=0.0)


# ------------------------------------------------------------------ variables
def test_variables_their_values_and_moves(book, stack):
    m = DesignMap(stack, book)
    assert [v.label for v in m.variables] == ["g0.start", "g0.end", "g0.angle", "g0.thickness", "g1.start", "g1.end",
                                              "g1.drop_spacing", "g1.angle", "g1.thickness"]
    assert [m.value(v) for v in m.variables] == pytest.approx([0.2, 2.6, 45.0, 0.0016, 0.0, 2.4, 0.5, 5.0, 0.004])
    for v in m.variables:
        moved = m.moved(v, m.value(v) + 1e-3)
        assert moved.value(v) == pytest.approx(m.value(v) + 1e-3)
        others = [w for w in m.variables if w != v]
        assert [moved.value(w) for w in others] == pytest.approx([m.value(w) for w in others])
    assert book["uc"].angle == 5.0  # the caller's book is not touched


def test_variables_that_do_not_exist_are_refused(book, stack):
    m = DesignMap(stack, book)
    with pytest.raises(ValueError, match="sets no drop_spacing"):
        m.value(_v("g0.drop_spacing"))
    with pytest.raises(ValueError, match="2 groups"):
        m.station_rates(_v("g2.end"))
    with pytest.raises(ValueError, match="kind"):
        DesignVariable(0, "count")
    with pytest.raises(ValueError, match="group"):
        DesignVariable(-1, "end")
    law = DesignMap(PlyStack([PlyGroup("tw", 2, 0.0, 1.0)]), book)
    assert "angle" not in {v.kind for v in law.variables}
    with pytest.raises(ValueError, match="law of span"):
        law.value(_v("g0.angle"))
    with pytest.raises(KeyError):
        m.inset_rate(_v("g0.end"), "nope#1", 1.0)


# ------------------------------------------------------------------ stations
def test_station_rates_in_closed_form(book, stack):
    m = DesignMap(stack, book)
    got = {v.label: [(r.z, r.rate, r.started, r.stopped) for r in m.station_rates(v)] for v in m.variables}
    assert got["g0.start"] == [(0.2, 1.0, ("bx#1", "bx#2"), ()), (pytest.approx(1.4), 0.5, (), ("bx#1",))]
    assert got["g0.end"] == [(pytest.approx(1.4), 0.5, (), ("bx#1",)), (2.6, 1.0, (), ("bx#2",))]
    assert [(z, rate) for z, rate, _, _ in got["g1.start"]] == [(0.0, 1.0), (0.5, 1.0), (1.0, 1.0), (1.5, 1.0)]
    assert got["g1.end"] == [(2.4, 1.0, (), ("uc#4",))]
    assert got["g1.drop_spacing"] == [(0.5, 1.0, (), ("uc#1",)), (1.0, 2.0, (), ("uc#2",)), (1.5, 3.0, (), ("uc#3",))]
    assert got["g0.angle"] == got["g1.thickness"] == []


def _span_integral(m):
    """The integral of the bound laminate's (A, D) over the span, exact between stations."""
    ends = np.unique([z for r in m.rows for z in r.z_range])
    total = np.zeros((6, 3))
    for a, b in zip(ends, ends[1:]):
        keys, ts = m.stack.keys_at(m.book, 0.5 * (a + b))
        total += (b - a) * _stiffness(m, keys, ts)
    return total


def _stiffness(m, keys, ts):
    if not keys:
        return np.zeros((6, 3))
    abd = np.asarray(integrate_abd(m.book.laminate(keys, ts)))
    return np.vstack([abd[:3, :3], abd[3:, 3:]])


@pytest.mark.parametrize("label", ["g0.start", "g0.end", "g1.start", "g1.end", "g1.drop_spacing"])
def test_station_rates_differentiate_a_span_integral(book, stack, label):
    m, v = DesignMap(stack, book), _v(label)
    rate = np.zeros((6, 3))
    for s in m.station_rates(v):
        root, tip = (m.stack.keys_at(book, s.z + side) for side in (-1e-6, 1e-6))
        rate += s.rate * (_stiffness(m, *root) - _stiffness(m, *tip))
    h = 1e-4
    diff = (_span_integral(m.moved(v, m.value(v) + h)) - _span_integral(m.moved(v, m.value(v) - h))) / (2 * h)
    assert np.abs(rate).max() > 0.0
    for block in (slice(0, 3), slice(3, 6)):
        assert np.allclose(rate[block], diff[block], rtol=0.0, atol=1e-8 * np.abs(rate[block]).max())


# ------------------------------------------------------------------ layers in a cut
def _report(m, jet, t_range):
    return jet.layer_assignment(m.stack.extents(m.book, (HOST,), t_range, rule=m.rule, geo=m.geo, zs=[jet.cut.z]
                                                if m.rule else None))


def test_layer_rates_match_differences_of_the_kernels_report(book, stack, jet):
    m, t_range = DesignMap(stack, book), (0.13, 0.88)
    a = _report(m, jet, t_range)
    assert any(0.0 < s < 1.0 for ss in a.layer_shares for s in ss)  # the band ends inside segments
    for v in m.variables:
        got = {(r.laminate_id, r.ply, r.kind): r.rate for r in m.layer_rates(v, a.layers, a.layer_shares, jet.cut.z)}
        h = 1e-5
        up, down = (m.moved(v, m.value(v) + s * h) for s in (1, -1))
        ru, rd = _report(up, jet, t_range), _report(down, jet, t_range)
        assert ru.layers == rd.layers == a.layers
        want = {}
        for i, keys in enumerate(a.layers):
            for p, key in enumerate(keys):
                want[i, p, "thickness"] = (ru.layer_thicknesses[i][p] - rd.layer_thicknesses[i][p]) / (2 * h)
                want[i, p, "angle"] = (up.book[key].angle_at(0.7) - down.book[key].angle_at(0.7)) / (2 * h)
        for at, value in want.items():
            assert got.get(at, 0.0) == pytest.approx(value, abs=1e-9), (v.label, at)
        assert set(got) <= set(want)
        assert bool(got) == (v.kind in ("thickness", "angle"))


def test_names_are_the_section_models(book, stack):
    m = DesignMap(stack, book)
    rates = m.layer_rates(_v("g1.thickness"), [(), ("wall", "bx#1", "uc#2")], [(), (1.0, 1.0, 0.5)], 0.7)
    assert rates == (LayupRate(1, 2, "thickness", 0.125),)
    assert rates[0].label == "L1.p3.thickness"


def test_hosts_and_fibre_rule_angles(book, stack):
    m = DesignMap(stack, book)
    layers, shares, hosts = [("uc#1",), ("uc#1",)], [(1.0,), (1.0,)], ["cap", "skin"]
    size, angle = _v("g1.thickness"), _v("g1.angle")
    assert [r.laminate_id for r in m.layer_rates(size, layers, shares, 0.7, hosts=hosts, on=["cap"])] == [0]
    assert len(m.layer_rates(size, layers, shares, [0.7, 0.8])) == 2
    # The angle is the book ply's: it turns the ply on every host, except where a fibre rule gives the angle.
    assert len(m.layer_rates(angle, layers, shares, 0.7, hosts=hosts, on=["cap"])) == 2
    ruled = m.layer_rates(angle, layers, shares, 0.7, angles=[(0.3,), (np.nan,)])
    assert [r.laminate_id for r in ruled] == [1]
    with pytest.raises(ValueError, match="hosts"):
        m.layer_rates(size, layers, shares, 0.7, on=["cap"])
    with pytest.raises(ValueError, match="layer_shares"):
        m.layer_rates(size, layers, shares[:1], 0.7)
    with pytest.raises(ValueError, match="shares"):
        m.layer_rates(size, layers, [(1.0,), ()], 0.7)
    with pytest.raises(ValueError, match="angles"):
        m.layer_rates(angle, layers, shares, 0.7, angles=[(0.3,), ()])


def test_elements_that_share_a_laminate_are_listed_once(book, stack):
    m = DesignMap(stack, book)
    layers, shares, hosts = [("uc#1",), ("uc#1",), ()], [(1.0,), (1.0,), ()], ["cap", "skin", "web"]
    size = _v("g1.thickness")
    assert m.layer_rates(size, layers, shares, 0.7, laminate_ids=[3, 3, 0]) == (LayupRate(3, 0, "thickness", 0.25),)
    with pytest.raises(ValueError, match="laminates of their own"):
        m.layer_rates(size, layers, shares, 0.7, hosts=hosts, on=["cap"], laminate_ids=[3, 3, 0])
    with pytest.raises(ValueError, match="laminate_ids"):
        m.layer_rates(size, layers, shares, 0.7, laminate_ids=[3])


# ------------------------------------------------------------------ staggered edges
@pytest.mark.parametrize("width", [None, 5.0, 0.12], ids=["free", "wide", "tightened"])
@pytest.mark.parametrize("rule", [DropRule(ramp_ratio=20.0, min_width=0.01),
                                  DropRule(ramp_ratio=20.0, plies_per_step=2, edges="start", widest="inside")])
def test_inset_rates_match_differences_of_the_stagger(book, stack, rule, width):
    m = DesignMap(stack, book, rule)
    tightened = 0
    for v in m.variables:
        h = 1e-7 if v.kind == "thickness" else 1e-5
        up, down = (m.moved(v, m.value(v) + s * h)._stagger for s in (1, -1))
        for z in (0.13, 0.7, 1.23, 1.9, 2.47):  # off the interval midpoints, where the count has kinks
            for k, row in enumerate(m.rows):
                want = (up.inset(k, z, width) - down.inset(k, z, width)) / (2 * h)
                got = m.inset_rate(v, row.key, z, width)
                assert got == pytest.approx(want, rel=1e-5, abs=1e-8), (v.label, row.key, z)
                tightened += v.kind != "thickness" and got != 0.0
    assert (tightened > 0) == (width == 0.12 and rule.sides == 2)


def test_inset_rates_where_several_plies_stop_together(book):
    """PB-005: next to such a station the deepest step sets the tightened stagger, and its rate is that of (R4.7)."""
    stack = PlyStack([PlyGroup("bx", 3, 4.0, 8.0, n_end=3), PlyGroup("uc", 3, 4.0, 9.0, n_end=3)])
    m, h, width, moving = DesignMap(stack, book, DropRule(20.0)), 1e-5, 0.0708, 0
    for label in ("g0.end", "g1.end"):
        v = _v(label)
        up, down = (m.moved(v, m.value(v) + s * h)._stagger for s in (1, -1))
        for z in (6.5, 7.0, 7.9, 8.05, 8.1, 8.3):
            want = (up.inset(3, z, width) - down.inset(3, z, width)) / (2 * h)
            assert m.inset_rate(v, "uc#1", z, width) == pytest.approx(want, rel=1e-5, abs=1e-8), (label, z)
            moving += abs(want) > 1e-6
    assert moving >= 6


def test_a_tightened_stagger_with_plies_that_would_part_has_no_rate(book):
    rule = DropRule(ramp_ratio=50.0)
    m = DesignMap(PlyStack([PlyGroup("bx", 2, 0.0, 2.0, n_end=1), PlyGroup("uc", 3, 0.0, 3.0, n_end=1)]), book, rule)
    with pytest.raises(ValueError, match="move apart"):
        m.inset_rate(_v("g1.start"), "bx#1", 0.4, 0.05)
    assert m.inset_rate(_v("g1.start"), "bx#1", 0.4, 100.0) == 0.0


def test_a_moving_edge_in_a_partly_covered_segment_waits_for_the_kernel(book, stack, geo, jet):
    rule = DropRule(ramp_ratio=5.0)
    m = DesignMap(stack, book, rule, geo)
    a = _report(m, jet, (0.0, 1.0))
    assert m.inset_rate(_v("g1.thickness"), "bx#1", 0.7, float(host_width(geo, HOST, 0.7))) > 0.0
    with pytest.raises(NotImplementedError, match="geometry kernel"):
        m.layer_rates(_v("g1.thickness"), a.layers, a.layer_shares, jet.cut.z, hosts=a.hosts)
    with pytest.raises(ValueError, match="hosts"):
        m.layer_rates(_v("g1.thickness"), a.layers, a.layer_shares, jet.cut.z)
    # An angle moves no edge, and neither does a start where the stagger is not tightened.
    assert m.layer_rates(_v("g1.angle"), a.layers, a.layer_shares, jet.cut.z, hosts=a.hosts)
    assert m.layer_rates(_v("g1.start"), a.layers, a.layer_shares, jet.cut.z, hosts=a.hosts) == ()


# ------------------------------------------------------------------ a cap that a web splits
def test_a_region_named_in_on_takes_in_its_pieces(book, stack):
    """PB-003: the kernel names a split cap's pieces ``<cap>:<piece>``; ``on=[cap]`` left them out."""
    m = DesignMap(stack, book)
    hosts = ["cap", "cap:bay_3", "cap:leading_edge", "cap_2:bay_3", "skin"]
    layers, shares = [("uc#1",)] * 5, [(1.0,)] * 5

    def reached(on):
        return [r.laminate_id for r in m.layer_rates(_v("g1.thickness"), layers, shares, 0.7, hosts=hosts, on=on)]

    assert reached(["cap"]) == [0, 1, 2]
    assert reached(["cap:bay_3"]) == [1]
    assert reached(["cap:bay_3", "cap"]) == [0, 1, 2]


def test_a_moving_edge_on_a_piece_is_judged_by_the_width_of_the_cap(book, split_cap_blade):
    """PB-004: the ramp fits the cap and not its pieces, so the edge moves with the ply thickness on every piece."""
    cap, z = "spar_cap_suction_surface_0", 8.0
    names = [r.name for r in split_cap_blade.section_at(z).shell_graph().loop if r.name.startswith(cap + ":")]
    assert len(names) == 2
    m = DesignMap(PlyStack([PlyGroup("uc", 6, 4.0, 9.0, n_end=6)]), book, DropRule(4.0), split_cap_blade)
    size = _v("g0.thickness")
    widths = [float(host_width(split_cap_blade, name, z)) for name in names]
    assert m.inset_rate(size, "uc#1", z, sum(widths)) == pytest.approx(5 * 4.0 / 6)
    assert all(m.inset_rate(size, "uc#1", z, w) == 0.0 for w in widths)
    for host in (cap, *names):
        for on in (None, [cap]):
            with pytest.raises(NotImplementedError, match="moves the edge"):
                m.layer_rates(size, [("uc#1",)], [(0.5,)], z, hosts=[host], on=on)
    # A stack laid on one piece is tightened to that piece: its edge does not move, and the rate is the share's.
    (r,) = m.layer_rates(size, [("uc#1",)], [(0.5,)], z, hosts=[names[0]], on=[names[0]])
    assert r.rate == pytest.approx(0.5 / 6)


def test_a_moving_edge_on_a_band_is_judged_by_the_width_of_the_band(book, split_cap_blade):
    """PB-017: the ramp fits the cap and not half of it, so the edge of a stack on half the cap is held by the band."""
    cap, z, size = "spar_cap_suction_surface_0", 8.0, _v("g0.thickness")
    stack = PlyStack([PlyGroup("uc", 6, 4.0, 9.0, n_end=6)])
    half = DesignMap(stack, book, DropRule(4.0), split_cap_blade, (0.0, 0.5))
    for m in (half, half.moved(size, 0.0061), half.moved(_v("g0.angle"), 5.0)):
        (r,) = m.layer_rates(size, [("uc#1",)], [(0.5,)], z, hosts=[cap])
        assert r.rate == pytest.approx(0.5 / 6)
    with pytest.raises(NotImplementedError, match="moves the edge"):
        DesignMap(stack, book, DropRule(4.0), split_cap_blade).layer_rates(size, [("uc#1",)], [(0.5,)], z, hosts=[cap])


# ------------------------------------------------------------------ rounding
def test_rounding_a_design_to_whole_plies(book):
    design = PlyStack([PlyGroup("uc", 4, 0.0, 6.0, n_end=2, thickness=0.0014, drop_spacing=1.0),
                       PlyGroup("core", 1, 0.0, 6.0, thickness=0.0123),
                       PlyGroup("bx", 1, 0.0, 6.0, thickness=0.0003)])
    r = round_to_whole_plies(design, book)
    uc, core, bx = r.report
    # 5.6 mm and 2.8 mm of 1 mm plies: 6 and 3, the three drops over the same 2 m.
    assert (uc.n_start, uc.n_end) == (6, 3)
    assert r.stack.groups[0] == PlyGroup("uc", 6, 0.0, 6.0, n_end=3, drop_spacing=2.0 / 3.0)
    assert uc.max_difference == pytest.approx(0.0008)  # between 1 m and 4/3 m: 5 mm against 4.2 mm
    assert uc.thickness_ratio == pytest.approx((6 * 2 / 3 + 5 * 2 / 3 + 4 * 2 / 3 + 3 * 4) / (5.6 + 4.2 + 2.8 * 4))
    assert core.continuous and r.stack.groups[1] == design.groups[1]
    assert bx.vanishes and bx.n_start == 0 and len(r.stack.groups) == 2
    assert bx.thickness_ratio == 0.0 and bx.max_difference == pytest.approx(0.0003)
    with pytest.raises(ValueError, match="nothing is left"):
        round_to_whole_plies(PlyStack(design.groups[2:]), book)


def test_rounding_whole_plies_changes_nothing(book, stack):
    r = round_to_whole_plies(stack, book)
    assert r.stack.rows(book) == stack.rows(book)
    assert all(g.max_difference == 0.0 and g.thickness_ratio == pytest.approx(1.0) and not g.vanishes for g in r.report)


def test_rounding_reports_the_part_of_the_span_left_without_a_ply(book):
    (row,) = round_to_whole_plies(PlyStack([PlyGroup("uc", 5, 0.0, 6.0, n_end=1, thickness=0.0004)]), book).report
    assert (row.n_start, row.n_end) == (2, 0)
    assert row.vanishes


def _face(start, end=None, z=(0.0, 6.0), n=None, ply="uc"):
    """A group of ``start`` book plies' thickness at its start, dropping to ``end``."""
    n = n or (1 if end is None else 10)
    return PlyGroup(ply, n, *z, n_end=None if end is None else round(n * end / start), thickness=start * 0.001 / n)


@pytest.mark.parametrize("inner, outer, plies", [
    ((1.5,), (1.5,), ((1, 1), (2, 2))), ((1.3,), (1.3,), ((1, 1), (2, 2))), ((1.2,), (1.2,), ((1, 1), (1, 1))),
    ((1.4,), (3.4,), ((1, 1), (4, 4))), ((2.0,), (2.0,), ((2, 2), (2, 2))), ((0.7,), (0.7,), ((0, 0), (1, 1))),
    ((5.0, 1.5), (5.0, 1.5), ((5, 1), (5, 2))), ((1.3,), (1.3, 1.17), ((1, 1), (2, 1)))])
def test_groups_of_one_ply_round_to_the_nearest_whole_stack(book, inner, outer, plies):
    design = PlyStack([_face(*inner), PlyGroup("core", 1, 0.0, 6.0, thickness=0.02), _face(*outer)])
    r = round_to_whole_plies(design, book)
    assert tuple((g.n_start, g.n_end) for g in r.report if not g.continuous) == plies
    for z in (1e-6, 6.0 - 1e-6):  # the ends of the window
        got, want = (sum(t for k, t in zip(*s.keys_at(book, z)) if k.startswith("uc")) for s in (r.stack, design))
        assert abs(got - want) <= 0.0005 + 1e-12
    assert r.report[0].vanishes == (plies[0][0] == 0)


def test_a_short_group_takes_what_the_longer_one_leaves(book):
    for groups in ([_face(1.4), _face(1.4, z=(1.0, 3.0))], [_face(1.4, z=(1.0, 3.0)), _face(1.4)]):
        counts = {g.z_end: g.n_start for g in round_to_whole_plies(PlyStack(groups), book).stack.groups}
        assert counts == {6.0: 1, 3.0: 2}  # 1.4 plies alone: 1; 2.8 plies together: 3


@pytest.mark.parametrize("other", [_face(1.5, ply="tw"), _face(1.5, z=(3.0, 9.0)), _face(1.5, z=(6.0, 9.0))])
def test_other_groups_round_on_their_own(book, other):
    first = _face(1.5)
    r = round_to_whole_plies(PlyStack([first, other]), book)
    assert r.stack.groups == tuple(round_to_whole_plies(PlyStack([g]), book).stack.groups[0] for g in (first, other))
