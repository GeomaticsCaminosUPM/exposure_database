"""Complete building exposure database: footprints, height, year, roof material and footprint attributes."""

from .api import add_columns, build, get_footprints
from .modules import (
    roof_finish,
    roof_match,
    roof_prepare,
    run_attributes,
    run_height,
    run_year,
)
from .modules import floor_height_note, set_verbose
from .viz import default_topics, map, map_rasters, plot_summary

__all__ = [
    "add_columns",
    "build",
    "floor_height_note",
    "get_footprints",
    "map",
    "plot_summary",
    "roof_finish",
    "roof_match",
    "roof_prepare",
    "run_attributes",
    "run_height",
    "run_year",
]
__version__ = "0.1.0"
