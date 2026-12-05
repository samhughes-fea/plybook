"""plybook: the ply book of a composite blade, bound to the geometry kernel's layers."""

from plybook.book import AngleLaw, PlyBook, PlyDefinition, book_from_materials
from plybook.groups import KEY_SEPARATOR, PlyGroup, PlyRow, PlyStack, drop_stations, layer_key, ply_name

__version__ = "0.1.0"

__all__ = [
    "AngleLaw", "KEY_SEPARATOR", "PlyBook", "PlyDefinition", "PlyGroup", "PlyRow", "PlyStack",
    "book_from_materials", "drop_stations", "layer_key", "ply_name",
]
