"""Reports on where a book's plies end up: one row per ply over a set of elements or walls.

A consumer (shell-fem, the section model) binds each element or wall segment to
``PlyBook.laminate(keys, thicknesses, z)``. :func:`ply_table` reads the same keys
and thicknesses back, so a run can show what each ply contributes: in how many
elements it lies, its thickest and thinnest share, and, given each element's area,
its area, volume and mass.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass

from plybook.book import PlyBook, _checked_thickness
from plybook.groups import ply_name


@dataclass(frozen=True)
class PlyTableRow:
    """One layer key over the elements given to :func:`ply_table`.

    ``key`` is the layer key as the kernel carries it (``"uc#2"`` for the second
    ply of a numbered group); ``ply`` is the book ply it names.

    ``area`` (m²), ``volume`` (m³) and ``mass`` (kg) are NaN when no areas were given.
    """

    key: str
    ply: str
    material: str
    structural: bool
    elements: int
    min_thickness: float
    max_thickness: float
    area: float
    volume: float
    mass: float


def ply_table(book: PlyBook, layers: Sequence[Sequence[str]], thicknesses: Sequence[Sequence[float]],
              areas: Sequence[float] | None = None) -> list[PlyTableRow]:
    """One row per layer key that appears in ``layers``, in the book's order of their plies.

    ``layers[i]`` and ``thicknesses[i]`` are element (or wall segment) ``i``'s keys
    and thicknesses as the kernel gives them (``ShellMesh.layers`` and
    ``layer_thicknesses``, or ``CutLayerAssignment.layers`` and
    ``layer_thicknesses``). ``areas[i]`` is its area in m² (a mesh element's area,
    or a segment's length times a span width); without it the area, volume and mass
    are NaN. Where a layer covers part of an element, its thickness there is its
    thickness times the covered share: volume and mass are the layer's own, while
    ``area`` counts the whole element.

    Raises
    ------
    KeyError
        A key the book does not define.
    ValueError
        Sequences of different lengths, or a negative or non-finite area or thickness.
    """
    if len(layers) != len(thicknesses):
        raise ValueError(f"{len(layers)} layer lists but {len(thicknesses)} thickness lists")
    if areas is not None and len(areas) != len(layers):
        raise ValueError(f"{len(areas)} areas for {len(layers)} elements")
    acc: dict[str, list[float]] = {}
    for i, (keys, ts) in enumerate(zip(layers, thicknesses)):
        if len(keys) != len(ts):
            raise ValueError(f"element {i}: {len(keys)} layer keys but {len(ts)} thicknesses")
        a = math.nan
        if areas is not None:
            a = float(areas[i])
            if not (math.isfinite(a) and a >= 0.0):
                raise ValueError(f"element {i}: area {areas[i]!r} is not finite and non-negative")
        for key, t in zip(keys, ts):
            if key not in book:
                raise KeyError(f"no ply {ply_name(key)!r} in the book for layer {key!r}")
            t = _checked_thickness(key, t)
            row = acc.setdefault(key, [0, math.inf, -math.inf, 0.0, 0.0])
            row[0] += 1
            row[1] = min(row[1], t)
            row[2] = max(row[2], t)
            row[3] += a
            row[4] += a * t
    order = {name: k for k, name in enumerate(book)}
    out = []
    for key in sorted(acc, key=lambda k: (order[book[k].name], _number(k, book[k].name), k)):
        n, t_min, t_max, area, volume = acc[key]
        d = book[key]
        out.append(PlyTableRow(key, d.name, d.material.name, d.structural, int(n), t_min, t_max, area,
                               volume, volume * d.material.density))
    return out


def _number(key: str, ply: str) -> int:
    tail = key[len(ply):].lstrip("#")
    return int(tail) if tail.isdigit() else 0
