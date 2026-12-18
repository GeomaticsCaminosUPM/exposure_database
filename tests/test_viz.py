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


def test_roof_match_map_is_centred_on_clusters(tmp_path):
    """The cluster map must open on the clusters (fit_bounds is ignored before the map is drawn)."""
    from types import SimpleNamespace

    import numpy as np
    import rasterio
    from rasterio.transform import from_origin

    from exposure_database import modules

    arr = (np.arange(40 * 40).reshape(40, 40) % 4).astype("int32")
    with rasterio.open(tmp_path / "kmeans_clusters_4.tif", "w", driver="GTiff", height=40, width=40, count=1,
                       dtype="int32", crs="EPSG:4326", transform=from_origin(-79.52, 9.00, 0.0005, 0.0005)) as dst:
        dst.write(arr, 1)
    m = modules.roof_match(SimpleNamespace(output_directory=str(tmp_path)),
                           {0: "dark_shadow", 1: "metalic", 2: "light_concrete", 3: "asphalt"}, auto_accept=False)
    overlays = [lyr for lyr in m.map.layers if type(lyr).__name__ == "ImageOverlay"]
    assert len(overlays) == 1 and m.ids == [0, 1, 2, 3]
    assert m.map.zoom >= 12
    assert abs(m.map.center[0] - 8.99) < 0.01 and abs(m.map.center[1] + 79.51) < 0.01
