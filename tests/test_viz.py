import geopandas as gpd
import shapely

import exposure_database as ed


def test_map_aliases_year_and_roof():
    g = gpd.GeoDataFrame(
        {"height": [5.0, 9.0], "rs_firstConstructionYear": [1985, 1990], "rs_roof": ["asphalt", None]},
        geometry=[shapely.box(0, 0, 1e-4, 1e-4), shapely.box(1e-3, 1e-3, 1.1e-3, 1.1e-3)],
        crs=4326,
    )
    assert "rs_firstConstructionYear" in ed.map(g, color_by="year").html
    assert "rs_roof" in ed.map(g, color_by="roof").html
