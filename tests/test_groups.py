"""Ply groups, their drop schedule and the kernel layer extents they make."""

import numpy as np
import pytest
from laminate_constitutive_model import create_default_library

from plybook import PlyBook, PlyDefinition, PlyGroup, PlyStack, drop_stations, layer_key, ply_name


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


def test_drop_stations_are_the_interior_span_ends(book):
    a = PlyStack([PlyGroup("uc", 3, 0.0, 6.0, n_end=1)])
    b = PlyStack([PlyGroup("triax", 2, 0.0, 2.0, n_end=1)])
    assert a.drop_stations(0.0, 6.0) == pytest.approx((2.0, 4.0))
    assert drop_stations([a, b], 0.0, 6.0) == pytest.approx((1.0, 2.0, 4.0))


def test_extents_go_to_the_kernel_one_per_ply_and_host(book):
    pytest.importorskip("implicit_geometry_kernel.structure", reason="needs the kernel's layer extents")
    from implicit_geometry_kernel.structure import LayerExtent, check_layer_extents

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
