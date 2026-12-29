"""Fixtures that several test files use."""

import numpy as np
import pytest


@pytest.fixture(scope="session")
def split_cap_blade():
    """The kernel's gallery blade, 12 m long: a web's foot falls inside the suction cap near z = 8 m."""
    from implicit_geometry_kernel import Airfoil, BladeGeometry, Station
    from implicit_geometry_kernel.blade.concepts import BladeConcept

    root, foil = Airfoil.ellipse(1.0), Airfoil.naca4("0024")
    foils = [root, *(Airfoil.blend(root, foil, w, spacing="uniform") for w in (0.15, 0.50, 0.85)), foil,
             *(Airfoil.naca4(name) for name in ("0022", "0020", "0018", "0015", "0013", "0012"))]
    z = 0.6 * np.array([0.0, 1.0, 2.5, 4.0, 5.0, 6.5, 8.5, 11.0, 14.0, 17.0, 20.0])
    chord = 0.6 * np.array([1.80, 1.88, 2.05, 2.28, 2.40, 2.20, 1.85, 1.50, 1.10, 0.90, 0.75])
    twist = [12.0, 11.5, 10.0, 8.8, 8.0, 6.5, 4.8, 2.8, 1.0, -0.6, -2.0]
    axis = [0.50, 0.47, 0.40, 0.33, *[0.30] * 7]
    return BladeGeometry.from_concept(
        BladeConcept("2C-F-PA-0R"),
        [Station(*row[:3], twist=row[3], pitch_axis=row[4]) for row in zip(z, chord, foils, twist, axis)],
        0.0024, spar_cap_thickness=0.0048, shear_web_thickness=0.0024, pitch_axis=(z, axis))
