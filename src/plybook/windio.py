"""A ply book from the material and fibre-orientation half of a windIO blade.

A windIO 2.x blade lists its ``materials`` and, under the blade's structure, its
``layers``: each layer names a material, a thickness along the span and a fibre
orientation. The geometric half of a layer (its arc anchors and thickness) is
placed by the geometry kernel (``blade.layer_extents_from_windio``), which keys each
extent by the layer's name. This module reads the other half into a
:class:`~plybook.PlyBook` under the same names, so the kernel's layer keys bind
to it directly.

plybook reads no file and no database: the caller hands in the loaded
``materials`` and ``layers`` lists (decision 0001; the orchestrator populates
the book).

Material cards. An orthotropic windIO material gives ``E = [E1, E2, E3]``,
``G = [G12, G13, G23]`` and ``nu = [nu12, nu13, nu23]``; an isotropic one gives
scalars, with ``G = E / (2 (1 + nu))`` when it omits ``G``. Strengths
(``Xt``, ``Xc``, ``S``) go on the card only when every in-plane one is
published and positive; otherwise the card has none
(``MaterialCard.strength is None``). Nothing is filled in. A material with no
modulus cannot become a card: pass its card in ``cards``.
"""

from __future__ import annotations

import math
import warnings
from collections.abc import Callable, Collection, Mapping, Sequence
from typing import Any

import numpy as np
from laminate_constitutive_model import ElasticProperties3D, MaterialCard, StrengthProperties3D

from plybook.book import PlyBook, PlyDefinition

#: Normalised span position ``s`` in ``[0, 1]`` at span ``z`` in metres, as the
#: blade's reference axis maps them.
SpanMap = Callable[[float], float]


def _three(value: Any, what: str) -> list[float]:
    """The three values an orthotropic material gives for ``what``."""
    vals = [float(v) for v in (value if isinstance(value, (list, tuple)) else [value])]
    if len(vals) != 3:
        raise ValueError(f"{what}: expected 3 values, got {len(vals)}")
    return vals


def _one(value: Any, what: str) -> float:
    """The one value an isotropic material gives for ``what``; a list must hold the same value throughout."""
    vals = [float(v) for v in (value if isinstance(value, (list, tuple)) else [value])]
    if not vals or any(v != vals[0] for v in vals):
        raise ValueError(f"{what}: an isotropic material has one value, got {vals}")
    return vals[0]


def _positive(values: Sequence[Any]) -> bool:
    try:
        return all(math.isfinite(float(v)) and float(v) > 0.0 for v in values)
    except (TypeError, ValueError):
        return False


def _strength(m: Mapping[str, Any], orth: bool) -> StrengthProperties3D | None:
    xt, xc, s = m.get("Xt"), m.get("Xc"), m.get("S")
    if xt is None or xc is None or s is None:
        return None
    if not orth:
        xt1, xc1, s1 = _one(xt, "Xt"), _one(xc, "Xc"), _one(s, "S")
        return StrengthProperties3D(xt1, xc1, xt1, xc1, s1) if _positive([xt1, xc1, s1]) else None
    xts = [float(v) for v in (xt if isinstance(xt, (list, tuple)) else [xt])]
    xcs = [float(v) for v in (xc if isinstance(xc, (list, tuple)) else [xc])]
    ss = [float(v) for v in (s if isinstance(s, (list, tuple)) else [s])]
    if len(xts) < 2 or len(xcs) < 2 or not _positive([xts[0], xts[1], xcs[0], xcs[1], ss[0]]):
        return None
    third = {}
    if len(xts) > 2 and _positive([xts[2]]):
        third["Zt"] = xts[2]
    if len(xcs) > 2 and _positive([xcs[2]]):
        third["Zc"] = xcs[2]
    if len(ss) > 2 and _positive(ss[1:3]):
        third["S13"], third["S23"] = ss[1], ss[2]
    return StrengthProperties3D(xts[0], xcs[0], xts[1], xcs[1], ss[0], **third)


# blade-numbers: published, windIO file of the reference turbine of NREL/TP-5000-75698 (its medium_density_foam, in the example)
def material_card(entry: Mapping[str, Any]) -> MaterialCard:
    """The laminate-constitutive-model card of one windIO material.

    Raises
    ------
    ValueError
        A material with no modulus ``E`` (mass only), or one whose constants are
        missing or not admissible: an orthotropic material gives three of each, and
        an isotropic one a single value (or a list of equal ones).

    Examples
    --------
    The foam of the IEA 15 MW reference turbine's windIO file (NREL/TP-5000-75698), to three figures:

    >>> card = material_card({"name": "foam", "orth": 0, "E": 1.29e8, "nu": 0.32, "rho": 130.0})
    >>> round(card.elastic.G12 / 1e6, 2), card.density, card.has_strength
    (48.86, 130.0, False)
    """
    name = str(entry["name"])
    if "E" not in entry:
        raise ValueError(f"windIO material {name!r} has no modulus E; pass its card in `cards`")
    orth = bool(float(entry.get("orth", 0) or 0))
    try:
        if orth:
            e1, e2, e3 = _three(entry["E"], "E")
            g12, g13, g23 = _three(entry["G"], "G")
            v12, v13, v23 = _three(entry["nu"], "nu")
            elastic = ElasticProperties3D(e1, e2, e3, v12, v23, v13, g12, g23, g13)
        else:
            e = _one(entry["E"], "E")
            nu = _one(entry["nu"], "nu")
            if "G" in entry:
                g = _one(entry["G"], "G")
                elastic = ElasticProperties3D(e, e, e, nu, nu, nu, g, g, g)
            else:
                elastic = ElasticProperties3D.isotropic(e, nu)
        density = float(entry["rho"])
        strength = _strength(entry, orth)
    except KeyError as exc:
        raise ValueError(f"windIO material {name!r} has no {exc.args[0]!r}") from exc
    except ValueError as exc:
        raise ValueError(f"windIO material {name!r}: {exc}") from exc
    return MaterialCard(name, elastic, strength, density=density,
                        description=str(entry.get("description", "")))


def _angle(layer: Mapping[str, Any], s_of_z: SpanMap | None) -> float | Callable[[float], float]:
    fo = layer.get("fiber_orientation", layer.get("fibre_orientation"))
    if fo is None:
        return 0.0
    grid = np.asarray(fo["grid"], dtype=np.float64)
    values = np.asarray(fo["values"], dtype=np.float64)
    if grid.shape != values.shape or grid.size == 0 or not np.all(np.isfinite(values)):
        raise ValueError(f"layer {layer['name']!r}: fibre orientation needs matching finite grid and values")
    if np.all(values == values[0]):
        return float(values[0])
    if s_of_z is None:
        raise ValueError(f"layer {layer['name']!r}: its fibre orientation varies along the span; "
                         "pass s_of_z to map span z to the windIO grid")
    order = np.argsort(grid, kind="stable")
    g, v = grid[order], values[order]
    return lambda z: float(np.interp(float(s_of_z(float(z))), g, v))


def _warn_off_axis(layers: Sequence[Mapping[str, Any]], oriented: Collection[str]) -> None:
    """One warning naming the layers whose fibre angle has the wrong sign on the suction side (bug PB-010).

    ``oriented`` are the materials whose stiffness may depend on the angle. At 0 or 90 degrees the sign makes no
    difference.
    """
    names = []
    for layer in layers:
        fo = layer.get("fiber_orientation", layer.get("fibre_orientation"))
        if fo is not None and str(layer["material"]) in oriented:
            turn = np.asarray(fo["values"], dtype=np.float64) % 90.0
            if np.any(np.minimum(turn, 90.0 - turn) > 1e-9):
                names.append(str(layer["name"]))
    if names:
        warnings.warn(f"windIO layers {', '.join(map(repr, names))} have fibres off 0 and 90 degrees: windIO turns a positive "
                      "angle towards the leading edge, and the book turns it towards the trailing edge on the suction side "
                      "(plybook issue 111)", UserWarning, stacklevel=3)


def book_from_windio(materials: Sequence[Mapping[str, Any]], layers: Sequence[Mapping[str, Any]], *,
                     s_of_z: SpanMap | None = None, cards: Mapping[str, MaterialCard] | None = None,
                     non_structural: Collection[str] = (), name: str = "") -> PlyBook:
    """One ply per windIO layer, named as the layer, from loaded ``materials`` and ``layers``.

    Parameters
    ----------
    materials:
        The windIO ``materials`` list, as loaded.
    layers:
        The blade's ``layers`` list (skin and web layers alike), as loaded.
    s_of_z:
        Normalised span ``s`` at span ``z`` in metres; needed only when a
        layer's fibre orientation varies along the span. windIO angles are in
        degrees. The book takes them about the outward normal from ``e1`` of the
        kernel's E frame, which is the wrong sign on the suction side; a
        ``UserWarning`` names the layers it matters for (bug PB-010).
    cards:
        Material cards by windIO material name that replace the ones read from
        ``materials`` (a material with no modulus, or a card from a materials
        database).
    non_structural:
        Material or layer names that add mass but no stiffness (a coating, by
        the design basis in use).
    name:
        The book's name.

    Raises
    ------
    ValueError
        A layer naming a material that is not listed, two layers of one name,
        or a material that cannot become a card.
    """
    cards = dict(cards or {})
    by_name = {str(m["name"]): m for m in materials}
    made: dict[str, MaterialCard] = {}
    plies = []
    for layer in layers:
        mat = str(layer["material"])
        if mat not in cards and mat not in by_name:
            raise ValueError(f"layer {layer['name']!r}: material {mat!r} is not in the materials list")
        if mat not in made:
            made[mat] = cards[mat] if mat in cards else material_card(by_name[mat])
        ply_t = by_name.get(mat, {}).get("ply_t")
        plies.append(PlyDefinition(
            str(layer["name"]), made[mat], _angle(layer, s_of_z),
            structural=not (mat in non_structural or str(layer["name"]) in non_structural),
            ply_thickness=float(ply_t) if ply_t is not None and float(ply_t) > 0.0 else None))
    _warn_off_axis(layers, {m for m in made if m in cards or bool(float(by_name[m].get("orth", 0) or 0))})
    return PlyBook(plies, name=name)


__all__ = ["SpanMap", "book_from_windio", "material_card"]
