import json

import geopandas as gpd
import pandas as pd
import pytest
from shapely.geometry import box

from exposure_database import construction_quality_from_rules, height_class

GOOD = {"good": 1.0}
POOR = {"poor": 1.0}
MIXED = {"good": 0.5, "medium": 0.5}


def _fp():
    return gpd.GeoDataFrame(
        {"codeQuality": ["low-code", "low-code", "high-code", "low-code"],
         "structuralSystem": ["ADO", "ADO", "RC", "RC"], "height": [3.0, 8.0, 3.0, 3.0]},
        geometry=[box(0, 0, 1e-4, 1e-4), box(1, 1, 1.0001, 1.0001), box(2, 2, 2.0001, 2.0001), box(3, 3, 3.0001, 3.0001)],
        crs=4326,
    )


def test_height_classes():
    cls = height_class(pd.Series([3.0, 5.0, 12.0, None]), [5.0, 10.0])
    assert cls.iloc[:3].tolist() == [0.0, 1.0, 2.0] and cls.isna().iloc[3]


def test_most_specific_rule_wins_and_default_fills_the_rest():
    rules = [{"height": 0, "distribution": POOR},
             {"code": "low-code", "system": "ADO", "height": 0, "distribution": MIXED}]
    out = construction_quality_from_rules(_fp(), rules, [5.0])
    assert json.loads(out["constructionQualityDistribution"].iloc[0]) == {"poor": 0.0, "medium": 0.5, "good": 0.5, "very good": 0.0}
    assert out["constructionQuality"].tolist() == ["medium", "good", "poor", "poor"]
    assert out["constructionQualitySource"].tolist() == ["rule", "default", "rule", "rule"]


def test_later_rule_wins_a_tie():
    rules = [{"code": "low-code", "distribution": POOR}, {"system": "ADO", "distribution": GOOD}]
    assert construction_quality_from_rules(_fp(), rules)["constructionQuality"].iloc[0] == "good"


def test_region_rules_come_first():
    region = {"geometry": box(-1, -1, 1.5, 1.5).__geo_interface__, "rules": [{"system": "ADO", "distribution": POOR}]}
    out = construction_quality_from_rules(_fp(), [{"distribution": GOOD}], regions=[region])
    assert out["constructionQuality"].tolist() == ["poor", "poor", "good", "good"]
    assert out["constructionQualitySource"].tolist() == ["area", "area", "rule", "rule"]


def test_a_bad_distribution_is_refused():
    with pytest.raises(ValueError):
        construction_quality_from_rules(_fp(), [{"distribution": {"good": 0.4}}])
