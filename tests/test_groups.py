"""Ply groups, their drop schedule and the kernel layer extents they make."""

import dataclasses

import numpy as np
import pytest
from laminate_constitutive_model import create_default_library

from implicit_geometry_kernel.structure import LayerExtent
from plybook import (DropRule, PlyBook, PlyDefinition, PlyGroup, PlyStack, drop_stations, layer_key, ply_name,
                     whole_ply_extents)


@pytest.fixture(scope="module")
def book():
    lib = create_default_library()
    return PlyBook([
        PlyDefinition("triax", lib.get("E-glass/epoxy"), 0.0, ply_thickness=0.0012),
        PlyDefinition("uc", lib.get("T300/5208"), 0.0, ply_thickness=0.001),
    ])


def test_drops_are_evenly_spaced_and_the_inner_plies_drop_first():
    g = PlyGroup("uc", 5, 0.0, 6.0, n_end=2)
    w = g.windows()
    assert [z0 for z0, _ in w] == [0.0] * 5
    # three drops at 1.5, 3.0, 4.5 m, innermost first; two plies run to the end
    assert [z1 for _, z1 in w] == pytest.approx([1.5, 3.0, 4.5, 6.0, 6.0])


def test_the_schedule_matches_the_orchestrators_ply_group():
    # the orchestrator's PlyGroup.runs: ends linspace(z_start, z_end, drops + 2)[1:-1]
    # plus n_end at z_end, outer face first, outermost longest
    n_start, n_end, z0, z1 = 30, 6, 0.0, 12.001
    ends = sorted(list(np.linspace(z0, z1, n_start - n_end + 2)[1:-1]) + [z1] * n_end, reverse=True)
    w = PlyGroup("uc", n_start, z0, z1, n_end=n_end).windows()
    assert [e for _, e in reversed(w)] == pytest.approx(ends)


def test_no_drops_by_default_and_bad_groups_raise():
    assert PlyGroup("uc", 3, 0.0, 2.0).windows() == ((0.0, 2.0),) * 3
    for bad in (dict(n_start=0), dict(n_end=4), dict(n_end=-1), dict(z_end=0.0), dict(thickness=0.0)):
        kw = dict(ply="uc", n_start=3, z_start=0.0, z_end=2.0) | bad
        with pytest.raises(ValueError):
            PlyGroup(**kw)


def test_layer_keys_number_each_ply_and_the_book_reads_them(book):
    stack = PlyStack([PlyGroup("triax", 2, 0.0, 9.0), PlyGroup("uc", 3, 0.0, 9.0, n_end=1)])
    rows = stack.rows(book)
    assert [r.key for r in rows] == ["triax#1", "triax#2", "uc#1", "uc#2", "uc#3"]
    assert [r.thickness for r in rows] == [0.0012, 0.0012, 0.001, 0.001, 0.001]
    assert ply_name("uc#3") == "uc" and ply_name("uc") == "uc" and layer_key("uc", 2) == "uc#2"
    assert book["uc#3"] is book["uc"]
    assert "glass#1" not in book and "uc#7" in book
    with pytest.raises(KeyError):
        PlyStack([PlyGroup("glass", 1, 0.0, 1.0)]).rows(book)
    lam = book.laminate(*stack.keys_at(book, 1.0))
    assert [p.name for p in lam.plies] == ["triax#1", "triax#2", "uc#1", "uc#2", "uc#3"]
    keys, _ = stack.keys_at(book, 8.0)
    assert keys == ("triax#1", "triax#2", "uc#3")  # the inner uc plies dropped at 3 and 6 m


@pytest.mark.parametrize("end, start", [(0.1 + 0.2, 0.3), (0.3, 0.1 + 0.2)], ids=["overlap", "gap"])
def test_groups_that_meet_at_one_station_but_for_round_off_hand_over_there(book, end, start):
    # bug log PB-014: the two numbers differ by 6e-17 m, and the overlap gave both groups, the gap neither
    assert end != start
    stack = PlyStack([PlyGroup("uc", 2, 0.0, end), PlyGroup("triax", 3, start, 6.0)])
    before, after = ("uc#1", "uc#2"), ("triax#1", "triax#2", "triax#3")
    for z in (0.3, 0.1 + 0.2):
        assert stack.keys_at(book, z)[0] == after
    assert stack.keys_at(book, 0.3 - 1e-6)[0] == before
    assert stack.keys_at(book, 0.3 + 1e-6)[0] == after


def test_drop_stations_are_the_interior_span_ends(book):
    a = PlyStack([PlyGroup("uc", 3, 0.0, 6.0, n_end=1)])
    b = PlyStack([PlyGroup("triax", 2, 0.0, 2.0, n_end=1)])
    assert a.drop_stations(0.0, 6.0) == pytest.approx((2.0, 4.0))
    assert drop_stations([a, b], 0.0, 6.0) == pytest.approx((1.0, 2.0, 4.0))


def test_a_station_given_twice_with_round_off_is_listed_once(book):
    # bug log PB-015: a pair of numbers one floating-point step apart that rounding to 1e-12 keeps apart
    z = next(z for z in np.random.default_rng(15).uniform(1.0, 5.0, 10_000) if round(z, 12) != round(np.nextafter(z, 9.0), 12))
    a, b = PlyStack([PlyGroup("uc", 1, 0.0, z), PlyGroup("uc", 1, 0.0, 6.0)]), PlyStack([PlyGroup("uc", 1, 0.0, np.nextafter(z, 9.0))])
    both = PlyStack(a.groups + b.groups)
    assert len(both.drop_stations(0.0, 6.0)) == len(drop_stations([a, b], 0.0, 6.0)) == 1
    assert both.drop_stations(0.0, np.nextafter(6.0, 9.0)) == pytest.approx((z,))  # 6 m is the end, not inside it
    assert len(both.samples(book)) == 5  # three ends and two midpoints


def test_extents_go_to_the_kernel_one_per_ply_and_host(book):
    pytest.importorskip("implicit_geometry_kernel.structure", reason="needs the kernel's layer extents")
    from implicit_geometry_kernel.structure import check_layer_extents

    skin = PlyStack([PlyGroup("triax", 2, 0.0, 5.0)])
    cap = PlyStack([PlyGroup("uc", 3, 0.0, 4.0, n_end=1)])
    host = "spar_cap_suction_surface"
    ex = skin.extents(book, [host]) + cap.extents(book, [host], t_range=(0.1, 0.9), position=2)
    assert all(isinstance(e, LayerExtent) for e in ex)
    assert check_layer_extents(ex) == []
    assert [e.layer for e in ex] == ["triax#1", "triax#2", "uc#1", "uc#2", "uc#3"]
    assert [e.position for e in ex] == [0.0, 1.0, 2.0, 3.0, 4.0]
    assert ex[2].z_range == pytest.approx((0.0, 4.0 / 3.0))
    with pytest.raises(ValueError):
        skin.extents(book, [])


def test_the_kernel_meshes_a_station_at_every_drop_and_the_book_reads_its_layers(book):
    kernel = pytest.importorskip("implicit_geometry_kernel")
    pytest.importorskip("implicit_geometry_kernel.structure", reason="needs the kernel's layer extents")
    from implicit_geometry_kernel.mesh import apply_layer_extents, shell_mesh

    geo = kernel.BladeGeometry([
        kernel.Station(0.0, 1.0, kernel.Airfoil.naca4("2424"), twist=0.0, pitch_axis=0.3),
        kernel.Station(5.0, 0.6, kernel.Airfoil.naca4("2418"), twist=0.0, pitch_axis=0.3),
    ], "2D-F-LC-0R", 0.004, spar_cap_thickness=0.02, shear_web_thickness=0.004, pitch_axis=0.3, trailing_edge="pinch")
    host = "spar_cap_suction_surface"
    stack = PlyStack([PlyGroup("triax", 2, 0.0, 5.0), PlyGroup("uc", 4, 0.0, 5.0, n_end=1)])
    ex = stack.extents(book, [host])
    mesh = apply_layer_extents(shell_mesh(geo, h=0.3, method="partition", sub_partitions=ex), geo, ex)
    for z in stack.drop_stations(0.0, 5.0):
        assert min(abs(np.asarray(mesh.stations) - z)) < 1e-9
    nodes = np.asarray(mesh.nodes)
    on_host = [i for i, p in enumerate(mesh.partition) if p == host]
    assert on_host
    for i in on_host:
        zc = float(nodes[list(mesh.elements[i]), 2].mean())
        keys, ts = stack.keys_at(book, zc)
        assert tuple(mesh.layers[i]) == keys
        lam = book.laminate(mesh.layers[i], mesh.layer_thicknesses[i], zc)
        assert lam.thickness == pytest.approx(sum(ts))


def _fibre_rules():
    structure = pytest.importorskip("implicit_geometry_kernel.structure", reason="needs the kernel's layer extents")
    if not hasattr(structure, "AlongDirection"):
        pytest.skip("needs the kernel's fibre rules (kernel decision 0051, v0.9.16)")
    return structure


def test_a_ply_with_a_fibre_rule_hands_it_to_its_extents():
    structure = _fibre_rules()
    lib = create_default_library()
    rule = structure.AlongDirection((1.0, 0.0, 0.0), 0.2)
    book = PlyBook([PlyDefinition("hoop", lib.get("T300/5208"), 0.0, ply_thickness=0.001, fibre=rule),
                    PlyDefinition("uc", lib.get("T300/5208"), 0.0, ply_thickness=0.001)])
    stack = PlyStack([PlyGroup("hoop", 2, 0.0, 4.0), PlyGroup("uc", 1, 0.0, 4.0)])
    host = "spar_cap_suction_surface"
    plain = stack.extents(book, [host])
    staggered = stack.extents(book, [host], rule=DropRule(20.0))
    for ex in (plain, staggered):
        assert [e.fibre for e in ex] == [rule, rule, None]


def test_a_ply_refuses_a_fibre_that_is_not_a_kernel_rule():
    lib = create_default_library()
    with pytest.raises(TypeError, match="fibre rule"):
        PlyDefinition("hoop", lib.get("T300/5208"), fibre=30.0)


def _ruled_cylinder():
    """A circular blade, a book of two rule plies and a plain one, their extents on one skin host."""
    kernel = pytest.importorskip("implicit_geometry_kernel")
    structure = _fibre_rules()

    # a circle of diameter = chord about its centre: the skin is a cylinder about z
    foil = kernel.Airfoil.ellipse(1.0)
    geo = kernel.BladeGeometry([kernel.Station(0.0, 1.0, foil, pitch_axis=0.5),
                                kernel.Station(2.0, 1.0, foil, pitch_axis=0.5)],
                               "2D-F-LC-0R", 0.004, spar_cap_thickness=0.008, shear_web_thickness=0.004,
                               pitch_axis=0.5, trailing_edge="pinch")
    lib = create_default_library()
    book = PlyBook([
        PlyDefinition("helix", lib.get("T300/5208"), 99.0, ply_thickness=0.001,
                      fibre=structure.GeodesicFrom(np.radians(10.0), z0=1.0, n_tows=9)),
        PlyDefinition("hoop", lib.get("T300/5208"), 99.0, ply_thickness=0.001,
                      fibre=structure.AlongDirection((1.0, 0.0, 0.0))),
        PlyDefinition("plain", lib.get("E-glass/epoxy"), 15.0, ply_thickness=0.001),
    ])
    host = "skin_suction_surface:leading_edge"
    stack = PlyStack([PlyGroup("helix", 1, 0.6, 1.4), PlyGroup("hoop", 1, 0.6, 1.4), PlyGroup("plain", 1, 0.6, 1.4)])
    ex = stack.extents(book, [host], t_range=(0.35, 0.65))
    return geo, book, ex


def _check_ruled_laminate(lam):
    got = {p.name: p.angle for p in lam.plies}
    # a geodesic on a cylinder is a helix: the start angle everywhere; the hoop ply runs round the
    # circle, 90 degrees from the axis; the plain ply keeps the book's own angle
    assert got["helix#1"] == pytest.approx(10.0, abs=1e-4)
    assert abs(got["hoop#1"]) == pytest.approx(90.0, abs=1e-6)
    assert got["plain#1"] == 15.0


def test_the_book_binds_the_angles_the_kernel_evaluates_from_its_rules():
    geo, book, ex = _ruled_cylinder()
    from implicit_geometry_kernel.mesh import apply_layer_extents, shell_mesh

    mesh = apply_layer_extents(shell_mesh(geo, h=0.15, method="partition", sub_partitions=ex), geo, ex)
    nodes = np.asarray(mesh.nodes)
    covered = [i for i, keys in enumerate(mesh.layers) if "helix#1" in keys]
    assert covered
    for i in covered:
        zc = float(nodes[list(mesh.elements[i]), 2].mean())
        lam = book.laminate(mesh.layers[i], mesh.layer_thicknesses[i], zc, angles=mesh.layer_angles[i])
        _check_ruled_laminate(lam)


def test_the_book_binds_the_angles_of_a_section_cut():
    geo, book, ex = _ruled_cylinder()
    from implicit_geometry_kernel.blade import BladeField, probe

    z = 1.2
    cut = probe(BladeField(geo), z)
    layers = cut.layer_assignment(ex)
    if not hasattr(layers, "layer_angles"):
        pytest.skip("needs the kernel's fibre angles on section cuts (v0.9.18)")
    covered = [i for i, keys in enumerate(layers.layers) if "helix#1" in keys]
    assert covered and len(covered) < len(layers.layers)
    for i in covered:
        _check_ruled_laminate(book.laminate(layers.layers[i], layers.layer_thicknesses[i], z,
                                            angles=layers.layer_angles[i]))
    # a segment no extent reaches has an empty row; without a rule on any extent there are no rows
    assert all(layers.layer_angles[i] == () for i, keys in enumerate(layers.layers) if not keys)
    assert cut.layer_assignment([dataclasses.replace(e, fibre=None) for e in ex]).layer_angles == ()


def test_a_ply_named_like_a_numbered_key_is_not_taken_for_it(book):
    # bug log PB-021: the second ply of "uc" was bound to the definition of "uc#2"
    both = PlyBook([*book.values(), PlyDefinition("uc#2", book["triax"].material, 45.0, ply_thickness=0.001)])
    assert PlyStack([PlyGroup("uc", 1, 0.0, 1.0)]).keys_at(both, 0.5)[0] == ("uc#1",)
    assert PlyStack([PlyGroup("uc#2", 1, 0.0, 1.0)]).keys_at(both, 0.5)[0] == ("uc#2#1",)
    with pytest.raises(ValueError, match="ply 2 of 'uc' has the layer key 'uc#2'"):
        PlyStack([PlyGroup("uc", 3, 0.0, 1.0)]).rows(both)
    layer = LayerExtent("uc@cap", "cap", (0.0, 1.0), 0.003, (0.0, 1.0), layer="uc")
    with pytest.raises(ValueError, match="ply 2 of 'uc'"):
        whole_ply_extents([layer], both)
    # one extent for the whole layer makes no numbered key
    assert [e.layer for e in whole_ply_extents([layer], both, per_ply=False).extents] == ["uc"]
