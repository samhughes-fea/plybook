"""The ply table against tables and masses worked by hand (V2, "The ply table"; kind: equations)."""

import math

import numpy as np
import pytest
from laminate_constitutive_model import create_default_library

from implicit_geometry_kernel import Airfoil, BladeGeometry, Station
from implicit_geometry_kernel.blade import host_width
from implicit_geometry_kernel.mesh import assign_layer_extents, shell_mesh
from plybook import DropRule, PlyBook, PlyDefinition, PlyGroup, PlyStack, ply_table

HOST = "spar_cap_suction_surface"


@pytest.fixture(scope="module")
def book():
    lib = create_default_library()
    return PlyBook([PlyDefinition("skin", lib.get("E-glass/epoxy"), 45.0),
                    PlyDefinition("uc", lib.get("T300/5208"), 0.0, ply_thickness=0.001),
                    PlyDefinition("coat", lib.get("E-glass/epoxy"), 0.0, structural=False)])


def test_a_table_worked_by_hand(book):
    """Three elements of 2, 3 and 5 m²; ``uc#1`` covers a quarter of the third, which the kernel reports as 0.25 mm."""
    layers = [("uc#2", "uc#1", "skin"), ("uc#1", "skin", "coat"), ("uc#1", "skin")]
    thicknesses = [(0.001, 0.001, 0.002), (0.001, 0.002, 0.0005), (0.00025, 0.004)]
    glass, carbon = book["skin"].material.density, book["uc"].material.density
    rows = ply_table(book, layers, thicknesses, [2.0, 3.0, 5.0])
    # key, elements, thinnest, thickest, area, volume, density: worked by hand
    expected = [("skin", 3, 0.002, 0.004, 10.0, 0.030, glass),  # 2 * 2 + 3 * 2 + 5 * 4 = 30 litres
                ("uc#1", 3, 0.00025, 0.001, 10.0, 0.00625, carbon),  # 2 + 3 + 5 / 4 = 6.25 litres
                ("uc#2", 1, 0.001, 0.001, 2.0, 0.002, carbon),
                ("coat", 1, 0.0005, 0.0005, 3.0, 0.0015, glass)]
    assert [r.key for r in rows] == [e[0] for e in expected]
    for r, (_, n, thin, thick, area, volume, density) in zip(rows, expected):
        assert (r.elements, r.min_thickness, r.max_thickness) == (n, thin, thick)
        assert (r.area, r.volume, r.mass) == pytest.approx((area, volume, volume * density), rel=1e-12)
    assert [r.structural for r in rows] == [True, True, True, False]
    # The same mass as (R2.4) element by element.
    by_element = sum(a * book.mass_per_area(k, t) for a, k, t in zip([2.0, 3.0, 5.0], layers, thicknesses))
    assert sum(r.mass for r in rows) == pytest.approx(by_element, rel=1e-12)


def test_the_mass_of_a_staggered_cap_worked_by_hand(book):
    """Six 1 mm plies to two over a straight 6 m cap, stepping in 20 mm at each edge for every ply outside them.

    Each ply is its thickness times its length times what the ramp leaves of the cap's width. The tolerance is that of
    the hand-worked schedules (V4): the mesh's flat elements are 4e-4 narrower than the cap's arc.
    """
    foil = Airfoil.naca4("2424")
    blade = BladeGeometry([Station(z, 1.0, foil, twist=0.0, pitch_axis=0.3) for z in (0.0, 6.0)], "2D-F-LC-0R", 0.004,
                          spar_cap_thickness=0.02, shear_web_thickness=0.004, pitch_axis=0.3, trailing_edge="pinch")
    width = float(host_width(blade, HOST, 3.0))
    ends, insets = (1.2, 2.4, 3.6, 4.8, 6.0, 6.0), (0.100, 0.080, 0.060, 0.040, 0.020, 0.0)
    extents = PlyStack([PlyGroup("uc", 6, 0.0, 6.0, n_end=2)]).extents(book, [HOST], rule=DropRule(20.0))
    mesh = shell_mesh(blade, h=0.3, method="partition", sub_partitions=extents)
    placed = assign_layer_extents(mesh, blade, extents)
    nodes = np.asarray(mesh.nodes)

    def area(element):
        p = nodes[[n for n in element if n >= 0]]
        return 0.5 * float(np.linalg.norm(np.sum(np.cross(p, np.roll(p, -1, axis=0)), axis=0)))

    covered = [i for i, keys in enumerate(placed.layers) if any(k.startswith("uc#") for k in keys)]
    rows = ply_table(book, [placed.layers[i] for i in covered], [placed.layer_thicknesses[i] for i in covered],
                     [area(mesh.elements[i]) for i in covered])
    rho = book["uc"].material.density
    mass = {r.key: r.mass for r in rows}
    by_hand = [rho * 0.001 * end * (width - 2.0 * inset) for end, inset in zip(ends, insets)]
    assert [mass[f"uc#{k}"] for k in range(1, 7)] == pytest.approx(by_hand, rel=1e-3)


@pytest.mark.parametrize("layers, thicknesses, areas, message", [
    ([("skin",)], [(0.001, 0.001)], None, "element 0: 1 layer keys but 2 thicknesses"),
    ([("skin",)], [], None, "1 layer lists but 0 thickness lists"),
    ([("skin",)], [(0.001,)], [-1.0], "not finite and non-negative"),
    ([("skin",)], [(0.001,)], [math.nan], "not finite and non-negative"),
    ([("skin",), ("skin",)], [(0.002,), (-0.001,)], [1.0, 1.0], "layer 'skin': thickness -0.001"),  # bug log PB-023
    ([("skin",), ("skin",)], [(0.002,), (math.nan,)], None, "layer 'skin': thickness nan")])
def test_bad_tables_are_refused(book, layers, thicknesses, areas, message):
    with pytest.raises(ValueError, match=message):
        ply_table(book, layers, thicknesses, areas)


def test_a_ply_whose_own_name_ends_in_a_number_has_its_row(book):
    # bug log PB-021: a KeyError for "uc"
    numbered = PlyBook([PlyDefinition("web#2", book["skin"].material, 0.0), book["skin"]])
    rows = ply_table(numbered, [("skin", "web#2", "web#2#1")], [(0.001, 0.002, 0.003)])
    assert [(r.key, r.ply) for r in rows] == [("web#2", "web#2"), ("web#2#1", "web#2"), ("skin", "skin")]
