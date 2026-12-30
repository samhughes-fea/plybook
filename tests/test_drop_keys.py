"""Drop keys reach the kernel's reports at their stations (plan P7, V4 section 3).

Every ply of a stack is one layer extent with its own key. Where a ply stops, the
kernel's shell mesh and its section cut must both carry that key on the root side of
the station and neither may carry it on the tip side; and the kernel's own
``drop_stations`` of the extents must be the stations plybook reports. Checked without
and with a drop rule, whose ``Inset`` ends the kernel resolves.
"""

import numpy as np
import pytest
from laminate_constitutive_model import create_default_library

from implicit_geometry_kernel import Airfoil, BladeGeometry, Station
from implicit_geometry_kernel.blade import BladeField, probe
from implicit_geometry_kernel.mesh import apply_layer_extents, shell_mesh
from implicit_geometry_kernel.structure import drop_stations as kernel_drop_stations
from plybook import DropRule, PlyBook, PlyDefinition, PlyGroup, PlyStack, drop_stations

HOST = "spar_cap_suction_surface"
GAP = 0.05  # metres either side of a station at which the cut is taken


@pytest.fixture(scope="module")
def geo():
    stations = [Station(0.0, 1.0, Airfoil.naca4("2424"), pitch_axis=0.3),
                Station(3.0, 0.7, Airfoil.naca4("2418"), pitch_axis=0.3)]
    return BladeGeometry(stations, "2D-F-LC-0R", 0.004, spar_cap_thickness=0.02, shear_web_thickness=0.004,
                         pitch_axis=0.3, trailing_edge="pinch")


@pytest.fixture(scope="module")
def field(geo):
    return BladeField(geo, refine=False)


@pytest.fixture(scope="module")
def book():
    lib = create_default_library()
    return PlyBook([PlyDefinition("uc", lib.get("T300/5208"), 0.0, ply_thickness=0.001),
                    PlyDefinition("bx", lib.get("E-glass/epoxy"), 45.0, ply_thickness=0.0008)])


@pytest.fixture(scope="module")
def stack():
    return PlyStack([PlyGroup("bx", 2, 0.2, 2.6, n_end=1), PlyGroup("uc", 4, 0.0, 2.4, n_end=1)])


def _ends(stack, book):
    """``(z, key)`` of every ply that stops before the stack's last station, and of every ply that starts after its first."""
    rows = stack.rows(book)
    lo = min(r.z_range[0] for r in rows)
    hi = max(r.z_range[1] for r in rows)
    stops = [(r.z_range[1], r.key) for r in rows if r.z_range[1] < hi]
    starts = [(r.z_range[0], r.key) for r in rows if r.z_range[0] > lo]
    return stops, starts


def _cut_keys(field, extents, z):
    # The kernel resolves Inset ends before it drops the extents that miss the cut, and
    # raises on an Inset extent whose span window misses it (implicit-geometry-kernel
    # #288), so those are left out here. Extents without insets all go to the kernel, so
    # the unstaggered case checks the kernel's own filtering.
    here = [e for e in extents
            if not e.has_insets or e.z_range is None or e.z_range[0] - 1e-12 <= z <= e.z_range[1] + 1e-12]
    a = probe(field, z).layer_assignment(here)  # straight axis: s = z
    return {k for keys in a.layers for k in keys}


@pytest.mark.parametrize("rule", [None, DropRule(ramp_ratio=20.0)], ids=["no-rule", "staggered"])
def test_every_drop_key_reaches_the_kernel_reports_at_its_station(geo, field, book, stack, rule):
    extents = stack.extents(book, (HOST,), rule=rule, geo=geo if rule else None)
    names = {e.layer for e in extents}
    stops, starts = _ends(stack, book)
    assert stops and starts

    # The kernel's stations are plybook's.
    assert np.allclose(kernel_drop_stations(extents), drop_stations([stack]), rtol=0.0, atol=1e-9)

    # Section cuts either side of each station.
    for z, key in stops:
        assert key in names
        assert key in _cut_keys(field, extents, z - GAP), f"{key} missing on the root side of its drop at {z:g}"
        assert key not in _cut_keys(field, extents, z + GAP), f"{key} still present past its drop at {z:g}"
    for z, key in starts:
        assert key not in _cut_keys(field, extents, z - GAP), f"{key} present before its start at {z:g}"
        assert key in _cut_keys(field, extents, z + GAP), f"{key} missing after its start at {z:g}"

    # The shell mesh: a station at every drop, and each element owns its stack from its bay root.
    mesh = apply_layer_extents(shell_mesh(geo, h=0.3, sub_partitions=extents), geo, extents)
    owner = np.asarray(mesh.owner_z, float)
    for z, key in stops:
        has = np.array([key in keys for keys in mesh.layers])
        assert has.any(), f"{key} on no element"
        assert owner[has].max() < z, f"{key} on an element owned at or past its drop at {z:g}"
    for z, key in starts:
        has = np.array([key in keys for keys in mesh.layers])
        assert has.any() and owner[has].min() >= z - 1e-9, f"{key} on an element owned before its start at {z:g}"


def test_a_cut_just_beside_a_drop_has_the_plies_of_keys_at(field, book):
    # At the station itself the cut also has the plies that end there (bug log PB-013), so users cut beside it.
    stack = PlyStack([PlyGroup("uc", 4, 0.0, 1.5, n_end=2), PlyGroup("bx", 3, 1.5, 2.6)])
    extents = stack.extents(book, (HOST,))
    stations = stack.drop_stations(0.0, 3.0)
    assert 1.5 in stations and len(stations) == 4
    for z in stations:
        for side in (-1e-6, 1e-6):
            keys, _ = stack.keys_at(book, z + side)
            assert _cut_keys(field, extents, z + side) & {e.layer for e in extents} == set(keys)
