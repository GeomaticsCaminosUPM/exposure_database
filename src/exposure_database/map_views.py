"""Rasters, arrows and views of the exposure map (fancymaps)."""

from __future__ import annotations

import warnings
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd

from .footprints import area_of
from .styles import YEAR_RAMP
from .thematic import HEIGHT_SOURCES, PROB_COLUMN, TRUTH_COLUMNS, YEAR_SOURCES, _camel, _cap

#: Roof class raster codes written by roof_material (index in ``ROOF_LABELS``) and their colours.
ROOF_COLORS = {0: "#8744ad", 1: "#4299e1", 2: "#f2e3b3", 3: "#6b7280"}
#: ``{column of segments: (layer name, options of fancymaps.Arrows)}``
ARROWS = {
    "_arr_L1": ("L1 (long side)", {"style": "arrow", "bidirectional": True, "width": 3.0}),
    "_arr_L2": ("L2 (short side)", {"style": "arrow", "bidirectional": True, "width": 3.0}),
    "_arr_a1": ("a1 (main shape)", {"style": "dimension", "width": 1.4}),
    "_arr_a2": ("a2 (main shape, other axis)", {"style": "dimension", "width": 1.4}),
    "_arr_b": ("b (setback)", {"style": "dimension", "width": 1.4, "dash": (0.4, 2.2)}),
    "_arr_c": ("c (setback depth)", {"style": "dimension", "width": 1.4, "dash": (0.4, 2.2)}),
    "_arr_forces": ("Contact forces", {"style": "arrow", "width": 1.5, "gray": 0.55}),
    "_arr_resultant": ("Resultant force", {"style": "arrow", "width": 3.4, "gray": 0.0}),
}
_SIZE_ARROWS = ("_arr_L1", "_arr_L2", "_arr_a1", "_arr_a2", "_arr_b", "_arr_c")
_FORCE_ARROWS = ("_arr_forces", "_arr_resultant")


def arrow_layers(gdf: gpd.GeoDataFrame) -> list:
    """One ``fancymaps.Arrows`` layer per ``_arr_*`` column of ``gdf`` that has arrows."""
    import fancymaps as fm

    return [fm.Arrows(gdf[[column, "geometry"]], segments=column, name=name, **options)
            for column, (name, options) in ARROWS.items()
            if column in gdf.columns and gdf[column].notna().any()]


def _rasterize(gdf: gpd.GeoDataFrame, col: str, path: Path, res_m: float = 3.0, classes: dict | None = None):
    """Rasterise a numeric column (or ``classes`` mapping of a text column) to a GeoTIFF in UTM.

    Pixels without building are nodata (0). Returns the path, or None when the column is empty.
    """
    import rasterio
    from rasterio import features
    from rasterio.transform import from_origin

    if col not in gdf.columns:
        return None
    vals = gdf[col].map(classes) if classes else pd.to_numeric(gdf[col], errors="coerce")
    ok = vals.notna()
    if not ok.any():
        return None
    sub = gdf.loc[ok]
    utm = sub.estimate_utm_crs()
    sub = sub.to_crs(utm)
    minx, miny, maxx, maxy = sub.total_bounds
    res = max(res_m, 0.5)
    w, h = int((maxx - minx) / res) + 2, int((maxy - miny) / res) + 2
    tr = from_origin(minx - res, maxy + res, res, res)
    shift = 1.0 if classes else 0.0  # class codes start at 1 so 0 stays nodata
    arr = features.rasterize(zip(sub.geometry, vals[ok].astype("float32") + shift), out_shape=(h, w),
                             transform=tr, fill=0, dtype="float32")
    path.parent.mkdir(parents=True, exist_ok=True)
    with rasterio.open(path, "w", driver="GTiff", dtype="float32", count=1, width=w, height=h, crs=utm,
                       transform=tr, nodata=0, compress="deflate") as dst:
        dst.write(arr, 1)
    return path


def union_bounds(*bounds):
    """Union of ``(minx, miny, maxx, maxy)`` tuples (None entries are skipped)."""
    b = [x for x in bounds if x is not None]
    return (min(x[0] for x in b), min(x[1] for x in b), max(x[2] for x in b), max(x[3] for x in b))


def aoi_bounds(aoi):
    """``(minx, miny, maxx, maxy)`` in EPSG:4326 of an AOI in any form of :func:`~.footprints.area_of`, or None."""
    return None if aoi is None else tuple(float(v) for v in area_of(aoi).total_bounds)


def _height_domain(gdf, column: str):
    """``(0, 98th percentile)`` of a height column, or None."""
    values = pd.to_numeric(gdf[column], errors="coerce").dropna() if column in gdf else []
    return (0.0, max(float(np.quantile(values, 0.98)), 1.0)) if len(values) else None


def _adder(layers: list, min_pixel_m: float):
    """``add(path, name, **options)`` that appends the raster of an existing file."""
    import fancymaps as fm

    from .viz import _max_pixels

    def add(path, name, **options):
        if path and Path(path).exists():
            layers.append(fm.Raster(str(path), name=name, max_pixels=_max_pixels(path, min_pixel_m), visible=False,
                                    **options))

    return add


def _roof_rasters(add, work: Path, gdf, res_m: float) -> None:
    """Roof class raster, clay ratio and the multispectral image of the roof step."""
    from .modules import ROOF_LABELS

    rdir = work / "roof"
    labels = {i: lab.replace("_", " ") for i, lab in enumerate(ROOF_LABELS)}
    full, bld = rdir / "roof_material_classes_full_extent.tif", rdir / "roof_material_classes.tif"
    for tif, name in ((full, "Roof class raster (4 m, whole AOI)"), (bld, "Roof class raster (4 m, buildings)")):
        if tif.exists():  # codes are the index in ROOF_LABELS
            add(tif, name, opacity=0.6, classes=ROOF_COLORS, labels=labels, nodata=-1)
            break
    else:
        if gdf is not None and "rs_roof" in gdf:
            cls = {lab: i for i, lab in enumerate(ROOF_LABELS)}
            cls["metallic"] = cls["metalic"]
            add(_rasterize(gdf, "rs_roof", rdir / "roof_class_rasterized.tif", res_m, cls),
                "Roof class raster (rasterised buildings)", opacity=0.6,
                classes={i + 1: c for i, c in ROOF_COLORS.items()}, labels={i + 1: v for i, v in labels.items()})
    add(rdir / "rs_clayRatio.tif", "Clay ratio (rs_clayRatio, 20 m)", cmap="viridis", opacity=0.7)
    # bands B02 B03 B04 B05 B06 B07 B08 B8A B09 B11 B12
    ms = rdir / "sentinel_preprocessed_10m.tif"
    add(ms, "Multispectral image (Sentinel-2, true colour, 10 m)", rgb=(3, 2, 1), domain=(0.02, 0.25), opacity=1.0,
        info="Sentinel-2 bands B04, B03 and B02 as red, green and blue.")
    add(ms, "Multispectral image (Sentinel-2, false colour, 10 m)", rgb=(7, 3, 2), domain=(0.02, 0.5), opacity=1.0,
        info="Sentinel-2 bands B08, B04 and B03 as red, green and blue. Vegetation is red.")


def _year_rasters(add, work: Path, gdf, res_m: float) -> None:
    """Year raster of the whole area (per building when it cannot be built) and the WSF settlement year."""
    ydir = work / "year"
    yr = None
    try:
        from building_year import year_raster

        yr = year_raster(ydir / "cache", ydir / "cache" / "year" / "year_raster.tif")
    except Exception as exc:  # no WSF/GHSL cache (every building had a cadaster or survey year)
        warnings.warn(f"whole-area year raster not available ({exc}); rasterising the building years instead")
    if yr is not None:
        add(yr, "Year (latest of construction and modification, 30 m)", cmap=YEAR_RAMP, domain=(1985, 2025),
            nodata=0, opacity=0.75)
    elif gdf is not None:
        for col, label in (("rs_firstConstructionYear", "First construction year"),
                           ("rs_lastModificationYear", "Last modification year"), ("year", "Year")):
            add(_rasterize(gdf, col, ydir / f"{col}.tif", res_m), f"{label} (buildings, {res_m:g} m)",
                cmap="viridis", domain=(1975, 2025), opacity=0.8)
    add(ydir / "cache" / "wsf" / "wsf_evolution_aoi.tif", "Settlement year (WSF, 30 m)",
        cmap="viridis", domain=(1985, 2015), nodata=0, opacity=0.7)


def map_rasters(work, gdf: gpd.GeoDataFrame | None = None, min_pixel_m: float = 0.5, res_m: float = 3.0,
                aoi=None) -> list:
    """Low-resolution rasters of the map, from the work folder of the pipeline.

    Layers (when the data exist): DTM elevation (FABDEM, else Copernicus GLO-30; cached under
    ``work/height``) over the AOI and the footprints; GBA and consolidated height rasterised from the
    buildings; the roof class raster, ``rs_clayRatio`` and the multispectral image of roof_material; the
    year raster of the whole area (``building_year.year_raster``, else the building years) and the WSF
    settlement year. Nothing is shown finer than ``min_pixel_m`` metres per pixel.

    Args:
        work: Work directory of the pipeline steps.
        gdf: Exposure GeoDataFrame (rasterised per building; the DTM covers its extent).
        min_pixel_m: Finest displayed pixel size in metres.
        res_m: Pixel size in metres of the rasterised building columns.
        aoi: AOI the DTM should cover; default the footprints.

    Returns:
        List of ``fancymaps.Raster``.
    """
    from .viz import _dtm

    work = Path(work)
    layers: list = []
    add = _adder(layers, min_pixel_m)
    fp_bounds = tuple(float(v) for v in gdf.to_crs(4326).total_bounds) if gdf is not None else None
    if fp_bounds is not None or aoi is not None:
        dtm, src = _dtm(union_bounds(fp_bounds, aoi_bounds(aoi)), work)
        if dtm is not None:
            label = {"fabdem": "FABDEM", "copernicus": "Copernicus GLO-30"}[src]
            add(dtm, f"DTM elevation ({label}, 30 m)", cmap="terrain", opacity=0.7, unit="m")
    if gdf is not None:
        for col, name, file in (("gba_height", "GBA building height", "gba_height.tif"),
                                ("height", "Consolidated height", "height.tif")):
            add(_rasterize(gdf, col, work / "height" / file, res_m), f"{name} ({res_m:g} m)",
                cmap="magma", opacity=0.75, unit="m", domain=_height_domain(gdf, col))
    _roof_rasters(add, work, gdf, res_m)
    _year_rasters(add, work, gdf, res_m)
    return layers


# -- views -----------------------------------------------------------------------------------
#: Buildings in the views that do not colour them.
NEUTRAL_GRAY = "#d9d9d9"


def _has(cols, *names):
    return [n for n in names if n in cols]


def _view(gdf, rasters, name: str, color: str, popup: list, info: str, *, three_d: bool = True,
          shown: tuple = (), arrows: tuple = ()):
    """A ``fancymaps.View``; ``shown`` are fragments of raster names, ``arrows`` columns of segments."""
    from fancymaps import View

    names = [r.name for r in (rasters or [])]
    return View(
        name, color=color, three_d=three_d, info=info, popup=[c for c in dict.fromkeys(popup) if c in gdf.columns],
        rasters=[n for n in names if any(f in n for f in shown)],
        arrows=[ARROWS[c][0] for c in arrows if c in gdf.columns and gdf[c].notna().any()],
    )


def _source_views(gdf, rasters) -> list:
    """Footprints, Height, Roof and Year."""
    cols = list(gdf.columns)
    cset = set(cols)
    names = [r.name for r in (rasters or [])]
    views = []
    if "geometrySource" in cset:
        counts = gdf["geometrySource"].value_counts()
        info = "Footprints per source: " + ", ".join(f"{k} {v}" for k, v in counts.items())
        srcs = [c for c in cols if c.endswith(("_height", "_nFloors"))]
        views.append(_view(gdf, rasters, "Footprints", "geometrySource", ["id", "geometrySource", *srcs[:6]], info))
    hsrc = [f"{s}_height" for s in HEIGHT_SOURCES if f"{s}_height" in cset]
    fsrc = [c for c in cols if c.endswith("_nFloors")]
    ends = tuple(_cap(_camel(h)) for h in hsrc)
    diffs = [c for c in cols if (c.startswith("diff_") and c.endswith(ends)) or c == "heightSourceRange"]
    if "height" in cset:
        attrs = _has(cset, "height", "nFloors", "heightSource", "heightColumn", "nFloorsSource", "nFloorsColumn",
                     *hsrc, *fsrc, *diffs)
        views.append(_view(gdf, rasters, "Height", "height", attrs, "Height per building, height rasters (GBA, "
                           "consolidated), DTM and the differences between height sources.",
                           shown=("DTM elevation",)))
    if "rs_roof" in cset:
        popup = [c for c in cols if c.startswith("rs_roof")] + _has(cset, "rs_clayRatio")
        colour = "Multispectral image (Sentinel-2, true colour"
        views.append(_view(gdf, rasters, "Roof", "rs_roof", popup, "Roof material per building, the multispectral "
                           "image, the roof class raster and the clay-ratio raster.",
                           shown=(colour,) if any(colour in n for n in names) else ("Roof class",)))
    ys = _has(cset, "year", "yearSource", "rs_firstConstructionYear", "rs_lastModificationYear",
              "modificationSpanYears", *YEAR_SOURCES.values(), "rs_firstConstructionConsensus",
              "rs_constructionDateAgreement", "rs_firstConstructionDifference")
    if ys:
        attrs = list(dict.fromkeys(ys + [c for c in cols if c.startswith("diff_year")]))
        fragments = ("Year (latest", "Year (buildings", "First construction year", "Last modification year")
        first = next((n for n in names if any(f in n for f in fragments)), None)
        views.append(_view(gdf, rasters, "Year", attrs[0], attrs, "Year per building (survey > cadaster > remote "
                           "sensing), per-source years and their differences, with the whole-area year raster.",
                           shown=(first,) if first else ()))
    return views


def _structure_views(gdf, rasters) -> list:
    """Structural system, its model and Quality."""
    cset = set(gdf.columns)
    views = []
    ss = _has(cset, "structuralSystemDetail", "structuralSystem", "structuralSystemSource",
              "cadaster_structuralSystem", "survey_structuralSystem", "ml_structuralSystem")
    if "structuralSystem" in cset or "structuralSystemDetail" in cset:
        first = "structuralSystemDetail" if "structuralSystemDetail" in cset else "structuralSystem"
        bars = _has(cset, PROB_COLUMN)
        views.append(_view(gdf, rasters, "Structural system", first, [*ss, *bars], "Specific structural system "
                           "(survey > cadaster > ml), the broad category and the source. Grey where empty."))
        if "ml_structuralSystemEntropy" in cset:
            unc = _has(cset, "ml_structuralSystemEntropy", "ml_structuralSystemMargin", "mlAgreement",
                       "structuralSystem")
            popup = [*ss, *_has(cset, "ml_structuralSystemModel", "ml_structuralSystemEntropy",
                                "ml_structuralSystemMargin", "mlAgreement", *TRUTH_COLUMNS), *bars]
            views.append(_view(gdf, rasters, "Structural system model", unc[0], popup, "How sure the structural "
                               "system model is. High entropy and a low margin mean the model is unsure. With true "
                               "labels, the agreement of the model with them."))
    qs = _has(cset, "codeQuality", "constructionQuality", "year", "constructionQualityDistribution")
    if "codeQuality" in cset or "constructionQuality" in cset:
        first = "codeQuality" if "codeQuality" in cset else "constructionQuality"
        views.append(_view(gdf, rasters, "Quality", first, qs, "Code quality (from the year) and construction "
                           "quality (from your polygons). Grey where empty."))
    return views


def _shape_views(gdf, rasters) -> list:
    """Building sizes, Shape and Block position."""
    cols = list(gdf.columns)
    cset = set(cols)
    views = []
    sz = [c for c in cols if c.startswith("size")]
    if "sizeL1" in cset and "_arr_L1" in cset:
        views.append(_view(gdf, rasters, "Building sizes", "sizeL1", sz, "Plan dimensions: L1, L2, a, setback b/c "
                           "(at their true place and length).", three_d=False, arrows=_SIZE_ARROWS))
        views[-1].color = NEUTRAL_GRAY
    norms = [c for c in cols if c.split("_")[0] in ("EC8", "GNDTII", "ASCE7", "NTC23", "CSCR2010")
             or c.startswith("compliance_")]
    extra = _has(cset, "polsbyPopper", "convexHullIrregularity", "inertiaCircleRatio",
                 "slendernessBbox", "slendernessInertia")
    if norms or extra:
        attrs = [c for c in norms + extra if not c.startswith("compliance_")]
        attrs += [c for c in norms if c.startswith("compliance_")]
        views.append(_view(gdf, rasters, "Shape", attrs[0], attrs, "Shape regularity parameters by norm (EC8, "
                           "GNDT-II, ASCE 7, NTC 23, CSCR 2010) and their compliance."))
    if "blockPosition" in cset:
        pos = [c for c in cols if c == "blockPosition" or c.startswith("contact")]
        views.append(_view(gdf, rasters, "Block position", "blockPosition", pos, "Position in the block and "
                           "wall-contact forces (arrow length ~ force).", three_d=False, arrows=_FORCE_ARROWS))
    return views


def default_views(gdf: gpd.GeoDataFrame, rasters=None) -> list:
    """The views for the columns present in ``gdf``.

    Views: Footprints, Height, Roof, Year, Building sizes (2D, arrows), Shape, Block position (2D, force
    arrows), Structural system, its model and Quality. A view is left out when its columns are missing.
    Each view shows only its own rasters and arrows.

    Args:
        gdf: Exposure GeoDataFrame (after :func:`~exposure_database.thematic.derive_columns`).
        rasters: Raster layers from :func:`map_rasters`.

    Returns:
        List of ``fancymaps.View``.
    """
    views = [*_source_views(gdf, rasters), *_shape_views(gdf, rasters), *_structure_views(gdf, rasters)]
    order = ["Footprints", "Height", "Roof", "Year", "Building sizes", "Shape", "Block position",
             "Structural system", "Structural system model", "Quality"]
    return sorted(views, key=lambda v: order.index(v.name))
