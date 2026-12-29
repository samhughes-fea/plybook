"""Staggered ply drops against schedules worked by hand from R4 (V4, "Schedules worked by hand"; kind: equations).

Each schedule lists every ply's end station and how far in from the host's edge it stops, in numbers
worked on paper from (R4.1) to (R4.12), never from plybook's own functions. The plies are read back from
the kernel's extents, and from its shell mesh on a blade of constant section, whose cap has one width.
"""

import numpy as np
import pytest
from laminate_constitutive_model import create_default_library

from implicit_geometry_kernel import Airfoil, BladeGeometry, Station
from implicit_geometry_kernel.blade import host_width
from implicit_geometry_kernel.mesh import assign_layer_extents, shell_mesh
from implicit_geometry_kernel.structure import LayerExtent, TableLaw
from plybook import DropRule, PlyBook, PlyDefinition, PlyGroup, PlyStack, whole_ply_extents

HOST = "spar_cap_suction_surface"
#: Relative tolerance on a volume on the mesh. Its flat elements are 4e-4 narrower than the cap's arc, which the
#: hand-worked volumes use; a ply edge 1 mm out of place, or a drop one element out, changes a ply's volume by about 3e-3 or more.
VOLUME = 1e-3


@pytest.fixture(scope="module")
def book():
    lib = create_default_library()
    return PlyBook([PlyDefinition("uc", lib.get("T300/5208"), 0.0, ply_thickness=0.001),
                    PlyDefinition("thick", lib.get("E-glass/epoxy"), 0.0, ply_thickness=0.002)])


@pytest.fixture(scope="module")
def prism():
    """A straight, untapered blade 6 m long: its cap is as wide at every station."""
    foil = Airfoil.naca4("2424")
    return BladeGeometry([Station(z, 1.0, foil, twist=0.0, pitch_axis=0.3) for z in (0.0, 6.0)], "2D-F-LC-0R", 0.004,
                         spar_cap_thickness=0.02, shear_web_thickness=0.004, pitch_axis=0.3, trailing_edge="pinch")


@pytest.fixture(scope="module")
def cap(prism):
    """The width of the cap in metres."""
    return float(host_width(prism, HOST, 3.0))


def _inset(end, z):
    """Metres in from the host's edge of one end of an extent's ``t_range`` (0 at the edge itself)."""
    metres = getattr(end, "metres", 0.0)
    return abs(float(metres(z)) if callable(metres) else float(metres))


def _mesh_volumes(blade, extents):
    """Each layer's volume on the kernel's shell mesh, in cubic metres, and the last station it reaches."""
    mesh = shell_mesh(blade, h=0.3, method="partition", sub_partitions=extents)
    placed = assign_layer_extents(mesh, blade, extents)
    nodes = np.asarray(mesh.nodes)
    volume, last = {}, {}
    for element, keys, ts in zip(mesh.elements, placed.layers, placed.layer_thicknesses):
        p = nodes[[n for n in element if n >= 0]]
        area = sum(0.5 * np.linalg.norm(np.cross(p[i] - p[0], p[i + 1] - p[0])) for i in range(1, len(p) - 1))
        for key, t in zip(keys, ts):
            volume[key] = volume.get(key, 0.0) + area * t
            last[key] = max(last.get(key, 0.0), float(p[:, 2].max()))
    return volume, last


# Six plies of 1 mm to two over 6 m: four drops, 6 / 5 = 1.2 m apart (R4.1). Inside first.
ENDS = (1.2, 2.4, 3.6, 4.8, 6.0, 6.0)


def test_a_wide_cap_keeps_the_full_ramp(book, prism, cap):
    """1:20 on 1 mm plies is 20 mm a step, (R4.6). The outermost ply is whole and the innermost stops 100 mm in."""
    insets = (0.100, 0.080, 0.060, 0.040, 0.020, 0.0)
    assert cap > 0.24  # 5 steps of 20 mm at each edge, and room for (R4.7): 2 * 7 * 20 mm = 280 mm without it
    stack = PlyStack([PlyGroup("uc", 6, 0.0, 6.0, n_end=2)])
    extents = stack.extents(book, [HOST], rule=DropRule(20.0))
    assert [e.layer for e in extents] == [f"uc#{k}" for k in range(1, 7)]
    for e, end, inset in zip(extents, ENDS, insets):
        assert e.z_range == pytest.approx((0.0, end), abs=1e-12) and e.thickness == 0.001
        assert [_inset(t, 0.5 * end) for t in e.t_range] == pytest.approx([inset, inset], abs=1e-12)
    # Sum of length times inset: 1.2 * 0.1 + 2.4 * 0.08 + 3.6 * 0.06 + 4.8 * 0.04 + 6 * 0.02 = 0.84 m2.
    # The plies are 24 m long in all, so they hold 1 mm * (24 m * W - 2 * 0.84 m2).
    volume, last = _mesh_volumes(prism, extents)
    assert [last[e.layer] for e in extents] == pytest.approx(ENDS, abs=1e-9)
    for e, end, inset in zip(extents, ENDS, insets):
        assert volume[e.layer] == pytest.approx(0.001 * end * (cap - 2 * inset), rel=VOLUME)
    assert sum(volume.values()) == pytest.approx(0.001 * (24.0 * cap - 2 * 0.84), rel=VOLUME)


def test_a_narrow_cap_shares_out_its_room(book, prism, cap):
    """The rule may use 70 mm of the cap, so (R4.7) gives s = 70 mm / (2 (n + 1)), less than 20 mm everywhere.

    The step count n is 6, 5, 4, 3 and 2 at the middles of the five intervals (0.6, 1.8, ... 5.4 m), linear between
    them and constant beyond, so 2 (n + 1) is a whole number at every 0.6 m.
    """
    shares = (14, 14, 13, 12, 11, 10, 9, 8, 7, 6, 6)  # 2 (n + 1) at z = 0, 0.6, ... 6 m
    step = [0.070 / m for m in shares]
    stack = PlyStack([PlyGroup("uc", 6, 0.0, 6.0, n_end=2)])
    with pytest.warns(UserWarning, match="steeper than asked for"):
        extents = stack.extents(book, [HOST], rule=DropRule(20.0, min_width=cap - 0.070), geo=prism)
    volume, last = _mesh_volumes(prism, extents)
    assert [last[e.layer] for e in extents] == pytest.approx(ENDS, abs=1e-9)
    for number, (e, end) in enumerate(zip(extents, ENDS)):
        inner = 5 - number  # steps between this ply and the outermost one
        at = [i for i in range(11) if 0.6 * i <= end + 1e-9]
        want = [inner * step[i] for i in at]
        for t in e.t_range:
            assert [_inset(t, min(0.6 * i, end)) for i in at] == pytest.approx(want, rel=1e-6)
        assert min(cap - 2 * w for w in want) > cap - 0.070  # the minimum width, (R4.10)
        # The extents carry the inset as a straight line between these stations: the trapezium rule is exact.
        lost = sum(0.6 * 0.5 * (a + b) for a, b in zip(want, want[1:]))
        assert volume[e.layer] == pytest.approx(0.001 * (end * cap - 2 * lost), rel=VOLUME)


def test_plies_that_stop_together_on_one_ramped_edge(book, prism, cap):
    """Four 1 mm plies all stop at 4 m, inside two 2 mm plies that run on; two plies a step, 1:10, start edge only.

    Up to 4 m a step is two plies of the mean 8 mm / 6, (R4.5): 8/3 mm, so 80/3 mm a step. From the outside the plies
    lie at steps 0, 0, 1, 1, 2, 2, (R4.4): inset 0, 80/3 and 160/3 mm.
    """
    stack = PlyStack([PlyGroup("uc", 4, 0.0, 4.0), PlyGroup("thick", 2, 0.0, 6.0)])
    extents = stack.extents(book, [HOST], rule=DropRule(10.0, plies_per_step=2, edges="start"), geo=prism)
    volume, last = _mesh_volumes(prism, extents)
    schedule = {"uc#1": (4.0, 0.16 / 3), "uc#2": (4.0, 0.16 / 3), "uc#3": (4.0, 0.08 / 3), "uc#4": (4.0, 0.08 / 3),
                "thick#1": (6.0, 0.0), "thick#2": (6.0, 0.0)}
    assert [e.layer for e in extents] == list(schedule)
    for e in extents:
        end, inset = schedule[e.layer]
        assert e.z_range == (0.0, end) and last[e.layer] == pytest.approx(end, abs=1e-9)
        assert [_inset(t, z) for t in e.t_range for z in (0.0, 3.9)] == pytest.approx([inset] * 2 + [0.0] * 2, abs=1e-12)
    # 4 plies of 1 mm over 4 m less 4 m * (2 * 160 + 2 * 80) / 3 mm, and 2 plies of 2 mm over 6 m.
    assert sum(volume.values()) == pytest.approx(0.001 * (16.0 * cap - 0.64) + 0.002 * 12.0 * cap, rel=VOLUME)


def test_a_tapered_design_becomes_whole_plies_of_its_own_volume(book, prism, cap):
    """3 mm tapering to nothing over 6 m, in 1 mm plies: they end where 2.5, 1.5 and 0.5 mm are left, 1, 3 and 5 m.

    Their lengths add up to 9 m, the design's 3 mm * 6 m / 2, so without a stagger the plies hold the design's volume.
    With 1:20 the second and third ply lose 20 and 40 mm at each edge.
    """
    layer = LayerExtent("uc@cap", HOST, (0.0, 1.0), TableLaw([0.0, 6.0], [0.003, 0.0]), (0.0, 6.0), layer="uc")
    ends, insets = {"uc#1": 5.0, "uc#2": 3.0, "uc#3": 1.0}, {"uc#1": 0.0, "uc#2": 0.020, "uc#3": 0.040}
    for rule, lost in ((None, 0.0), (DropRule(20.0), 3.0 * 0.020 + 1.0 * 0.040)):
        extents = whole_ply_extents([layer], book, rule=rule, geo=prism).extents
        assert {e.layer: e.z_range for e in extents} == {k: pytest.approx((0.0, z), abs=1e-12) for k, z in ends.items()}
        for e in extents:
            if rule is not None:
                assert [_inset(t, 0.5) for t in e.t_range] == pytest.approx([insets[e.layer]] * 2, abs=1e-12)
        volume, last = _mesh_volumes(prism, extents)
        assert last == pytest.approx(ends, abs=1e-9)
        assert sum(volume.values()) == pytest.approx(0.001 * (9.0 * cap - 2 * lost), rel=VOLUME)
