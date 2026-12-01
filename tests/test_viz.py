import geopandas as gpd
import shapely

import exposure_database as ed


def test_map_aliases_year_and_roof():
    g = gpd.GeoDataFrame(
        {"height": [5.0, 9.0], "first_construction_year": [1985, 1990], "roof_material": ["asphalt", None]},
        geometry=[shapely.box(0, 0, 1e-4, 1e-4), shapely.box(1e-3, 1e-3, 1.1e-3, 1.1e-3)],
        crs=4326,
    )
    assert "first_construction_year" in ed.map(g, color_by="year").html
    assert "roof_material" in ed.map(g, color_by="roof").html
