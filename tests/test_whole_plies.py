"""windIO layer thickness as whole plies (plan P11, decision 0005, V5)."""

import math

import pytest
from laminate_constitutive_model import create_default_library

from implicit_geometry_kernel import Airfoil, BladeGeometry, Station
from implicit_geometry_kernel.mesh import apply_layer_extents, shell_mesh
from implicit_geometry_kernel.structure import LayerExtent, TableLaw, check_layer_extents
from implicit_geometry_kernel.structure import drop_stations as kernel_drop_stations
from plybook import DropRule, PlyBook, PlyDefinition, PlyGroup, PlyStack, round_to_whole_plies, whole_ply_extents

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


@pytest.mark.parametrize("thickness, vanishes", [((0.002, 0.0), True), ((0.0, 0.0005), True), ((0.0004, 0.0004), True),
                                                 ((0.0015, 0.0005), False), ((0.0005, 0.0005), False)])
def test_a_layer_that_tapers_straight_to_nothing_is_reported_as_vanishing(book, thickness, vanishes):
    out = whole_ply_extents([_cap(thickness, z=(0.0, 1.0))], book)
    assert out.row("uc").vanishes is vanishes
    covered = sum(b - a for a, b in (e.z_range for e in out.extents if e.layer == "uc#1"))
    assert (covered < 1.0 - 1e-9) is vanishes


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


# Layers of one material in one wall share their rounding (bug log PB-006).

FULL = (0.0, 1.0)


def _faces(front, back, z=(0.0, 1.0), bands=(FULL, FULL), names=("front", "back"), host="web"):
    """The two faces of a wall, the front one outermost, each a table law over ``z``."""
    return [LayerExtent(f"{n}@{host}", host, band, TableLaw(list(z), list(t)), (z[0], z[-1]), position=p, layer=n)
            for n, t, band, p in zip(names, (front, back), bands, (3.0, 1.0))]


@pytest.fixture(scope="module")
def web_book():
    lib = create_default_library()
    glass, carbon = lib.get("E-glass/epoxy"), lib.get("T300/5208")
    return PlyBook([PlyDefinition("front", glass, 45.0, ply_thickness=TP),
                    PlyDefinition("back", lib.get("E-glass/epoxy"), 45.0, ply_thickness=TP),  # an equal card, not the same object
                    PlyDefinition("turned", glass, 0.0, ply_thickness=TP),
                    PlyDefinition("thick", glass, 45.0, ply_thickness=2 * TP),
                    PlyDefinition("carbon", carbon, 45.0, ply_thickness=TP),
                    PlyDefinition("foam", glass, 0.0)])


def _plies(extents, layer, z, t=0.5):
    """How many plies of ``layer`` lie at ``(t, z)``."""
    return sum(1 for e in extents if e.layer.split("#")[0] == layer and e.z_range[0] <= z < e.z_range[1]
               and e.t_window(z)[0] <= t <= e.t_window(z)[1])


@pytest.mark.parametrize("front, back, plies", [(1.5, 1.5, (2, 1)), (1.3, 1.3, (2, 1)), (2.0, 2.0, (2, 2)), (1.2, 1.2, (1, 1)),
                                                (0.7, 0.7, (1, 0)), (3.4, 1.4, (4, 1)), (3.2, 1.4, (3, 2)), (3.6, 1.6, (4, 1))])
def test_two_faces_of_one_material_round_to_the_nearest_whole_wall(web_book, front, back, plies):
    foam = LayerExtent("foam@web", "web", FULL, 0.02, (0.0, 1.0), position=2.0, layer="foam")
    out = whole_ply_extents([*_faces([front * TP] * 2, [back * TP] * 2), foam], web_book)
    assert (_plies(out.extents, "front", 0.5), _plies(out.extents, "back", 0.5)) == plies
    assert foam in out.extents
    alone = tuple(math.floor(t + 0.5) for t in (front, back))
    assert [(s.host, s.layers, s.z_range, s.plies) for s in out.splits] == (
        [] if plies == alone else [("web", ("front", "back"), (0.0, 1.0), plies)])
    assert out.row("back").vanishes == (plies[1] == 0)
    assert out.row("back").max_plies == plies[1]
    assert out.row("back").max_difference == pytest.approx(abs(plies[1] - back) * TP, abs=1e-12)


@pytest.mark.parametrize("per_ply", [True, False])
def test_a_tapering_wall_is_never_more_than_half_a_ply_from_the_file(web_book, per_ply):
    # Faces that taper at different rates from 5 and 3 plies: worked against the file's total at each z.
    front, back, z = (0.005, 0.0041, 0.0007), (0.003, 0.0032, 0.0011), (0.0, 1.0, 3.0)
    faces = _faces(front, back, z)
    out = whole_ply_extents(faces, web_book, per_ply=per_ply)
    assert not check_layer_extents(out.extents)
    worst = {"front": 0.0, "back": 0.0}
    for i in range(600):
        at = 3.0 * (i + 0.37) / 600
        file = [float(e.thickness_at(0.5, at)) for e in faces]
        got = {n: sum(float(e.thickness_at(0.5, at)) for e in out.extents
                      if e.layer.split("#")[0] == n and e.z_range[0] <= at <= e.z_range[1]) for n in worst}
        assert abs(sum(got.values()) - sum(file)) <= 0.5 * TP + 1e-9
        for n, t in zip(worst, file):
            worst[n] = max(worst[n], abs(got[n] - t))
        row = [s.plies for s in out.splits if s.z_range[0] <= at < s.z_range[1]]
        plies = tuple(round(v / TP) for v in got.values())
        assert row == ([] if plies == tuple(math.floor(t / TP + 0.5) for t in file) else [plies])
    assert all(worst[n] <= out.row(n).max_difference <= TP for n in worst)


def test_the_split_rows_are_where_equal_faces_hold_an_odd_number_of_plies(web_book):
    # Both faces taper from 2 to 1 ply: the wall holds 4 plies to 1.75 each, 3 to 1.25, then 2.
    out = whole_ply_extents(_faces((0.002, 0.001), (0.002, 0.001)), web_book)
    assert [(s.layers, s.plies) for s in out.splits] == [(("front", "back"), (2, 1))]
    assert out.splits[0].z_range == pytest.approx((0.25, 0.75), abs=1e-8)
    # Each ply is one piece: none stops where another of the same material starts.
    assert sorted(e.layer for e in out.extents) == ["back#1", "back#2", "front#1", "front#2"]


def test_a_narrower_inner_layer_takes_the_rounding_and_the_wider_one_keeps_its_own(web_book):
    # The inner skin stops short of the host's edge, as at a trailing edge: 1.4 plies each.
    for bands, names in ((((0.0, 1.0), (0.0, 0.7)), ("front", "back")), (((0.0, 0.7), (0.0, 1.0)), ("back", "front"))):
        out = whole_ply_extents(_faces([0.0014] * 2, [0.0014] * 2, bands=bands, names=names), web_book)
        assert (_plies(out.extents, "front", 0.5), _plies(out.extents, "back", 0.5)) == (1, 2)  # 2.8 plies: 3
        assert (_plies(out.extents, "front", 0.5, 0.9), _plies(out.extents, "back", 0.5, 0.9)) == (1, 0)  # 1.4: 1


def test_layers_share_their_rounding_only_over_the_span_and_band_they_share(web_book):
    short = [_faces([0.0014] * 2, [0.0014] * 2)[0], _faces([0.0014] * 2, [0.0014] * 2, z=(0.4, 2.0))[1]]
    out = whole_ply_extents(short, web_book)
    assert [_plies(out.extents, "front", z) for z in (0.2, 0.7)] == [1, 2]
    assert [_plies(out.extents, "back", z) for z in (0.7, 1.5)] == [1, 1]
    assert [s.z_range for s in out.splits] == [(0.4, 1.0)]
    # A band that opens along the span: the wider band keeps its own rounding.
    opening = (0.0, TableLaw([0.0, 1.0], [0.5, 1.0]))
    out = whole_ply_extents(_faces([0.0014] * 2, [0.0014] * 2, bands=((0.0, 0.8), opening)), web_book)
    assert [(s.layers, s.plies) for s in out.splits] == [
        (("front", "back"), (1, 2)), (("front", "back"), (2, 1)), (("back", "front"), (1, 2))]
    # The back band is the narrower to 0.79, the same band to 0.81, then the wider.
    assert [v for s in out.splits for v in s.z_range] == pytest.approx([0.0, 0.58, 0.58, 0.62, 0.62, 1.0])


@pytest.mark.parametrize("extents", [
    _faces([0.0014] * 2, [0.0014] * 2, bands=((0.0, 0.5), (0.5, 1.0))),  # side by side
    _faces([0.0014] * 2, [0.0014] * 2, bands=((0.0, 0.7), (0.3, 1.0))),  # neither covers the other
    _faces([0.0014] * 2, [0.0014] * 2, names=("front", "carbon")),  # another material
    _faces([0.0014] * 2, [0.0014] * 2, names=("front", "turned")),  # another fibre angle
    _faces([0.0014] * 2, [0.0014] * 2, names=("front", "thick")),  # another ply thickness
    _faces([0.0014] * 2, [0.0014] * 2)[:1] + _faces([0.0014] * 2, [0.0014] * 2, host="other")[1:],  # two walls
])
def test_walls_without_split_layers_round_each_layer_on_its_own(web_book, extents):
    out = whole_ply_extents(extents, web_book)
    alone = [x for e in extents for x in whole_ply_extents([e], web_book).extents]
    assert [(e.name, e.host, e.t_range, e.thickness, e.z_range, e.position, e.layer) for e in out.extents] == [
        (e.name, e.host, e.t_range, e.thickness, e.z_range, e.position, e.layer) for e in alone]
    assert out.splits == ()


def test_split_layers_take_a_drop_rule(web_book):
    faces = _faces((0.0055, 0.0015), (0.0055, 0.0015))
    plain, out = whole_ply_extents(faces, web_book), whole_ply_extents(faces, web_book, rule=DropRule(20.0))
    assert [(e.layer, e.z_range) for e in out.extents] == [(e.layer, e.z_range) for e in plain.extents]
    assert out.splits == plain.splits and out.report == plain.report
    assert any(e.has_insets for e in out.extents if e.layer.startswith("back"))


def test_the_kernels_mesh_carries_the_shared_rounding_of_split_layers(geo, web_book):
    faces = _faces((0.0025, 0.0013), (0.0025, 0.0013), z=(0.0, 2.6), bands=((0.1, 0.9), (0.1, 0.9)), host=HOST)
    out = whole_ply_extents(faces, web_book, per_ply=False)
    mesh = apply_layer_extents(shell_mesh(geo, h=0.2, method="partition", sub_partitions=out.extents), geo, out.extents)
    seen = set()
    for keys, ts, nodes in zip(mesh.layers, mesh.layer_thicknesses, mesh.elements):
        got = {k: t for k, t in zip(keys, ts) if k in ("front", "back")}
        if got:
            z = mesh.nodes[[n for n in nodes if n >= 0], 2].mean()  # the kernel takes a law at the element's middle
            total = math.floor(2 * faces[0].thickness_at(0.5, z) / TP + 0.5)
            assert (round(got["front"] / TP), round(got["back"] / TP)) == (total - total // 2, total // 2)
            assert sum(got.values()) == pytest.approx(total * TP, rel=1e-12)
            seen.add(total)
    assert seen == {3, 4, 5}


@pytest.mark.parametrize("bands", [
    ((0.0, 0.995), (0.995, 1.0)),    # a sliver beside a wide band
    ((0.0, 0.004), (0.004, 0.008)),  # two slivers side by side
    ((0.0, 0.05), (0.045, 0.095)),   # narrow bands that overlap a little
])
def test_a_narrow_band_beside_another_is_not_taken_as_covered(web_book, bands):
    faces = _faces([0.0014] * 2, [0.0014] * 2, bands=bands)
    for order in (faces, faces[::-1]):
        out = whole_ply_extents(order, web_book)
        assert [e.layer for e in out.extents] == [f"{e.layer}#1" for e in order]
        assert out.splits == ()


def test_a_sliver_inside_a_wider_one_leaves_the_wider_ones_count(web_book):
    for bands, names in ((((0.496, 0.504), (0.4995, 0.5005)), ("front", "back")),
                         (((0.4995, 0.5005), (0.496, 0.504)), ("back", "front"))):
        out = whole_ply_extents(_faces([0.0014] * 2, [0.0014] * 2, bands=bands, names=names), web_book)
        assert (_plies(out.extents, "front", 0.5), _plies(out.extents, "back", 0.5)) == (1, 2)


@pytest.mark.parametrize("front, back, plies, one_sided", [
    (0.7, 0.7, (1, 0), True), (0.6, 0.3, (1, 0), True), (0.3, 0.6, (0, 1), True), (0.8, 0.8, (1, 1), None), (0.2, 0.2, (0, 0), None),
    (1.3, 1.3, (2, 1), False)])
def test_the_splits_say_where_a_face_has_no_ply(web_book, front, back, plies, one_sided):
    out = whole_ply_extents(_faces([front * TP] * 2, [back * TP] * 2), web_book)
    assert (_plies(out.extents, "front", 0.5), _plies(out.extents, "back", 0.5)) == plies
    assert [(s.z_range, s.plies, bool(s.without_ply)) for s in out.splits] == (
        [] if one_sided is None else [((0.0, 1.0), plies, one_sided)])
    if one_sided:
        assert out.splits[0].without_ply == (("back",) if plies[1] == 0 else ("front",))


@pytest.mark.parametrize("ply", [0.0001, 0.000125, 0.00025, 0.0003, 0.0006, 0.0009, 0.00094, 0.001, 0.0012])
def test_a_half_ply_rounds_up_whatever_the_decimals(ply):
    # bug log PB-016: 0.00015 / 0.0001 is one floating-point step below 1.5, and gave one ply
    one = PlyBook([PlyDefinition("uc", create_default_library().get("T300/5208"), 0.0, ply_thickness=ply)])
    for k in range(20):
        thickness = round((k + 0.5) * ply, 9)
        flat = LayerExtent("uc@cap", "cap", (0.0, 1.0), thickness, (0.0, 2.0), layer="uc")
        out = whole_ply_extents([flat], one)
        assert [e.z_range for e in out.extents] == [(0.0, 2.0)] * (k + 1)
        assert len(whole_ply_extents([flat], one, per_ply=False).extents) == 1
        group = PlyStack([PlyGroup("uc", 1, 0.0, 2.0, thickness=thickness)])
        assert round_to_whole_plies(group, one).report[0].n_start == k + 1
    # a taper from a half on: the ply that the half gives stops where the taper starts, to the 1e-9 m of one station
    taper = _cap((1.5 * ply, 1.5 * ply, 0.6 * ply), (0.0, 1.0, 2.0))
    ends = sorted(e.z_range[1] for e in whole_ply_extents([taper], one).extents)
    assert ends == pytest.approx([1.0, 2.0], abs=1e-9)


def test_a_thickness_below_a_half_by_more_than_round_off_rounds_down(book):
    flat = LayerExtent("uc@cap", "cap", (0.0, 1.0), (2.5 - 1e-6) * TP, (0.0, 2.0), layer="uc")
    assert len(whole_ply_extents([flat], book).extents) == 2
