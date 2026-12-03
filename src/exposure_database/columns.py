"""Catalogue of every column of the exposure database: what it is, its values, where it comes from.

:data:`CATALOG` is a list of dicts (one per column, or per family of columns); :func:`describe` finds the
entry of any column name, including the members of a family (``gba_height``, ``diff_a_minus_b``,
``roof_B11`` ...); :func:`columns_table` returns the catalogue as a DataFrame. The docs page
*Column reference* is generated from the same data (``docs/build_column_reference.py``).

Values, thresholds and descriptions of the ``footprint_attributes`` columns are built from that package's own
parameter registry and compliance tables, so they cannot drift from the code.
"""

from __future__ import annotations

import itertools
import math
import re
from typing import Any

import pandas as pd

GROUPS = ["Footprints", "Height", "Year", "Roof", "Shape", "Position", "Sizes", "Derived", "Map-only"]

#: Fields every entry has.
FIELDS = ["name", "pattern", "group", "dtype", "unit", "range", "description", "values", "produced_by",
          "also_produced_by", "derived_from", "legacy_names", "notes", "example", "members"]

FD, BH, BY, RM, FA, ED = ("footprint_downloaders", "building_height", "building_year", "roof_material",
                          "footprint_attributes", "exposure_database")

#: Sources whose value columns exist (name used in ``<source>_height``), best first.
HEIGHT_SOURCES = ["photo", "cadaster", "vantor", "survey", "overture", "osm", "gba", "microsoft"]
#: Sources that can give a floor count.
N_FLOORS_SOURCES = ["cadaster", "survey", "overture", "osm"]
#: Year sources compared by ``diff_year_<a>_minus_<b>`` (name -> column), as in ``exposure_database.thematic``.
YEAR_SOURCES = {"cadaster": "cadaster_year", "survey": "survey_year", "wsf": "first_construction_wsf",
                "ghsl": "first_construction_ghsl"}

SOURCE_NAME_VALUES = [
    {"value": "photo", "meaning": "photogrammetry: drone or aerial photos, DSM, point cloud, lidar (columns `photo_*`)"},
    {"value": "cadaster", "meaning": "the cadaster / land registry (columns `cadaster_*`)"},
    {"value": "vantor", "meaning": "Vantor data that you provide (columns `vantor_*`)"},
    {"value": "user_survey", "meaning": "your own field survey (`survey_*`) or any column with a prefix of your own "
                                       "(e.g. `lidar_height`), unless you map the prefix with `source_names=`"},
    {"value": "overture", "meaning": "Overture Maps (`overture_*`)"},
    {"value": "osm", "meaning": "OpenStreetMap (`osm_*`)"},
    {"value": "gba", "meaning": "Global Building Atlas (`gba_*`)"},
    {"value": "microsoft", "meaning": "Microsoft building footprints (`microsoft_*`)"},
]


def _entry(group: str, *, name: str | None = None, pattern: str | None = None, dtype: str = "", unit: str = "",
           range: str = "", description: str = "", values=None, produced_by: str = "", also_produced_by=None,
           derived_from=None, legacy_names=None, notes: str = "", example: str = "", members=None) -> dict:
    return {"name": name, "pattern": pattern, "group": group, "dtype": dtype, "unit": unit, "range": range,
            "description": description, "values": list(values or []), "produced_by": produced_by,
            "also_produced_by": list(also_produced_by or []), "derived_from": list(derived_from or []),
            "legacy_names": list(legacy_names or []), "notes": notes, "example": example,
            "members": list(members or [])}


def _v(value, meaning) -> dict:
    return {"value": str(value), "meaning": meaning}


# ---------------------------------------------------------------------------------------------------
# Footprints, heights, years, roof (written by hand from the code of each package)
# ---------------------------------------------------------------------------------------------------
def _footprints() -> list[dict]:
    g = "Footprints"
    return [
        _entry(g, name="id", dtype="string", description="Unique identifier of the building footprint. It is the key that "
               "joins the results of every step.",
               produced_by=f"{FD}.download_footprints / load_user_footprints (exposure_database.get_footprints)",
               notes="Your own ids are kept as strings (`id_column=` names the column when it is not `id`; the old `id` "
                     "is then kept as `id_original`). Blank ids become `user/<row>` and repeated ids get a `_2`, `_3` "
                     "suffix. Downloaded footprints get `<source>/<number>`. Ids stay unique after merging.",
               example="overture/1204, user/7, 28001_2"),
        _entry(g, name="id_original", dtype="string", description="The `id` column of your own layer when you named a different "
               "column with `id_column=` (the chosen column becomes `id`).",
               produced_by=f"{FD}.load_user_footprints", derived_from=["id"], example="0345101VK3704F"),
        _entry(g, name="geometry_source", dtype="string", description="Where the footprint polygon of this building comes from.",
               values=[
                   _v("cadaster", "downloaded from the cadaster"),
                   _v("overture", "downloaded from Overture Maps"),
                   _v("osm", "downloaded from OpenStreetMap (the regional file, not the Overpass API)"),
                   _v("vantor", "your Vantor layer (`vantor=` argument)"),
                   _v("gba", "downloaded from the Global Building Atlas"),
                   _v("microsoft", "downloaded from the Microsoft building footprints"),
                   _v("user_survey", "your own layer that has no source column of its own"),
                   _v("(your own values)", "if your layer has a `geometry_source` (or old `source`) column its values are kept, "
                                          "so a layer can mix several sources"),
               ],
               produced_by=f"{FD}.download_footprints / load_user_footprints (schema.standardize)",
               legacy_names=["source"],
               notes="Footprints are merged without overlaps in the priority order of `sources`; your own layer ranks above "
                     "every download. The old column `source` held `user` for your own footprints.",
               example="overture"),
        _entry(g, name="geometry", dtype="geometry", unit="EPSG:4326", description="Footprint polygon (EPSG:4326, no overlaps; the "
               "GeoPackage can be written in another CRS with `crs=`).",
               produced_by=f"{FD}.download_footprints / load_user_footprints", example="POLYGON ((-79.53 8.98, ...))"),
    ]


def _heights() -> list[dict]:
    g = "Height"
    try:
        from building_height.consolidate import N_FLOORS_PRIORITY, PRIORITY
    except Exception:  # pragma: no cover - sibling package missing
        PRIORITY, N_FLOORS_PRIORITY = [f"{s}_height" for s in HEIGHT_SOURCES], [f"{s}_n_floors" for s in N_FLOORS_SOURCES]
    prio = ", ".join(PRIORITY)
    nprio = ", ".join(N_FLOORS_PRIORITY)
    out = [
        _entry(g, pattern="<source>_height", dtype="float", unit="m", range="2 m or more (smaller values are invalid)",
               description="Height of the building given by one source. Every source keeps its own column so that sources "
               "can be compared; `height` is chosen among them.",
               members=[f"{s}_height" for s in HEIGHT_SOURCES],
               produced_by=f"{FD} (value columns of the footprints: schema.standardize, load_user_footprints)",
               also_produced_by=[f"{BH}.complete_heights (adds `gba_height` and `microsoft_height` for buildings that lack a "
                                 "better height)",
                                 f"{ED}.run_height (calls {BH})"],
               legacy_names=["drone_height, pointcloud_height, lidar_height -> photo_height",
                             "catastro_height, cadastre_height, cadastral_height -> cadaster_height",
                             "field_height -> survey_height"],
               notes="Prefixes: `photo` (photogrammetry), `cadaster`, `vantor`, `survey` (field survey), `overture`, `osm`, `gba`, "
                     "`microsoft`. A prefix of your own (`lidar_height`) works too once it is in a priority list. The bare names "
                     "`height` and `num_floors` are ambiguous and are never guessed: use `column_map={'height': 'survey_height'}`. "
                     f"Default `height_priority`: {prio}.",
               example="gba_height = 11.4"),
        _entry(g, pattern="<source>_n_floors", dtype="float", unit="floors", range="1 or more (smaller values are invalid)",
               description="Count of floors given by one source.",
               members=[f"{s}_n_floors" for s in N_FLOORS_SOURCES],
               produced_by=f"{FD} (value columns of the footprints)",
               also_produced_by=[f"{ED}.run_height / {BH}.normalize_height_columns (renames legacy names)"],
               legacy_names=["overture_num_floors -> overture_n_floors", "osm_levels -> osm_n_floors",
                             "catastro_n_floors, cadastre_n_floors, cadastral_n_floors -> cadaster_n_floors",
                             "field_n_floors -> survey_n_floors"],
               notes=f"A column listed in `n_floors_priority` is a count of floors, not metres. Default `n_floors_priority`: {nprio}.",
               example="survey_n_floors = 4"),
        _entry(g, name="height", dtype="float", unit="m", range="2 m or more",
               description="Final height of the building: the first valid column of `height_priority`. A floor count that ranks "
               "there is multiplied by the floor height.",
               produced_by=f"{BH}.consolidate_heights", also_produced_by=[f"{ED}.run_height (wraps it)"],
               derived_from=["<source>_height", "<source>_n_floors"], legacy_names=[],
               notes="The floor height is 2.9 m, or the median `height / n_floors` of at least 50 buildings with a reliable floor "
                     "count and a reliable height (`good_n_floors`, `good_heights`). The value used is in "
                     "`gdf.attrs['floor_height']` (with `floor_height_source` = user, median or default, and `floor_height_n`).",
               example="9.6"),
        _entry(g, name="height_source", dtype="string", description="NAME of the source that gave `height`.",
               values=SOURCE_NAME_VALUES, produced_by=f"{BH}.consolidate_heights", also_produced_by=[f"{ED}.run_height (wraps it)"],
               derived_from=["height_column"],
               notes="The default map is photo->photo, cadaster->cadaster, vantor->vantor, survey->user_survey, overture->overture, "
                     "osm->osm, gba->gba, microsoft->microsoft. A custom prefix gives `user_survey` unless you pass "
                     "`source_names=`. The exact column is in `height_column`. Empty where no height is known.",
               legacy_names=["height_source used to hold the column name (e.g. `gba_height`); that is now `height_column`"],
               example="gba"),
        _entry(g, name="height_column", dtype="string", description="Column that gave `height` (the winner of `height_priority`).",
               values=[_v("<source>_height", "a height column, e.g. `gba_height`"),
                       _v("<source>_n_floors", "a floor-count column that ranks in `height_priority`; its value was multiplied "
                                              "by the floor height")],
               produced_by=f"{BH}.consolidate_heights", also_produced_by=[f"{ED}.run_height (wraps it)"],
               notes="Use `height_source` for the name of the source and this column for the exact column.",
               example="gba_height"),
        _entry(g, name="n_floors", dtype="Int64", unit="floors", range="1 or more",
               description="Final count of floors: the first valid count of `n_floors_priority`, else `round(height / floor height)` "
               "(at least 1).",
               produced_by=f"{BH}.consolidate_heights", also_produced_by=[f"{ED}.run_height (wraps it)"],
               derived_from=["<source>_n_floors", "height"], example="3"),
        _entry(g, name="n_floors_source", dtype="string", description="NAME of the source that gave `n_floors`.",
               values=[*SOURCE_NAME_VALUES,
                       _v("height", "the count was not given by any source: it is `round(height / floor height)`")],
               produced_by=f"{BH}.consolidate_heights", also_produced_by=[f"{ED}.run_height (wraps it)"],
               derived_from=["n_floors_column"], legacy_names=["n_floors_source used to hold the column name"],
               example="cadaster"),
        _entry(g, name="n_floors_column", dtype="string", description="Column that gave `n_floors`, or `height` when it was derived "
               "from the height.",
               values=[_v("<source>_n_floors", "a floor-count column, e.g. `cadaster_n_floors`"),
                       _v("height", "derived from `height`")],
               produced_by=f"{BH}.consolidate_heights", also_produced_by=[f"{ED}.run_height (wraps it)"], example="cadaster_n_floors"),
    ]
    return out


def _years() -> list[dict]:
    g = "Year"
    try:
        from building_year.pipeline_urbanization import _AGREEMENT_MODERATE_MAX_DIFF as MOD
        from building_year.pipeline_urbanization import _AGREEMENT_STRONG_MAX_DIFF as STR
    except Exception:  # pragma: no cover
        STR, MOD = 5, 10
    py = f"{BY}.assign_years (compose_years)"
    run = f"{ED}.run_year (calls {BY}.assign_years)"
    return [
        _entry(g, name="first_construction_year", dtype="float", unit="year", range="calendar year; empty if unknown",
               description="Year the building was first built: cadaster year if there is one, else the survey year, else the "
               "remote-sensing estimate (WSF Evolution, falling back to GHSL).",
               produced_by=py, also_produced_by=[run, f"{BY}.pipeline_urbanization (the raw remote-sensing estimate)"],
               derived_from=["cadaster_year", "survey_year", "first_construction_wsf", "first_construction_ghsl"],
               notes="Which tier was used is in `year_source`.", example="1987"),
        _entry(g, name="last_modification_year", dtype="float", unit="year", range="calendar year; empty if unknown",
               description="Year of the last modification: from the cadaster or survey if given, else the year of the change detected "
               "by remote sensing. A value not after the construction year is dropped as inconsistent.",
               produced_by=py, also_produced_by=[run], derived_from=["cadaster_last_modification_year", "change_year"],
               example="2004"),
        _entry(g, name="year", dtype="float", unit="year", range="calendar year; empty if unknown",
               description="The more recent of `first_construction_year` and `last_modification_year`.",
               produced_by=py, also_produced_by=[run], derived_from=["first_construction_year", "last_modification_year"],
               example="2004"),
        _entry(g, name="year_source", dtype="string", description="Which tier of data gave the year columns.",
               values=[_v("cadaster", "the cadaster year (best)"), _v("survey", "your field-survey year"),
                       _v("remote_sensing", "estimated from satellite data (WSF Evolution, GHSL, change detection)"),
                       _v("none", "no year is known")],
               produced_by=py, also_produced_by=[run], example="remote_sensing"),
        _entry(g, name="cadaster_year", dtype="float", unit="year", range="calendar year",
               description="Year of construction given by the cadaster.",
               produced_by=f"{FD} (value column of the footprints)", also_produced_by=[f"{ED}.run_year / {BY} (reads it, "
                                                                                  "keeps it in the output)"],
               legacy_names=["catastro_year, cadastre_year, cadastral_year"], example="1975"),
        _entry(g, name="survey_year", dtype="float", unit="year", range="calendar year",
               description="Year of construction from your own field survey.",
               produced_by=f"{FD} (value column of your layer)", also_produced_by=[f"{ED}.run_year / {BY} (reads it, "
                                                                                  "keeps it in the output)"],
               example="1990"),
        _entry(g, pattern="<source>_first_construction_year", dtype="float", unit="year", range="calendar year",
               description="First-construction year given by the cadaster or by your survey (takes precedence over `<source>_year`).",
               members=["cadaster_first_construction_year", "survey_first_construction_year"],
               produced_by=f"{FD} (value columns of the footprints)", also_produced_by=[f"{BY}.compose_years (reads it)"],
               example="cadaster_first_construction_year = 1975"),
        _entry(g, pattern="<source>_last_modification_year", dtype="float", unit="year", range="calendar year",
               description="Last-modification year given by the cadaster or by your survey.",
               members=["cadaster_last_modification_year", "survey_last_modification_year"],
               produced_by=f"{FD} (value columns of the footprints)", also_produced_by=[f"{BY}.compose_years (reads it)"],
               example="survey_last_modification_year = 2010"),
        _entry(g, name="first_construction_wsf", dtype="float", unit="year", range="calendar year",
               description="First year the building location appears as built in the World Settlement Footprint (WSF) Evolution raster.",
               produced_by=f"{BY}.pipeline_urbanization", also_produced_by=[run], example="1992"),
        _entry(g, name="first_construction_ghsl", dtype="float", unit="year", range="calendar year (epoch)",
               description="First epoch in which the Global Human Settlement Layer (GHSL) shows the building location as built.",
               produced_by=f"{BY}.pipeline_urbanization", also_produced_by=[run], example="1990"),
        _entry(g, name="first_construction_difference", dtype="float", unit="years", range="0 or more; empty if one source is missing",
               description="Absolute difference in years between `first_construction_wsf` and `first_construction_ghsl`.",
               produced_by=f"{BY}.pipeline_urbanization", also_produced_by=[run],
               derived_from=["first_construction_wsf", "first_construction_ghsl"], example="3"),
        _entry(g, name="construction_date_agreement", dtype="string", description="How well WSF and GHSL agree on the first-construction year.",
               values=[_v("strong", f"the two years differ by at most {STR} years"),
                       _v("moderate", f"they differ by more than {STR} and at most {MOD} years"),
                       _v("weak", f"they differ by more than {MOD} years"),
                       _v("unavailable", "one of the two sources has no value")],
               produced_by=f"{BY}.pipeline_urbanization", also_produced_by=[run],
               derived_from=["first_construction_difference"], example="strong"),
        _entry(g, name="first_construction_consensus", dtype="float", unit="year", range="calendar year",
               description=f"Earlier of the WSF and GHSL years when they agree strongly or moderately (difference of at most {MOD} years).",
               produced_by=f"{BY}.pipeline_urbanization",
               derived_from=["first_construction_wsf", "first_construction_ghsl"],
               notes="A diagnostic of building_year; `exposure_database.run_year` does not keep it.", example="1990"),
        _entry(g, pattern="wsf_* / ghsl_* diagnostics", dtype="mixed", description="Diagnostics of the WSF and GHSL sampling: validity flag "
               "and sampling method of each raster, and the GHSL epoch.",
               members=["wsf_valid", "wsf_sampling_method", "ghsl_first_period", "ghsl_valid", "ghsl_sampling_method"],
               produced_by=f"{BY}.pipeline_urbanization",
               notes="Not kept by `exposure_database.run_year`; available when you call building_year directly."),
        _entry(g, pattern="change_* (change detection)", dtype="mixed", description="Change detection from Landsat and Sentinel-2 time "
               "series: whether a building changed, in which year, how sure it is and the probable type of change.",
               members=["change_detected", "change_year", "change_years", "change_year_status", "change_interval_start",
                        "change_interval_end", "change_year_uncertainty", "change_confidence", "change_type_probable",
                        "changed_pixel_fraction", "first_observation_year", "last_observation_year"],
               produced_by=f"{BY}.pipeline_changes",
               also_produced_by=[f"{BY}.compose_years (reads `change_detected` and `change_year` to set `last_modification_year`)"],
               notes="`change_years` is the list of all candidate years. These columns feed `last_modification_year`; "
                     "`exposure_database.run_year` does not keep them."),
    ]


def _roof() -> list[dict]:
    g = "Roof"
    try:
        from roof_material.unsupervised_classification import zonal_assignment as za
        st = (za.STATUS_CLASSIFIED, za.STATUS_LOW_DOMINANCE, za.STATUS_INSUFFICIENT_DATA, za.STATUS_MAPPING_REQUIRED)
    except Exception:  # pragma: no cover
        st = ("classified", "low_dominance", "insufficient_data", "mapping_required")
    try:
        from roof_material.config import ZonalAssignmentConfig  # noqa: F401
        minfrac = ZonalAssignmentConfig().minimum_majority_fraction
    except Exception:  # pragma: no cover
        minfrac = 0.5
    zon = f"{RM}.zonal_assignment (via {ED}.roof_finish, which prefixes every column with `roof_`)"
    ep = [f"{ED}.roof_finish (renames the output to `roof_*`)"]
    entries = [
        _entry(g, name="roof_material", dtype="string", description="Roof material of the building: the class of the majority of its "
               "roof pixels after K-means clustering of the fused Sentinel-2 / orthophoto imagery.",
               values=[_v("dark_shadow", "dark pixels, mostly shadow or very dark surfaces (`roof_shadow_dominated_flag` is true)"),
                       _v("metalic", "metal roofs (the spelling in the data is `metalic`; the aliases `metallic` and `metal` are accepted as input)"),
                       _v("light_concrete", "bright concrete or cement roofs (alias `bright_concrete`)"),
                       _v("asphalt", "asphalt / bituminous roofs"),
                       _v("cluster_<n>", "the cluster has no label (no mapping was given)")],
               produced_by=zon, also_produced_by=ep, derived_from=["roof_majority_cluster"],
               notes="The four K-means clusters are matched to labels on a map (`ed.roof_match`) or by the brightness suggestion "
                     "(dark_shadow < asphalt < light_concrete < metalic). Check `roof_classification_status` before trusting a value.",
               example="light_concrete"),
        _entry(g, name="roof_majority_cluster", dtype="int", description="Id (0 to 3) of the K-means cluster that has most of the roof pixels.",
               range="0 to 3", produced_by=zon, also_produced_by=ep, example="2"),
        _entry(g, name="roof_majority_pixel_count", dtype="int", unit="pixels", range="0 or more",
               description="Number of valid roof pixels in the majority cluster.", produced_by=zon, also_produced_by=ep, example="42"),
        _entry(g, name="roof_majority_fraction", dtype="float", range="0 to 1",
               description="Share of the valid roof pixels that belong to the assigned class (the majority cluster). Empty when the "
               "building is unclassified.",
               produced_by=zon, also_produced_by=ep, derived_from=["roof_majority_pixel_count", "roof_valid_pixel_count"],
               notes=f"In roof_material, below {minfrac} (`zonal_assignment.minimum_majority_fraction`) the status is `low_dominance`.", example="0.83"),
        _entry(g, name="roof_second_cluster", dtype="int", range="0 to 3; empty if there is no second cluster",
               description="Id of the second most frequent K-means cluster.", produced_by=zon, also_produced_by=ep, example="1"),
        _entry(g, name="roof_second_fraction", dtype="float", range="0 to 1",
               description="Share of the valid roof pixels in the second cluster.", produced_by=zon, also_produced_by=ep, example="0.12"),
        _entry(g, name="roof_valid_pixel_count", dtype="int", unit="pixels", range="0 or more",
               description="Roof pixels with valid data (not no-data, not masked).", produced_by=zon, also_produced_by=ep, example="50"),
        _entry(g, name="roof_total_pixel_count", dtype="int", unit="pixels", range="0 or more",
               description="All pixels inside the footprint.", produced_by=zon, also_produced_by=ep, example="64"),
        _entry(g, name="roof_nodata_fraction", dtype="float", range="0 to 1",
               description="Share of the footprint pixels without valid data.", produced_by=zon, also_produced_by=ep,
               derived_from=["roof_valid_pixel_count", "roof_total_pixel_count"], example="0.22"),
        _entry(g, name="roof_cluster_distance_mean", dtype="float", description="Mean distance of the roof pixels to the centroid of the "
               "majority cluster, in the fused feature space (smaller is a cleaner match).", range="0 or more",
               produced_by=zon, also_produced_by=ep, example="0.31"),
        _entry(g, name="roof_cluster_distance_margin", dtype="float", range="0 or more",
               description="Mean difference between the distance to the second-nearest and to the nearest cluster centroid "
               "(larger means the pixels are clearly in one cluster).", produced_by=zon, also_produced_by=ep, example="0.18"),
        _entry(g, name="roof_shadow_dominated_flag", dtype="bool", description="True when the roof material is `dark_shadow`.",
               values=[_v("True", "the majority class is dark_shadow: the material may be hidden by shadow"),
                       _v("False", "any other class")],
               produced_by=zon, also_produced_by=ep, derived_from=["roof_material"], example="False"),
        _entry(g, name="roof_classification_status", dtype="string", description="Quality flag of the roof classification of the building.",
               values=[_v(st[0], f"the majority cluster holds at least {minfrac} of the valid pixels and a cluster mapping exists"),
                       _v(st[1], f"the majority cluster holds less than {minfrac} of the valid pixels"),
                       _v(st[2], "not enough valid pixels to classify"),
                       _v(st[3], "no cluster-to-label mapping was given")],
               produced_by=zon, also_produced_by=ep, derived_from=["roof_majority_fraction"], example="classified"),
        _entry(g, name="roof_building_id", dtype="int", description="Integer id roof_material used internally for the building "
               "(1..n in footprint order).", produced_by=f"{RM}.finish (renamed by {ED}.roof_finish)",
               notes="roof_material needs integer ids; exposure_database maps them back to `id`.", example="12"),
        _entry(g, name="roof_swir_albedo", dtype="float", unit="reflectance", range="0 to 1",
               description="Mean reflectance of Sentinel-2 bands B11 and B12 (about 1.6 and 2.2 micrometres) over the roof; low for dark "
               "asphalt and wet or bituminous surfaces, high for bright concrete and bare metal.",
               produced_by=f"{RM}.compute_roof_spectra", derived_from=["roof_B11", "roof_B12"], example="0.21"),
        _entry(g, name="roof_ndbi", dtype="float", range="-1 to 1",
               description="Normalised difference built-up index (B11 - B08) / (B11 + B08): built-up and dry-mineral surfaces versus "
               "vegetation and dark bitumen.", produced_by=f"{RM}.compute_roof_spectra", derived_from=["roof_B11", "roof_B08"],
               example="0.05"),
        _entry(g, name="roof_clay_ratio", dtype="float", range="0 or more",
               description="B11 / B12, the clay-mineral ratio: about 1 for flat spectra (metal, asphalt) and above about 1.15 where "
               "the 2.2 micrometre absorption of fired clay, cement and concrete shows.",
               produced_by=f"{RM}.compute_roof_spectra", derived_from=["roof_B11", "roof_B12"], example="1.2"),
        _entry(g, name="roof_spectral_flatness", dtype="float", range="0 or more",
               description="Standard deviation of the band means divided by their mean: near 0 for grey, flat spectra and larger for "
               "strongly sloped ones.", produced_by=f"{RM}.compute_roof_spectra", example="0.18"),
        _entry(g, name="roof_brightness", dtype="float", unit="0-255", range="0 to 255",
               description="Mean of the red, green and blue values of the roof. Optional (`include_visible`): it depends on paint and shading.",
               produced_by=f"{RM}.compute_roof_spectra", example="148"),
        _entry(g, name="roof_ndvi", dtype="float", range="-1 to 1",
               description="Vegetation index (B08 - B04) / (B08 + B04) of the roof. Optional (`include_visible`).",
               produced_by=f"{RM}.compute_roof_spectra", derived_from=["roof_B08", "roof_B04"], example="0.02"),
        _entry(g, pattern="roof_<band>", dtype="float", unit="reflectance", range="0 to 1",
               description="Mean reflectance of one Sentinel-2 band over the roof. Optional (`include_bands`).",
               members=[f"roof_{b}" for b in _sentinel_bands()],
               produced_by=f"{RM}.compute_roof_spectra", example="roof_B11 = 0.24"),
    ]


    internal = {"roof_majority_cluster", "roof_second_cluster", "roof_second_fraction", "roof_majority_pixel_count",
                "roof_cluster_distance_mean", "roof_cluster_distance_margin", "roof_shadow_dominated_flag",
                "roof_total_pixel_count", "roof_valid_pixel_count", "roof_nodata_fraction", "roof_classification_status"}
    for e in entries:
        if e["name"] in internal:
            e["produced_by"] = f"{RM}.zonal_assignment (roof_material package only)"
            e["also_produced_by"] = []
            e["notes"] = ("roof_material package only (not in the exposure database): `exposure_database.roof_finish` drops it "
                          "unless `keep_internal=True`. " + e["notes"]).strip()
    return entries


def _sentinel_bands() -> list[str]:
    try:
        from roof_material.unsupervised_classification.spectra import SENTINEL_BANDS
        return list(SENTINEL_BANDS)
    except Exception:  # pragma: no cover
        return ["B02", "B03", "B04", "B05", "B06", "B07", "B08", "B8A", "B09", "B11", "B12"]


# ---------------------------------------------------------------------------------------------------
# footprint_attributes: built from the package's own registry
# ---------------------------------------------------------------------------------------------------
def _limit_values(table, higher_is_regular_note: str = "") -> list[dict]:
    """Rows of a compliance table: the range of the parameter, the label and the score."""
    rows, lo = [], None
    for e in table:
        hi = e["max"]
        rng = (f"<= {hi:g}" if lo is None else f"> {lo:g}" if math.isinf(hi) else f"> {lo:g} and <= {hi:g}")
        rows.append({"label": e["label"], "score": e["score"], "range": rng})
        lo = hi
    return rows


def _shape_entries() -> list[dict]:
    from footprint_attributes import shape as fa_shape
    from footprint_attributes.runner import _NORMS_BY_NAME

    g = "Shape"
    out = []
    names = {"EC8": "Eurocode 8", "GNDTII": "GNDT Level II (Italy)", "ASCE7": "ASCE 7 (USA)", "NTC23": "NTC-23 (Mexico)",
             "CSCR2010": "CSCR 2010 (Costa Rica)"}
    for norm_name, norm in _NORMS_BY_NAME.items():
        for param in norm.parameters.values():
            col = param.column_name
            full = col if col.startswith(f"{norm_name}_") else f"{norm_name}_{col}"
            out.append(_entry(g, name=full, dtype="float", unit="dimensionless" if "Angle" not in col else "degrees",
                              description=f"{param.description}. Plan-irregularity parameter of {names.get(norm_name, norm_name)}.",
                              produced_by=f"{FA}.shape.{norm_name}.{param.name}",
                              also_produced_by=[f"{ED}.run_attributes (calls {FA}.run)"], derived_from=["geometry"],
                              notes=f"Request all columns of the code with `attributes=['{norm_name}']`. Footprints are projected "
                                    "to a metric CRS first.",
                              example=f"{full} = 0.12"))
            if param.limits is not None:
                rows = _limit_values(param.limits)
                out.append(_entry(g, name=f"compliance_{full}", dtype="float", unit="score", range="0 to 100",
                                  description=f"Score of `{full}` against the limit of {names.get(norm_name, norm_name)} "
                                  "(100 satisfies the code limit, 0 is the worst violation).",
                                  values=[_v(f"{r['label']} (score {r['score']})", f"`{full}` {r['range']}") for r in rows],
                                  produced_by=f"{FA}.shape.{norm_name} (config.{norm_name}_LIMITS, compliance_score)",
                                  also_produced_by=[f"{ED}.run_attributes (calls {FA}.run)"], derived_from=[full],
                                  notes="The label of each range is listed in the table; the column holds the numeric score "
                                        "(the table shows both).",
                                  example=f"compliance_{full} = 100"))
    code_independent = {
        "polsby_popper": ("Polsby-Popper compactness index 4 pi A / P^2: near 1 for compact (near-circular) shapes, lower for "
                          "elongated or irregular footprints. Courtyards are ignored.", "(0, 1]"),
        "convex_hull_irregularity": ("(hull area - footprint area) / footprint area: 0 for a convex shape, higher for deeper or "
                                     "larger setbacks. Interior holes are filled.", "0 or more"),
        "inertia_circle_ratio": ("Polar inertia of the circle with the same area divided by that of the footprint: 1 for a circle, "
                                 "lower for irregular shapes.", "(0, 1]"),
    }
    for name, (desc, rng) in code_independent.items():
        out.append(_entry(g, name=name, dtype="float", unit="dimensionless", range=rng, description=desc,
                          produced_by=f"{FA}.shape.{name}", also_produced_by=[f"{ED}.run_attributes (calls {FA}.run)"],
                          derived_from=["geometry"], example=f"{name} = 0.7"))
    for key, m in fa_shape.slenderness._methods.items():
        col = m.column_name
        out.append(_entry(g, name=col, dtype="float", unit="dimensionless", range="1 or more",
                          description=f"{m.description}: long side over short side of the plan.",
                          produced_by=f"{FA}.shape.slenderness.{key}", also_produced_by=[f"{ED}.run_attributes (calls {FA}.run)"],
                          derived_from=["geometry"], notes=f"`{key}` takes the sides from the " +
                          ("minimum bounding box" if key == "bbox" else "principal axes of inertia") + ".",
                          example=f"{col} = 1.8"))
        if m._compliance_limits is not None:
            rows = _limit_values(m._compliance_limits)
            out.append(_entry(g, name=f"compliance_EC8_{col}", dtype="float", unit="score", range="0 to 100",
                              description=f"Score of `{col}` against the Eurocode 8 plan slenderness limit.",
                              values=[_v(f"{r['label']} (score {r['score']})", f"`{col}` {r['range']}") for r in rows],
                              produced_by=f"{FA}.shape.slenderness.{key} (config.SLENDERNESS_LIMITS['EC8'])",
                              also_produced_by=[f"{ED}.run_attributes (calls {FA}.run)"], derived_from=[col],
                              example=f"compliance_EC8_{col} = 100"))
    return out


def _position_entries() -> list[dict]:
    from footprint_attributes.config import POSITION_DEFAULTS as P

    g = "Position"
    fa = f"{FA}.position"
    ep = [f"{ED}.run_attributes (calls {FA}.run)"]
    return [
        _entry(g, name="blockPosition", dtype="string", description="Position of the building in its urban block, from the walls it "
               "shares with neighbours (decreasing priority: torque, confined, corner, lateral, isolated).",
               values=[_v("isolated", "touches no neighbour"),
                       _v("lateral", f"touches neighbours on one side (resultant contact force above {P['minForce']})"),
                       _v("corner", f"touches on two perpendicular sides (weighted angle between forces above {P['minAngle']} rad, about 45 deg)"),
                       _v("confined", f"touches on two opposite sides (confinement ratio above {P['minConfinement']})"),
                       _v("torque", f"confined or corner building with high angular acceleration (above {P['minAngularAcc']}): "
                                    "potentially damaging torsional response")],
               produced_by=f"{fa}.block_position (position())", also_produced_by=ep,
               derived_from=["contact_force", "contact_confinementRatio", "contact_angularAcc", "contact_angle", "height"],
               notes=f"Walls closer than {P['buffer']} m count as shared (digitisation noise). The thresholds can be changed in "
                     "`footprint_attributes.config.POSITION_DEFAULTS`. Footprints need a height: missing heights are filled with the "
                     "median for this step only.",
               example="lateral"),
        _entry(g, name="contact_force", dtype="float", unit="dimensionless", range="0 or more",
               description="Magnitude of the resultant contact force of the neighbours' walls, normalised by the square root of the "
               "footprint area. A virtual unit pressure acts on every shared wall; force is proportional to wall length times height.",
               produced_by=f"{fa}.contact_forces_df", also_produced_by=ep, derived_from=["geometry", "height"],
               notes="0 for isolated buildings.", example="0.42"),
        _entry(g, name="contact_confinementRatio", dtype="float", unit="dimensionless", range="0 to 1",
               description="Share of the total wall force that is opposed by other wall forces: 0 for no opposed walls, 1 for two "
               "equal opposite walls.", produced_by=f"{fa}.contact_forces_df", also_produced_by=ep,
               derived_from=["geometry", "height"], example="0.35"),
        _entry(g, name="contact_angularAcc", dtype="float", unit="dimensionless", range="0 or more",
               description="Angular-acceleration proxy of the contact forces: momentum times area over the polar inertia I_z.",
               produced_by=f"{fa}.contact_forces_df", also_produced_by=ep, derived_from=["geometry", "height"], example="1.1"),
        _entry(g, name="contact_angle", dtype="float", unit="radians", range="0 or more",
               description="Force-weighted mean angle between the individual wall forces and the resultant.",
               produced_by=f"{fa}.contact_forces_df", also_produced_by=ep, derived_from=["geometry", "height"], example="0.6"),
        _entry(g, name="contact_height", dtype="float", unit="m",
               description="Height of the building used in the contact-force calculation (missing heights are replaced by the median).",
               produced_by=f"{fa}.position", also_produced_by=ep, derived_from=["height"],
               notes="Kept by footprint_attributes so a later call can undo the height scaling.", example="9.6"),
        _entry(g, name="bearing", dtype="float", unit="degrees clockwise from north", range="0 to 360",
               description="Direction of the building from the principal axes of inertia of the footprint.",
               produced_by=f"{FA}.direction.inertia", also_produced_by=ep, derived_from=["geometry"], example="87.5"),
        _entry(g, name="contact_resultant", dtype="float", unit="dimensionless", range="0 or more; empty without contacts",
               description="Magnitude of the net wall-contact force of buildings that touch another (the same vector as the arrows of the map).",
               produced_by=f"{ED}.thematic.force_attributes", also_produced_by=[f"{ED}.run_attributes (sizes=True)",
                                                                                  f"{FA}.position.contact_force_vectors (the vectors)"],
               derived_from=["geometry", "height"], example="3.2"),
        _entry(g, name="contact_resultant_dir", dtype="float", unit="degrees clockwise from north", range="0 to 360; empty without contacts",
               description="Bearing of the resultant wall-contact force, pointing towards the side where the neighbours touch the building "
               "(equal and opposite to the force they exert on it).",
               produced_by=f"{ED}.thematic.force_attributes", also_produced_by=[f"{ED}.run_attributes (sizes=True)"],
               derived_from=["geometry", "height"], example="90"),
    ]


def _sizes() -> list[dict]:
    g = "Sizes"
    pb = f"{ED}.thematic.size_attributes"
    ep = [f"{ED}.run_attributes (sizes=True)", f"{FA}.geometry.min_bounding_box (L1, L2)"]
    L = "metres"
    D = "degrees clockwise from north"
    items = [
        ("size_L1", L, "Long side of the minimum bounding box of the footprint."),
        ("size_L2", L, "Short side of the minimum bounding box."),
        ("size_a1", L, "Length of the main rectangle of the footprint along axis 1 (the setback-free body)."),
        ("size_a2", L, "Length of the main rectangle along axis 2."),
        ("size_b", L, "Width of the dominant setback, measured along its axis."),
        ("size_c", L, "Depth of the dominant setback, across its axis."),
        ("size_setback_ratio", "dimensionless", "`size_b` divided by the side of the bounding box it is measured along."),
        ("size_dir1", D, "Bearing of the long side (axis 1)."),
        ("size_dir2", D, "Bearing of the short side (axis 2)."),
        ("size_b_dir", D, "Bearing of the dominant setback width `b`."),
        ("size_c_dir", D, "Bearing of the dominant setback depth `c`."),
    ]
    return [_entry(g, name=n, dtype="float", unit=u, range="0 or more" if u != D else "0 to 360", description=d,
                   produced_by=pb, also_produced_by=ep, derived_from=["geometry"],
                   notes="The map draws L1, L2, a1, a2, b and c as arrows (Building sizes topic)." if n == "size_L1" else "",
                   example=f"{n} = 12.4") for n, u, d in items]


# ---------------------------------------------------------------------------------------------------
# Derived and map-only
# ---------------------------------------------------------------------------------------------------
def _derived_members() -> tuple[list[str], list[str]]:
    hc = [f"{s}_height" for s in HEIGHT_SOURCES]
    diffs = [f"diff_{a}_minus_{b}" for a, b in itertools.combinations(hc, 2)]
    ydiffs = [f"diff_year_{a}_minus_{b}" for a, b in itertools.combinations(YEAR_SOURCES, 2)]
    return diffs, ydiffs


def _derived() -> list[dict]:
    g = "Derived"
    diffs, ydiffs = _derived_members()
    dc = f"{ED}.thematic.derive_columns (added when the map is built)"
    return [
        _entry(g, pattern="diff_<a>_minus_<b>", dtype="float", unit="m", description="Difference in height between two sources, `a - b`, "
               "rounded to 2 decimals, for every pair of available `<source>_height` columns (better source first).",
               members=diffs, produced_by=dc, derived_from=["<a>", "<b>"],
               notes="Both names are full height columns, e.g. `diff_overture_height_minus_gba_height`. Empty where one source has no value.",
               example="diff_overture_height_minus_gba_height = 2.0"),
        _entry(g, name="height_source_range", dtype="float", unit="m", range="0 or more; empty with fewer than two sources",
               description="Largest minus smallest height among the available `<source>_height` columns: how much the sources disagree.",
               produced_by=dc, derived_from=["<source>_height"], example="4.5"),
        _entry(g, pattern="diff_year_<a>_minus_<b>", dtype="float", unit="years",
               description="Difference between two year sources, `a - b`. The sources are cadaster (`cadaster_year`), survey (`survey_year`), "
               "wsf (`first_construction_wsf`) and ghsl (`first_construction_ghsl`).",
               members=ydiffs, produced_by=dc, derived_from=list(YEAR_SOURCES.values()), example="diff_year_cadaster_minus_wsf = 5"),
        _entry(g, name="modification_span_years", dtype="float", unit="years",
               description="`last_modification_year - first_construction_year`: how long ago the building was last changed after it was built.",
               produced_by=dc, derived_from=["first_construction_year", "last_modification_year"], example="15"),
    ]


def _map_only() -> list[dict]:
    g = "Map-only"
    th = f"{ED}.thematic.arrow_columns"
    note = ("Hidden column used only by the interactive map: it is not saved in the GeoPackage and never shown in the popup. Each value is a "
            "flat list `[x1, y1, x2, y2, ...]` of segments in integer decimetres east/north of the centre of the building's bounding box.")
    items = [
        ("_arr_L1", "Arrow of the long plan dimension, through the centroid along the box axis."),
        ("_arr_L2", "Arrow of the short plan dimension."),
        ("_arr_a1", "Dimension line of the main rectangle along axis 1."),
        ("_arr_a2", "Dimension line of the main rectangle along axis 2."),
        ("_arr_b", "Dimension line of the dominant setback width, drawn at the setback itself."),
        ("_arr_c", "Dimension line of the dominant setback depth."),
        ("_arr_forces", "One arrow per touching wall, at the wall's midpoint; all arrows share one scale."),
        ("_arr_resultant", "The net contact force, at the building centroid, on the same scale as `_arr_forces`."),
    ]
    return [_entry(g, name=n, dtype="list of int", description=d, produced_by=th, derived_from=["geometry", "height"],
                   notes=note, example="[0, 0, 120, 0]") for n, d in items]


def _custom_height_family() -> dict:
    return _entry("Height", pattern="<prefix>_height (your own prefix)", dtype="float", unit="m", range="2 m or more",
                  description="A height column with a prefix of your own (for example `lidar_height`). It is used once you put it in "
                  "`height_priority`.", produced_by="your own layer (read by building_height.normalize_height_columns)",
                  notes="`height_source` is `user_survey` for an unknown prefix unless you map it with `source_names=`.",
                  example="lidar_height = 8.7")


def build_catalog() -> list[dict]:
    """Build the catalogue (reads the parameter registry of footprint_attributes)."""
    cat = [*_footprints(), *_heights(), *_years(), *_roof(), *_shape_entries(), *_position_entries(), *_sizes(), *_derived(),
           *_map_only()]
    return cat


CATALOG: list[dict] = build_catalog()

# ---------------------------------------------------------------------------------------------------
# Lookup
# ---------------------------------------------------------------------------------------------------
_RE_FAMILIES = [
    (re.compile(r"^diff_year_.+_minus_.+$"), "diff_year_<a>_minus_<b>"),
    (re.compile(r"^diff_.+_minus_.+$"), "diff_<a>_minus_<b>"),
    (re.compile(r"^_arr_.+$"), None),
    (re.compile(r"^roof_B[0-9A]+$"), "roof_<band>"),
    (re.compile(r"^[a-z0-9]+_first_construction_year$"), "<source>_first_construction_year"),
    (re.compile(r"^[a-z0-9]+_last_modification_year$"), "<source>_last_modification_year"),
    (re.compile(r"^change_.+$"), "change_* (change detection)"),
    (re.compile(r"^(wsf|ghsl)_.+$"), "wsf_* / ghsl_* diagnostics"),
    (re.compile(r"^[a-z0-9]+_n_floors$"), "<source>_n_floors"),
    (re.compile(r"^[a-z0-9]+_height$"), "<source>_height"),
]


def _index() -> dict[str, dict]:
    idx = {}
    for e in CATALOG:
        if e["name"]:
            idx[e["name"]] = e
        for m in e["members"]:
            idx.setdefault(m, e)
    return idx


_INDEX = _index()
_BY_PATTERN = {e["pattern"]: e for e in CATALOG if e["pattern"]}


def describe(column: str) -> dict[str, Any]:
    """The catalogue entry of ``column`` (a copy; for a member of a family its ``name`` is the column).

    Resolves exact columns and the members of every family: ``<source>_height`` / ``<source>_n_floors`` (also
    with a prefix of your own), ``diff_<a>_minus_<b>``, ``diff_year_<a>_minus_<b>``, ``roof_<band>``,
    ``_arr_*`` and ``change_*``.

    Raises:
        KeyError: The column is not part of the exposure database.
    """
    e = _INDEX.get(column)
    if e is None:
        for rx, pat in _RE_FAMILIES:
            if rx.match(column):
                e = _BY_PATTERN.get(pat) if pat else None
                if e is None and pat is None:
                    e = _INDEX.get("_arr_L1")
                if e is not None:
                    break
    if e is None:
        raise KeyError(f"{column!r} is not a known column of the exposure database (see columns.CATALOG)")
    out = {k: (list(v) if isinstance(v, list) else v) for k, v in e.items()}
    if e["pattern"] and not e["name"]:
        out["family"] = e["pattern"]
    out["name"] = column
    return out


def column_names() -> list[str]:
    """Every concrete column name of the catalogue (family members expanded), in catalogue order."""
    names = []
    for e in CATALOG:
        names.extend([e["name"]] if e["name"] else e["members"])
    return list(dict.fromkeys(names))


def columns_table() -> pd.DataFrame:
    """The catalogue as a DataFrame, one row per concrete column (families expanded)."""
    rows = []
    for name in column_names():
        d = describe(name)
        rows.append({"name": name, "group": d["group"], "dtype": d["dtype"], "unit": d["unit"], "range": d["range"],
                     "description": d["description"], "produced_by": d["produced_by"],
                     "also_produced_by": "; ".join(d["also_produced_by"]), "derived_from": ", ".join(d["derived_from"]),
                     "legacy_names": "; ".join(d["legacy_names"]), "family": d.get("family", "")})
    return pd.DataFrame(rows)


def to_json_data() -> dict:
    """Data of the docs widget: entries (without expanded copies) plus the list of concrete names."""
    entries = []
    for e in CATALOG:
        entries.append({k: e[k] for k in FIELDS})
    items = []
    for i, e in enumerate(CATALOG):
        for n in ([e["name"]] if e["name"] else e["members"]):
            items.append({"name": n, "entry": i})
    seen, uniq = set(), []
    for it in items:
        if it["name"] not in seen:
            seen.add(it["name"])
            uniq.append(it)
    return {"groups": GROUPS, "entries": entries, "columns": uniq}
