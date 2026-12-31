import geopandas as gpd
import pytest
import shapely

import exposure_database as ed


def test_map_aliases_year_and_roof():
    g = gpd.GeoDataFrame(
        {"height": [5.0, 9.0], "rs_firstConstructionYear": [1985, 1990], "rs_roof": ["asphalt", None]},
        geometry=[shapely.box(0, 0, 1e-4, 1e-4), shapely.box(1e-3, 1e-3, 1.1e-3, 1.1e-3)],
        crs=4326,
    )
    assert '"color":"rs_firstConstructionYear"' in ed.map(g, color_by="year").to_html()
    assert '"color":"rs_roof"' in ed.map(g, color_by="roof").to_html()


def test_map_has_views_arrows_and_panels():
    g = gpd.GeoDataFrame(
        {"id": ["a", "b"], "height": [9.0, 6.0], "sizeL1": [10.0, 10.0],
         "structuralSystemDistribution": [{"CR": 0.7, "MUR": 0.3}, None], "_arr_L1": [[0, 0, 100, 0]] * 2},
        geometry=[shapely.box(0, 0, 1e-4, 1e-4), shapely.box(1e-4, 0, 2e-4, 1e-4)], crs=4326)
    m = ed.map(g)
    assert [v.name for v in m.views] == ["Overview", "Height", "Building sizes"]
    assert [layer.name for layer in m.layers] == ["Buildings", "L1 (long side)"]
    assert [p.name for p in m.panels] == ["controls", "column", "section"]
    assert m.layers[0].table["structuralSystemDistribution"].iloc[0] == {"CR": 0.7, "MUR": 0.3}  # popup bars
    assert "_arr_L1" not in m.layers[0].table


def test_roof_match_preset_and_mapping(tmp_path):
    from types import SimpleNamespace

    import numpy as np
    import rasterio
    from rasterio.transform import from_origin

    from exposure_database import modules

    arr = (np.arange(40 * 40).reshape(40, 40) % 4).astype("int32")
    with rasterio.open(tmp_path / "kmeans_clusters_4.tif", "w", driver="GTiff", height=40, width=40, count=1,
                       dtype="int32", crs="EPSG:4326", transform=from_origin(-79.52, 9.00, 0.0005, 0.0005)) as dst:
        dst.write(arr, 1)
    preset = {0: "dark_shadow", 1: "metalic", 2: "light_concrete", 3: "asphalt"}
    m = modules.roof_match(SimpleNamespace(output_directory=str(tmp_path)), preset, auto_accept=True)
    assert m.ids == [0, 1, 2, 3] and m.mapping == preset
    assert m.bounds == pytest.approx((-79.52, 8.98, -79.50, 9.00))
