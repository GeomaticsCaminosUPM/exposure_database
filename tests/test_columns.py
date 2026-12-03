"""The column catalogue: fields, families, coverage of the documented columns and the generated JSON."""

import importlib.util
import re
from pathlib import Path

import pytest

from exposure_database import columns as C

ROOT = Path(__file__).resolve().parents[1]


def _generator():
    spec = importlib.util.spec_from_file_location("build_column_reference", ROOT / "docs" / "build_column_reference.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_entries_have_required_fields():
    for e in C.CATALOG:
        assert set(C.FIELDS) <= set(e), e
        assert bool(e["name"]) != bool(e["pattern"]), "exactly one of name / pattern"
        assert e["group"] in C.GROUPS
        assert e["description"] and e["produced_by"]
        if e["pattern"]:
            assert e["members"], e["pattern"]


def test_every_group_is_used_and_names_are_unique():
    assert {e["group"] for e in C.CATALOG} == set(C.GROUPS)
    names = C.column_names()
    assert len(names) == len(set(names))


@pytest.mark.parametrize("name,group", [
    ("gba_height", "Height"), ("survey_n_floors", "Height"), ("EC8_radiusRatio", "Shape"),
    ("compliance_GNDTII_beta2_setbackRatio", "Shape"),
    ("diff_overture_height_minus_gba_height", "Derived"), ("diff_year_cadaster_minus_wsf", "Derived"),
    ("roof_B11", "Roof"), ("_arr_forces", "Map-only"), ("lidar_height", "Height"), ("drone_height", "Height"),
    ("geometry_source", "Footprints"), ("height_column", "Height"), ("n_floors_column", "Height"),
])
def test_families_resolve(name, group):
    d = C.describe(name)
    assert d["name"] == name and d["group"] == group


def test_unknown_column_raises():
    with pytest.raises(KeyError):
        C.describe("not_a_column")


def test_categorical_columns_have_values():
    for name in ["geometry_source", "height_source", "n_floors_source", "year_source", "construction_date_agreement",
                 "roof_material", "roof_classification_status", "blockPosition", "compliance_EC8_radiusRatio",
                 "compliance_GNDTII_beta2_setbackRatio"]:
        assert C.describe(name)["values"], name
    assert {v["value"] for v in C.describe("blockPosition")["values"]} == {"isolated", "lateral", "corner", "confined", "torque"}
    assert {v["value"] for v in C.describe("construction_date_agreement")["values"]} == {"strong", "moderate", "weak", "unavailable"}
    assert "user_survey" in {v["value"] for v in C.describe("height_source")["values"]}


def test_pipeline_columns_resolve():
    """Columns that the pipeline writes (a synthetic result frame) and the ones the docs list."""
    import geopandas as gpd
    import shapely
    from exposure_database import thematic

    g = gpd.GeoDataFrame({"id": ["a", "b"], "height": [10.0, 6.0], "overture_height": [10.0, 6.0], "gba_height": [9.0, 6.0],
                          "cadaster_year": [1990, 1980], "survey_year": [1991, 1981], "first_construction_wsf": [1985, 1985],
                          "first_construction_ghsl": [1990, 1990], "first_construction_year": [1985, 1990],
                          "last_modification_year": [2000, 1990]},
                         geometry=[shapely.box(0, 0, 10, 10), shapely.box(10, 0, 20, 10)], crs=32617).to_crs(4326)
    out = thematic.derive_columns(g)
    out = out.join(thematic.size_attributes(g)).join(thematic.force_attributes(g)).join(thematic.arrow_columns(g))
    for c in out.columns.drop("geometry"):
        C.describe(c)


def test_documented_columns_resolve():
    text = (ROOT / "docs" / "naming.rst").read_text() + (ROOT / "README.md").read_text()
    for name in re.findall(r"``([A-Za-z_][A-Za-z0-9_]*)``", text) + re.findall(r"`([A-Za-z_][A-Za-z0-9_]*)`", text):
        looks_like_column = (re.fullmatch(r"(survey|cadaster|photo|vantor|overture|osm|gba|microsoft)_(height|n_floors|year)", name)
                             or name in {"id", "height_source", "n_floors", "n_floors_source", "year_source", "roof_material",
                                         "blockPosition", "bearing", "polsby_popper", "convex_hull_irregularity",
                                         "inertia_circle_ratio", "first_construction_year", "last_modification_year",
                                         "cadaster_year", "survey_year", "construction_date_agreement",
                                         "first_construction_difference", "height_source_range", "modification_span_years",
                                         "size_L1", "size_L2", "size_a1", "size_a2", "size_b", "size_c", "size_setback_ratio",
                                         "roof_swir_albedo", "roof_ndbi", "roof_clay_ratio", "roof_spectral_flatness",
                                         "roof_majority_fraction", "roof_classification_status", "_arr_L1", "_arr_forces"})
        if looks_like_column:
            C.describe(name)


def test_columns_table():
    t = C.columns_table()
    assert len(t) == len(C.column_names()) and {"name", "group", "produced_by"} <= set(t.columns)


def test_columns_json_is_current():
    gen = _generator()
    target = ROOT / "docs" / "_static" / "column_reference"
    assert (target / "columns.json").read_text(encoding="utf-8") == gen.render()
    assert (target / "columns.js").read_text(encoding="utf-8") == "window.COLUMN_DATA = " + gen.render().rstrip() + ";\n"
