"""Opt-in: whole plies against a published ply schedule (V5, "A published ply schedule"; kind: published study).

The reference is Table 3 of Bir, Lawson and Li (2011), NREL/CP-5000-50658: at 74 stations of a tidal turbine
blade, the thickness the design needs of four laminates and the plies the authors chose for it. The report is free
to read (https://www.osti.gov/biblio/1028041) but not openly licensed, so neither its table nor anything
computed from it is kept here. To run the check, put its text in ``published_studies/`` in this repository's
root, or in the folder that ``PUBLISHED_STUDIES_DIR`` names::

    pdftotext -layout 50658.pdf published_studies/nrel-cp-5000-50658.txt
"""

from __future__ import annotations

import os
import re
from pathlib import Path

import numpy as np
import pytest
from laminate_constitutive_model import create_default_library

from implicit_geometry_kernel.structure import LayerExtent, TableLaw
from plybook import PlyBook, PlyDefinition, whole_ply_extents

FOLDER = Path(os.environ.get("PUBLISHED_STUDIES_DIR") or Path(__file__).resolve().parents[1] / "published_studies")
REPORT = FOLDER / "nrel-cp-5000-50658.txt"

pytestmark = pytest.mark.skipif(not REPORT.is_file(), reason="needs a local copy of NREL/CP-5000-50658 (see the docstring)")

# blade-numbers: published, NREL/CP-5000-50658, Table 2 (ply thicknesses) and Table 3 (its columns and rounding)
#: Laminate: ply thickness in mm, and the columns of Table 3 with its design thickness, whole-ply thickness and plies.
LAMINATES = {"skin": (0.53, 3, 4, 5), "trailing edge core": (3.125, 6, 7, 8), "unidirectional": (0.53, 9, 10, 11),
             "box core": (3.125, 12, None, 13)}
#: Table 3 prints thicknesses to 0.01 mm, so each is known to half of that (and a sum of round-off).
PRINTED = 0.005 + 1e-9


@pytest.fixture(scope="module")
def table():
    lines = REPORT.read_text(encoding="utf-8", errors="replace").splitlines()
    rows = np.array([line.split() for line in lines if re.fullmatch(r"\s*\d+(\s+\d+(\.\d+)?){16}\s*", line)], float)
    assert rows.shape == (74, 17) and list(rows[:, 0]) == list(range(1, 75)), "Table 3 was not read in full"
    return rows


@pytest.fixture(scope="module", params=LAMINATES)
def laminate(request, table):
    """Stations in metres, design thickness in plies, the published plies, and the ply thickness in mm."""
    tp, design, whole, plies = LAMINATES[request.param]
    if whole is not None:  # the table read right: its whole-ply thickness is its ply count
        assert np.all(np.abs(table[:, whole] - tp * table[:, plies]) <= PRINTED)
    return table[:, 1], table[:, design] / tp, table[:, plies].astype(int), tp


def _plies(z, c, tp):
    """The whole plies of a layer ``c`` plies thick at stations ``z``: their number at each station, and their ends."""
    book = PlyBook([PlyDefinition("ply", create_default_library().get("E-glass/epoxy"), 0.0, ply_thickness=0.001 * tp)])
    layer = LayerExtent("ply@wall", "wall", (0.0, 1.0), TableLaw(list(z), list(0.001 * tp * c)), (z[0], z[-1]), layer="ply")
    windows = [e.z_range for e in whole_ply_extents([layer], book).extents]
    count = [sum(a <= v < b or v == b == z[-1] for a, b in windows) for v in z]
    return np.array(count), np.array([v for w in windows for v in w if z[0] < v < z[-1]])


def test_rounded_up_as_the_study_does_the_plies_and_their_drops_are_the_studys(laminate):
    """The study takes the plies that hold at least the design's thickness; plybook takes the nearest number.

    The nearest whole number to ``c + 1/2`` is ``c`` rounded up, so plybook is given half a ply more than the design,
    less a hair for a thickness that is a whole number of plies already. A printed thickness within 0.005 mm of a
    whole number of plies does not say on which side the study's own lay: either count is right there.
    """
    z, c, published, tp = laminate
    count, ends = _plies(z, np.where(c > 0.0, c + 0.5 - 1e-6, 0.0), tp)
    either = np.abs(c - np.round(c)) * tp <= PRINTED
    assert np.all((count == published) | (either & (np.abs(count - published) == 1)))
    # A ply starts or stops between two stations exactly as often as the published count changes there.
    sure = (count == published)[:-1] & (count == published)[1:]
    changes = np.histogram(ends, z)[0]
    assert np.all(changes[sure] == np.abs(np.diff(published))[sure])


def test_plybooks_own_rounding_is_the_studys_count_or_one_ply_less(laminate):
    """Rounding to the nearest leaves a ply out where the last one is less than half needed, and only there."""
    z, c, published, tp = laminate
    count, _ = _plies(z, c, tp)
    either = np.abs(c - np.round(c)) * tp <= PRINTED
    needed = c - (published - 1)  # the part of the last published ply that the design needs
    assert np.all((published - count == (needed < 0.5)) | either)
    assert np.all(np.abs(count - c) <= 0.5 + 1e-9)
