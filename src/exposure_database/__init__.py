"""Complete building exposure database: footprints, height, year, roof material and footprint attributes."""

from .api import add_columns, build, get_footprints, save
from .modules import (
    roof_finish,
    roof_match,
    roof_prepare,
    run_attributes,
    run_height,
    run_quality,
    run_structural_system,
    run_year,
)
from . import structural_systems
from .modules import floor_height_note, set_verbose
from .quality import construction_quality_from_rules, height_class
from .viz import default_topics, map, map_rasters, plot_summary

__all__ = [
    "add_columns",
    "build",
    "construction_quality_from_rules",
    "floor_height_note",
    "get_footprints",
    "height_class",
    "map",
    "plot_summary",
    "roof_finish",
    "roof_match",
    "roof_prepare",
    "run_attributes",
    "run_height",
    "run_quality",
    "run_structural_system",
    "run_year",
    "save",
    "structural_systems",
]
__version__ = "0.1.0"
