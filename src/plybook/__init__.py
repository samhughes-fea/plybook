"""plybook: the ply book of a composite blade, bound to the geometry kernel's layers."""

from plybook.book import AngleLaw, PlyBook, PlyDefinition, book_from_materials
from plybook.design import (DESIGN_KINDS, DesignMap, DesignVariable, LayupRate, RoundedGroup, RoundedStack, StationRate,
                            round_to_whole_plies)
from plybook.drops import DropRule, SpanDropRow, Stagger, StaggerRow, span_drop_report, stagger_report
from plybook.report import PlyTableRow, ply_table
from plybook.groups import KEY_SEPARATOR, PlyGroup, PlyRow, PlyStack, drop_stations, layer_key, ply_name
from plybook.whole_plies import SplitLayerRow, WholePlies, WholePlyRow, whole_ply_extents
from plybook.windio import SpanMap, book_from_windio, key_by_surface, material_card, surface_key

__version__ = "0.4.0"

__all__ = [
    "AngleLaw", "DropRule", "KEY_SEPARATOR", "PlyBook", "PlyDefinition", "PlyGroup", "PlyRow", "PlyStack", "PlyTableRow",
    "SpanDropRow", "SpanMap", "Stagger", "StaggerRow", "book_from_materials", "book_from_windio", "drop_stations",
    "layer_key", "material_card", "ply_name", "ply_table", "span_drop_report", "stagger_report",
    "SplitLayerRow", "WholePlies", "WholePlyRow", "whole_ply_extents",
    "DESIGN_KINDS", "DesignMap", "DesignVariable", "LayupRate", "RoundedGroup", "RoundedStack", "StationRate",
    "round_to_whole_plies", "key_by_surface", "surface_key",
]
