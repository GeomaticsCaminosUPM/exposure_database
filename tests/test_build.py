from pathlib import Path

import geopandas as gpd
import pandas as pd
import pytest
import shapely

import exposure_database as ed
from exposure_database import modules


def _fp(n=4):
    return gpd.GeoDataFrame(
        {"id": [f"a{i}" for i in range(n)]},
        geometry=[shapely.box(i * 0.001, 0, i * 0.001 + 0.0005, 0.0005) for i in range(n)],
        crs=4326,
    )


def test_align_by_id_and_order():
    fp = _fp()
    shuffled = pd.DataFrame({"id": ["a2", "a0", "a1", "a3"], "x": [2, 0, 1, 3]})
    assert modules._align(shuffled, fp).loc["a2", "x"] == 2
    ordered = pd.DataFrame({"x": range(4)})
    assert modules._align(ordered, fp).index.tolist() == fp["id"].tolist()


def test_get_footprints_user_only_renames_legacy_height():
    fp = _fp()
    fp["drone_height"] = [5.0, 6.0, 7.0, 8.0]
    with pytest.warns(UserWarning):
        out = ed.get_footprints(fp)
    assert "photo_height" in out and "drone_height" not in out and out["id"].is_unique


def test_build_runs_steps_in_order_and_merges(tmp_path, monkeypatch):
    calls = []

    def height(fp, work, floor_height, sources):
        calls.append("height")
        return fp.assign(height=5.0, nFloors=2)

    def year(fp, work, use_cadaster):
        calls.append("year")
        return pd.DataFrame({"year": 1990.0}, index=fp["id"].rename("id"))

    class M:
        mapping = {0: "asphalt"}  # noqa: RUF012

    monkeypatch.setattr(modules, "run_height", height)
    monkeypatch.setattr(modules, "run_year", year)
    monkeypatch.setattr(modules, "roof_prepare", lambda *a, **k: calls.append("roof") or object())
    monkeypatch.setattr(modules, "roof_match", lambda cfg, labels, auto_accept: M())
    monkeypatch.setattr(
        modules, "roof_finish",
        lambda cfg, fp, m: pd.DataFrame({"rs_roof": "asphalt"}, index=fp["id"].rename("id")),
    )
    monkeypatch.setattr(
        modules, "run_attributes",
        lambda *a, **k: calls.append("attrs") or pd.DataFrame({"polsbyPopper": 1.0}, index=_fp()["id"].rename("id")),
    )
    gdf = ed.build(footprints=_fp(), out=tmp_path / "e.gpkg")
    assert calls == ["height", "year", "roof", "attrs"]
    assert {"height", "nFloors", "year", "rs_roof", "polsbyPopper"} <= set(gdf.columns)
    assert len(gpd.read_file(tmp_path / "e.gpkg")) == 4


def test_build_failed_module_warns_and_continues(tmp_path, monkeypatch):
    def boom(*a, **k):
        raise RuntimeError("no network")

    monkeypatch.setattr(modules, "run_height", boom)
    with pytest.warns(UserWarning, match="height"):
        gdf = ed.build(
            footprints=_fp(), out=tmp_path / "e.gpkg", roof=False, year=False, attributes=["polsbyPopper"]
        )
    assert len(gdf) == 4 and gdf["id"].is_unique and "polsbyPopper" in gdf
    assert len(gpd.read_file(tmp_path / "e.gpkg")) == 4


def test_get_footprints_requires_input():
    with pytest.raises(ValueError):
        ed.get_footprints()


def test_largest_polygon_repairs_bowtie():
    import shapely
    from shapely.geometry import Polygon

    from exposure_database.modules import _largest_polygon

    bow = Polygon([(0, 0), (2, 2), (2, 0), (0, 2)])  # self-intersecting
    fixed = _largest_polygon(shapely.make_valid(bow))
    assert fixed.geom_type == "Polygon" and fixed.is_valid


def test_run_attributes_tolerates_missing_height():
    import geopandas as gpd
    import numpy as np
    import pytest
    from shapely.geometry import box

    from exposure_database.modules import run_attributes

    fp = gpd.GeoDataFrame(
        {"id": ["a", "b"], "height": [8.0, np.nan]},
        geometry=[box(-79.5, 9.0, -79.4999, 9.0001), box(-79.4998, 9.0, -79.4997, 9.0001)],
        crs=4326,
    )
    with pytest.warns(UserWarning, match="no height"):
        df = run_attributes(fp, ["EC8"], "height")
    assert list(df.index) == ["a", "b"]


def test_build_passes_the_priority_lists_to_the_height_step(monkeypatch, tmp_path):
    from exposure_database import modules

    seen = {}

    def height(fp, work, floor_height, sources, height_priority=None, n_floors_priority=None):
        seen.update(h=height_priority, n=n_floors_priority)
        return fp.assign(height=5.0, nFloors=2)

    monkeypatch.setattr(modules, "run_height", height)
    ed.build(footprints=_fp(), out=tmp_path / "e.gpkg", year=False, roof=False, attributes=False,
             height_priority=["mine_height", "mine_nFloors"], n_floors_priority=["mine_nFloors"])
    assert seen == {"h": ["mine_height", "mine_nFloors"], "n": ["mine_nFloors"]}


def test_build_passes_source_names_and_names_the_user_source(monkeypatch, tmp_path):
    from exposure_database import modules

    seen = {}

    def height(fp, work, floor_height, sources, source_names=None):
        seen["names"] = source_names
        return fp.assign(height=5.0, nFloors=2)

    monkeypatch.setattr(modules, "run_height", height)
    out = ed.build(footprints=_fp(), out=None, year=False, roof=False, attributes=False,
                   source_names={"lidar": "vantor"}, user_source="my_survey")
    assert seen["names"] == {"lidar": "vantor"}
    assert set(out["geometrySource"]) == {"my_survey"} and "source" not in out


def test_run_height_gives_source_names_and_columns():
    from exposure_database.modules import run_height

    fp = _fp().assign(lidar_height=[12.0] * len(_fp()))
    out = run_height(fp, Path("."), sources=(), height_priority=["lidar_height"], source_names={"lidar": "vantor"})
    assert set(out["heightSource"]) == {"vantor"} and set(out["heightColumn"]) == {"lidar_height"}
    out = run_height(fp, Path("."), sources=(), height_priority=["lidar_height"])
    assert set(out["heightSource"]) == {"user_survey"}


def test_a_surface_model_gives_the_photo_height(tmp_path):
    import geopandas as gpd
    import numpy as np
    import rasterio
    from rasterio.transform import from_origin
    from shapely.geometry import box

    from exposure_database.modules import run_height

    surface = np.full((200, 200), 10.0, dtype="float32")
    surface[80:120, 80:120] = 22.0
    with rasterio.open(tmp_path / "dsm.tif", "w", driver="GTiff", dtype="float32", count=1, width=200, height=200, crs=32630,
                       transform=from_origin(500000, 4500200, 1, 1), nodata=-32767) as dst:
        dst.write(surface, 1)
    fp = gpd.GeoDataFrame({"id": ["a"], "overture_height": [5.0]}, geometry=[box(500080, 4500080, 500120, 4500120)], crs=32630).to_crs(4326)
    out = run_height(fp, tmp_path / "work", sources=(), dsm=tmp_path / "dsm.tif")
    assert out["heightSource"].tolist() == ["photo"] and abs(out["height"].iloc[0] - 12.0) < 0.5


def test_roof_finish_keeps_only_meaningful_columns(monkeypatch):
    import sys
    from types import SimpleNamespace

    n = len(_fp())
    res = gpd.GeoDataFrame(
        {"id": list(range(1, n + 1)), "building_id": list(range(1, n + 1)),
         "rs_roof": ["asphalt"] * (n - 1) + [None], "rs_roofShare": [0.9] * n, "rs_clayRatio": [1.2] * n, "rs_swirAlbedo": [0.2] * n,
         "rs_ndbi": [0.1] * n, "rs_spectralFlatness": [0.4] * n, "rs_ndvi": [0.5] * n, "rs_roofMajorityCluster": [1] * n, "rs_roofClusterDistanceMargin": [0.3] * n,
         "rs_roofValidPixelCount": [50] * n, "rs_roofClassificationStatus": ["classified"] * n},
        geometry=_fp().geometry.to_numpy(), crs=4326)
    fake = SimpleNamespace(assign_clusters=lambda *a, **k: None, finish=lambda cfg: res)
    monkeypatch.setitem(sys.modules, "roof_material", fake)
    fp = _fp()
    out = modules.roof_finish(object(), fp, {0: "dark_shadow", 1: "metalic", 2: "light_concrete", 3: "asphalt"})
    assert set(out.columns) == {"rs_roof", "rs_roofShare", "rs_clayRatio", "rs_ndbi", "rs_spectralFlatness"}
    assert out["rs_roofShare"].isna().sum() == 1  # no label -> no share
    extra = modules.roof_finish(SimpleNamespace(columns="all"), fp, {0: "a", 1: "b", 2: "c", 3: "d"})
    assert {"rs_swirAlbedo", "rs_ndvi"} <= set(extra.columns)  # asked for with columns
    kept = modules.roof_finish(object(), fp, {0: "a", 1: "b", 2: "c", 3: "d"}, keep_internal=True)
    assert {"rs_roofMajorityCluster", "rs_roofClassificationStatus"} <= set(kept.columns)


def test_run_attributes_adds_height_slenderness_and_sizes():
    from shapely.geometry import box

    g = gpd.GeoDataFrame({"id": ["a", "b"], "height": [9.0, 20.0]},
                         geometry=[box(0, 0, 10, 8), box(10.5, 0, 30, 8)], crs=32617).to_crs(4326)
    df = modules.run_attributes(g, height_column="height")
    assert {"NTC23_heightSlenderness", "compliance_NTC23_heightSlenderness", "sizeL1", "contactResultant"} <= set(df.columns)
    assert df.loc["a", "NTC23_heightSlenderness"] == pytest.approx(9 / 8, abs=0.05)  # H / short side
    assert df.loc["b", "compliance_NTC23_heightSlenderness"] == 0                  # 20 / 8 = 2.5 + : slender
