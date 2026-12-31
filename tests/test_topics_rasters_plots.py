"""Topic rasters/arrows, whole-area raster layers and norm-coloured summary plots."""

import base64
import io
from types import SimpleNamespace

import geopandas as gpd
import numpy as np
import pandas as pd
import pytest
import rasterio
from PIL import Image
from rasterio.transform import from_origin
from shapely.geometry import box

from exposure_database.map_views import arrow_layers, default_views, map_rasters
from exposure_database.viz import GRADE_COLORS, norm_limits, plot_summary


def _gdf(**cols):
    g = gpd.GeoDataFrame({"id": ["a", "b"], **cols}, geometry=[box(0, 0, 10, 10), box(10, 0, 20, 10)], crs=32617)
    return g.to_crs(4326)


def _layers(*names):
    return [SimpleNamespace(name=n) for n in names]


def test_building_sizes_view_shows_the_arrows_with_their_styles():
    g = _gdf(sizeL1=[10.0, 10.0], sizeL2=[10.0, 10.0], height=[3.0, 3.0],
             **{f"_arr_{k}": [[0, 0, 10, 0]] * 2 for k in ("L1", "L2", "a1", "a2", "b", "c")})
    view = {v.name: v for v in default_views(g)}["Building sizes"]
    assert view.three_d is False and view.rasters == []
    by = {a.name: a for a in arrow_layers(g)}
    assert view.arrows == list(by)
    l1, l2 = by["L1 (long side)"], by["L2 (short side)"]
    a1, b = by["a1 (main shape)"], by["b (setback)"]
    assert l1.style == l2.style == "arrow" and l1.width == l2.width and l1.dash == l2.dash
    assert a1.style == b.style == "dimension" and not a1.dash and b.dash
    assert b.width == a1.width < l1.width
    assert all(a.gray == 0.0 for a in by.values())  # arrows are never coloured


def test_views_show_the_rasters_that_exist():
    g = _gdf(height=[5.0, 6.0], rs_roof=["asphalt", "metalic"], year=[1990.0, 2000.0], yearSource=["cadaster"] * 2)
    layers = _layers("DTM elevation (FABDEM, 30 m)", "Roof class raster (4 m, whole AOI)",
                     "Clay ratio (rs_clayRatio, 20 m)", "Year (latest of construction and modification, 30 m)")
    v = {x.name: x for x in default_views(g, layers)}
    assert v["Height"].rasters == ["DTM elevation (FABDEM, 30 m)"]
    assert v["Roof"].rasters == ["Roof class raster (4 m, whole AOI)"]
    assert v["Year"].rasters == ["Year (latest of construction and modification, 30 m)"]
    ms = _layers("Multispectral image (Sentinel-2, true colour, 10 m)", "Roof class raster (4 m, whole AOI)")
    assert {x.name: x for x in default_views(g, ms)}["Roof"].rasters == [ms[0].name]
    v = {x.name: x for x in default_views(g, [])}
    assert v["Height"].rasters == v["Roof"].rasters == v["Year"].rasters == []


def test_map_rasters_use_whole_area_files_and_keep_nan_transparent(tmp_path, monkeypatch):
    from exposure_database import viz

    monkeypatch.setattr(viz, "_dtm", lambda bounds, work: (None, None))
    roof = tmp_path / "roof"
    roof.mkdir()
    tr = from_origin(-79.52, 9.006, 0.001, 0.001)
    kw = dict(driver="GTiff", height=10, width=10, count=1, crs="EPSG:4326", transform=tr)
    with rasterio.open(roof / "roof_material_classes_full_extent.tif", "w", dtype="int16", nodata=-1, **kw) as d:
        d.write(np.full((10, 10), 2, "int16"), 1)
    idx = np.linspace(0.2, 0.4, 100, dtype="float32").reshape(10, 10)
    idx[:3, :3] = np.nan  # outside the valid imagery
    with rasterio.open(roof / "rs_clayRatio.tif", "w", dtype="float32", nodata=float("nan"), **kw) as d:
        d.write(idx, 1)
    layers = map_rasters(tmp_path, _gdf(height=[5.0, 6.0]))
    names = [la.name for la in layers]
    assert "Roof class raster (4 m, whole AOI)" in names and any(n.startswith("Clay ratio") for n in names)
    swir = next(la for la in layers if la.name.startswith("Clay ratio"))
    rgba = np.asarray(Image.open(io.BytesIO(base64.b64decode(swir.spec()["url"].split(",")[1]))))
    assert rgba[..., 3].min() == 0 and rgba[..., 3].max() == 255  # NaN pixels transparent, the rest opaque


def test_norm_limits_come_from_footprint_attributes():
    lim = norm_limits("EC8_radiusRatio")
    assert lim is not None and lim[0]["max"] == 1.0 and norm_limits("compliance_EC8_radiusRatio") == lim
    assert norm_limits("slendernessBbox")[0]["max"] == 4.0
    assert norm_limits("NTC23_heightSlenderness")[0]["max"] == 2.5
    assert norm_limits("height") is None


def _face_colors(ax):
    from matplotlib.colors import to_hex

    return {to_hex(p.get_facecolor()) for p in ax.patches}


def test_plot_summary_colours_bars_by_compliance_and_marks_the_limit():
    rng = np.random.default_rng(0)
    df = pd.DataFrame({"EC8_radiusRatio": rng.uniform(0.4, 2.0, 400), "height": rng.uniform(3, 30, 400),
                       "compliance_EC8_radiusRatio": rng.choice([0, 100], 400)})
    fig = plot_summary(df, ["EC8_radiusRatio", "height", "compliance_EC8_radiusRatio"], ncols=3)
    ax_norm, ax_h, ax_c = fig.axes[:3]
    assert {GRADE_COLORS["good"], GRADE_COLORS["bad"]} <= _face_colors(ax_norm)
    assert any(abs(line.get_xdata()[0] - 1.0) < 1e-9 for line in ax_norm.lines)  # the limit line at 1.0
    assert not (_face_colors(ax_h) & set(GRADE_COLORS.values()))                 # non-norm columns stay neutral
    assert {GRADE_COLORS["good"], GRADE_COLORS["bad"]} <= _face_colors(ax_c)


def test_plot_summary_grades_with_three_levels_get_yellow():
    df = pd.DataFrame({"GNDTII_beta1_mainShapeSlenderness": np.linspace(0.05, 1.0, 300)})
    fig = plot_summary(df, ["GNDTII_beta1_mainShapeSlenderness"])
    assert {GRADE_COLORS["good"], GRADE_COLORS["mid"], GRADE_COLORS["bad"]} <= _face_colors(fig.axes[0])
