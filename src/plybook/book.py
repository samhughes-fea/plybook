"""The ply book: named plies with their material, fibre angle and role.

A :class:`PlyDefinition` is what a layer key names: the material card, the fibre
angle about ``e1`` of the kernel's E frame (constant, or a function of span
``z``), and whether it carries load. :class:`PlyBook` holds the definitions by
name and turns an element's ordered layer keys and thicknesses, as the kernel
reports them, into a laminate-constitutive-model :class:`Laminate`.

Orientation. The kernel lists an element's layers inside first, and its
element normal points out of the section on the skin. A
:class:`~laminate_constitutive_model.Laminate` lists plies bottom to top along
its own ``+z``. With the laminate's ``+z`` on the kernel's element normal, the
kernel's order is the laminate's order, and the laminate's ``x`` is ``e1``.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from laminate_constitutive_model import Laminate, MaterialCard, Ply, is_monoclinic_z

#: A fibre angle in degrees as a function of span ``z`` in metres.
AngleLaw = Callable[[float], float]


@dataclass(frozen=True)
class PlyDefinition:
    """One named ply of the book.

    Attributes
    ----------
    name:
        The layer key the geometry kernel reports for this ply.
    material:
        Its material card: orthotropic constants or a general stiffness
        (``AnisotropicProperties3D``). A stiffness or an expansion that is not
        monoclinic about the ply normal is refused (decision 0004, choice 5).
        Expansion stays on the card (``MaterialCard.hygrothermal``).
    angle:
        Fibre angle in degrees, counter-clockwise about the element normal from
        ``e1`` of the kernel's E frame: a number, or a function of span ``z``.
    structural:
        False for a ply that adds mass but no stiffness (a bond line, a
        coating). A core is structural.
    ply_thickness:
        Nominal cured thickness of one ply in metres, or ``None``; used to
        count plies in a layer (:meth:`PlyBook.ply_count`).
    fibre:
        A fibre rule of the geometry kernel (``structure.AlongDirection`` or
        ``structure.GeodesicFrom``, kernel decision 0051), or ``None``. The
        book does not evaluate it (decision 0004, choice 1): the ply's extents
        carry it to the kernel (:meth:`PlyStack.extents`,
        :func:`whole_ply_extents`), the kernel reports the angle per element
        and :meth:`PlyBook.laminate` binds it through ``angles=``. ``angle``
        stays the ply's angle wherever the kernel reports none.
    """

    name: str
    material: MaterialCard
    angle: float | AngleLaw = 0.0
    structural: bool = True
    ply_thickness: float | None = None
    fibre: Any = None

    def __post_init__(self) -> None:
        if not self.name:
            raise ValueError("a ply needs a name")
        if not isinstance(self.material, MaterialCard):
            raise TypeError(f"ply {self.name!r}: material must be a MaterialCard")
        if not is_monoclinic_z(self.material.elastic.stiffness_matrix()):
            raise ValueError(f"ply {self.name!r}: the stiffness of material {self.material.name!r} is not monoclinic "
                             "about z (C14, C15, C24, C25, C34, C35, C46 and C56 must be zero)")
        expansion = self.material.hygrothermal
        if expansion is not None and not expansion.is_monoclinic_about_z:
            raise ValueError(f"ply {self.name!r}: the expansion of material {self.material.name!r} is not monoclinic "
                             "about z (alpha23, alpha13, beta23 and beta13 must be zero)")
        if self.ply_thickness is not None and not (math.isfinite(self.ply_thickness) and self.ply_thickness > 0.0):
            raise ValueError(f"ply {self.name!r}: ply_thickness must be positive and finite")
        if self.fibre is not None and not isinstance(getattr(self.fibre, "kind", None), str):
            raise TypeError(f"ply {self.name!r}: fibre must be a kernel fibre rule (structure.AlongDirection "
                            f"or structure.GeodesicFrom), got {type(self.fibre).__name__}")

    def angle_at(self, z: float) -> float:
        """Fibre angle in degrees at span ``z``."""
        a = self.angle(float(z)) if callable(self.angle) else self.angle
        a = float(a)
        if not math.isfinite(a):
            raise ValueError(f"ply {self.name!r}: angle is not finite at z={z:g}")
        return a

    def _extent_options(self) -> dict[str, Any]:
        """Keyword arguments this ply adds to its kernel ``LayerExtent``: ``fibre=`` when it has a rule."""
        return {} if self.fibre is None else {"fibre": self.fibre}


class PlyBook(Mapping[str, PlyDefinition]):
    """Ply definitions by name, and the laminates they make."""

    def __init__(self, plies: Iterable[PlyDefinition], name: str = "") -> None:
        self.name = name
        self._plies: dict[str, PlyDefinition] = {}
        for p in plies:
            if p.name in self._plies:
                raise ValueError(f"duplicate ply {p.name!r}")
            self._plies[p.name] = p

    def __getitem__(self, key: str) -> PlyDefinition:
        """The ply ``key`` names: a book name, or a stack's numbered layer key ``"<ply>#<n>"``."""
        found = self._plies.get(key)
        if found is None:
            head, sep, tail = key.rpartition("#")
            if sep and head and tail.isdigit():
                found = self._plies.get(head)
        if found is None:
            raise KeyError(f"no ply {key!r} in the book; plies: {', '.join(self._plies)}")
        return found

    def __iter__(self) -> Iterator[str]:
        return iter(self._plies)

    def __len__(self) -> int:
        return len(self._plies)

    def laminate(self, keys: Sequence[str], thicknesses: Sequence[float], z: float = 0.0, *,
                 structural_only: bool = False, name: str = "", offset: float = 0.0,
                 angles: Sequence[float] | None = None) -> Laminate:
        """The laminate of one element or wall from the kernel's layer keys and thicknesses.

        ``keys`` and ``thicknesses`` (metres) are in the kernel's order, inside
        first; ``z`` is the span position the angles are taken at (the
        element's owning station). With ``structural_only`` the plies that only
        add mass are left out. ``offset`` is passed to the laminate.

        ``angles`` are the fibre angles the geometry kernel reports for these
        layers (``ShellMesh.layer_angles``, kernel decision 0051, decision 0004
        choice 1): one per key, in radians about the element normal from E's
        ``e1``, NaN where the layer has no fibre rule. A finite angle is bound as
        it is, converted to degrees; a NaN keeps the ply's own angle at ``z``. With
        ``angles`` left out every ply takes its own angle, as before. shell-fem's
        ``build_layered`` passes them as this keyword.

        Raises
        ------
        KeyError
            A key the book does not define.
        ValueError
            Keys and thicknesses (or angles) of different lengths, a thickness
            that is not positive and finite, an infinite angle, or no plies left.
        """
        if len(keys) != len(thicknesses):
            raise ValueError(f"{len(keys)} layer keys but {len(thicknesses)} thicknesses")
        given = [math.nan] * len(keys) if angles is None else [float(a) for a in angles]
        if len(given) != len(keys):
            raise ValueError(f"{len(keys)} layer keys but {len(given)} angles")
        plies = []
        for key, t, rule_angle in zip(keys, thicknesses, given):
            d = self[key]
            t = float(t)
            if not (math.isfinite(t) and t > 0.0):
                raise ValueError(f"layer {key!r}: thickness {t!r} is not positive and finite")
            if structural_only and not d.structural:
                continue
            if math.isinf(rule_angle):
                raise ValueError(f"layer {key!r}: the kernel's angle {rule_angle!r} is not finite")
            angle = d.angle_at(z) if math.isnan(rule_angle) else math.degrees(rule_angle)
            plies.append(Ply(d.material, t, angle, name=key))
        if not plies:
            raise ValueError("no plies in the laminate")
        return Laminate(plies, name=name, offset=offset)

    def ply_count(self, key: str, thickness: float, rtol: float = 0.05) -> int:
        """How many plies of ``key`` make ``thickness``; raises when it is not a whole number within ``rtol``."""
        d = self[key]
        if d.ply_thickness is None:
            raise ValueError(f"ply {key!r} has no ply_thickness")
        n = float(thickness) / d.ply_thickness
        k = max(1, round(n))
        if abs(n - k) > rtol * k:
            raise ValueError(f"layer {key!r}: {thickness:g} m is {n:.3f} plies of {d.ply_thickness:g} m")
        return int(k)

    def mass_per_area(self, keys: Sequence[str], thicknesses: Sequence[float]) -> float:
        """Areal mass in kg/m² of a stack, every ply included.

        Raises when the two lists differ in length, or a thickness is negative or not finite.
        """
        if len(keys) != len(thicknesses):
            raise ValueError(f"{len(keys)} layer keys but {len(thicknesses)} thicknesses")
        return float(sum(self[k].material.density * _checked_thickness(k, t) for k, t in zip(keys, thicknesses)))


def _checked_thickness(key: str, thickness: Any) -> float:
    """A reported layer thickness in metres; raises where it is negative or not finite."""
    t = float(thickness)
    if not (math.isfinite(t) and t >= 0.0):
        raise ValueError(f"layer {key!r}: thickness {t!r} is not finite and non-negative")
    return t


def book_from_materials(cards: Mapping[str, MaterialCard], angles: Mapping[str, float | AngleLaw] | None = None,
                        **common: object) -> PlyBook:
    """A book with one ply per material card, named after the card (``angles`` by name, default 0).

    Raises
    ------
    KeyError
        An angle for a name that is not among the cards.

    Examples
    --------
    >>> from laminate_constitutive_model import create_default_library
    >>> lib = create_default_library()
    >>> book = book_from_materials({"T300/5208": lib.get("T300/5208")}, {"T300/5208": 45.0})
    >>> lam = book.laminate(["T300/5208", "T300/5208"], [0.001, 0.001])
    >>> [ply.angle for ply in lam.plies]
    [45.0, 45.0]
    """
    angles = angles or {}
    unknown = [n for n in angles if n not in cards]
    if unknown:
        raise KeyError(f"angles for {', '.join(map(repr, unknown))}, which no card is named; cards: {', '.join(cards)}")
    return PlyBook(PlyDefinition(n, c, angles.get(n, 0.0), **common) for n, c in cards.items())  # type: ignore[arg-type]


__all__ = ["AngleLaw", "PlyBook", "PlyDefinition", "book_from_materials"]
