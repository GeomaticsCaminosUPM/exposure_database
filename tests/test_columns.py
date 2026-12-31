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
    ("gba_height", "Height"), ("survey_nFloors", "Height"), ("EC8_radiusRatio", "Shape"),
    ("compliance_GNDTII_beta2_setbackRatio", "Shape"), ("NTC23_heightSlenderness", "Shape"),
    ("compliance_NTC23_heightSlenderness", "Shape"),
    ("diff_overtureHeightMinusGbaHeight", "Derived"), ("diff_yearCadasterMinusWsf", "Derived"),
    ("_arr_forces", "Map-only"), ("lidar_height", "Height"), ("drone_height", "Height"),
    ("geometrySource", "Footprints"), ("heightColumn", "Height"), ("nFloorsColumn", "Height"),
    ("rs_roof", "Roof"), ("rs_roofShare", "Roof"), ("rs_clayRatio", "Roof"), ("rs_ndbi", "Roof"), ("rs_spectralFlatness", "Roof"), ("rs_changeYear", "Year"),
    ("wsf_firstConstructionYear", "Year"), ("cadaster_firstConstructionYear", "Year"), ("polsbyPopper", "Shape"),
    ("sizeL1", "Sizes"), ("contactForce", "Position"),
])
def test_families_resolve(name, group):
    d = C.describe(name)
    assert d["name"] == name and d["group"] == group


def test_unknown_column_raises():
    with pytest.raises(KeyError):
        C.describe("not_a_column")


@pytest.mark.parametrize("old,new", [
    ("source", "geometrySource"), ("geometry_source", "geometrySource"), ("n_floors", "nFloors"),
    ("height_source", "heightSource"), ("n_floors_source", "nFloorsSource"), ("year_source", "yearSource"),
    ("gba_n_floors", "gba_nFloors"), ("first_construction_year", "rs_firstConstructionYear"),
    ("last_modification_year", "rs_lastModificationYear"), ("first_construction_wsf", "wsf_firstConstructionYear"),
    ("roof_material", "rs_roof"), ("roof_majority_fraction", "rs_roofShare"), ("roof_clay_ratio", "rs_clayRatio"),
    ("change_detected", "rs_changeDetected"), ("polsby_popper", "polsbyPopper"),
    ("size_L1", "sizeL1"), ("size_b_dir", "sizeBDir"), ("contact_resultant_dir", "contactResultantDir"),
    ("diff_overture_height_minus_gba_height", "diff_overtureHeightMinusGbaHeight"),
    ("diff_year_cadaster_minus_wsf", "diff_yearCadasterMinusWsf"),
    ("height_source_range", "heightSourceRange"), ("modification_span_years", "modificationSpanYears"),
])
def test_old_names_resolve_to_the_new_entry(old, new):
    d = C.describe(old)
    assert d["name"] == new and d["renamed_to"] == new and d["queried_as"] == old
    assert "renamed_to" not in C.describe(new)


def test_every_legacy_name_in_the_catalogue_resolves():
    for e in C.CATALOG:
        for old in e["legacy_names"]:
            if re.fullmatch(r"[A-Za-z0-9_]+", old) and old != e["name"]:
                assert C.describe(old)["group"] == e["group"] or e["pattern"], old


def test_no_snake_case_names_in_the_catalogue():
    """The convention: camelCase words; an underscore only after a prefix."""
    prefixes = ("rs", "survey", "cadaster", "photo", "ml", "vantor", "overture", "osm", "gem15", "gba", "microsoft", "wsf", "ghsl",
                "EC8", "GNDTII", "ASCE7", "NTC23", "CSCR2010", "compliance", "diff", "_arr")
    for name in C.column_names():
        if name in ("id_original", "geometry", "lidar_height") or name.startswith("_arr_"):
            continue
        head, _, rest = name.partition("_")
        assert head in prefixes or "_" not in name, name
        if head in prefixes:
            assert "_" not in rest or head in ("EC8", "GNDTII", "ASCE7", "NTC23", "CSCR2010", "compliance", "_arr", ""), name


def test_categorical_columns_have_values():
    for name in ["geometrySource", "heightSource", "nFloorsSource", "yearSource", "rs_constructionDateAgreement",
                 "rs_roof", "rs_roofClassificationStatus", "blockPosition", "compliance_EC8_radiusRatio",
                 "compliance_GNDTII_beta2_setbackRatio"]:
        assert C.describe(name)["values"], name
    assert {v["value"] for v in C.describe("blockPosition")["values"]} == {"isolated", "lateral", "corner", "confined", "torque"}
    assert {v["value"] for v in C.describe("rs_constructionDateAgreement")["values"]} == {"strong", "moderate", "weak", "unavailable"}
    assert "user_survey" in {v["value"] for v in C.describe("heightSource")["values"]}
    assert "user_survey" in {v["value"] for v in C.describe("geometrySource")["values"]}


def test_rs_year_columns_are_remote_sensing_only():
    for name in ("rs_firstConstructionYear", "rs_lastModificationYear"):
        assert "remote" in C.describe(name)["description"].lower() or "remote" in C.describe(name)["notes"].lower()
    assert C.describe("year")["group"] == "Year" and "cadaster" in C.describe("year")["description"]


def test_roof_internals_are_marked_roof_material_only():
    for name in ("rs_roofMajorityCluster", "rs_roofClusterDistanceMean", "rs_roofClassificationStatus", "rs_roofNodataFraction"):
        assert "roof_material package only" in C.describe(name)["notes"]
    for name in ("rs_roof", "rs_roofShare", "rs_clayRatio", "rs_ndbi", "rs_spectralFlatness"):
        assert "package only" not in C.describe(name)["notes"]


def test_pipeline_columns_resolve():
    """Columns that the pipeline writes (a synthetic result frame) and the ones the docs list."""
    import geopandas as gpd
    import shapely
    from exposure_database import thematic

    g = gpd.GeoDataFrame({"id": ["a", "b"], "height": [10.0, 6.0], "overture_height": [10.0, 6.0], "gba_height": [9.0, 6.0],
                          "cadaster_year": [1990, 1980], "survey_year": [1991, 1981],
                          "wsf_firstConstructionYear": [1985, 1985], "ghsl_firstConstructionYear": [1990, 1990],
                          "rs_firstConstructionYear": [1985, 1990], "rs_lastModificationYear": [2000, 1990]},
                         geometry=[shapely.box(0, 0, 10, 10), shapely.box(10, 0, 20, 10)], crs=32617).to_crs(4326)
    out = thematic.derive_columns(g)
    out = out.join(thematic.size_attributes(g)).join(thematic.force_attributes(g)).join(thematic.arrow_columns(g))
    for c in out.columns.drop("geometry"):
        C.describe(c)


def test_documented_columns_resolve():
    """Every column named in the naming page and the README is in the catalogue (names are camelCase or prefixed)."""
    text = (ROOT / "docs" / "guide" / "naming.md").read_text() + (ROOT / "README.md").read_text()
    in_old_names = text.split("Old names\n---------")[-1].split("Files and folders")[0] if "Old names" in text else ""
    text = text.replace(in_old_names, "")
    pat = re.compile(r"(survey|cadaster|photo|vantor|overture|osm|gba|microsoft)_(height|nFloors|year)|rs_[A-Za-z0-9]+|"
                     r"(wsf|ghsl)_[A-Za-z]+|(EC8|GNDTII|ASCE7|NTC23|CSCR2010)_[A-Za-z0-9_]+|compliance_[A-Za-z0-9_]+")
    explicit = {"geometrySource", "heightSource", "heightColumn", "nFloors", "nFloorsSource", "nFloorsColumn", "year",
                "yearSource", "blockPosition", "bearing", "polsbyPopper", "convexHullIrregularity", "inertiaCircleRatio",
                "slendernessBbox", "slendernessInertia", "heightSourceRange", "modificationSpanYears", "sizeL1", "sizeL2",
                "sizeA1", "sizeA2", "sizeB", "sizeC", "sizeSetbackRatio", "sizeDir1", "sizeDir2", "sizeBDir", "sizeCDir",
                "contactForce", "contactConfinementRatio", "contactAngularAcc", "contactAngle", "_arr_L1", "_arr_forces",
                "diff_overtureHeightMinusGbaHeight", "diff_yearCadasterMinusWsf"}
    for name in re.findall(r"``([A-Za-z_][A-Za-z0-9_]*)``", text) + re.findall(r"`([A-Za-z_][A-Za-z0-9_]*)`", text):
        if name in explicit or pat.fullmatch(name):
            if name in ("EC8_", "compliance_"):
                continue
            C.describe(name)


def test_columns_table():
    t = C.columns_table()
    assert len(t) == len(C.column_names()) and {"name", "group", "produced_by"} <= set(t.columns)


def test_columns_json_is_current():
    gen = _generator()
    target = ROOT / "docs" / "_static" / "column_reference"
    assert (target / "columns.json").read_text(encoding="utf-8") == gen.render()
    assert (target / "columns.js").read_text(encoding="utf-8") == "window.COLUMN_DATA = " + gen.render().rstrip() + ";\n"
