"""A ply book from the material and fibre-orientation half of a windIO blade (plan P4)."""

import math
import warnings

import pytest
from laminate_constitutive_model import MaterialCard, create_default_library

from plybook import book_from_windio, material_card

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
    with pytest.warns(UserWarning, match="'cap', 'flat'"):
        book = book_from_windio([UD], [_layer("cap", "ud", fo), _layer("flat", "ud", {"grid": [0, 1], "values": [45, 45]})],
                                s_of_z=lambda z: z / 50.0)
    assert book["cap"].angle_at(25.0) == pytest.approx(10.0)
    assert book["cap"].angle_at(37.5) == pytest.approx(20.0)
    assert book["flat"].angle == 45.0


def test_layers_off_axis_are_named_in_a_warning():
    """Their sign is wrong on the suction side (bug PB-010); at 0 or 90 degrees and in isotropic materials it has no effect."""
    def at(*angles):
        return {"grid": [i / (len(angles) - 1) for i in range(len(angles))], "values": list(angles)}

    quiet = [_layer("a", "ud", at(0.0, 0.0)), _layer("b", "ud", at(90.0, 90.0)), _layer("c", "ud", at(-90.0, 180.0)),
             _layer("core", "foam", at(20.0, 20.0))]
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        book_from_windio([UD, FOAM], quiet, s_of_z=lambda z: z)
    loud = [*quiet, _layer("cap_ss", "ud", at(10.0, 10.0)), _layer("skin", "ud", at(0.0, -5.0))]
    with pytest.warns(UserWarning, match="layers 'cap_ss', 'skin' have fibres off") as caught:
        book = book_from_windio([UD, FOAM], loud, s_of_z=lambda z: z)
    assert len(caught) == 1 and caught[0].filename == __file__
    assert book["cap_ss"].angle == 10.0  # the warning changes no angle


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
