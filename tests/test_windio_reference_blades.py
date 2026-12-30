"""Opt-in: the windIO book on the open blades of a blade database checkout (decision 0003).

Reads the checkout through ``REFERENCE_BLADES_DIR`` or ``reference_blades/`` in this
repository's root, as the database's lookup rules say, and skips without it.
It checks behaviour only and asserts no value from the files: nothing computed from
them is committed here (shared rule G-0026). It names no blade; the catalogue does.
"""

from __future__ import annotations

import math
import os
from pathlib import Path

import pytest
from laminate_constitutive_model import MaterialCard

from plybook import book_from_windio, material_card, surface_key
from plybook.windio import SIDES

yaml = pytest.importorskip("yaml")

REPO_ROOT = Path(__file__).resolve().parents[1]


def _checkout() -> Path | None:
    env = os.environ.get("REFERENCE_BLADES_DIR")
    root = Path(env) if env else REPO_ROOT / "reference_blades"
    return root if (root / "catalogue.yaml").is_file() else None


def _open_windio_files() -> list[tuple[str, Path]]:
    root = _checkout()
    if root is None:
        return []
    catalogue = yaml.safe_load((root / "catalogue.yaml").read_text(encoding="utf-8"))
    blades = catalogue.get("blades", catalogue)
    out = []
    for key, entry in blades.items():
        if not isinstance(entry, dict) or entry.get("class") != "open":
            continue
        for item in entry.get("inputs", []):
            if item.get("format") == "windio":
                out.append((f"{key}:{item['file']}", root / entry["folder"] / item["file"]))
    return out


FILES = _open_windio_files()

pytestmark = [
    pytest.mark.private_data,
    pytest.mark.skipif(not FILES, reason="needs the blade database checkout: set REFERENCE_BLADES_DIR "
                                         "or clone it to reference_blades/"),
]


def _cards(materials):
    cards, refused = {}, {}
    for m in materials:
        try:
            cards[m["name"]] = material_card(m)
        except ValueError as exc:
            refused[m["name"]] = str(exc)
    return cards, refused


@pytest.mark.parametrize("path", [p for _, p in FILES], ids=[i for i, _ in FILES])
def test_each_material_becomes_a_card_or_is_refused_by_name(path):
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    cards, refused = _cards(data.get("materials", []))
    assert all(isinstance(c, MaterialCard) and c.name == n for n, c in cards.items())
    for name, message in refused.items():
        assert message.startswith(f"windIO material {name!r}"), message


@pytest.mark.parametrize("path", [p for _, p in FILES], ids=[i for i, _ in FILES])
def test_every_layer_gets_a_ply_or_the_book_names_the_material_it_cannot_make(path):
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    layers = (data.get("components", {}).get("blade", {}).get("structure", {}) or {}).get("layers") or []
    if not layers:
        pytest.skip("no structural layers table in this file")
    materials = data.get("materials", [])
    cards, refused = _cards(materials)
    used = {layer["material"] for layer in layers}
    if used & refused.keys():
        with pytest.raises(ValueError, match="windIO material"):
            book_from_windio(materials, layers, s_of_z=lambda z: z)
        return
    book = book_from_windio(materials, layers, s_of_z=lambda z: z)
    # An off-axis layer is held once for each side of the blade (R3.4).
    names = {layer["name"]: [layer["name"]] if layer["name"] in book else [surface_key(layer["name"], s) for s in SIDES]
             for layer in layers}
    assert list(book) == [name for layer in layers for name in names[layer["name"]]]
    by_material: dict[str, MaterialCard] = {}
    for layer in layers:
        for ply in (book[name] for name in names[layer["name"]]):
            assert ply.material is by_material.setdefault(layer["material"], ply.material)
            assert ply.material.name == layer["material"]
            assert all(math.isfinite(ply.angle_at(s)) for s in (0.0, 0.5, 1.0))
