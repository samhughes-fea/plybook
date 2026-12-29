"""Opt-in: the windIO reader and the ply counts against pyNuMAD (V3 and V5; kind: code to code).

pyNuMAD (Sandia National Laboratories, BSD licence) reads the same windIO tables and turns each layer's thickness
into a number of plies, in code that shares nothing with plybook. To run the check, install it and put one or more
public windIO 1.x blade files in ``windio_blades/`` in this repository's root, or in the folder that
``WINDIO_BLADES_DIR`` names. pyNuMAD's own examples will do::

    pip install pynumad==1.0.0
    git clone --depth 1 https://github.com/sandialabs/pyNuMAD ../pyNuMAD
    WINDIO_BLADES_DIR=../pyNuMAD/examples/example_data pytest tests/test_code_to_code_windio.py

Nothing read or computed from the files is kept here (decision 0003). A file pyNuMAD cannot read is skipped.
"""

from __future__ import annotations

import math
import os
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from implicit_geometry_kernel.structure import LayerExtent, TableLaw
from plybook import book_from_windio, whole_ply_extents

yaml = pytest.importorskip("yaml")
reader = pytest.importorskip("pynumad.io.yaml_to_blade", reason="needs pyNuMAD (see the docstring)")

FOLDER = Path(os.environ.get("WINDIO_BLADES_DIR") or Path(__file__).resolve().parents[1] / "windio_blades")
FILES = sorted(FOLDER.glob("*.yaml"))

pytestmark = [pytest.mark.external,
              pytest.mark.skipif(not FILES, reason="needs public windIO blade files (see the docstring)")]

#: Metres of span the files' 0 to 1 is laid over. The counts do not depend on it.
SPAN = 100.0


@pytest.fixture(scope="module", params=FILES, ids=lambda p: p.stem)
def blade(request):
    """The file's materials and layers, and what pyNuMAD makes of them."""
    data = yaml.load(request.param.read_text(encoding="utf-8"), Loader=getattr(yaml, "CSafeLoader", yaml.SafeLoader))
    structure = data["components"]["blade"].get("internal_structure_2d_fem")
    if structure is None:
        pytest.skip("not a windIO 1.x blade")
    # Its reader fills in the definition and then asks the blade for its geometry, which this check does not need.
    theirs = SimpleNamespace(update_blade=lambda: None)
    try:
        reader.yaml_to_blade(theirs, str(request.param))
    except (KeyError, ValueError) as exc:
        pytest.skip(f"pyNuMAD does not read this file: {exc!r}")
    return SimpleNamespace(materials=data["materials"], layers=structure["layers"], theirs=theirs.definition)


@pytest.fixture(scope="module")
def book(blade):
    return book_from_windio(blade.materials, blade.layers, s_of_z=lambda z: z / SPAN)


def test_every_material_has_pynumads_constants(blade, book):
    seen = set()
    for layer in blade.layers:
        ours, theirs = book[layer["name"]], blade.theirs.materials[layer["material"]]
        e = ours.material.elastic
        assert (e.E1, e.E2, e.E3) == (theirs.ex, theirs.ey, theirs.ez)
        assert (e.v12, e.v13, e.v23) == (theirs.prxy, theirs.prxz, theirs.pryz)
        assert (e.G12, e.G13, e.G23) == (theirs.gxy, theirs.gxz, theirs.gyz)
        assert ours.material.density == theirs.density
        if ours.ply_thickness is not None:  # pyNuMAD assumes 1 mm where the file gives none; plybook assumes nothing
            assert 1000.0 * ours.ply_thickness == pytest.approx(theirs.layerthickness, rel=1e-12)
        seen.add(layer["material"])
    assert len(seen) > 2


def test_every_layer_has_pynumads_material_and_angle(blade, book):
    assert list(book) == list(blade.theirs.components)
    for name, theirs in blade.theirs.components.items():
        assert book[name].material.name == theirs.materialid
        if not callable(book[name].angle):  # pyNuMAD keeps the mean of an angle that varies along the span
            assert book[name].angle == pytest.approx(theirs.fabricangle, abs=1e-12)


def test_every_layer_has_pynumads_plies_at_every_station(blade, book):
    compared = 0
    for layer in blade.layers:
        ply = book[layer["name"]]
        if ply.ply_thickness is None:
            continue
        z = SPAN * np.asarray(layer["thickness"]["grid"], float)
        t = np.asarray(layer["thickness"]["values"], float)
        extent = LayerExtent(layer["name"], "wall", (0.0, 1.0), TableLaw(list(z), list(t)), (z[0], z[-1]),
                             layer=layer["name"])
        plies = whole_ply_extents([extent], book).extents
        # pyNuMAD resamples each table at the blade's own stations: compare at those that are knots of the layer's.
        for s, count in blade.theirs.components[layer["name"]].control_points:
            at = np.flatnonzero(np.isclose(z, SPAN * s, rtol=0.0, atol=1e-9))
            if at.size != 1:
                continue
            zi, ti = z[at[0]], t[at[0]]
            n = ti / ply.ply_thickness
            ours = sum(e.z_range[0] <= zi <= e.z_range[1] for e in plies)
            if math.isclose(n % 1.0, 0.5, abs_tol=1e-9):  # a half: plybook changes count just here, pyNuMAD rounds to even
                assert math.floor(n) <= ours <= math.ceil(n) and math.floor(n) <= count <= math.ceil(n)
            else:
                assert ours == count, f"{layer['name']} at s = {zi / SPAN:g}: {n:.3f} plies thick"
                compared += 1
    assert compared > len(blade.layers)  # the check compared something: at least a station for each layer
