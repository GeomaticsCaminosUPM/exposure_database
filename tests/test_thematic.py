"""Thematic map helpers: derived columns, sizes, force vectors and topics."""

import geopandas as gpd
import numpy as np
import pandas as pd
import pytest
from shapely.geometry import box

from exposure_database.thematic import (derive_columns, force_attributes, size_attributes,
                                        thematic_topics)


def _gdf(**cols):
    # two touching 10 x 10 m squares near Panama City (EPSG:4326), ~ metric via UTM inside the helpers
    g = gpd.GeoDataFrame({"id": ["a", "b"], **cols},
                         geometry=[box(0, 0, 10, 10), box(10, 0, 20, 10)], crs=32617).to_crs(4326)
    return g


def test_derive_height_and_year_diffs():
    g = _gdf(overture_height=[10.0, 6.0], gba_height=[8.0, np.nan], cadaster_year=[1990, 1980],
             first_construction_wsf=[1985, 1985], first_construction_year=[1985, 1990],
             last_modification_year=[2000, 1990])
    out = derive_columns(g)
    assert out["diff_overture_height_minus_gba_height"].iloc[0] == 2.0
    assert np.isnan(out["diff_overture_height_minus_gba_height"].iloc[1])
    assert out["diff_year_cadaster_minus_wsf"].tolist() == [5, -5]
    assert out["modification_span_years"].tolist() == [15, 0]


def test_sizes_of_rectangles():
    g = gpd.GeoDataFrame({"id": [1]}, geometry=[box(0, 0, 30, 10)], crs=32617).to_crs(4326)
    s = size_attributes(g)
    assert s["size_L1"].iloc[0] == pytest.approx(30, abs=0.3)
    assert s["size_L2"].iloc[0] == pytest.approx(10, abs=0.3)
    # the long side runs east-west: bearing 90 or 270
    assert round(s["size_dir1"].iloc[0]) % 180 == 90


def test_force_direction_points_to_neighbour():
    g = _gdf(height=[10.0, 10.0])
    f = force_attributes(g, "height")
    assert f["contact_resultant_dir"].iloc[0] == pytest.approx(90, abs=2)   # a touches b on its east side
    assert f["contact_resultant_dir"].iloc[1] == pytest.approx(270, abs=2)  # b touches a on its west side


def test_topics_follow_columns():
    g = derive_columns(_gdf(source=["overture", "gba"], height=[10.0, 6.0], overture_height=[10.0, 6.0],
                            gba_height=[9.0, 6.0], blockPosition=["lateral", "lateral"],
                            contact_force=[1.0, 2.0], contact_resultant_dir=[90.0, 270.0]))
    names = [t.name for t in thematic_topics(g)]
    assert names == ["Footprints", "Height", "Block position"]
    bp = thematic_topics(g)[-1]
    assert bp.view == "2d" and bp.arrows and bp.arrows[0].col == "contact_resultant_dir"
    assert "overture_height" in thematic_topics(g)[1].attributes
