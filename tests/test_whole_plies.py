"""windIO layer thickness as whole plies (plan P11, decision 0005, V5)."""

import math

import pytest
from laminate_constitutive_model import create_default_library

from implicit_geometry_kernel import Airfoil, BladeGeometry, Station
from implicit_geometry_kernel.mesh import apply_layer_extents, shell_mesh
from implicit_geometry_kernel.structure import LayerExtent, TableLaw, check_layer_extents
from implicit_geometry_kernel.structure import drop_stations as kernel_drop_stations
from plybook import DropRule, PlyBook, PlyDefinition, whole_ply_extents

HOST = "spar_cap_suction_surface"
TP = 0.001  # ply thickness of "uc", metres


@pytest.fixture(scope="module")
def book():
    lib = create_default_library()
    return PlyBook([PlyDefinition("uc", lib.get("T300/5208"), 0.0, ply_thickness=TP),
                    PlyDefinition("foam", lib.get("E-glass/epoxy"), 0.0)])


def _cap(thickness=(0.0042, 0.0042, 0.0013), z=(0.0, 1.0, 2.6), position=2.0, layer="uc"):
    """A windIO-style extent: the file's thickness as a table law over its span window."""
    return LayerExtent(f"{layer}@{HOST}", HOST, (0.1, 0.9), TableLaw(list(z), list(thickness)), (z[0], z[-1]),
                       position=position, layer=layer)


def test_ply_count_is_the_nearest_whole_number_and_ply_ends_are_the_half_ply_crossings(book):
    out = whole_ply_extents([_cap()], book)
    by_key = {e.layer: e for e in out.extents}
    assert sorted(by_key) == ["uc#1", "uc#2", "uc#3", "uc#4"]
    # T(z) = 4.2 mm to z = 1, then linear to 1.3 mm at z = 2.6: ply k ends where T = (k - 1/2) TP.
    for k in (2, 3, 4):
        z_end = 1.0 + (4.2 - (k - 0.5)) / (4.2 - 1.3) * 1.6
        assert by_key[f"uc#{k}"].z_range == pytest.approx((0.0, z_end), abs=1e-12)
    assert by_key["uc#1"].z_range == pytest.approx((0.0, 2.6))
    for e in out.extents:
        assert e.thickness == TP and e.host == HOST and e.t_range == (0.1, 0.9)
    assert not check_layer_extents(out.extents)


def test_plies_stack_inside_the_layers_place_with_the_shortest_innermost(book):
    other = LayerExtent("foam@" + HOST, HOST, (0.1, 0.9), 0.01, (0.0, 2.6), position=1.0, layer="foam")
    out = whole_ply_extents([other, _cap(position=2.0)], book)
    pos = {e.layer: e.position for e in out.extents}
    assert pos["foam"] == 1.0
    assert pos["uc#4"] == 2.0 < pos["uc#3"] < pos["uc#2"] < pos["uc#1"] < 2.5


def test_report_bounds_the_difference_by_half_a_ply_and_lists_continuous_layers(book):
    foam = LayerExtent("foam@" + HOST, HOST, (0.1, 0.9), 0.01, (0.0, 2.6), position=1.0, layer="foam")
    out = whole_ply_extents([_cap(), foam], book)
    uc, fo = out.row("uc"), out.row("foam")
    assert uc.max_plies == 4 and uc.ply_thickness == TP and not uc.continuous
    assert uc.max_difference == pytest.approx(0.0005, abs=1e-12)  # at each half-ply crossing
    assert uc.max_difference <= 0.5 * TP + 1e-15
    # The whole plies hold 4 mm to z = 1 against the file's 4.2 mm, and match it on average on the ramp.
    file = 0.0042 * 1.0 + 0.5 * (0.0042 + 0.0013) * 1.6
    ply = TP * (2.6 + 3 * 1.0 + sum((4.2 - (k - 0.5)) / 2.9 * 1.6 for k in (2, 3, 4)))
    assert uc.thickness_ratio == pytest.approx(ply / file, rel=1e-12)
    assert fo.continuous and fo.max_plies == 0 and fo.thickness_ratio == 1.0
    assert foam in out.extents  # unchanged


def test_a_layer_thinner_than_half_a_ply_somewhere_is_reported_as_vanishing(book):
    out = whole_ply_extents([_cap(thickness=(0.0021, 0.0021, 0.0002))], book)
    assert out.row("uc").vanishes
    assert max(e.z_range[1] for e in out.extents) < 2.6
    assert not whole_ply_extents([_cap()], book).row("uc").vanishes


def test_a_layer_that_regrows_gives_a_ply_in_two_windows(book):
    out = whole_ply_extents([_cap(thickness=(0.002, 0.001, 0.002), z=(0.0, 1.0, 2.0))], book)
    second = sorted(e.z_range for e in out.extents if e.layer == "uc#2")
    assert len(second) == 2
    assert second[0] == pytest.approx((0.0, 0.5)) and second[1] == pytest.approx((1.5, 2.0))
    assert len({e.name for e in out.extents}) == len(out.extents)
    assert not check_layer_extents(out.extents)


def test_a_constant_thickness_and_a_law_without_knots(book):
    flat = LayerExtent("uc@" + HOST, HOST, (0.0, 1.0), 0.0031, (0.0, 2.0), layer="uc")
    assert [e.z_range for e in whole_ply_extents([flat], book).extents] == [(0.0, 2.0)] * 3

    class Linear(TableLaw):  # a law evaluated by sampling, not read from its knots
        pass

    lin = LayerExtent("uc@" + HOST, HOST, (0.0, 1.0), Linear([0.0, 2.0], [0.004, 0.0]), (0.0, 2.0), layer="uc")
    ends = sorted(e.z_range[1] for e in whole_ply_extents([lin], book).extents)
    assert ends == pytest.approx([0.25, 0.75, 1.25, 1.75])


def test_bad_inputs_are_refused(book):
    with pytest.raises(KeyError, match="no ply 'gc'"):
        whole_ply_extents([_cap(layer="gc")], book)
    nowin = LayerExtent("uc@" + HOST, HOST, (0.0, 1.0), 0.002, None, layer="uc")
    with pytest.raises(ValueError, match="span window"):
        whole_ply_extents([nowin], book)


@pytest.fixture(scope="module")
def geo():
    stations = [Station(0.0, 1.0, Airfoil.naca4("2424"), pitch_axis=0.3),
                Station(3.0, 0.7, Airfoil.naca4("2418"), pitch_axis=0.3)]
    return BladeGeometry(stations, "2D-F-LC-0R", 0.004, spar_cap_thickness=0.02, shear_web_thickness=0.004,
                         pitch_axis=0.3, trailing_edge="pinch")


@pytest.mark.parametrize("rule", [None, DropRule(ramp_ratio=20.0)])
def test_the_kernel_places_the_plies_and_meshes_a_station_at_every_drop(geo, book, rule):
    out = whole_ply_extents([_cap(z=(0.0, 1.0, 2.6))], book, rule=rule, geo=geo)
    drops = sorted({round(e.z_range[1], 9) for e in out.extents})  # the layer's own end, 2.6, too
    assert [round(z, 9) for z in kernel_drop_stations(out.extents, 0.0, 3.0)] == drops
    mesh = shell_mesh(geo, h=0.1, sub_partitions=out.extents)
    mesh = apply_layer_extents(mesh, geo, out.extents)
    seen = 0
    for keys, ts, part, z in zip(mesh.layers, mesh.layer_thicknesses, mesh.partition, mesh.owner_z):
        if part != HOST or not (0.0 < z < 2.6):
            continue
        uc = [t for k, t in zip(keys, ts) if k.startswith("uc#")]
        if not uc:
            continue
        seen += 1
        if rule is None:  # whole plies only: every element in the band carries n(z) full plies
            assert all(math.isclose(t, TP, rel_tol=1e-12) for t in uc)
            assert len(uc) == len({k for k in keys if k.startswith("uc#")})
    assert seen > 0


def test_whole_plies_report_and_warn_of_the_ramp(geo, book):
    extents = [_cap(z=(0.0, 1.0, 2.6))]
    with pytest.warns(UserWarning, match=r"of layer 'uc' on .* steeper than asked for") as caught:
        out = whole_ply_extents(extents, book, rule=DropRule(ramp_ratio=200.0), geo=geo)
    assert len(caught) == 1 and caught[0].filename == __file__
    assert out.ramps and all((r.host, r.layer) == (HOST, "uc") for r in out.ramps)
    second = next(e for e in out.extents if e.layer == "uc#2").t_range[0].metres
    for r in out.ramps:  # the second ply stops one step in from the edge
        assert r.effective_ratio == pytest.approx(second(r.z) / TP)
    assert whole_ply_extents(extents, book).ramps == ()


def test_whole_plies_and_continuous_layers_carry_their_plys_fibre_rule():
    from implicit_geometry_kernel import structure

    if not hasattr(structure, "AlongDirection"):
        pytest.skip("needs the kernel's fibre rules (kernel decision 0051, v0.9.16)")
    lib = create_default_library()
    rule = structure.AlongDirection((0.0, 0.0, 1.0), 0.1)
    book = PlyBook([PlyDefinition("uc", lib.get("T300/5208"), 0.0, ply_thickness=TP, fibre=rule),
                    PlyDefinition("foam", lib.get("E-glass/epoxy"), 0.0, fibre=rule)])
    foam = LayerExtent("foam@" + HOST, HOST, (0.1, 0.9), 0.01, (0.0, 2.6), position=1.0, layer="foam")
    out = whole_ply_extents([_cap(), foam], book)
    assert out.extents and all(e.fibre is rule for e in out.extents)


@pytest.mark.parametrize("thickness, z", [((0.0042, 0.0042, 0.0013), (0.0, 1.0, 2.6)),
                                          ((0.002, 0.0001, 0.003), (0.0, 1.0, 2.0)),
                                          ((0.002, 0.002), (0.0, 2.0))])
def test_a_layer_as_one_stepped_extent_has_the_same_plies(book, thickness, z):
    split = whole_ply_extents([_cap(thickness, z)], book)
    whole = whole_ply_extents([_cap(thickness, z)], book, per_ply=False)
    assert {e.layer for e in whole.extents} == {"uc"} and whole.report == split.report
    assert not check_layer_extents(whole.extents)

    def total(extents, at):
        return sum(float(e.thickness_at(0.5, at)) for e in extents if e.z_range[0] <= at <= e.z_range[1])

    for k in range(1, 200):
        at = z[-1] * (k + 0.37) / 201
        assert total(whole.extents, at) == pytest.approx(total(split.extents, at), abs=1e-12)
    # only the ends of the layer are drop stations, and it is never there with no ply
    ends = {round(v, 9) for e in split.extents if e.layer == "uc#1" for v in e.z_range}
    assert {round(v, 9) for e in whole.extents for v in e.z_range} == ends


def test_stepped_extents_reach_the_mesh_as_whole_plies_and_refuse_a_rule(geo, book):
    extents = whole_ply_extents([_cap()], book, per_ply=False).extents
    mesh = apply_layer_extents(shell_mesh(geo, h=0.2, method="partition", sub_partitions=extents), geo, extents)
    counts = {round(t / TP, 9) for keys, ts in zip(mesh.layers, mesh.layer_thicknesses)
              for key, t in zip(keys, ts) if key == "uc"}
    assert counts == {1.0, 2.0, 3.0, 4.0}
    with pytest.raises(ValueError, match="per_ply"):
        whole_ply_extents([_cap()], book, rule=DropRule(20.0), per_ply=False)
