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


def test_kernel_order_is_the_laminate_bottom_to_top(cards):
    """(R1.7): 0 deg inside and 90 deg outside gives B11 = t^2 (Q22 - Q11) / 2 < 0."""
    from laminate_constitutive_model import integrate_abd

    t = 0.001
    book = PlyBook([PlyDefinition("zero", cards["T300/5208"], 0.0),
                    PlyDefinition("ninety", cards["T300/5208"], 90.0)])
    q11 = integrate_abd(book.laminate(("zero",), (t,)))[0, 0] / t
    q22 = integrate_abd(book.laminate(("ninety",), (t,)))[0, 0] / t
    b11 = integrate_abd(book.laminate(("zero", "ninety"), (t, t)))[0, 3]
    assert b11 == pytest.approx(0.5 * t * t * (q22 - q11), rel=1e-12)
    assert b11 < 0.0
    flipped = integrate_abd(book.laminate(("ninety", "zero"), (t, t)))[0, 3]
    assert flipped == pytest.approx(-b11, rel=1e-12)


def test_angle_sign_about_the_element_normal(cards):
    """+45 and -45 plies have A16 of opposite sign; a balanced pair has none."""
    from laminate_constitutive_model import integrate_abd

    book = PlyBook([PlyDefinition("plus", cards["T300/5208"], 45.0),
                    PlyDefinition("minus", cards["T300/5208"], lambda z: -45.0)])
    plus = integrate_abd(book.laminate(("plus",), (0.001,)))
    minus = integrate_abd(book.laminate(("minus",), (0.001,)))
    assert plus[0, 2] > 0.0
    assert minus[0, 2] == pytest.approx(-plus[0, 2], rel=1e-12)
    pair = integrate_abd(book.laminate(("plus", "minus"), (0.001, 0.001)))
    assert abs(pair[0, 2]) < 1e-12 * pair[0, 0]


def test_leaving_out_a_mass_only_ply_closes_the_stack(book, cards):
    """R1 limits: the bond's thickness leaves the laminate but stays in the areal mass."""
    keys, ts = ("triax", "bond", "triax"), (0.001, 0.002, 0.001)
    full = book.laminate(keys, ts)
    structural = book.laminate(keys, ts, structural_only=True)
    assert full.thickness == pytest.approx(0.004)
    assert structural.thickness == pytest.approx(0.002)
    rho = cards["E-glass/epoxy"].density
    assert book.mass_per_area(keys, ts) == pytest.approx(rho * 0.004, rel=1e-12)


def test_ply_count_tolerance_is_relative_to_the_count(book):
    """(R2.3): within 5 % of N; from N = 10 every thickness rounds to an accepted count."""
    tp = book["uc"].ply_thickness
    assert book.ply_count("uc", 3.1 * tp) == 3
    with pytest.raises(ValueError, match="plies of"):
        book.ply_count("uc", 3.4 * tp)
    assert book.ply_count("uc", 10.49 * tp) == 10
    assert book.ply_count("uc", 20.6 * tp) == 21
    assert book.ply_count("uc", 0.97 * tp) == 1
    with pytest.raises(ValueError, match="plies of"):
        book.ply_count("uc", 0.5 * tp)
    with pytest.raises(ValueError, match="no ply_thickness"):
        book.ply_count("twisted", 0.001)


def test_the_kernels_angles_bind_where_a_rule_gave_one(book):
    """Decision 0004 choice 1: the kernel's angle (rad) binds; NaN keeps the ply's own angle."""
    nan = float("nan")
    lam = book.laminate(("uc", "triax", "twisted"), (0.001, 0.00094, 0.001), 2.0,
                        angles=(np.radians(12.5), nan, -0.2))
    assert [p.angle for p in lam.plies] == pytest.approx([12.5, 45.0, np.degrees(-0.2)])
    plain = book.laminate(("uc", "twisted"), (0.001, 0.001), 2.0, angles=(nan, nan))
    assert [p.angle for p in plain.plies] == pytest.approx([0.0, 20.0])


def test_kernel_angles_stay_aligned_when_mass_only_plies_go(book):
    lam = book.laminate(("bond", "uc"), (0.0005, 0.001), angles=(0.3, 0.1), structural_only=True)
    assert [p.name for p in lam.plies] == ["uc"]
    assert lam.plies[0].angle == pytest.approx(np.degrees(0.1))


def test_kernel_angles_must_match_the_keys(book):
    with pytest.raises(ValueError, match="angles"):
        book.laminate(("uc", "triax"), (0.001, 0.00094), angles=(0.1,))
    with pytest.raises(ValueError, match="not finite"):
        book.laminate(("uc",), (0.001,), angles=(float("inf"),))
