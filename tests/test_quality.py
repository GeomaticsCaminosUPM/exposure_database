"""codeQuality and constructionQuality columns."""

import geopandas as gpd
import pandas as pd
import pytest
from shapely.geometry import box

from exposure_database import modules
from exposure_database.quality import construction_quality


def _fp():
    geoms = [box(0, 0, 0.0001, 0.0001), box(0.001, 0, 0.0011, 0.0001), box(0.01, 0, 0.0101, 0.0001)]
    return gpd.GeoDataFrame({"id": ["a", "b", "c"], "year": [1960.0, 1990.0, None]}, geometry=geoms, crs=4326)


def _polys():
    return gpd.GeoDataFrame(
        {"constructionQuality": ["good", "poor", "Very_Good"]},
        geometry=[
            box(-0.0005, -0.0005, 0.002, 0.0005),
            box(0.0005, -0.0005, 0.002, 0.0005),
            box(0.5, 0.5, 0.6, 0.6),
        ],
        crs=4326,
    )


def test_code_quality_defaults_and_own_years():
    df = modules.run_quality(_fp(), country="costa_rica")
    assert df["codeQuality"].tolist()[:2] == ["pre-code", "medium-code"]
    assert pd.isna(df["codeQuality"].iloc[2])
    own = modules.run_quality(_fp(), country="panama", code_years={"low-code": 1950, "high-code": 1980})
    assert own["codeQuality"].tolist()[:2] == ["low-code", "high-code"]


def test_no_table_gives_empty_column_and_warns():
    with pytest.warns(UserWarning, match="no year table"):
        df = modules.run_quality(_fp(), country="panama")
    assert df["codeQuality"].isna().all()
    assert df["constructionQuality"].eq("good").all()
    assert df["constructionQualitySource"].eq("default").all()


def test_construction_lowest_wins_and_default():
    s = construction_quality(_fp(), _polys())
    assert s.tolist()[0] == "good"
    assert s.tolist()[1] == "poor"  # inside both overlapping polygons, lowest wins
    assert pd.isna(s.iloc[2])
    s = construction_quality(_fp(), _polys(), default="medium")
    assert s.iloc[2] == "medium"


def test_construction_errors():
    with pytest.raises(KeyError):
        construction_quality(_fp(), _polys().rename(columns={"constructionQuality": "q"}))
    bad = _polys().assign(constructionQuality=["good", "great", "poor"])
    with pytest.raises(ValueError):
        construction_quality(_fp(), bad)


def test_run_quality_both_columns():
    df = modules.run_quality(_fp(), "costa_rica", None, _polys(), default_construction_quality="medium")
    assert list(df.columns) == ["codeQuality", "constructionQuality", "constructionQualitySource"]
    assert df.index.tolist() == ["a", "b", "c"]


def _dist_polys():
    return gpd.GeoDataFrame(
        {"poor": [50.0, 0.0], "medium": [30.0, 0.0], "good": [20.0, 0.0], "very_good": [0.0, 100.0]},
        geometry=[box(-0.0005, -0.0005, 0.0005, 0.0005), box(0.0005, -0.0005, 0.002, 0.0005)],
        crs=4326,
    )


def test_distribution_from_wide_columns_and_dominant():
    from exposure_database.quality import construction_quality_distribution

    fp = _fp()
    dist = construction_quality_distribution(fp, _dist_polys())
    assert dist.iloc[0] == {"poor": 0.5, "medium": 0.3, "good": 0.2, "very good": 0.0}
    assert dist.iloc[1]["very good"] == 1.0
    assert dist.iloc[2] is None
    assert construction_quality(fp, _dist_polys()).tolist()[:2] == ["poor", "very good"]


def test_distribution_column_json_and_label_fallback():
    from exposure_database.quality import construction_quality_distribution

    polys = gpd.GeoDataFrame(
        {
            "constructionQualityDistribution": ['{"good": 0.25, "very good": 0.75}', None],
            "constructionQuality": [None, "medium"],
        },
        geometry=[box(-0.0005, -0.0005, 0.0005, 0.0005), box(0.0005, -0.0005, 0.002, 0.0005)],
        crs=4326,
    )
    dist = construction_quality_distribution(_fp(), polys, default="poor")
    assert dist.iloc[0] == {"poor": 0.0, "medium": 0.0, "good": 0.25, "very good": 0.75}
    assert dist.iloc[1]["medium"] == 1.0
    assert dist.iloc[2]["poor"] == 1.0
    assert construction_quality(_fp(), polys).tolist()[:2] == ["very good", "medium"]


def test_distribution_overlap_lowest_expected_wins_and_tie_goes_low():
    from exposure_database.quality import dominant

    polys = gpd.GeoDataFrame(
        {"constructionQualityDistribution": [{"good": 1.0}, {"poor": 0.4, "very good": 0.6}]},
        geometry=[box(-0.0005, -0.0005, 0.0005, 0.0005)] * 2,
        crs=4326,
    )
    out = construction_quality(_fp(), polys)
    assert out.iloc[0] == "very good"  # expected 1.8 for the second polygon, 2.0 for the first
    assert dominant({"poor": 0.5, "medium": 0.0, "good": 0.0, "very good": 0.5}) == "poor"


@pytest.mark.parametrize("bad", [{"poor": 0.5}, {"poor": 1.5, "good": -0.5}, {"bogus": 1.0}, {"poor": 60, "good": 60}])
def test_distribution_invalid(bad):
    from exposure_database.quality import check_distribution

    with pytest.raises(ValueError):
        check_distribution(bad)


def test_run_quality_adds_distribution_column_only_with_distributions():
    df = modules.run_quality(_fp(), construction_polygons=_dist_polys())
    assert df["constructionQuality"].tolist()[:2] == ["poor", "very good"]
    assert df["constructionQualityDistribution"].iloc[0]["medium"] == 0.3
    assert "constructionQualityDistribution" not in modules.run_quality(_fp(), construction_polygons=_polys())


def test_distribution_storage_roundtrip():
    from exposure_database.structural_systems import decode_from_storage, encode_for_storage

    df = modules.run_quality(_fp(), construction_polygons=_dist_polys())
    back = decode_from_storage(encode_for_storage(df))
    assert back["constructionQualityDistribution"].iloc[0]["poor"] == 0.5


def test_default_good_and_source_with_partial_coverage():
    df = modules.run_quality(_fp(), construction_polygons=_polys())
    assert df["constructionQuality"].tolist() == ["good", "poor", "good"]
    assert df["constructionQualitySource"].tolist() == ["user", "user", "default"]
    assert "constructionQualityDistribution" not in df


def test_default_without_polygons():
    df = modules.run_quality(_fp(), country="costa_rica")
    assert df["constructionQuality"].eq("good").all()
    assert df["constructionQualitySource"].eq("default").all()


def test_default_none_keeps_empty_and_override():
    df = modules.run_quality(_fp(), construction_polygons=_polys(), default_construction_quality=None)
    assert df["constructionQuality"].isna().tolist() == [False, False, True]
    assert df["constructionQualitySource"].isna().tolist() == [False, False, True]
    assert "constructionQuality" not in modules.run_quality(_fp(), default_construction_quality=None)
    df = modules.run_quality(_fp(), construction_polygons=_polys(), default_construction_quality="poor")
    assert df["constructionQuality"].iloc[2] == "poor"


def test_default_distribution_row():
    df = modules.run_quality(_fp(), construction_polygons=_dist_polys())
    assert df["constructionQualitySource"].tolist() == ["user", "user", "default"]
    assert df["constructionQualityDistribution"].iloc[2]["good"] == 1.0
