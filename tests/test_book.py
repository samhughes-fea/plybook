import numpy as np
import pytest
from laminate_constitutive_model import create_default_library

from plybook import PlyBook, PlyDefinition


@pytest.fixture(scope="module")
def cards():
    lib = create_default_library()
    return {n: lib.get(n) for n in ("E-glass/epoxy", "T300/5208")}


@pytest.fixture(scope="module")
def book(cards):
    return PlyBook([
        PlyDefinition("triax", cards["E-glass/epoxy"], 45.0, ply_thickness=0.00094),
        PlyDefinition("uc", cards["T300/5208"], 0.0, ply_thickness=0.001),
        PlyDefinition("twisted", cards["E-glass/epoxy"], lambda z: 10.0 * z),
        PlyDefinition("bond", cards["E-glass/epoxy"], structural=False),
    ])


def test_laminate_keeps_the_kernel_order_inside_first(book):
    lam = book.laminate(("uc", "triax"), (0.003, 0.00188))
    assert [p.name for p in lam.plies] == ["uc", "triax"]
    assert lam.plies[0].angle == 0.0 and lam.plies[1].angle == 45.0
    assert lam.thickness == pytest.approx(0.00488)


def test_angle_laws_are_evaluated_at_z(book):
    assert book.laminate(("twisted",), (0.001,), z=2.5).plies[0].angle == pytest.approx(25.0)


def test_structural_only_leaves_out_mass_only_plies(book):
    lam = book.laminate(("triax", "bond", "uc"), (0.001, 0.0005, 0.002), structural_only=True)
    assert [p.name for p in lam.plies] == ["triax", "uc"]


def test_bad_inputs_raise(book):
    with pytest.raises(KeyError, match="no ply 'nope'"):
        book.laminate(("nope",), (0.001,))
    with pytest.raises(ValueError, match="thicknesses"):
        book.laminate(("uc",), (0.001, 0.002))
    with pytest.raises(ValueError, match="positive"):
        book.laminate(("uc",), (0.0,))
    with pytest.raises(ValueError, match="duplicate"):
        PlyBook([book["uc"], book["uc"]])


def test_ply_count_and_mass(book, cards):
    assert book.ply_count("uc", 0.0030) == 3
    with pytest.raises(ValueError, match="plies of"):
        book.ply_count("uc", 0.0025)
    rho = cards["T300/5208"].density
    assert book.mass_per_area(("uc",), (0.002,)) == pytest.approx(rho * 0.002)


def test_abd_of_a_symmetric_stack_has_no_coupling(book):
    lam = book.laminate(("triax", "uc", "triax"), (0.001, 0.002, 0.001))
    from laminate_constitutive_model import integrate_abd

    abd = integrate_abd(lam)
    assert np.allclose(abd[:3, 3:], 0.0, atol=1e-9 * np.abs(abd[:3, :3]).max())
