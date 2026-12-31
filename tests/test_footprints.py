"""Footprints through pygeofeatures, with synthetic sources instead of downloads."""

import geopandas as gpd
import pytest
from pygeofeatures import buildings
from pygeofeatures.buildings import COLUMNS, combined, list_sources, refine
from shapely.geometry import box

import exposure_database as ed
from exposure_database import footprints

AREA = (-0.01, -0.01, 0.05, 0.01)


def _box(x: float):
    return box(x, 0, x + 0.0001, 0.0001)


def _source(name, xs, **values):
    table = gpd.GeoDataFrame({c: [None] * len(xs) for c in COLUMNS}, geometry=[_box(x) for x in xs], crs=4326)
    table["source"], table["building_id"] = name, [f"{i}" for i in range(len(xs))]
    for column, value in values.items():
        table[column] = value
    return table


@pytest.fixture(autouse=True)
def sources(monkeypatch):
    tables = {
        "overture": _source("overture", [0.0], height_m=[10.0], floors_above=[3]),
        # one copy of the Overture building and three more, far from the user layer
        "osm": _source("osm", [0.0, 0.021, 0.0213, 0.0216], height_m=[11.0, 5.0, None, None],
                       floors_above=[None, None, 2, 2]),
        "gba": _source("gba", [0.0, 0.04], height_m=[9.0, 7.0]),
        "microsoft": _source("microsoft", []),
    }
    monkeypatch.setattr(combined, "_read", lambda name, aoi, cache_dir: tables[name].copy())
    monkeypatch.setattr(refine, "non_building_areas",
                        lambda *a: gpd.GeoDataFrame(geometry=[box(0.0399, -0.001, 0.0402, 0.001)], crs=4326))


def test_values_of_every_source():
    out = ed.get_footprints(aoi=AREA)
    assert out["geometrySource"].tolist() == ["overture", "osm", "osm", "osm"]  # the GBA one is on a road
    first = out.iloc[0]
    assert (first["overture_height"], first["osm_height"], first["gba_height"]) == (10.0, 11.0, 9.0)
    assert first["overture_nFloors"] == 3 and out["osm_nFloors"].notna().sum() == 2
    assert first["id"] == "overture/0" and out["id"].is_unique
    assert "microsoft_height" not in out


def test_own_layer_ids_columns_and_gap_filling():
    user = gpd.GeoDataFrame({"ref": ["A", "A"], "survey_height": [4.0, 5.0]}, geometry=[_box(0.0), _box(0.001)],
                            crs=4326)
    alone = ed.get_footprints(user, AREA, id_column="ref")
    assert alone["id"].tolist() == ["A", "A_2"] and set(alone["geometrySource"]) == {"user_survey"}
    assert alone["survey_height"].tolist() == [4.0, 5.0] and "overture_height" not in alone
    auto = ed.get_footprints(user, AREA, sources=["overture", "osm"], id_column="ref")
    assert auto["geometrySource"].tolist() == ["user_survey"] * 2 + ["osm"] * 3  # only the incomplete cell
    assert auto["overture_height"].iloc[0] == 10.0 and auto["survey_height"].iloc[0] == 4.0
    none = ed.get_footprints(user, AREA, sources=["overture", "osm"], id_column="ref", fill_gaps=False)
    assert none["id"].tolist() == ["A", "A_2"] and none["osm_height"].iloc[0] == 11.0


def test_vantor_ranks_between_osm_and_gba():
    vantor = gpd.GeoDataFrame({"height": [8.0, 6.0]}, geometry=[_box(0.0), _box(0.01)], crs=4326)
    out = ed.get_footprints(aoi=AREA, vantor=vantor)
    assert out["geometrySource"].tolist() == ["overture", "osm", "osm", "osm", "vantor"]
    assert out["vantor_height"].iloc[0] == 8.0 and out["vantor_height"].iloc[-1] == 6.0


def test_no_fill_keeps_the_best_source():
    out = ed.get_footprints(aoi=AREA, fill_gaps=False)
    assert out["geometrySource"].tolist() == ["overture"] and out["gba_height"].tolist() == [9.0]


def test_unknown_source_and_missing_vantor():
    with pytest.raises(ValueError, match="vantor"):
        ed.get_footprints(aoi=AREA, sources=["vantor"])
    with pytest.raises(ValueError, match="unknown"):
        ed.get_footprints(aoi=AREA, sources=["nope"])


def test_cadaster_prefix_and_year_on_your_footprint(monkeypatch):
    catalog = list_sources()
    key = next(s for s in buildings.BY_COUNTRY["ESP"] if s in set(catalog.loc[catalog["footprints"], "source"]))
    table = _source(key, [0.0, 0.03], year_built=[1975, 1990], height_m=[6.0, 8.0])
    monkeypatch.setattr(footprints, "_official", lambda area: [key])
    monkeypatch.setattr(combined, "_source_order", lambda aoi, country, sources, *a: list(sources))  # test area is outside Spain
    monkeypatch.setattr(combined, "_read", lambda name, aoi, cache_dir: table.copy())
    user = gpd.GeoDataFrame(geometry=[_box(0.0)], crs=4326)
    mine = ed.get_footprints(user, AREA, sources=["cadaster"], fill_gaps=True)
    assert mine["geometrySource"].tolist() == ["user_survey", "cadaster"]
    assert mine["cadaster_year"].tolist() == [1975, 1990] and mine["cadaster_height"].tolist() == [6.0, 8.0]
