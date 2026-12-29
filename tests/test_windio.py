"""A ply book from the material and fibre-orientation half of a windIO blade (plan P4)."""

import math
import warnings

import numpy as np
import pytest
from laminate_constitutive_model import MaterialCard, create_default_library

from implicit_geometry_kernel import Airfoil, BladeGeometry, Station
from implicit_geometry_kernel.mesh import apply_layer_extents, shell_mesh
from implicit_geometry_kernel.mesh.shell.frames import element_axes
from implicit_geometry_kernel.structure import LayerExtent
from plybook import book_from_windio, key_by_surface, material_card, surface_key, whole_ply_extents

# windIO entries in the schema's shapes. UD is made up, with a different value for each index the reader must keep apart.
# blade-numbers: published, windIO file of the IEA 15 MW reference turbine (Gaertner et al. 2020; Apache-2.0 licence),
# https://github.com/IEAWindTask37/IEA-15-240-RWT/blob/2e4c0346ec3ac7cf027c27b815bedb07bbf45a2e/WT_Ontology/IEA-15-240-RWT.yaml:
# its glass_triax, medium_density_foam, resin and Gelcoat, rounded to two or three figures (TRIAX_NO_S's density is made up).
UD = {"name": "ud", "orth": 1, "rho": 1900.0, "ply_t": 0.001,
      "E": [40.0e9, 10.0e9, 10.0e9], "G": [4.0e9, 4.0e9, 3.5e9], "nu": [0.28, 0.28, 0.4],
      "Xt": [900.0e6, 40.0e6, 40.0e6], "Xc": [700.0e6, 140.0e6, 140.0e6], "S": [60.0e6, 60.0e6, 50.0e6]}
TRIAX_NO_S = {"name": "triax", "orth": 1.0, "rho": 1900.0,
              "E": [28.0e9, 16.0e9, 16.0e9], "G": [8.0e9, 3.5e9, 3.5e9], "nu": [0.5, 0.0, 0.17],
              "Xt": [400.0e6, 75.0e6]}
FOAM = {"name": "foam", "orth": 0, "rho": 130.0, "E": 1.3e8, "nu": 0.3, "Xt": 2.0e6, "Xc": 1.5e6, "S": 1.2e6}
RESIN = {"name": "resin", "orth": 0, "rho": 1150.0, "E": 1.0e6, "nu": 0.3, "G": 3.1e5, "Xt": 0, "Xc": 0, "S": 0}
GEL = {"name": "gel", "orth": 0, "rho": 1235.0, "E": 3.4e9, "nu": 0.3}


def _layer(name, material, fo=None, web=None):
    out = {"name": name, "material": material, "thickness": {"grid": [0.0, 1.0], "values": [0.001, 0.001]},
           "fiber_orientation": fo or {"grid": [0.0, 1.0], "values": [0.0, 0.0]}}
    if web:
        out["web"] = web
    return out


def test_an_orthotropic_material_maps_windio_order_to_the_card():
    c = material_card(UD)
    e = c.elastic
    assert (e.E1, e.E2, e.E3) == (40.0e9, 10.0e9, 10.0e9)
    assert (e.G12, e.G13, e.G23) == (4.0e9, 4.0e9, 3.5e9)
    assert (e.v12, e.v13, e.v23) == (0.28, 0.28, 0.4)
    st = c.require_strength()
    assert (st.Xt, st.Yt, st.Zt, st.Xc, st.Yc, st.Zc) == (900e6, 40e6, 40e6, 700e6, 140e6, 140e6)
    assert (st.S12, st.S13, st.S23) == (60e6, 60e6, 50e6)
    assert c.density == 1900.0


def test_an_isotropic_material_uses_its_g_or_the_isotropic_relation():
    foam = material_card(FOAM)
    assert foam.elastic.G12 == pytest.approx(1.3e8 / 2.6)
    assert foam.require_strength().S12 == 1.2e6
    resin = material_card(RESIN)
    assert resin.elastic.G23 == 3.1e5


def test_one_shear_strength_for_an_orthotropic_material_holds_in_every_plane():
    for s in (60.0e6, [60.0e6]):
        st = material_card({**UD, "S": s}).require_strength()
        assert (st.S12, st.S13, st.S23) == (60.0e6, 60.0e6, 60.0e6)


def test_a_material_with_no_orth_field_is_isotropic():
    for m in (FOAM, RESIN):
        assert material_card({k: v for k, v in m.items() if k != "orth"}) == material_card(m)


def test_strengths_that_are_not_all_published_are_left_off():
    assert not material_card(TRIAX_NO_S).has_strength  # no shear strength
    assert not material_card(RESIN).has_strength  # zeros
    assert not material_card(GEL).has_strength  # none


@pytest.mark.parametrize("bad", [{"name": "m", "rho": 1.0}, {**UD, "E": [1.0e9, 1.0e9]},
                                 {"name": "m", "orth": 0, "rho": 1.0, "E": 1.0e9}])
def test_a_material_that_cannot_become_a_card_raises(bad):
    with pytest.raises(ValueError, match="windIO material"):
        material_card(bad)


def test_the_book_has_one_ply_per_layer_named_as_the_kernel_keys_it():
    layers = [_layer("skin", "triax"), _layer("cap_ss", "ud"), _layer("cap_ps", "ud"),
              _layer("web0_core", "foam", web="web0"), _layer("coat", "gel")]
    book = book_from_windio([UD, TRIAX_NO_S, FOAM, GEL], layers, non_structural={"gel"})
    assert list(book) == ["skin", "cap_ss", "cap_ps", "web0_core", "coat"]
    assert book["cap_ss"].material is book["cap_ps"].material  # one card per material
    assert book["cap_ss"].ply_thickness == 0.001 and book["skin"].ply_thickness is None
    assert not book["coat"].structural and book["skin"].structural
    lam = book.laminate(["skin", "cap_ss", "coat"], [0.002, 0.004, 0.0005], structural_only=True)
    assert [p.name for p in lam.plies] == ["skin", "cap_ss"]


def test_fibre_orientation_is_read_in_degrees_and_mapped_along_the_span():
    fo = {"grid": [0.0, 0.5, 1.0], "values": [0.0, 10.0, 30.0]}
    with pytest.raises(ValueError, match="s_of_z"):
        book_from_windio([UD], [_layer("cap", "ud", fo)])
    book = book_from_windio([UD], [_layer("cap", "ud", fo), _layer("flat", "ud", {"grid": [0, 1], "values": [45, 45]})],
                            s_of_z=lambda z: z / 50.0)
    assert list(book) == ["cap@suction", "cap@pressure", "flat@suction", "flat@pressure"]
    for side, sign in (("suction", -1.0), ("pressure", 1.0)):  # (R3.4)
        cap = book[surface_key("cap", side)]
        assert cap.angle_at(25.0) == pytest.approx(sign * 10.0)
        assert cap.angle_at(37.5) == pytest.approx(sign * 20.0)
        assert book[surface_key("flat", side)].angle == sign * 45.0


def _at(*angles):
    return {"grid": [i / (len(angles) - 1) for i in range(len(angles))], "values": list(angles)}


def test_only_a_layer_whose_sign_matters_is_held_by_side():
    layers = [_layer("a", "ud", _at(0.0, 0.0)), _layer("b", "ud", _at(90.0, 90.0)), _layer("c", "ud", _at(-90.0, 180.0)),
              _layer("core", "foam", _at(20.0, 20.0))]
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        book = book_from_windio([UD, FOAM], [*layers, _layer("skin", "ud", _at(0.0, -5.0))], s_of_z=lambda z: z)
    assert list(book) == ["a", "b", "c", "core", "skin@suction", "skin@pressure"]
    with pytest.warns(UserWarning, match="'web_glass' are on a web") as caught:
        book = book_from_windio([UD], [_layer("web_glass", "ud", _at(45.0, 45.0), web="web0")])
    assert len(caught) == 1 and caught[0].filename == __file__
    assert list(book) == ["web_glass"] and book["web_glass"].angle == 45.0


@pytest.fixture(scope="module")
def geo():
    stations = [Station(0.0, 1.0, Airfoil.naca4("2424"), pitch_axis=0.3),
                Station(3.0, 0.7, Airfoil.naca4("2418"), pitch_axis=0.3)]
    return BladeGeometry(stations, "2D-F-LC-0R", 0.004, spar_cap_thickness=0.02, shear_web_thickness=0.004,
                         pitch_axis=0.3, trailing_edge="pinch")


@pytest.mark.parametrize("whole", [False, True])
def test_a_positive_windio_angle_turns_the_fibre_towards_the_leading_edge_on_both_sides(geo, whole):
    """windIO's definition of ``fiber_orientation``, read as a direction on the kernel's mesh (bug PB-010)."""
    angle = 10.0
    book = book_from_windio([UD], [_layer("cap", "ud", _at(angle, angle)), _layer("axial", "ud")])
    hosts = ("spar_cap_suction_surface", "spar_cap_pressure_surface")
    extents = [LayerExtent(f"{layer}:{host}", host, (0.0, 1.0), 0.002, (0.0, 3.0), position=float(k), layer=layer)
               for host in hosts for k, layer in enumerate(("cap", "axial"))]
    placed = whole_ply_extents(extents, book).extents if whole else key_by_surface(extents, book)
    mesh = apply_layer_extents(shell_mesh(geo, h=0.5, sub_partitions=placed), geo, placed)
    axes = element_axes(mesh, geo)
    seen = set()
    for i, host in enumerate(mesh.partition):
        if host not in hosts:
            continue
        seen.add(host)
        plies = book.laminate(mesh.layers[i], mesh.layer_thicknesses[i]).plies
        off = [p for p in plies if p.name.startswith("cap@")]
        assert len(off) == (2 if whole else 1) and all(p.angle == 0.0 for p in plies if p not in off)
        e1, e3 = axes.e1[i], axes.e3[i]
        towards_le = np.cross(e3, e1) * (1.0 if host == hosts[1] else -1.0)
        assert towards_le[0] < -0.9  # the kernel's x grows from the leading edge to the trailing edge
        for p in off:
            a = math.radians(p.angle)
            fibre = math.cos(a) * e1 + math.sin(a) * np.cross(e3, e1)
            assert fibre @ towards_le == pytest.approx(math.sin(math.radians(angle)), abs=1e-12)
    assert seen == set(hosts)


def test_a_positive_angle_on_a_web_turns_the_fibre_towards_the_pressure_side(geo):
    """plybook's rule for webs, (R3.5), read as a direction on every web of the kernel's mesh."""
    angle = 30.0
    with pytest.warns(UserWarning, match="towards the pressure side"):
        book = book_from_windio([UD], [_layer("glass", "ud", _at(angle, angle), web="web0")])
    webs = ("shear_web_0", "shear_web_1")
    extents = key_by_surface([LayerExtent(f"glass:{w}", w, (0.0, 1.0), 0.002, (0.0, 3.0), layer="glass") for w in webs], book)
    mesh = apply_layer_extents(shell_mesh(geo, h=0.5, sub_partitions=extents), geo, extents)
    axes = element_axes(mesh, geo)
    seen = set()
    for i, host in enumerate(mesh.partition):
        if host in webs:
            seen.add(host)
            (ply,) = book.laminate(mesh.layers[i], mesh.layer_thicknesses[i]).plies
            a = math.radians(ply.angle)
            fibre = math.cos(a) * axes.e1[i] + math.sin(a) * np.cross(axes.e3[i], axes.e1[i])
            # The kernel's y grows from the pressure side to the suction side. The webs taper by a few degrees at most.
            assert fibre[1] == pytest.approx(-math.sin(math.radians(angle)), abs=0.05)
    assert seen == set(webs)


def test_an_off_axis_layer_on_neither_side_is_refused():
    book = book_from_windio([UD], [_layer("cap", "ud", _at(10.0, 10.0)), _layer("axial", "ud")])
    base = [LayerExtent(f"{layer}@te", "trailing_edge_base", (0.0, 1.0), 0.002, (0.0, 3.0), layer=layer)
            for layer in ("axial", "cap")]
    assert key_by_surface(base[:1], book) == (base[0],)
    with pytest.raises(ValueError, match="neither the suction nor the pressure side"):
        key_by_surface(base, book)
    with pytest.raises(ValueError, match="side must be one of"):
        surface_key("cap", "upper")


def test_cards_passed_in_replace_the_file_and_cover_materials_it_cannot_make():
    db = create_default_library().get("T300/5208")
    gel = MaterialCard("gel", db.elastic, None, density=1235.0)
    book = book_from_windio([UD, {"name": "gel", "rho": 1235.0}], [_layer("cap", "ud"), _layer("coat", "gel")],
                            cards={"ud": db, "gel": gel})
    assert book["cap"].material is db and book["coat"].material is gel
    with pytest.raises(ValueError, match="not in the materials list"):
        book_from_windio([UD], [_layer("x", "nope")])
    with pytest.raises(ValueError, match="duplicate"):
        book_from_windio([UD], [_layer("x", "ud"), _layer("x", "ud")])
    assert math.isclose(book.mass_per_area(["cap", "coat"], [0.001, 0.001]), db.density * 0.001 + 1.235)


def test_a_missing_constant_is_named():
    with pytest.raises(ValueError, match=r"windIO material 'm' has no 'nu'"):
        material_card({"name": "m", "orth": 0, "rho": 1.0, "E": 1.0e9})
    with pytest.raises(ValueError, match=r"windIO material 'm' has no 'rho'"):
        material_card({"name": "m", "orth": 0, "E": 1.0e9, "nu": 0.3})


@pytest.mark.parametrize("change, message", [
    ({"E": [40.0e9, 10.0e9, 10.0e9]}, "E: an isotropic material has one value"),
    ({"G": [4.0e9, 3.5e9, 3.5e9]}, "G: an isotropic material has one value"),
    ({"nu": [0.3, 0.3, 0.4]}, "nu: an isotropic material has one value"),
    ({"Xt": [2.0e6, 1.0e6, 1.0e6]}, "Xt: an isotropic material has one value"),
    ({"E": []}, "E: an isotropic material has one value")])
def test_an_isotropic_material_with_conflicting_values_is_refused(change, message):
    """The first value was taken in every direction (bug PB-012)."""
    with pytest.raises(ValueError, match=f"windIO material 'foam': {message}"):
        material_card({**FOAM, **change})
    same = material_card({**FOAM, "E": [1.3e8] * 3, "Xt": [2.0e6] * 3})
    assert same.elastic == material_card(FOAM).elastic and same.strength == material_card(FOAM).strength


@pytest.mark.parametrize("name", ["E", "G", "nu"])
def test_an_orthotropic_material_with_more_than_three_values_is_refused(name):
    """The extra values were dropped (bug PB-012)."""
    with pytest.raises(ValueError, match=f"windIO material 'ud': {name}: expected 3 values, got 4"):
        material_card({**UD, name: [*UD[name], UD[name][2]]})
