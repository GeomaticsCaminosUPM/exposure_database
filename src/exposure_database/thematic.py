"""Thematic maps: derived columns, building sizes/forces, rasters and the Topic presets."""

from __future__ import annotations

import itertools
import warnings
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd

#: Height sources, best first (``<name>_height`` columns); ``drone`` is the legacy name of ``photo``.
HEIGHT_SOURCES = ["photo", "drone", "cadaster", "vantor", "survey", "overture", "osm", "gba", "microsoft"]
#: Per-source year columns, best first: ``{short name: column}``.
YEAR_SOURCES = {
    "cadaster": "cadaster_year", "survey": "survey_year",
    "wsf": "first_construction_wsf", "ghsl": "first_construction_ghsl",
}
#: Roof class raster codes written by roof_material (index in ``ROOF_LABELS``) and their colours.
ROOF_COLORS = {0: "#8744ad", 1: "#4299e1", 2: "#f2e3b3", 3: "#6b7280"}
#: Colours of the building-size arrows (Okabe-Ito, colourblind safe).
SIZE_COLORS = {"L1": "#D55E00", "L2": "#0072B2", "a": "#009E73", "b": "#CC79A7", "c": "#E69F00"}


# -- derived columns --------------------------------------------------------------------------
def derive_columns(gdf: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """Add cheap derived columns: height/year differences between sources and the year span.

    Adds ``diff_<a>_height_minus_<b>`` for every pair of available ``<source>_height`` columns
    (better source first), ``height_source_range`` (max - min over sources), per-source year
    differences ``diff_year_<a>_minus_<b>`` and ``modification_span_years``. Existing columns
    are kept.

    Args:
        gdf: Exposure GeoDataFrame.

    Returns:
        A copy with the extra columns.
    """
    out = gdf.copy()
    hcols = [f"{s}_height" for s in HEIGHT_SOURCES if f"{s}_height" in out.columns]
    num = {c: pd.to_numeric(out[c], errors="coerce") for c in hcols}
    for a, b in itertools.combinations(hcols, 2):
        name = f"diff_{a}_minus_{b}"
        if name not in out:
            out[name] = (num[a] - num[b]).round(2)
    if len(hcols) > 1 and "height_source_range" not in out:
        both = pd.concat([num[c] for c in hcols], axis=1)
        out["height_source_range"] = (both.max(axis=1) - both.min(axis=1)).where(both.notna().sum(axis=1) > 1).round(2)
    ycols = {k: c for k, c in YEAR_SOURCES.items() if c in out.columns}
    for (ka, ca), (kb, cb) in itertools.combinations(ycols.items(), 2):
        name = f"diff_year_{ka}_minus_{kb}"
        if name not in out:
            out[name] = pd.to_numeric(out[ca], errors="coerce") - pd.to_numeric(out[cb], errors="coerce")
    if {"first_construction_year", "last_modification_year"} <= set(out.columns) and "modification_span_years" not in out:
        out["modification_span_years"] = (
            pd.to_numeric(out["last_modification_year"], errors="coerce")
            - pd.to_numeric(out["first_construction_year"], errors="coerce"))
    return out


# -- building sizes and contact-force vectors (footprint_attributes) ------------------------------
def _bearing(vec: np.ndarray) -> np.ndarray:
    """Compass bearing in degrees [0, 360) of ``(dx, dy)`` vectors (clockwise from north)."""
    return (np.degrees(np.arctan2(vec[:, 0], vec[:, 1])) % 360.0).round(2)


def _clean_utm(fp: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """Footprints in a metric CRS, repaired, one polygon each (as footprint_attributes needs)."""
    import shapely

    from .modules import _largest_polygon

    g = fp[["geometry"]].copy().to_crs(fp.estimate_utm_crs())
    g["geometry"] = [_largest_polygon(x) for x in shapely.make_valid(g.geometry.to_numpy())]
    return g


def size_attributes(fp: gpd.GeoDataFrame) -> pd.DataFrame:
    """Plan dimensions of each building with footprint_attributes (minimum bounding box axes).

    Columns (metres / degrees clockwise from north): ``size_L1`` (long side), ``size_L2``,
    ``size_a1``/``size_a2`` (main rectangle along the two axes), ``size_b``/``size_c`` (dominant
    setback along/across its axis), ``size_setback_ratio`` (b / its side), ``size_dir1``,
    ``size_dir2``, ``size_b_dir``, ``size_c_dir``.

    Args:
        fp: Footprints (any CRS).

    Returns:
        DataFrame with the columns above, indexed like ``fp``.
    """
    from footprint_attributes.geometry import min_bounding_box
    from footprint_attributes.notebook_utils import basic_length_axis

    g = _clean_utm(fp)
    L1, d1, L2, d2 = min_bounding_box(g)
    ax = basic_length_axis(g, L1, d1, L2, d2)
    L1, L2 = np.asarray(L1, float), np.asarray(L2, float)
    d1, d2 = np.asarray(d1, float), np.asarray(d2, float)
    b = np.asarray(ax["b"], float)
    b_dir = np.asarray(ax["b_dir"], float)
    side = np.where(np.abs((b_dir * d1).sum(axis=1)) > 0.5, L1, L2)  # side of the box b is measured along
    out = pd.DataFrame({
        "size_L1": L1, "size_L2": L2, "size_a1": np.asarray(ax["a1"], float),
        "size_a2": np.asarray(ax["a2"], float), "size_b": b, "size_c": np.asarray(ax["c"], float),
        "size_setback_ratio": b / np.maximum(side, 1e-9),
        "size_dir1": _bearing(d1), "size_dir2": _bearing(d2),
        "size_b_dir": _bearing(b_dir),
        "size_c_dir": _bearing(np.asarray(ax["c_dir"], float)),
    }, index=fp.index)
    return out.round(3)


def force_attributes(fp: gpd.GeoDataFrame, height_column: str = "height") -> pd.DataFrame:
    """Direction and size of the net contact force of every building that touches another.

    ``contact_resultant_dir`` is the bearing (degrees clockwise from north) of the resultant
    wall-contact force, pointing towards the side where the neighbours touch the building (it is
    equal and opposite to the force they exert on it). ``contact_resultant`` is its magnitude.
    Buildings without contacts get NaN.

    Args:
        fp: Footprints with a height column (missing heights use the median).
        height_column: Column with heights in metres.

    Returns:
        DataFrame with ``contact_resultant`` and ``contact_resultant_dir``, indexed like ``fp``.
    """
    from footprint_attributes.position import contact_force_vectors

    g = _clean_utm(fp)
    h = pd.to_numeric(fp[height_column], errors="coerce") if height_column in fp else pd.Series(np.nan, index=fp.index)
    g[height_column] = h.fillna(h.median() if h.notna().any() else 3.0).to_numpy()
    g = g.reset_index(drop=True)
    _, res = contact_force_vectors(g, height_column=height_column)
    out = pd.DataFrame(index=range(len(g)), columns=["contact_resultant", "contact_resultant_dir"], dtype=float)
    if len(res):
        vec = np.vstack(res["vector"].to_numpy()).astype(float)
        ids = res["geom_id"].to_numpy()
        out.loc[ids, "contact_resultant"] = np.hypot(vec[:, 0], vec[:, 1])
        out.loc[ids, "contact_resultant_dir"] = _bearing(vec)
    out.index = fp.index
    return out.round(3)


# -- rasters ---------------------------------------------------------------------------------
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


def thematic_rasters(work, gdf: gpd.GeoDataFrame | None = None, min_pixel_m: float = 0.5, res_m: float = 3.0):
    """Low-resolution rasters of the thematic map, all hidden until a topic switches them on.

    Layers (when the data exist): DTM elevation and hillshade (FABDEM, else Copernicus GLO-30;
    cached under ``work/height``), GBA and consolidated building height, the roof class raster,
    first-construction and last-modification year, and the WSF settlement year. Aerial imagery is
    left to the basemaps. Nothing is shown finer than ``min_pixel_m`` metres per pixel.

    Args:
        work: Work directory of the pipeline steps.
        gdf: Exposure GeoDataFrame (rasterised per building; the DTM covers its extent).
        min_pixel_m: Finest displayed pixel size in metres (0.5 or coarser).
        res_m: Pixel size in metres of the rasterised building columns.

    Returns:
        List of ``fancymaps.RasterLayer``.
    """
    import fancymaps as fm

    from .modules import ROOF_LABELS
    from .viz import _dtm, _max_pixels

    work = Path(work)
    layers: list = []

    def add(path, name, **kw):
        if path and Path(path).exists():
            layers.append(fm.RasterLayer(str(path), name, max_pixels=_max_pixels(path, min_pixel_m),
                                         visible=False, **kw))

    hdir = work / "height"
    if gdf is not None:
        dtm, src = _dtm(tuple(gdf.to_crs(4326).total_bounds), work)
        if dtm is not None:
            label = {"fabdem": "FABDEM", "copernicus": "Copernicus GLO-30"}[src]
            add(dtm, f"DTM hillshade ({label}, 30 m)", hillshade=True, cmap="gray", opacity=0.6)
            add(dtm, f"DTM elevation ({label}, 30 m)", cmap="terrain", opacity=0.7, unit="m")
        add(_rasterize(gdf, "gba_height", hdir / "gba_height.tif", res_m), f"GBA building height ({res_m:g} m)",
            cmap="magma", opacity=0.75, unit="m", vmin=0)
        add(_rasterize(gdf, "height", hdir / "height.tif", res_m), f"Consolidated height ({res_m:g} m)",
            cmap="magma", opacity=0.75, unit="m", vmin=0)
    roof_tif = work / "roof" / "roof_material_classes.tif"
    labels = {i: lab.replace('_', ' ') for i, lab in enumerate(ROOF_LABELS)}
    if roof_tif.exists():  # codes are the index in ROOF_LABELS (checked against the cluster mapping)
        layers.append(fm.RasterLayer(str(roof_tif), "Roof class raster (4 m)", opacity=0.8, visible=False,
                                     classes=ROOF_COLORS, class_labels=labels, nodata=-1,
                                     max_pixels=_max_pixels(roof_tif, min_pixel_m)))
    elif gdf is not None and "roof_material" in gdf:
        cls = {lab: i for i, lab in enumerate(ROOF_LABELS)}
        cls["metallic"] = cls["metalic"]
        p = _rasterize(gdf, "roof_material", hdir.parent / "roof" / "roof_material_rasterized.tif", res_m, cls)
        if p:
            layers.append(fm.RasterLayer(str(p), "Roof class raster (rasterised)", opacity=0.8, visible=False,
                                         classes={i + 1: c for i, c in ROOF_COLORS.items()},
                                         class_labels={i + 1: v for i, v in labels.items()}))
    ydir = work / "year"
    if gdf is not None:
        for col, label in (("first_construction_year", "First construction year"),
                           ("last_modification_year", "Last modification year")):
            add(_rasterize(gdf, col, ydir / f"{col}.tif", res_m), f"{label} ({res_m:g} m)",
                cmap="viridis", vmin=1975, vmax=2025, opacity=0.8, unit="year")
    add(ydir / "cache" / "wsf" / "wsf_evolution_aoi.tif", "Settlement year (WSF, 30 m)",
        cmap="viridis", vmin=1985, vmax=2015, nodata=0, opacity=0.7, unit="year")
    return layers


# -- topics ----------------------------------------------------------------------------------
def _has(cols, *names):
    return [n for n in names if n in cols]


def thematic_topics(gdf: gpd.GeoDataFrame, rasters=None):
    """The thematic Topic presets for the columns present in ``gdf``.

    Topics: Footprints, Height (3D), Roof, Year, Building sizes (2D, arrows), Shape (3D, per norm)
    and Block position (2D, force arrows). A topic is left out when its columns are missing.

    Args:
        gdf: Exposure GeoDataFrame (after :func:`derive_columns`).
        rasters: Raster layers from :func:`thematic_rasters` (topics switch them on by name).

    Returns:
        List of ``fancymaps.Topic``.
    """
    from fancymaps import Arrow, Topic

    cols = list(gdf.columns)
    cset = set(cols)
    topics = []

    # 1. footprints
    if "source" in cset:
        counts = gdf["source"].value_counts()
        desc = "Footprints per source: " + ", ".join(f"{k} {v}" for k, v in counts.items())
        srcs = [c for c in cols if c.endswith("_height") or c.endswith("_n_floors")]
        topics.append(Topic("Footprints", "source", ["source"], "2d", [], popup=["id", "source", *srcs[:6]],
                            description=desc))

    # 2. height
    hsrc = [f"{s}_height" for s in HEIGHT_SOURCES if f"{s}_height" in cset]
    fsrc = [c for c in cols if c.endswith("_n_floors") and c not in ("n_floors",)]
    diffs = [c for c in cols if c.startswith("diff_") and c.endswith(tuple(hsrc)) or c == "height_source_range"]
    if "height" in cset:
        attrs = _has(cset, "height", "n_floors", "height_source", "n_floors_source", *hsrc, *fsrc, *diffs)
        topics.append(Topic("Height", "height", attrs, "3d", ["DTM hillshade", "Consolidated height"],
                            available_rasters=["DTM", "GBA", "Consolidated height"],
                            popup=attrs, description="Height per building, height rasters (GBA, consolidated), "
                            "DTM and the differences between height sources."))

    # 3. roof
    roof = [c for c in cols if c.startswith("roof_") and c not in ("roof_building_id",)]
    if "roof_material" in cset:
        attrs = _has(cset, "roof_material", "roof_swir_albedo", "roof_ndbi", "roof_clay_ratio",
                     "roof_spectral_flatness", "roof_majority_fraction", "roof_shadow_dominated_flag",
                     "roof_classification_status", "roof_cluster_distance_margin", "roof_nodata_fraction")
        topics.append(Topic("Roof", "roof_material", attrs, "2d", ["Roof class raster"],
                            available_rasters=["Roof class"], popup=roof,
                            basemap="satellite", description="Roof material per building and the roof class raster."))

    # 4. year
    ys = _has(cset, "first_construction_year", "last_modification_year", "year", "year_source",
              "modification_span_years", *YEAR_SOURCES.values(), "first_construction_consensus",
              "construction_date_agreement", "first_construction_difference")
    ydiff = [c for c in cols if c.startswith("diff_year_")]
    if ys:
        attrs = list(dict.fromkeys(ys + ydiff))
        topics.append(Topic("Year", attrs[0], attrs, "3d", ["First construction year", "Last modification year"],
                            available_rasters=["year"],
                            popup=attrs, description="First construction and last modification year per building, "
                            "per-source years and their differences, with year rasters."))

    # 5. building sizes
    sz = [c for c in cols if c.startswith("size_")]
    if "size_L1" in cset:
        arrows = [
            Arrow("size_dir1", "size_L1", color=SIZE_COLORS["L1"], label="L1 (long side)", bidirectional=True, style="dimension"),
            Arrow("size_dir2", "size_L2", color=SIZE_COLORS["L2"], label="L2 (short side)", bidirectional=True, style="dimension"),
        ]
        if "size_a1" in cset:
            arrows.append(Arrow("size_dir1", "size_a1", color=SIZE_COLORS["a"], label="a1 (main body along L1)", style="dimension"))
        if "size_b" in cset:
            arrows.append(Arrow("size_b_dir", "size_b", color=SIZE_COLORS["b"], label="b (setback)", style="dimension"))
            arrows.append(Arrow("size_c_dir", "size_c", color=SIZE_COLORS["c"], label="c (setback depth)", style="dimension"))
        topics.append(Topic("Building sizes", "size_L1", [c for c in sz if "dir" not in c], "2d", [], arrows=arrows,
                            popup=sz, description="Plan dimensions: L1, L2, a, setback b/c (arrows at true length)."))

    # 6. shape
    norms = [c for c in cols if c.split("_")[0] in ("EC8", "GNDTII", "ASCE7", "NTC23", "CSCR2010")
             or c.startswith("compliance_")]
    extra = _has(cset, "polsby_popper", "convex_hull_irregularity", "inertia_circle_ratio",
                 "slenderness_bbox", "slenderness_inertia")
    if norms or extra:
        attrs = [c for c in norms + extra if not c.startswith("compliance_")] + [c for c in norms if c.startswith("compliance_")]
        topics.append(Topic("Shape", attrs[0], attrs, "3d", [], popup=attrs,
                            description="Shape regularity parameters by norm (EC8, GNDT-II, ASCE 7, NTC 23, "
                            "CSCR 2010) and their compliance."))

    # 7. block position
    pos = [c for c in cols if c == "blockPosition" or c.startswith("contact_")]
    if "blockPosition" in cset:
        arrows = []
        if "contact_resultant_dir" in cset:
            scale = 1.0
            if "contact_force" in cset and gdf["contact_force"].notna().any():
                q = float(gdf["contact_force"].quantile(0.95))
                scale = 18.0 / q if q > 0 else 1.0
            arrows = [Arrow("contact_resultant_dir", "contact_force", scale=scale, color=SIZE_COLORS["L1"],
                            label="Net contact force (towards the touching neighbours)")]
        topics.append(Topic("Block position", "blockPosition", _has(cset, "blockPosition", "contact_force",
                            "contact_confinementRatio", "contact_angularAcc", "contact_angle"), "2d", [],
                            arrows=arrows, popup=pos,
                            description="Position in the block and wall-contact forces (arrow length ~ force)."))
    return topics


def _warn_skip(step: str, exc: Exception) -> None:
    warnings.warn(f"{step} skipped: {exc}", stacklevel=2)
