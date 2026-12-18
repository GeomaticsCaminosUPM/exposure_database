"""Catalogue of every column of the exposure database: what it is, its values, where it comes from.

:data:`CATALOG` is a list of dicts (one per column, or per family of columns); :func:`describe` finds the
entry of any column name, including the members of a family (``gba_height``, ``diff_a_minus_b``,
``rs_B11`` ...); :func:`columns_table` returns the catalogue as a DataFrame. The docs page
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

GROUPS = ["Footprints", "Height", "Year", "Structural system", "Quality", "Roof", "Shape", "Position", "Sizes", "Derived", "Map-only"]

#: Fields every entry has.
FIELDS = ["name", "pattern", "group", "dtype", "unit", "range", "description", "values", "produced_by",
          "also_produced_by", "derived_from", "legacy_names", "notes", "example", "members"]

FD, BH, BY, RM, FA, ED = ("footprint_downloaders", "building_height", "building_year", "roof_material",
                          "footprint_attributes", "exposure_database")


def camel(snake: str) -> str:
    """``overture_height`` -> ``overtureHeight`` (the name of a quantity inside a derived column)."""
    return re.sub(r"_([A-Za-z0-9])", lambda m: m.group(1).upper(), snake)


def diff_name(a: str, b: str, year: bool = False) -> str:
    """``diff_overtureHeightMinusGbaHeight`` (or ``diff_yearCadasterMinusWsf``) from two quantity names."""
    ca, cb = camel(a), camel(b)
    ca, cb = ca[:1].upper() + ca[1:], cb[:1].upper() + cb[1:]
    if year:
        return f"diff_year{ca}Minus{cb}"
    return f"diff_{camel(a)}Minus{cb}"


#: Sources whose value columns exist (name used in ``<source>_height``), best first.
HEIGHT_SOURCES = ["photo", "cadaster", "vantor", "survey", "overture", "osm", "gba", "microsoft"]
#: Sources that can give a floor count.
N_FLOORS_SOURCES = ["cadaster", "survey", "overture", "osm"]
#: Year sources compared by ``diff_year<A>Minus<B>`` (name -> column), as in ``exposure_database.thematic``.
YEAR_SOURCES = {"cadaster": "cadaster_year", "survey": "survey_year", "wsf": "wsf_firstConstructionYear",
                "ghsl": "ghsl_firstConstructionYear"}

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

#: Old (snake_case) name -> new name, the table of the naming convention. Families are handled by
#: :func:`legacy_to_new`.
LEGACY_RENAMES = {
    "source": "geometrySource", "geometry_source": "geometrySource", "height_source": "heightSource",
    "n_floors_source": "nFloorsSource", "height_column": "heightColumn", "n_floors_column": "nFloorsColumn",
    "n_floors": "nFloors", "year_source": "yearSource",
    "id_original": "id_original",
    "first_construction_year": "rs_firstConstructionYear", "last_modification_year": "rs_lastModificationYear",
    "first_construction_wsf": "wsf_firstConstructionYear", "first_construction_ghsl": "ghsl_firstConstructionYear",
    "first_construction_difference": "rs_firstConstructionDifference",
    "construction_date_agreement": "rs_constructionDateAgreement",
    "first_construction_consensus": "rs_firstConstructionConsensus",
    "survey_first_construction_year": "survey_firstConstructionYear",
    "survey_last_modification_year": "survey_lastModificationYear",
    "cadaster_first_construction_year": "cadaster_firstConstructionYear",
    "cadaster_last_modification_year": "cadaster_lastModificationYear",
    "wsf_sampling_method": "wsf_samplingMethod", "ghsl_sampling_method": "ghsl_samplingMethod",
    "ghsl_first_period": "ghsl_firstPeriod",
    "roof_material": "rs_roof", "roof_majority_fraction": "rs_roofShare", "roof_clay_ratio": "rs_clayRatio",
    "roof_ndbi": "rs_ndbi", "roof_spectral_flatness": "rs_spectralFlatness",
    "roof_majority_cluster": "rs_roofMajorityCluster", "roof_second_cluster": "rs_roofSecondCluster",
    "roof_second_fraction": "rs_roofSecondShare", "roof_majority_pixel_count": "rs_roofMajorityPixelCount",
    "roof_cluster_distance_mean": "rs_roofClusterDistanceMean", "roof_cluster_distance_margin": "rs_roofClusterDistanceMargin",
    "roof_shadow_dominated_flag": "rs_roofShadowDominated", "roof_total_pixel_count": "rs_roofTotalPixelCount",
    "roof_valid_pixel_count": "rs_roofValidPixelCount", "roof_nodata_fraction": "rs_roofNodataFraction",
    "roof_classification_status": "rs_roofClassificationStatus", "roof_building_id": "rs_roofBuildingId",
    "polsby_popper": "polsbyPopper", "convex_hull_irregularity": "convexHullIrregularity",
    "inertia_circle_ratio": "inertiaCircleRatio", "slenderness_bbox": "slendernessBbox",
    "slenderness_inertia": "slendernessInertia",
    "size_L1": "sizeL1", "size_L2": "sizeL2", "size_a1": "sizeA1", "size_a2": "sizeA2", "size_b": "sizeB", "size_c": "sizeC",
    "size_setback_ratio": "sizeSetbackRatio", "size_dir1": "sizeDir1", "size_dir2": "sizeDir2", "size_b_dir": "sizeBDir",
    "size_c_dir": "sizeCDir", "contact_force": "contactForce", "contact_confinementRatio": "contactConfinementRatio",
    "contact_angularAcc": "contactAngularAcc", "contact_angle": "contactAngle", "contact_height": "contactHeight",
    "contact_resultant": "contactResultant", "contact_resultant_dir": "contactResultantDir",
    "height_source_range": "heightSourceRange", "modification_span_years": "modificationSpanYears",
    "changed_pixel_fraction": "rs_changedPixelFraction", "first_observation_year": "rs_firstObservationYear",
    "last_observation_year": "rs_lastObservationYear",
}


def legacy_to_new(column: str) -> str | None:
    """The new name of an old snake_case column of the exposure database, or None if it is not a legacy name.

    Covers the explicit table :data:`LEGACY_RENAMES` and the families: ``<prefix>_n_floors``,
    ``roof_<band>``, ``change_*``, ``diff_<a>_minus_<b>`` and ``diff_year_<a>_minus_<b>``.
    """
    if column in LEGACY_RENAMES and LEGACY_RENAMES[column] != column:
        return LEGACY_RENAMES[column]
    m = re.fullmatch(r"([a-z0-9]+)_n_floors", column)
    if m:
        return f"{m.group(1)}_nFloors"
    m = re.fullmatch(r"roof_(B[0-9A]+)", column)
    if m:
        return f"rs_{m.group(1)}"
    m = re.fullmatch(r"change_(.+)", column)
    if m:
        return "rs_change" + camel("_" + m.group(1))
    m = re.fullmatch(r"diff_year_(.+)_minus_(.+)", column)
    if m:
        return diff_name(m.group(1), m.group(2), year=True)
    m = re.fullmatch(r"diff_(.+)_minus_(.+)", column)
    if m:
        return diff_name(m.group(1), m.group(2))
    return None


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
        _entry(g, name="geometrySource", dtype="string", description="Where the footprint polygon of this building comes from.",
               values=[
                   _v("cadaster", "downloaded from the cadaster"),
                   _v("overture", "downloaded from Overture Maps"),
                   _v("osm", "downloaded from OpenStreetMap (the regional file, not the Overpass API)"),
                   _v("vantor", "your Vantor layer (`vantor=` argument)"),
                   _v("gba", "downloaded from the Global Building Atlas"),
                   _v("microsoft", "downloaded from the Microsoft building footprints"),
                   _v("user_survey", "your own layer that has no source column of its own (`user_source=` renames it)"),
                   _v("(your own values)", "if your layer has a `geometrySource` (or old `source`) column its values are kept, "
                                          "so a layer can mix several sources"),
               ],
               produced_by=f"{FD}.download_footprints / load_user_footprints (schema.standardize)",
               legacy_names=["source", "geometry_source"],
               notes="Footprints are merged without overlaps in the priority order of `sources` (default cadaster, overture, osm, "
                     "vantor, gba, microsoft); your own layer ranks above every download and, on its own, nothing is downloaded "
                     "unless you pass `sources=[...]` (see `fill_gaps`). The old column `source` held `user` for your own footprints.",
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
        PRIORITY, N_FLOORS_PRIORITY = [f"{s}_height" for s in HEIGHT_SOURCES], [f"{s}_nFloors" for s in N_FLOORS_SOURCES]
    prio = ", ".join(PRIORITY)
    nprio = ", ".join(N_FLOORS_PRIORITY)
    bh = f"{BH}.consolidate_heights"
    wrap = [f"{ED}.run_height (wraps it)"]
    return [
        _entry(g, pattern="<source>_height", dtype="float", unit="m", range="2 m or more (smaller values are invalid)",
               description="Height of the building given by one source. Every source keeps its own column so that sources "
               "can be compared; `height` is chosen among them.",
               members=[f"{s}_height" for s in HEIGHT_SOURCES],
               produced_by=f"{FD}.download_footprints(attributes=True) (raw attribute columns of the sources; also the value columns "
                           "of your own layer)",
               also_produced_by=[f"{BH}.complete_heights (adds `gba_height` and `microsoft_height` for buildings that lack a "
                                 "better height)",
                                 f"{ED}.run_height (calls {BH})"],
               legacy_names=["drone_height, pointcloud_height, lidar_height -> photo_height",
                             "catastro_height, cadastre_height, cadastral_height -> cadaster_height",
                             "field_height -> survey_height"],
               notes="Prefixes: `photo` (photogrammetry), `cadaster`, `vantor`, `survey` (field survey), `overture`, `osm`, `gba`, "
                     "`microsoft`. A prefix of your own (`lidar_height`) is appended after the listed ones with a warning, or ranked "
                     "where you list it in `height_priority`. The bare names `height` and `num_floors` are ambiguous and are never "
                     f"guessed: use `column_map={{'height': 'survey_height'}}`. Default `height_priority`: {prio}.",
               example="gba_height = 11.4"),
        _entry(g, pattern="<source>_nFloors", dtype="float", unit="floors", range="1 or more (smaller values are invalid)",
               description="Count of floors given by one source.",
               members=[f"{s}_nFloors" for s in N_FLOORS_SOURCES],
               produced_by=f"{FD}.download_footprints(attributes=True) (raw attribute columns of the sources; also the value "
                           "columns of your own layer)",
               also_produced_by=[f"{ED}.run_height / {BH}.normalize_height_columns (renames legacy names)"],
               legacy_names=["<source>_n_floors (every prefix)", "overture_num_floors -> overture_nFloors",
                             "osm_levels -> osm_nFloors",
                             "catastro_n_floors, cadastre_n_floors, cadastral_n_floors -> cadaster_nFloors",
                             "field_n_floors -> survey_nFloors"],
               notes=f"A column listed in `n_floors_priority` is a count of floors, not metres. Default `n_floors_priority`: {nprio}.",
               example="survey_nFloors = 4"),
        _entry(g, pattern="<prefix>_height (your own prefix)", dtype="float", unit="m", range="2 m or more",
               members=["lidar_height"],
               description="A height column with a prefix of your own (for example `lidar_height`). The code never guesses its rank: "
               "it is appended after the listed columns with one warning, or ranked where you list it in `height_priority`.",
               produced_by=f"{BH}.normalize_height_columns (reads the column of your own layer)",
               notes="`heightSource` is `user_survey` for an unknown prefix unless you map it with `source_names=`.",
               example="lidar_height = 8.7"),
        _entry(g, name="height", dtype="float", unit="m", range="2 m or more",
               description="Final height of the building: the first valid column of `height_priority`. A floor count that ranks "
               "there is multiplied by the floor height.",
               produced_by=bh, also_produced_by=wrap,
               derived_from=["<source>_height", "<source>_nFloors"],
               notes="The floor height is 2.9 m, or the median `height / nFloors` of at least 50 buildings with a trusted floor "
                     "count (cadaster, survey, Overture, OSM) and a trusted height (photo, cadaster, vantor, survey, Overture, OSM; "
                     "never GBA or Microsoft). The value used is in `gdf.attrs['floor_height']` (with `floor_height_source` = user, "
                     "median or default, and `floor_height_n`).",
               example="9.6"),
        _entry(g, name="heightSource", dtype="string", description="NAME of the source that gave `height`.",
               values=SOURCE_NAME_VALUES, produced_by=bh, also_produced_by=wrap,
               derived_from=["heightColumn"],
               notes="The default map is photo->photo, cadaster->cadaster, vantor->vantor, survey->user_survey, overture->overture, "
                     "osm->osm, gba->gba, microsoft->microsoft. A custom prefix gives `user_survey` unless you pass "
                     "`source_names=`. The exact column is in `heightColumn`. Empty where no height is known.",
               legacy_names=["height_source (it held the column name, e.g. `gba_height`; that is now `heightColumn`)"],
               example="gba"),
        _entry(g, name="heightColumn", dtype="string", description="Column that gave `height` (the winner of `height_priority`).",
               values=[_v("<source>_height", "a height column, e.g. `gba_height`"),
                       _v("<source>_nFloors", "a floor-count column that ranks in `height_priority`; its value was multiplied "
                                              "by the floor height")],
               produced_by=bh, also_produced_by=wrap,
               notes="Use `heightSource` for the name of the source and this column for the exact column.",
               legacy_names=["height_column"], example="gba_height"),
        _entry(g, name="nFloors", dtype="Int64", unit="floors", range="1 or more",
               description="Final count of floors: the first valid count of `n_floors_priority`, else `round(height / floor height)` "
               "(at least 1).",
               produced_by=bh, also_produced_by=wrap,
               derived_from=["<source>_nFloors", "height"], legacy_names=["n_floors"], example="3"),
        _entry(g, name="nFloorsSource", dtype="string", description="NAME of the source that gave `nFloors`.",
               values=[*SOURCE_NAME_VALUES,
                       _v("height", "the count was not given by any source: it is `round(height / floor height)`")],
               produced_by=bh, also_produced_by=wrap,
               derived_from=["nFloorsColumn"], legacy_names=["n_floors_source (it held the column name)"],
               example="cadaster"),
        _entry(g, name="nFloorsColumn", dtype="string", description="Column that gave `nFloors`, or `height` when it was derived "
               "from the height.",
               values=[_v("<source>_nFloors", "a floor-count column, e.g. `cadaster_nFloors`"),
                       _v("height", "derived from `height`")],
               produced_by=bh, also_produced_by=wrap, legacy_names=["n_floors_column"], example="cadaster_nFloors"),
    ]


def _years() -> list[dict]:
    g = "Year"
    try:
        from building_year.pipeline_urbanization import _AGREEMENT_MODERATE_MAX_DIFF as MOD
        from building_year.pipeline_urbanization import _AGREEMENT_STRONG_MAX_DIFF as STR
    except Exception:  # pragma: no cover
        STR, MOD = 5, 10
    py = f"{BY}.assign_years (compose_years)"
    run = f"{ED}.run_year (calls {BY}.assign_years)"
    urb = f"{BY}.pipeline_urbanization"
    chg = f"{BY}.pipeline_changes"
    return [
        _entry(g, name="year", dtype="float", unit="year", range="calendar year; empty if unknown",
               description="Final year of the building: the more recent of its first construction and last modification year, taken "
               "from the best tier that has data: cadaster, then your survey, then remote sensing.",
               produced_by=py, also_produced_by=[run],
               derived_from=["cadaster_year", "survey_year", "rs_firstConstructionYear", "rs_lastModificationYear"],
               notes="The tier that was used is in `yearSource`.", example="2004"),
        _entry(g, name="yearSource", dtype="string", description="Which tier of data gave `year`.",
               values=[_v("cadaster", "the cadaster year (best)"), _v("survey", "your field-survey year"),
                       _v("remote_sensing", "estimated from satellite data (WSF Evolution, GHSL, change detection)"),
                       _v("none", "no year is known")],
               produced_by=py, also_produced_by=[run], legacy_names=["year_source"], example="remote_sensing"),
        _entry(g, name="rs_firstConstructionYear", dtype="float", unit="year", range="calendar year; empty if unknown",
               description="Remote-sensing estimate of the year the building was first built: the WSF Evolution year, falling back to "
               "the first GHSL epoch.",
               produced_by=py, also_produced_by=[run, f"{urb} (the raw estimate)"],
               derived_from=["wsf_firstConstructionYear", "ghsl_firstConstructionYear"],
               legacy_names=["first_construction_year"],
               notes="Only remote-sensing values: it is empty where a cadaster or survey year decided (see `yearSource`).",
               example="1987"),
        _entry(g, name="rs_lastModificationYear", dtype="float", unit="year", range="calendar year; empty if unknown",
               description="Remote-sensing estimate of the last modification: the year of the change detected from Landsat and "
               "Sentinel-2 time series. A value not after the construction year is dropped as inconsistent.",
               produced_by=py, also_produced_by=[run], derived_from=["rs_changeYear", "rs_changeDetected"],
               legacy_names=["last_modification_year"],
               notes="Only remote-sensing values: empty where a cadaster or survey year decided.", example="2004"),
        _entry(g, name="cadaster_year", dtype="float", unit="year", range="calendar year",
               description="Year of construction given by the cadaster.",
               produced_by=f"{FD}.download_footprints(attributes=True) (value column of the footprints)",
               also_produced_by=[f"{ED}.run_year / {BY} (reads it, keeps it in the output)"],
               legacy_names=["catastro_year, cadastre_year, cadastral_year"], example="1975"),
        _entry(g, name="survey_year", dtype="float", unit="year", range="calendar year",
               description="Year of construction from your own field survey.",
               produced_by=f"{FD}.load_user_footprints (value column of your own layer)",
               also_produced_by=[f"{ED}.run_year / {BY} (reads it, keeps it in the output)"], example="1990"),
        _entry(g, pattern="<source>_firstConstructionYear", dtype="float", unit="year", range="calendar year",
               description="First-construction year given by the cadaster or by your survey (takes precedence over `<source>_year`).",
               members=["cadaster_firstConstructionYear", "survey_firstConstructionYear"],
               produced_by=f"{FD}.load_user_footprints (value column of your own layer or of the cadaster)",
               also_produced_by=[f"{BY}.compose_years (reads it)"],
               legacy_names=["<source>_first_construction_year"], example="cadaster_firstConstructionYear = 1975"),
        _entry(g, pattern="<source>_lastModificationYear", dtype="float", unit="year", range="calendar year",
               description="Last-modification year given by the cadaster or by your survey.",
               members=["cadaster_lastModificationYear", "survey_lastModificationYear"],
               produced_by=f"{FD}.load_user_footprints (value column of your own layer or of the cadaster)",
               also_produced_by=[f"{BY}.compose_years (reads it)"],
               legacy_names=["<source>_last_modification_year"], example="survey_lastModificationYear = 2010"),
        _entry(g, name="wsf_firstConstructionYear", dtype="float", unit="year", range="calendar year",
               description="First year the building location appears as built in the World Settlement Footprint (WSF) Evolution raster.",
               produced_by=urb, also_produced_by=[run], legacy_names=["first_construction_wsf"], example="1992"),
        _entry(g, name="ghsl_firstConstructionYear", dtype="float", unit="year", range="calendar year (epoch)",
               description="First epoch in which the Global Human Settlement Layer (GHSL) shows the building location as built.",
               produced_by=urb, also_produced_by=[run], legacy_names=["first_construction_ghsl"], example="1990"),
        _entry(g, name="rs_firstConstructionDifference", dtype="float", unit="years", range="0 or more; empty if one source is missing",
               description="Absolute difference in years between `wsf_firstConstructionYear` and `ghsl_firstConstructionYear`.",
               produced_by=urb, also_produced_by=[run],
               derived_from=["wsf_firstConstructionYear", "ghsl_firstConstructionYear"],
               legacy_names=["first_construction_difference"], example="3"),
        _entry(g, name="rs_constructionDateAgreement", dtype="string",
               description="How well WSF and GHSL agree on the first-construction year.",
               values=[_v("strong", f"the two years differ by at most {STR} years"),
                       _v("moderate", f"they differ by more than {STR} and at most {MOD} years"),
                       _v("weak", f"they differ by more than {MOD} years"),
                       _v("unavailable", "one of the two sources has no value")],
               produced_by=urb, also_produced_by=[run], derived_from=["rs_firstConstructionDifference"],
               legacy_names=["construction_date_agreement"], example="strong"),
        _entry(g, name="rs_firstConstructionConsensus", dtype="float", unit="year", range="calendar year",
               description=f"Earlier of the WSF and GHSL years when they agree strongly or moderately (difference of at most {MOD} years).",
               produced_by=urb, derived_from=["wsf_firstConstructionYear", "ghsl_firstConstructionYear"],
               legacy_names=["first_construction_consensus"],
               notes="A diagnostic of building_year; `exposure_database.run_year` does not keep it.", example="1990"),
        _entry(g, pattern="wsf_* / ghsl_* diagnostics", dtype="mixed", description="Diagnostics of the WSF and GHSL sampling: validity flag "
               "and sampling method of each raster, and the GHSL epoch.",
               members=["wsf_valid", "wsf_samplingMethod", "ghsl_firstPeriod", "ghsl_valid", "ghsl_samplingMethod"],
               produced_by=urb, legacy_names=["wsf_sampling_method", "ghsl_sampling_method", "ghsl_first_period"],
               notes="Not kept by `exposure_database.run_year`; available when you call building_year directly."),
        _entry(g, pattern="rs_change* (change detection)", dtype="mixed", description="Change detection from Landsat and Sentinel-2 time "
               "series: whether a building changed, in which year, how sure it is and the probable type of change.",
               members=["rs_changeDetected", "rs_changeYear", "rs_changeYears", "rs_changeYearStatus", "rs_changeIntervalStart",
                        "rs_changeIntervalEnd", "rs_changeYearUncertainty", "rs_changeConfidence", "rs_changeTypeProbable",
                        "rs_changedPixelFraction", "rs_firstObservationYear", "rs_lastObservationYear"],
               produced_by=chg,
               also_produced_by=[f"{BY}.compose_years (reads `rs_changeDetected` and `rs_changeYear` to set `rs_lastModificationYear`)"],
               legacy_names=["change_* -> rs_change*", "changed_pixel_fraction", "first_observation_year", "last_observation_year"],
               notes="`rs_changeYears` is the list of all candidate years. These columns feed `rs_lastModificationYear`; "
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
        from roof_material.config import ZonalAssignmentConfig
        minfrac = ZonalAssignmentConfig().minimum_majority_fraction
    except Exception:  # pragma: no cover
        minfrac = 0.5
    zon = f"{RM}.zonal_assignment"
    ep = [f"{ED}.roof_finish (returns it; the clustering internals only with `keep_internal=True`)"]
    sp = f"{RM}.compute_roof_spectra"
    entries = [
        _entry(g, name="rs_roof", dtype="string", description="Roof material of the building: the class of the majority of its "
               "roof pixels after K-means clustering of the fused Sentinel-2 / orthophoto imagery.",
               values=[_v("dark_shadow", "dark pixels, mostly shadow or very dark surfaces"),
                       _v("metalic", "metal roofs (the spelling in the data is `metalic`; the aliases `metallic` and `metal` are accepted as input)"),
                       _v("light_concrete", "bright concrete or cement roofs (alias `bright_concrete`)"),
                       _v("asphalt", "asphalt / bituminous roofs"),
                       _v("cluster_<n>", "the cluster has no label (no mapping was given)")],
               produced_by=zon, also_produced_by=ep, derived_from=["rs_roofMajorityCluster"], legacy_names=["roof_material"],
               notes="The four K-means clusters are matched to labels on a map (`ed.roof_match`) or by the brightness suggestion "
                     "(dark_shadow < asphalt < light_concrete < metalic). It is empty when the roof has too few valid pixels; "
                     "a low `rs_roofShare` marks a mixed roof.",
               example="light_concrete"),
        _entry(g, name="rs_roofShare", dtype="float", range="0 to 1",
               description="Share of the valid roof pixels that belong to the assigned class (the majority cluster). Empty when the "
               "building is unclassified; low values mark mixed roofs.",
               produced_by=zon, also_produced_by=ep, derived_from=["rs_roofMajorityPixelCount", "rs_roofValidPixelCount"],
               legacy_names=["roof_majority_fraction"],
               notes=f"In roof_material, below {minfrac} (`zonal_assignment.minimum_majority_fraction`) the status is `low_dominance`.",
               example="0.83"),
        _entry(g, name="rs_clayRatio", dtype="float", range="0 or more",
               description="Median over the roof pixels of the per-pixel B11 / B12 (about 1.61 and 2.19 micrometres, surface reflectance; "
               "pixels with B11 or B12 below 0.03 are ignored). About 1 for flat spectra (metal, asphalt) and above about 1.15 where the "
               "2.2 micrometre absorption of fired clay, cement and concrete shows. A ratio of two shortwave-infrared "
               "bands does not follow paint colour, sun angle or shade. Clay-mineral band ratio of Sabins (1999), Ore Geology Reviews 14, 157-183.",
               produced_by=sp, also_produced_by=ep, derived_from=["B11", "B12"], legacy_names=["roof_clay_ratio"],
               notes="Weaknesses: very wet roofs raise the ratio a little, and 10 to 20 m pixels mix roof and street.",
               example="1.2"),
        _entry(g, name="rs_ndbi", dtype="float", range="-1 to 1",
               description="Median over the roof pixels of the per-pixel (B11 - B08) / (B11 + B08), SWIR1 and near infrared, surface "
               "reflectance. Normalized Difference Built-up Index of Zha, Gu and Wang (2003), Int. J. Remote Sensing 24(3), 583-594. "
               "Higher for dry mineral surfaces, lower for vegetation and dark bitumen. A normalized difference does not follow a common "
               "brightness factor such as shade.",
               produced_by=sp, also_produced_by=ep, derived_from=["B08", "B11"], legacy_names=["roof_ndbi"],
               notes="Weaknesses: B08 is high for any vegetation in the pixel and B11 drops with moisture, so green and wet roofs read lower.",
               example="0.3"),
        _entry(g, name="rs_spectralFlatness", dtype="float", range="0 or more",
               description="Median over the roof pixels of the standard deviation of the 11 Sentinel-2 band reflectances divided by their "
               "mean (a coefficient of variation over the bands, not the Wiener entropy). 0 for a flat spectrum, larger for a sloped one. "
               "A common brightness factor cancels.",
               produced_by=sp, also_produced_by=ep, derived_from=["B02", "B03", "B04", "B05", "B06", "B07", "B08", "B8A", "B09", "B11", "B12"],
               legacy_names=["roof_spectral_flatness"],
               notes="Weakness: it includes the visible bands, so paint colour enters it.",
               example="0.4"),
        # clustering internals: roof_material package only
        _entry(g, name="rs_roofMajorityCluster", dtype="int", description="Id (0 to 3) of the K-means cluster that has most of the roof pixels.",
               range="0 to 3", produced_by=zon, legacy_names=["roof_majority_cluster"], example="2"),
        _entry(g, name="rs_roofMajorityPixelCount", dtype="int", unit="pixels", range="0 or more",
               description="Number of valid roof pixels in the majority cluster.", produced_by=zon,
               legacy_names=["roof_majority_pixel_count"], example="42"),
        _entry(g, name="rs_roofSecondCluster", dtype="int", range="0 to 3; empty if there is no second cluster",
               description="Id of the second most frequent K-means cluster.", produced_by=zon,
               legacy_names=["roof_second_cluster"], example="1"),
        _entry(g, name="rs_roofSecondShare", dtype="float", range="0 to 1",
               description="Share of the valid roof pixels in the second cluster.", produced_by=zon,
               legacy_names=["roof_second_fraction"], example="0.12"),
        _entry(g, name="rs_roofValidPixelCount", dtype="int", unit="pixels", range="0 or more",
               description="Roof pixels with valid data (not no-data, not masked).", produced_by=zon,
               legacy_names=["roof_valid_pixel_count"], example="50"),
        _entry(g, name="rs_roofTotalPixelCount", dtype="int", unit="pixels", range="0 or more",
               description="All pixels inside the footprint.", produced_by=zon, legacy_names=["roof_total_pixel_count"], example="64"),
        _entry(g, name="rs_roofNodataFraction", dtype="float", range="0 to 1",
               description="Share of the footprint pixels without valid data.", produced_by=zon,
               derived_from=["rs_roofValidPixelCount", "rs_roofTotalPixelCount"], legacy_names=["roof_nodata_fraction"],
               example="0.22"),
        _entry(g, name="rs_roofClusterDistanceMean", dtype="float", description="Mean distance of the roof pixels to the centroid of the "
               "majority cluster, in the fused feature space (smaller is a cleaner match).", range="0 or more",
               produced_by=zon, legacy_names=["roof_cluster_distance_mean"], example="0.31"),
        _entry(g, name="rs_roofClusterDistanceMargin", dtype="float", range="0 or more",
               description="Mean difference between the distance to the second-nearest and to the nearest cluster centroid "
               "(larger means the pixels are clearly in one cluster).", produced_by=zon,
               legacy_names=["roof_cluster_distance_margin"], example="0.18"),
        _entry(g, name="rs_roofShadowDominated", dtype="bool", description="True when the roof material is `dark_shadow`.",
               values=[_v("True", "the majority class is dark_shadow: the material may be hidden by shadow"),
                       _v("False", "any other class")],
               produced_by=zon, derived_from=["rs_roof"], legacy_names=["roof_shadow_dominated_flag"], example="False"),
        _entry(g, name="rs_roofClassificationStatus", dtype="string", description="Quality flag of the roof classification of the building.",
               values=[_v(st[0], f"the majority cluster holds at least {minfrac} of the valid pixels and a cluster mapping exists"),
                       _v(st[1], f"the majority cluster holds less than {minfrac} of the valid pixels"),
                       _v(st[2], "not enough valid pixels to classify"),
                       _v(st[3], "no cluster-to-label mapping was given")],
               produced_by=zon, derived_from=["rs_roofShare"], legacy_names=["roof_classification_status"], example="classified"),
        _entry(g, name="rs_roofBuildingId", dtype="int", description="Integer id roof_material used internally for the building "
               "(1..n in footprint order).", produced_by=f"{RM}.finish", legacy_names=["roof_building_id"],
               notes="roof_material needs integer ids; exposure_database maps them back to `id`.", example="12"),
    ]
    internal = {"rs_roofMajorityCluster", "rs_roofSecondCluster", "rs_roofSecondShare", "rs_roofMajorityPixelCount",
                "rs_roofClusterDistanceMean", "rs_roofClusterDistanceMargin", "rs_roofShadowDominated",
                "rs_roofTotalPixelCount", "rs_roofValidPixelCount", "rs_roofNodataFraction", "rs_roofClassificationStatus",
                "rs_roofBuildingId"}
    for e in entries:
        if e["name"] in internal:
            e["produced_by"] = f"{zon} (roof_material package only)" if e["name"] != "rs_roofBuildingId" else f"{RM}.finish (roof_material package only)"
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
def legacy_name(new: str) -> str:
    """The old snake_case spelling of a camelCase column (``polsbyPopper`` -> ``polsby_popper``)."""
    return re.sub(r"(?<!^)([A-Z])", lambda m: "_" + m.group(1).lower(), new)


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
            is_h = full == "NTC23_heightSlenderness"
            out.append(_entry(g, name=full, dtype="float", unit="dimensionless" if "Angle" not in col else "degrees",
                              description=(
                                  "Building height divided by B = max(a1, a2), the larger of the two main-shape widths "
                                  "(the same a1, a2 as `sizeA1` / `sizeA2`). NTC 2023 §9.3.6 aspect ratio, limit 2.5."
                                  if is_h else
                                  f"{param.description}. Plan-irregularity parameter of {names.get(norm_name, norm_name)}."),
                              produced_by=f"{FA}.shape.{norm_name}.{param.name}",
                              also_produced_by=[f"{ED}.run_attributes (calls {FA}.run)"],
                              derived_from=["height", "geometry"] if is_h else ["geometry"],
                              notes=(
                                  "NTC 2023 §9.3.6 defines B as the smallest plan dimension of the structural system. That is "
                                  "the main-shape width, B = max(a1, a2). Fallback: where a1 / a2 are undefined, B is the short side L2 "
                                  "of the minimum bounding rectangle. Needs a height column; skipped without one."
                                  if is_h else
                                  f"Request all columns of the code with `attributes=['{norm_name}']`. Footprints are projected "
                                  "to a metric CRS first."),
                              example=f"{full} = {'2.4' if is_h else '0.12'}"))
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
        "polsbyPopper": ("Polsby-Popper compactness index 4 pi A / P^2: near 1 for compact (near-circular) shapes, lower for "
                          "elongated or irregular footprints. Courtyards are ignored.", "(0, 1]"),
        "convexHullIrregularity": ("(hull area - footprint area) / footprint area: 0 for a convex shape, higher for deeper or "
                                     "larger setbacks. Interior holes are filled.", "0 or more"),
        "inertiaCircleRatio": ("Polar inertia of the circle with the same area divided by that of the footprint: 1 for a circle, "
                                 "lower for irregular shapes.", "(0, 1]"),
    }
    for name, (desc, rng) in code_independent.items():
        out.append(_entry(g, name=name, dtype="float", unit="dimensionless", range=rng, description=desc,
                          produced_by=f"{FA}.shape.{name}", also_produced_by=[f"{ED}.run_attributes (calls {FA}.run)"],
                          derived_from=["geometry"], legacy_names=[legacy_name(name)], example=f"{name} = 0.7"))
    for key, m in fa_shape.slenderness._methods.items():
        col = m.column_name
        out.append(_entry(g, name=col, dtype="float", unit="dimensionless", range="1 or more",
                          description=f"{m.description}: long side over short side of the plan.",
                          produced_by=f"{FA}.shape.slenderness.{key}", also_produced_by=[f"{ED}.run_attributes (calls {FA}.run)"],
                          derived_from=["geometry"], legacy_names=[legacy_name(col)],
                          notes=f"`{key}` takes the sides from the " +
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
               derived_from=["contactForce", "contactConfinementRatio", "contactAngularAcc", "contactAngle", "height"],
               notes=f"Walls closer than {P['buffer']} m count as shared (digitisation noise). The thresholds can be changed in "
                     "`footprint_attributes.config.POSITION_DEFAULTS`. Footprints need a height: missing heights are filled with the "
                     "median for this step only.",
               example="lateral"),
        _entry(g, name="contactForce", dtype="float", unit="dimensionless", range="0 or more",
               description="Magnitude of the resultant contact force of the neighbours' walls, normalised by the square root of the "
               "footprint area. A virtual unit pressure acts on every shared wall; force is proportional to wall length times height.",
               produced_by=f"{fa}.contactForces_df", also_produced_by=ep, derived_from=["geometry", "height"],
               notes="0 for isolated buildings.", example="0.42"),
        _entry(g, name="contactConfinementRatio", dtype="float", unit="dimensionless", range="0 to 1",
               description="Share of the total wall force that is opposed by other wall forces: 0 for no opposed walls, 1 for two "
               "equal opposite walls.", produced_by=f"{fa}.contactForces_df", also_produced_by=ep,
               derived_from=["geometry", "height"], example="0.35"),
        _entry(g, name="contactAngularAcc", dtype="float", unit="dimensionless", range="0 or more",
               description="Angular-acceleration proxy of the contact forces: momentum times area over the polar inertia I_z.",
               produced_by=f"{fa}.contactForces_df", also_produced_by=ep, derived_from=["geometry", "height"], example="1.1"),
        _entry(g, name="contactAngle", dtype="float", unit="radians", range="0 or more",
               description="Force-weighted mean angle between the individual wall forces and the resultant.",
               produced_by=f"{fa}.contactForces_df", also_produced_by=ep, derived_from=["geometry", "height"], example="0.6"),
        _entry(g, name="contactHeight", dtype="float", unit="m",
               description="Height of the building used in the contact-force calculation (missing heights are replaced by the median).",
               produced_by=f"{fa}.position", also_produced_by=ep, derived_from=["height"],
               notes="Kept by footprint_attributes so a later call can undo the height scaling.", example="9.6"),
        _entry(g, name="bearing", dtype="float", unit="degrees clockwise from north", range="0 to 360",
               description="Direction of the building from the principal axes of inertia of the footprint.",
               produced_by=f"{FA}.direction.inertia", also_produced_by=ep, derived_from=["geometry"], example="87.5"),
        _entry(g, name="contactResultant", dtype="float", unit="dimensionless", range="0 or more; empty without contacts",
               description="Magnitude of the net wall-contact force of buildings that touch another (the same vector as the arrows of the map).",
               produced_by=f"{ED}.thematic.force_attributes", also_produced_by=[f"{ED}.run_attributes (sizes=True)",
                                                                                  f"{FA}.position.contactForce_vectors (the vectors)"],
               derived_from=["geometry", "height"], example="3.2"),
        _entry(g, name="contactResultantDir", dtype="float", unit="degrees clockwise from north", range="0 to 360; empty without contacts",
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
        ("sizeL1", L, "Long side of the minimum bounding box of the footprint."),
        ("sizeL2", L, "Short side of the minimum bounding box."),
        ("sizeA1", L, "Length of the main rectangle of the footprint along axis 1 (the setback-free body)."),
        ("sizeA2", L, "Length of the main rectangle along axis 2."),
        ("sizeB", L, "Width of the dominant setback, measured along its axis."),
        ("sizeC", L, "Depth of the dominant setback, across its axis."),
        ("sizeSetbackRatio", "dimensionless", "`sizeB` divided by the side of the bounding box it is measured along."),
        ("sizeDir1", D, "Bearing of the long side (axis 1)."),
        ("sizeDir2", D, "Bearing of the short side (axis 2)."),
        ("sizeBDir", D, "Bearing of the dominant setback width `b`."),
        ("sizeCDir", D, "Bearing of the dominant setback depth `c`."),
    ]
    return [_entry(g, name=n, dtype="float", unit=u, range="0 or more" if u != D else "0 to 360", description=d,
                   produced_by=pb, also_produced_by=ep, derived_from=["geometry"],
                   notes="The map draws L1, L2, a1, a2, b and c as arrows (Building sizes topic)." if n == "sizeL1" else "",
                   example=f"{n} = 12.4") for n, u, d in items]


# ---------------------------------------------------------------------------------------------------
# Derived and map-only
# ---------------------------------------------------------------------------------------------------
def _derived_members() -> tuple[list[str], list[str]]:
    hc = [f"{s}_height" for s in HEIGHT_SOURCES]
    diffs = [diff_name(a, b) for a, b in itertools.combinations(hc, 2)]
    ydiffs = [diff_name(a, b, year=True) for a, b in itertools.combinations(YEAR_SOURCES, 2)]
    return diffs, ydiffs


def _derived() -> list[dict]:
    g = "Derived"
    diffs, ydiffs = _derived_members()
    dc = f"{ED}.thematic.derive_columns (added when the map is built)"
    return [
        _entry(g, pattern="diff_<a>Minus<B>", dtype="float", unit="m", description="Difference in height between two sources, `a - b`, "
               "rounded to 2 decimals, for every pair of available `<source>_height` columns (better source first).",
               members=diffs, produced_by=dc, derived_from=["<a>", "<b>"],
               legacy_names=["diff_<a>_minus_<b>"],
               notes="Both quantities are full height columns written in camelCase, e.g. `diff_overtureHeightMinusGbaHeight` "
                     "(`overture_height - gba_height`). Empty where one source has no value.",
               example="diff_overtureHeightMinusGbaHeight = 2.0"),
        _entry(g, name="heightSourceRange", dtype="float", unit="m", range="0 or more; empty with fewer than two sources",
               description="Largest minus smallest height among the available `<source>_height` columns: how much the sources disagree.",
               produced_by=dc, derived_from=["<source>_height"], legacy_names=["height_source_range"], example="4.5"),
        _entry(g, pattern="diff_year<A>Minus<B>", dtype="float", unit="years",
               description="Difference between two year sources, `a - b`. The sources are cadaster (`cadaster_year`), survey (`survey_year`), "
               "wsf (`wsf_firstConstructionYear`) and ghsl (`ghsl_firstConstructionYear`).",
               members=ydiffs, produced_by=dc, derived_from=list(YEAR_SOURCES.values()),
               legacy_names=["diff_year_<a>_minus_<b>"], example="diff_yearCadasterMinusWsf = 5"),
        _entry(g, name="modificationSpanYears", dtype="float", unit="years",
               description="Last modification year minus first construction year: how long after it was built the building was last changed.",
               produced_by=dc, derived_from=["rs_firstConstructionYear", "rs_lastModificationYear"],
               legacy_names=["modification_span_years"], example="15"),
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


def _quality() -> list[dict]:
    g = "Quality"
    run = f"{ED}.run_quality"
    return [
        _entry(g, name="codeQuality", dtype="string",
               description="Seismic code level at the time the building was built. Ordinal, from `year` and a year table "
               "per country. Empty without a table or without a year.",
               values=[_v("pre-code", "built before the first listed year"), _v("low-code", "first seismic code"),
                       _v("medium-code", "improved code"), _v("high-code", "modern code")],
               produced_by=f"{BY}.code_quality.code_quality_column", also_produced_by=[run], derived_from=["year"],
               notes="Defaults exist for Costa Rica, Dominican Republic and Guatemala. Give your own years with "
               "`code_years`. No years are guessed for other countries.", example="low-code"),
        _entry(g, name="constructionQuality", dtype="string",
               description="How well the building was built, from polygons you draw or supply, else the default `good`. Ordinal.",
               values=[_v("poor", "worst"), _v("medium", ""), _v("good", ""), _v("very good", "best")],
               produced_by=run, also_produced_by=[f"{ED}.quality.construction_quality"], derived_from=["geometry"],
               notes="A building takes the value of the polygon that holds its centroid. Where polygons overlap the "
               "lowest quality wins. Without polygon information it gets `default_construction_quality`, `good` unless you change it. "
               "None keeps it empty. See `constructionQualitySource`.",
               example="medium"),
        _entry(g, name="constructionQualitySource", dtype="string",
               description="Where `constructionQuality` came from.",
               values=[_v("user", "from your polygons or your column"), _v("default", "no information, the default was applied")],
               produced_by=run, derived_from=["constructionQuality"],
               notes="A default row has distribution `{good: 1.0}` (or the category you chose) when "
               "`constructionQualityDistribution` exists. Empty when `default_construction_quality` is None and "
               "no polygon covers the building.", example="default"),
        _entry(g, name="constructionQualityDistribution", dtype="object",
               description="Share of each construction quality category for the building, from polygons with a "
               "distribution you draw or supply. `constructionQuality` is its dominant category.",
               produced_by=run, also_produced_by=[f"{ED}.quality.construction_quality_distribution"],
               derived_from=["geometry"],
               notes="One dict per building, `{label: fraction}` over poor, medium, good and very good, summing to 1. "
               "A polygon gives fractions summing to 1 or percentages summing to 100. A polygon with a single label "
               "puts all weight on it. Where polygons overlap the one with the lowest expected quality wins. A tie "
               "of the dominant category goes to the lower quality. Only added when the polygons carry "
               "distributions. Stored as JSON text in files.",
               example='{"poor": 0.5, "medium": 0.3, "good": 0.2, "very good": 0.0}'),
    ]


def _structural_systems() -> list[dict]:
    from .structural_systems import GROUPS, SYSTEMS

    g = "Structural system"
    run = f"{ED}.run_structural_system"
    valid = [_v(s.code, f"{s.label}. {s.description}") for s in SYSTEMS]
    group_values = [_v(x.code, f"{x.label}. Default member {x.default}.") for x in GROUPS]
    return [
        _entry(g, name="structuralSystem", dtype="string",
               description="Broad category of the building: the group of `structuralSystemDetail`. This is the simple "
               "column. The specific code is in `structuralSystemDetail`.",
               values=group_values, produced_by=run, derived_from=["structuralSystemDetail"],
               notes="There is no group column. "
               "Unreinforced masonry (`MUR`) is never grouped with reinforced or confined masonry (`MRC`). "
               "The coarse class `M` maps to `MRC` with a warning. Use `exposure_database.structural_systems.aggregate_distribution` "
               "for the distribution at group level. An input column with this name is ignored. A warning is logged if it holds specific codes.",
               example="MRC"),
        _entry(g, name="structuralSystemDetail", dtype="string",
               description="Specific structural system of the building, the single most likely class: the first valid value of "
               "your survey, then the cadaster, then the ml prediction. Empty if none is valid.",
               values=valid, produced_by=run, derived_from=["survey_structuralSystem", "cadaster_structuralSystem",
                                                            "ml_structuralSystem"],
               notes="Codes come from the fixed list in `exposure_database.structural_systems` (GEM taxonomy based). "
               "`M` is a coarse class. A specific class is better. A group code is also accepted when only the group is known. "
               "Unknown input values are logged and treated as missing, and the row falls back to the next source. "
               "The source is in `structuralSystemSource`. A survey comes first because it is checked in the field. "
               "Before this version this column was called `structuralSystem`.",
               example="MCF"),
        _entry(g, name="structuralSystemSource", dtype="string",
               description="NAME of the source that gave `structuralSystemDetail`.",
               values=[_v("cadaster", "the cadaster column"), _v("user_survey", "your survey column"),
                       _v("ml", "the ml prediction"), _v("none", "no valid value")],
               produced_by=run, derived_from=["structuralSystemDetail"], example="cadaster"),
        _entry(g, name="cadaster_structuralSystem", dtype="string",
               description="Structural system given by the cadaster. It must already be in the GEM format of the fixed list.",
               values=valid, produced_by="you (input column)", also_produced_by=[f"{run} (reads it, keeps it)"],
               notes="Case and the documented aliases are accepted. Any other value is reported and treated as missing.",
               example="CR"),
        _entry(g, name="survey_structuralSystem", dtype="string",
               description="Structural system from your own field survey. A survey with a structural system must use "
               "this column and the fixed list.",
               values=valid, produced_by="you (input column)", also_produced_by=[f"{run} (reads it, keeps it)"],
               notes="Case and the documented aliases are accepted. Any other value is reported and treated as missing.",
               example="MUR"),
        _entry(g, name="ml_structuralSystem", dtype="string",
               description="Structural system predicted by the ml model. Optional, lowest priority. It is the most "
               "likely class of the ml probabilities when you do not give it.",
               values=valid, produced_by=f"{run} (from `ml_predictions`, `ml_probabilities` or `predictor`)",
               notes="The model package (ml_structural_system_models) is not imported by exposure_database. For the shipped model, "
               "`S/W` and `MUR/E/I` stay combined classes. The class is weak for these two. Use the probabilities.",
               example="MCF"),
        _entry(g, name="ml_structuralSystemModel", dtype="string",
               description="Variant of the ml model that predicted the row. Present when the predictor gives it.",
               values=[_v("full", "codeQuality and the three roof values"),
                       _v("no_code_quality", "roof values, no codeQuality"),
                       _v("no_roof", "codeQuality, no roof values"),
                       _v("no_code_quality_no_roof", "neither")],
               produced_by=f"{run} (from the `predictor`)",
               notes="The shipped model chooses the variant of each row from `codeQuality`, `rs_clayRatio`, `rs_ndbi` and "
               "`rs_spectralFlatness`. Rows with missing values fall back to a smaller variant.",
               example="full"),
        _entry(g, name="ml_structuralSystemPrior", dtype="string",
               description="Source of the class prior the ml model used for the row. Present when the predictor is "
               "called with `priors=`.",
               values=[_v("none", "no prior"), _v("area", "prior of the whole area"), _v("estimated", "prior estimated from the data"),
                       _v("region:<name>", "prior of the named region or polygon")],
               produced_by=f"{run} (from the `predictor`)", example="region:north"),
        _entry(g, name="ml_structuralSystemEntropy", dtype="float",
               description="Entropy of the ml class probabilities of the row. Present when the predictor gives it.",
               produced_by=f"{run} (from the `predictor`)", example="0.9"),
        _entry(g, name="ml_structuralSystemMargin", dtype="float",
               description="Probability of the top class minus the second class. Present when the predictor gives it.",
               produced_by=f"{run} (from the `predictor`)", example="0.2"),
        _entry(g, name="ml_structuralSystemProbabilities", dtype="object",
               description="Probabilities of the ml model, one dict {code: probability} per building. Optional.",
               produced_by=f"{run} (from `ml_probabilities` or `predictor`)", also_produced_by=["you (input column)"],
               notes="Codes of the fixed list, aliases accepted, rows scaled to sum to 1. As an input you can also give "
               "one column per class named `ml_structuralSystemProbabilities_<code>`. A file stores the dict as JSON "
               "text, see `exposure_database.save`.", example='{"MCF": 0.6, "MUR": 0.4}'),
        _entry(g, name="structuralSystemDistribution", dtype="object",
               description="Structural system as a probability distribution: one dict {code: probability} per "
               "building, codes from the fixed list, probabilities sum to 1. Empty (None) where there is nothing.",
               produced_by=run, derived_from=["structuralSystemDetail", "ml_structuralSystemProbabilities"],
               notes="Where `structuralSystemDetail` comes from the survey or the cadaster, the distribution is 1.0 on that "
               "class. Where it comes from the ml model, it is the ml probabilities. A building with no ml "
               "probabilities gets None, never a guess. Combined classes (`S/W`, `MUR/E/I`, joined by `/`) are valid keys and stay "
               "one key unless `expand_combined=True`. A file stores it as JSON text, see `exposure_database.save`. "
               "Downstream packages can mix capacity curves by these probabilities.",
               example='{"MCF": 0.6, "MUR": 0.4}'),
        _entry(g, name="structuralSystemMemberWeights", dtype="object",
               description="Member weights of the combined classes in `structuralSystemDistribution`, one dict "
               "{combined class: {member code: weight}} per building. Only for buildings with a combined class.",
               produced_by=run, derived_from=["structuralSystemDistribution"],
               notes="A combined class such as `S/W` or `MUR/E/I` means one of its members, unknown which. The weights "
               "say how likely each member is and sum to 1 per class. They come from the predictor (the model card "
               "default shares, or the member shares of the `priors` of the area or region) and are equal for survey and "
               "cadaster values. `seismic_vulnerability` reads this column to weight the capacity curves of the members. "
               "A file stores it as JSON text.",
               example='{"S/W": {"S_LFM": 0.25, "W": 0.75}}'),
    ]


def build_catalog() -> list[dict]:
    """Build the catalogue (reads the parameter registry of footprint_attributes)."""
    cat = [*_footprints(), *_heights(), *_years(), *_structural_systems(), *_quality(), *_roof(), *_shape_entries(), *_position_entries(), *_sizes(), *_derived(),
           *_map_only()]
    olds: dict[str, list[str]] = {}
    for old, new in LEGACY_RENAMES.items():
        if old != new:
            olds.setdefault(new, []).append(old)
    for e in cat:  # every renamed column lists its old name(s)
        if e["name"] in olds:
            text = " ".join(e["legacy_names"])
            e["legacy_names"] += [o for o in olds[e["name"]] if not re.search(rf"(?<![A-Za-z0-9_]){re.escape(o)}(?![A-Za-z0-9_])", text)]
    return cat


CATALOG: list[dict] = build_catalog()

# ---------------------------------------------------------------------------------------------------
# Lookup
# ---------------------------------------------------------------------------------------------------
_RE_FAMILIES = [
    (re.compile(r"^diff_year[A-Z].*Minus[A-Z].*$"), "diff_year<A>Minus<B>"),
    (re.compile(r"^diff_[a-z].*Minus[A-Z].*$"), "diff_<a>Minus<B>"),
    (re.compile(r"^_arr_.+$"), None),
    (re.compile(r"^rs_B[0-9A]+$"), "rs_<band>"),
    (re.compile(r"^[a-z0-9]+_firstConstructionYear$"), "<source>_firstConstructionYear"),
    (re.compile(r"^[a-z0-9]+_lastModificationYear$"), "<source>_lastModificationYear"),
    (re.compile(r"^rs_(change[A-Z]|changedPixel|firstObservation|lastObservation).*$"), "rs_change* (change detection)"),
    (re.compile(r"^(wsf|ghsl)_.+$"), "wsf_* / ghsl_* diagnostics"),
    (re.compile(r"^[a-z0-9]+_nFloors$"), "<source>_nFloors"),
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

    Resolves exact columns and the members of every family: ``<source>_height`` / ``<source>_nFloors`` (also
    with a prefix of your own), ``diff_<a>Minus<B>``, ``diff_year<A>Minus<B>``, ``rs_<band>``, ``_arr_*`` and
    ``rs_change*``. An OLD snake_case name (``n_floors``, ``roof_material``, ``first_construction_year`` ...)
    resolves to the entry of its new name; the result has ``renamed_to`` (the new name) and ``queried_as``
    (the name you asked for).

    Raises:
        KeyError: The column is not part of the exposure database.
    """
    e = _INDEX.get(column)
    if e is None and column in LEGACY_RENAMES and LEGACY_RENAMES[column] != column:
        e = None  # an explicit old name wins over the family patterns (contact_height is not a `<source>_height`)
    elif e is None:
        for rx, pat in _RE_FAMILIES:
            if rx.match(column):
                e = _BY_PATTERN.get(pat) if pat else None
                if e is None and pat is None:
                    e = _INDEX.get("_arr_L1")
                if e is not None:
                    break
    if e is None:
        new = legacy_to_new(column)
        if new is not None and new != column:
            out = describe(new)
            out["renamed_to"] = new
            out["queried_as"] = column
            return out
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
