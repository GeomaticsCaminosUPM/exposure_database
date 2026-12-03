"""Thematic map helpers: derived columns, sizes, force vectors and topics."""

import geopandas as gpd
import numpy as np
import pandas as pd
import pytest
from shapely.geometry import box

from exposure_database.thematic import (arrow_columns, derive_columns, force_attributes, size_attributes,
                                        thematic_topics)


def _gdf(**cols):
    # two touching 10 x 10 m squares near Panama City (EPSG:4326), ~ metric via UTM inside the helpers
    g = gpd.GeoDataFrame({"id": ["a", "b"], **cols},
                         geometry=[box(0, 0, 10, 10), box(10, 0, 20, 10)], crs=32617).to_crs(4326)
    return g


def test_derive_height_and_year_diffs():
    g = _gdf(overture_height=[10.0, 6.0], gba_height=[8.0, np.nan], cadaster_year=[1990, 1980],
             wsf_firstConstructionYear=[1985, 1985], rs_firstConstructionYear=[1985, 1990],
             rs_lastModificationYear=[2000, 1990])
    out = derive_columns(g)
    assert out["diff_overtureHeightMinusGbaHeight"].iloc[0] == 2.0
    assert np.isnan(out["diff_overtureHeightMinusGbaHeight"].iloc[1])
    assert out["diff_yearCadasterMinusWsf"].tolist() == [5, -5]
    assert out["heightSourceRange"].iloc[0] == 2.0
    # the first construction year comes from the best source: cadaster_year (1990, 1980) beats the remote-sensing one
    assert out["modificationSpanYears"].tolist() == [10, 10]


def test_sizes_of_rectangles():
    g = gpd.GeoDataFrame({"id": [1]}, geometry=[box(0, 0, 30, 10)], crs=32617).to_crs(4326)
    s = size_attributes(g)
    assert s["sizeL1"].iloc[0] == pytest.approx(30, abs=0.3)
    assert s["sizeL2"].iloc[0] == pytest.approx(10, abs=0.3)
    # the long side runs east-west: bearing 90 or 270
    assert round(s["sizeDir1"].iloc[0]) % 180 == 90


def test_force_direction_points_to_neighbour():
    g = _gdf(height=[10.0, 10.0])
    f = force_attributes(g, "height")
    assert f["contactResultantDir"].iloc[0] == pytest.approx(90, abs=2)   # a touches b on its east side
    assert f["contactResultantDir"].iloc[1] == pytest.approx(270, abs=2)  # b touches a on its west side


def test_topics_follow_columns():
    g = derive_columns(_gdf(geometrySource=["overture", "gba"], height=[10.0, 6.0], overture_height=[10.0, 6.0],
                            gba_height=[9.0, 6.0], blockPosition=["lateral", "lateral"],
                            contactForce=[1.0, 2.0], _arr_forces=[[0, 0, 10, 0], None], _arr_resultant=[[0, 0, 10, 0], None]))
    names = [t.name for t in thematic_topics(g)]
    assert names == ["Footprints", "Height", "Block position"]
    bp = thematic_topics(g)[-1]
    # contact forces and the resultant are two checkboxes, drawn without colour (grey level, width)
    assert bp.view == "2d" and [a.label for a in bp.arrows] == ["Contact forces", "Resultant force"]
    assert bp.arrows[0].gray > bp.arrows[1].gray and bp.arrows[0].width < bp.arrows[1].width
    assert "overture_height" in thematic_topics(g)[1].attributes


def test_arrow_columns_scale_and_placement():
    """Forces share one scale chosen at the 80th percentile of force / plan side; L1 runs through the middle."""
    g = _gdf(height=[10.0, 10.0])
    a = arrow_columns(g)
    side = 10.0  # both squares are 10 x 10 m
    assert a.attrs["force_scale"] > 0
    lengths = [np.hypot(*(np.array(v, float).reshape(-1, 4)[:, 2:] - np.array(v, float).reshape(-1, 4)[:, :2]).T / 10)
               for col in ("_arr_forces", "_arr_resultant") for v in a[col] if v is not None]
    # identical contacts: every arrow has the 80th-percentile length, which equals the longer side (it is a guide)
    assert np.concatenate(lengths) == pytest.approx(side, abs=0.2)
    # L1 is centred on the building (symmetric about its bounding-box centre)
    l1 = np.array(a["_arr_L1"].iloc[0], float)
    assert l1[0] == pytest.approx(-l1[2], abs=1) and l1[1] == pytest.approx(-l1[3], abs=1)


def test_arrows_may_exceed_the_plan_side():
    """The percentile sets the scale; stronger forces are drawn longer, not cut."""
    from shapely.geometry import box as _box

    # five touching 10 m squares in a row: the middle ones are pushed from both sides, heights differ
    geoms = [_box(10 * i, 0, 10 * (i + 1), 10) for i in range(5)]
    g = gpd.GeoDataFrame({"id": list("abcde"), "height": [3.0, 3.0, 3.0, 3.0, 40.0]}, geometry=geoms, crs=32617).to_crs(4326)
    a = arrow_columns(g, force_percentile=50)
    longest = max(np.hypot(*(np.array(v, float).reshape(-1, 4)[:, 2:] - np.array(v, float).reshape(-1, 4)[:, :2]).T / 10).max()
                  for col in ("_arr_forces", "_arr_resultant") for v in a[col] if v is not None)
    assert longest > 10.5   # the tall building's wall force is drawn longer than the 10 m side


def test_setback_dimensions_sit_at_the_setback():
    """For an L-shape, b is drawn along the notch (not through the centroid) and a across the main shape."""
    from shapely.geometry import Polygon

    L = Polygon([(0, 0), (20, 0), (20, 8), (8, 8), (8, 20), (0, 20)])  # 12 x 12 corner cut out
    g = gpd.GeoDataFrame({"id": [1], "height": [10.0]}, geometry=[L], crs=32617).to_crs(4326)
    a = arrow_columns(g)

    def seg(col):
        return np.array(a[col].iloc[0], float) / 10.0  # metres east/north of the bounding-box centre (10, 10)

    length = lambda v: float(np.hypot(v[2] - v[0], v[3] - v[1]))  # noqa: E731
    b, a1, l1 = seg("_arr_b"), seg("_arr_a1"), seg("_arr_L1")
    assert length(l1) == pytest.approx(20, abs=0.3)                  # the plan dimensions are 20 m
    assert length(b) == pytest.approx(12, abs=0.3)                   # the notch is 12 m deep
    # b lies on the notch, which is x, y in [-2, 10] relative to the box centre (not through the centroid)
    assert all(-2.2 <= v <= 10.2 for v in b)
    assert length(a1) == pytest.approx(8, abs=0.3)                   # the arms of the L are 8 m wide
