"""Thematic maps: derived columns, building sizes/forces, rasters and the Topic presets."""

from __future__ import annotations

import itertools
import warnings
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd

#: Height sources, best first (``<name>_height`` columns).
HEIGHT_SOURCES = ["photo", "cadaster", "vantor", "survey", "overture", "osm", "gba", "microsoft"]
#: Per-source year columns, best first: ``{short name: column}``.
YEAR_SOURCES = {
    "cadaster": "cadaster_year", "survey": "survey_year",
    "wsf": "wsf_firstConstructionYear", "ghsl": "ghsl_firstConstructionYear",
}
#: Light gray of the buildings in topics that do not colour them (Building sizes).
NEUTRAL_GRAY = "#d9d9d9"
#: Roof class raster codes written by roof_material (index in ``ROOF_LABELS``) and their colours.
ROOF_COLORS = {0: "#8744ad", 1: "#4299e1", 2: "#f2e3b3", 3: "#6b7280"}


# -- derived columns --------------------------------------------------------------------------
def _camel(column: str) -> str:
    """``overture_height`` -> ``overtureHeight`` (the prefix underscore folds into camelCase inside ``diff_`` names)."""
    head, *rest = column.split("_")
    return head + "".join(w[:1].upper() + w[1:] for w in rest)


def _cap(text: str) -> str:
    return text[:1].upper() + text[1:]


def _first_available(df: pd.DataFrame, columns: list[str]) -> pd.Series:
    """Per row the value of the first column (in order) that is not missing."""
    out = pd.Series(np.nan, index=df.index, dtype=float)
    for c in columns:
        if c in df.columns:
            out = out.fillna(pd.to_numeric(df[c], errors="coerce"))
    return out


#: Columns with the structural system of a building known from the field, best first.
TRUTH_COLUMNS = ("survey_structuralSystem", "cadaster_structuralSystem")
PROB_COLUMN = "ml_structuralSystemProbabilities"


def derive_columns(gdf: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """Add cheap derived columns: height/year differences between sources and the year span.

    Adds ``diff_<a>Minus<B>`` for every pair of available ``<source>_height`` columns (better source
    first, e.g. ``diff_overtureHeightMinusGbaHeight``), ``heightSourceRange`` (max - min over sources),
    per-source year differences (``diff_yearCadasterMinusWsf``) and ``modificationSpanYears`` (last
    modification minus first construction, each taken from the best source that has it: cadaster, survey,
    then remote sensing). Existing columns are kept.

    Args:
        gdf: Exposure GeoDataFrame.

    Returns:
        A copy with the extra columns.
    """
    out = gdf.copy()
    hcols = [f"{s}_height" for s in HEIGHT_SOURCES if f"{s}_height" in out.columns]
    num = {c: pd.to_numeric(out[c], errors="coerce") for c in hcols}
    for a, b in itertools.combinations(hcols, 2):
        name = f"diff_{_camel(a)}Minus{_cap(_camel(b))}"
        if name not in out:
            out[name] = (num[a] - num[b]).round(2)
    if len(hcols) > 1 and "heightSourceRange" not in out:
        both = pd.concat([num[c] for c in hcols], axis=1)
        out["heightSourceRange"] = (both.max(axis=1) - both.min(axis=1)).where(both.notna().sum(axis=1) > 1).round(2)
    truth = [c for c in TRUTH_COLUMNS if c in out.columns]
    if truth and "ml_structuralSystem" in out and "mlAgreement" not in out:
        known = out[truth].bfill(axis=1).iloc[:, 0]
        ml = out["ml_structuralSystem"].astype("string")
        out["mlAgreement"] = pd.Series("no true label", index=out.index).mask(
            known.notna() & ml.notna(), (known.astype("string") == ml).map({True: "agrees", False: "differs"}))
    ycols = {k: c for k, c in YEAR_SOURCES.items() if c in out.columns}
    for (ka, ca), (kb, cb) in itertools.combinations(ycols.items(), 2):
        name = f"diff_year{_cap(ka)}Minus{_cap(kb)}"
        if name not in out:
            out[name] = pd.to_numeric(out[ca], errors="coerce") - pd.to_numeric(out[cb], errors="coerce")
    if "modificationSpanYears" not in out:
        first = _first_available(out, ["cadaster_firstConstructionYear", "cadaster_year", "survey_firstConstructionYear",
                                       "survey_year", "rs_firstConstructionYear"])
        last = _first_available(out, ["cadaster_lastModificationYear", "survey_lastModificationYear",
                                      "rs_lastModificationYear"])
        if last.notna().any() and first.notna().any():
            out["modificationSpanYears"] = last - first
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

    Columns (metres / degrees clockwise from north): ``sizeL1`` (long side), ``sizeL2``,
    ``sizeA1``/``sizeA2`` (main rectangle along the two axes), ``sizeB``/``sizeC`` (dominant
    setback along/across its axis), ``sizeSetbackRatio`` (b / its side), ``sizeDir1``,
    ``sizeDir2``, ``sizeBDir``, ``sizeCDir``.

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
        "sizeL1": L1, "sizeL2": L2, "sizeA1": np.asarray(ax["a1"], float),
        "sizeA2": np.asarray(ax["a2"], float), "sizeB": b, "sizeC": np.asarray(ax["c"], float),
        "sizeSetbackRatio": b / np.maximum(side, 1e-9),
        "sizeDir1": _bearing(d1), "sizeDir2": _bearing(d2),
        "sizeBDir": _bearing(b_dir),
        "sizeCDir": _bearing(np.asarray(ax["c_dir"], float)),
    }, index=fp.index)
    return out.round(3)


def _pack(seg: np.ndarray, centre: np.ndarray) -> list[list[int]]:
    """Pack ``(N, 4)`` segments (x1, y1, x2, y2 in metres) as integer decimetres relative to ``centre`` (N, 2)."""
    rel = (seg - np.tile(centre, 2)) * 10.0
    return [[int(round(v)) for v in row] for row in rel]


def arrow_columns(fp: gpd.GeoDataFrame, height_column: str = "height", max_contacts: int = 8,
                  force_percentile: float = 80.0, force_max_side_factor: float = 1.5) -> pd.DataFrame:
    """Geometry of the arrows of the Building sizes and Block position topics (hidden ``_arr_*`` columns).

    Every value is a flat list ``[x1, y1, x2, y2, ...]`` of segments in integer decimetres east/north of the
    centre of the building's bounding box (see ``fancymaps.pack_segments``), so it can be drawn in the page
    at its true place and length. It is computed from the footprint geometry, so it is not stored in the GeoPackage.

    - ``_arr_L1`` / ``_arr_L2``: the two plan dimensions, through the centroid along the box axes.
    - ``_arr_a1`` / ``_arr_a2``: the main rectangle of the footprint (placed at its own centre).
    - ``_arr_b`` / ``_arr_c``: the dominant setback, at the setback itself (its own extent and centroid).
    - ``_arr_forces``: one segment per touching wall (at the wall's midpoint) and ``_arr_resultant``: the net
      force at the building centroid. All use the **same scale** (metres of arrow per unit of force): the one
      at which the ``force_percentile``-th percentile (default 80) of the arrows, measured as force over the
      longer plan side of their building, is as long as that side. The longer plan side is only a guide: the
      other ~20% of arrows are longer and are not cut, only limited to ``force_max_side_factor`` (default 1.5) times
      that side so an extreme force cannot draw an arrow across the neighbourhood.
      Only the ``max_contacts`` largest contacts of a building are drawn.

    Args:
        fp: Footprints with a height column (missing heights use the median).
        height_column: Column with heights in metres (weights the wall forces).
        max_contacts: Contact arrows kept per building.
        force_percentile: Percentile of force / plan side that sets the common arrow scale.
        force_max_side_factor: Longest arrow, in times the longer plan side of its building (default 1.5).

    Returns:
        DataFrame indexed like ``fp`` with the ``_arr_*`` columns (None where not available). The common force
        scale is in ``attrs["force_scale"]`` (metres per unit of force).
    """
    from footprint_attributes.geometry import min_bounding_box
    from footprint_attributes.notebook_utils import basic_length_axis
    from footprint_attributes.position import contact_force_vectors

    g = _clean_utm(fp).reset_index(drop=True)
    n = len(g)
    bounds = g.geometry.bounds.to_numpy()
    centre = np.column_stack([(bounds[:, 0] + bounds[:, 2]) / 2, (bounds[:, 1] + bounds[:, 3]) / 2])
    L1, d1, L2, d2 = (np.asarray(v, float) for v in min_bounding_box(g))
    ax = basic_length_axis(g, L1, d1, L2, d2)

    def centered(anchor, vec):
        anchor, vec = np.asarray(anchor, float), np.asarray(vec, float)
        return np.hstack([anchor - vec / 2, anchor + vec / 2])

    segs = {
        "L1": centered(ax["centroids"], d1 * L1[:, None]),
        "L2": centered(ax["centroids"], d2 * L2[:, None]),
        "a1": centered(ax["a_centers"], d2 * np.asarray(ax["a1"], float)[:, None]),
        "a2": centered(ax["a_centers"], d1 * np.asarray(ax["a2"], float)[:, None]),
        "b": np.hstack([np.asarray(ax["b_start"], float), np.asarray(ax["b_start"], float) + np.asarray(ax["b_vector"], float)]),
        "c": np.hstack([np.asarray(ax["c_start"], float), np.asarray(ax["c_start"], float) + np.asarray(ax["c_vector"], float)]),
    }
    out = pd.DataFrame({f"_arr_{k}": _pack(v, centre) for k, v in segs.items()}, index=range(n))

    h = pd.to_numeric(fp[height_column], errors="coerce").to_numpy() if height_column in fp else np.full(n, np.nan)
    g[height_column] = np.where(np.isnan(h), np.nanmedian(h) if np.isfinite(h).any() else 3.0, h)
    edges, res = contact_force_vectors(g, height_column=height_column)
    out["_arr_forces"], out["_arr_resultant"] = None, None
    out.attrs["force_scale"] = 0.0
    if len(edges):
        side = np.maximum(L1, L2)
        ev = np.vstack(edges["vector"].to_numpy()).astype(float)
        rv = np.vstack(res["vector"].to_numpy()).astype(float)
        ratio = np.concatenate([np.hypot(*ev.T) / side[edges["geom_id"].to_numpy()],
                                np.hypot(*rv.T) / side[res["geom_id"].to_numpy()]])
        top = float(np.percentile(ratio, force_percentile))
        scale = 1.0 / top if top > 0 else 0.0   # same for all buildings
        out.attrs["force_scale"] = float(scale)
        out.attrs["force_longer_than_side_share"] = float((ratio * scale > 1.0).mean())
        ea = np.vstack(edges["anchor"].to_numpy()).astype(float)
        ids = edges["geom_id"].to_numpy()
        def limited(vec, ids):  # same scale for all; only absurdly long arrows are shortened
            v = vec * scale
            length = np.maximum(np.hypot(*v.T), 1e-12)
            return v * np.minimum(1.0, force_max_side_factor * side[ids] / length)[:, None]

        ev_c, rv_c = limited(ev, ids), limited(rv, res["geom_id"].to_numpy())
        mag = np.hypot(*ev.T)
        forces: dict[int, list[int]] = {}
        for i in np.unique(ids):
            k = np.where(ids == i)[0]
            k = k[np.argsort(-mag[k])][:max_contacts]
            seg = np.hstack([ea[k], ea[k] + ev_c[k]])
            forces[int(i)] = [v for row in _pack(seg, np.tile(centre[i], (len(k), 1))) for v in row]
        ra = np.vstack(res["anchor"].to_numpy()).astype(float)
        rids = res["geom_id"].to_numpy()
        for j, i in enumerate(rids):
            seg = np.hstack([ra[j], ra[j] + rv_c[j]])[None, :]
            out.at[int(i), "_arr_resultant"] = _pack(seg, centre[int(i)][None, :])[0]
        for i, v in forces.items():
            out.at[i, "_arr_forces"] = v
    out.index = fp.index
    return out


def force_attributes(fp: gpd.GeoDataFrame, height_column: str = "height") -> pd.DataFrame:
    """Direction and size of the net contact force of every building that touches another.

    ``contactResultantDir`` is the bearing (degrees clockwise from north) of the resultant
    wall-contact force, pointing towards the side where the neighbours touch the building (it is
    equal and opposite to the force they exert on it). ``contactResultant`` is its magnitude.
    Buildings without contacts get NaN.

    Args:
        fp: Footprints with a height column (missing heights use the median).
        height_column: Column with heights in metres.

    Returns:
        DataFrame with ``contactResultant`` and ``contactResultantDir``, indexed like ``fp``.
    """
    from footprint_attributes.position import contact_force_vectors

    g = _clean_utm(fp)
    h = pd.to_numeric(fp[height_column], errors="coerce") if height_column in fp else pd.Series(np.nan, index=fp.index)
    g[height_column] = h.fillna(h.median() if h.notna().any() else 3.0).to_numpy()
    g = g.reset_index(drop=True)
    _, res = contact_force_vectors(g, height_column=height_column)
    out = pd.DataFrame(index=range(len(g)), columns=["contactResultant", "contactResultantDir"], dtype=float)
    if len(res):
        vec = np.vstack(res["vector"].to_numpy()).astype(float)
        ids = res["geom_id"].to_numpy()
        out.loc[ids, "contactResultant"] = np.hypot(vec[:, 0], vec[:, 1])
        out.loc[ids, "contactResultantDir"] = _bearing(vec)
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


def _union_bounds(*bounds):
    """Union of ``(minx, miny, maxx, maxy)`` tuples (None entries are skipped)."""
    b = [x for x in bounds if x is not None]
    return (min(x[0] for x in b), min(x[1] for x in b), max(x[2] for x in b), max(x[3] for x in b))


def aoi_bounds(aoi):
    """``(minx, miny, maxx, maxy)`` in EPSG:4326 of an AOI (bbox, shapely geometry, GeoDataFrame, selector) or None."""
    if aoi is None:
        return None
    if hasattr(aoi, "aoi") and not isinstance(aoi, gpd.GeoDataFrame):
        aoi = aoi.aoi
        if aoi is None:
            return None
    if isinstance(aoi, gpd.GeoDataFrame):
        return tuple(float(v) for v in aoi.to_crs(4326).total_bounds)
    if hasattr(aoi, "bounds"):
        return tuple(float(v) for v in aoi.bounds)
    return tuple(float(v) for v in aoi)


def thematic_rasters(work, gdf: gpd.GeoDataFrame | None = None, min_pixel_m: float = 0.5, res_m: float = 3.0,
                     aoi=None):
    """Low-resolution rasters of the thematic map, all hidden until a topic switches them on.

    Layers (when the data exist), whole-AOI ones first:

    - DTM elevation and hillshade (FABDEM, else Copernicus GLO-30; cached under ``work/height``) over the
      AOI (or the footprint extent plus a margin when no ``aoi`` is given);
    - roof class raster (``roof_material_classes_full_extent.tif``, the whole imagery extent; else the
      building-only class raster, else buildings rasterised from ``rs_roof``) and the ``rs_clayRatio``
      raster of roof_material;
    - year raster: the latest of first construction and last modification year per 30 m pixel over the whole
      area (``building_year.year_raster``); only when it cannot be built, first-construction and
      last-modification year rasterised from the buildings;
    - the WSF settlement year, and GBA / consolidated height rasterised from the buildings (3 m).

    Aerial imagery is left to the basemaps. Nothing is shown finer than ``min_pixel_m`` metres per pixel.

    Args:
        work: Work directory of the pipeline steps.
        gdf: Exposure GeoDataFrame (rasterised per building; the DTM covers its extent).
        min_pixel_m: Finest displayed pixel size in metres (0.5 or coarser).
        res_m: Pixel size in metres of the rasterised building columns.
        aoi: AOI (bbox, geometry, GeoDataFrame or selector) the DTM should cover; default the footprints.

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
    fp_bounds = tuple(float(v) for v in gdf.to_crs(4326).total_bounds) if gdf is not None else None
    if fp_bounds is not None or aoi is not None:
        dtm, src = _dtm(_union_bounds(fp_bounds, aoi_bounds(aoi)), work)
        if dtm is not None:
            label = {"fabdem": "FABDEM", "copernicus": "Copernicus GLO-30"}[src]
            add(dtm, f"DTM hillshade ({label}, 30 m)", hillshade=True, cmap="gray", opacity=0.6)
            add(dtm, f"DTM elevation ({label}, 30 m)", cmap="terrain", opacity=0.7, unit="m")
    if gdf is not None:
        add(_rasterize(gdf, "gba_height", hdir / "gba_height.tif", res_m), f"GBA building height ({res_m:g} m)",
            cmap="magma", opacity=0.75, unit="m", vmin=0)
        add(_rasterize(gdf, "height", hdir / "height.tif", res_m), f"Consolidated height ({res_m:g} m)",
            cmap="magma", opacity=0.75, unit="m", vmin=0)

    # roof: class raster over the whole imagery extent, then the remote-sensing index rasters
    rdir = work / "roof"
    labels = {i: lab.replace('_', ' ') for i, lab in enumerate(ROOF_LABELS)}
    full, bld = rdir / "roof_material_classes_full_extent.tif", rdir / "roof_material_classes.tif"
    for tif, name in ((full, "Roof class raster (4 m, whole AOI)"), (bld, "Roof class raster (4 m, buildings)")):
        if tif.exists():  # codes are the index in ROOF_LABELS (checked against the cluster mapping)
            layers.append(fm.RasterLayer(str(tif), name, opacity=0.6, visible=False, classes=ROOF_COLORS,
                                         class_labels=labels, nodata=-1, max_pixels=_max_pixels(tif, min_pixel_m)))
            break
    else:
        if gdf is not None and "rs_roof" in gdf:
            cls = {lab: i for i, lab in enumerate(ROOF_LABELS)}
            cls["metallic"] = cls["metalic"]
            p = _rasterize(gdf, "rs_roof", rdir / "roof_class_rasterized.tif", res_m, cls)
            if p:
                layers.append(fm.RasterLayer(str(p), "Roof class raster (rasterised buildings)", opacity=0.6,
                                             visible=False, classes={i + 1: c for i, c in ROOF_COLORS.items()},
                                             class_labels={i + 1: v for i, v in labels.items()}))
    # NaN outside the valid imagery is the files' own nodata (RasterLayer honours it, so those pixels stay transparent)
    add(rdir / "rs_clayRatio.tif", "Clay ratio (rs_clayRatio, 20 m)", cmap="viridis", opacity=0.7)
    # multispectral image used for the roof classes: bands B02 B03 B04 B05 B06 B07 B08 B8A B09 B11 B12
    ms = rdir / "sentinel_preprocessed_10m.tif"
    add(ms, "Multispectral image (Sentinel-2, true colour, 10 m)", rgb=(3, 2, 1), vmin=0.02, vmax=0.25, opacity=1.0,
        info="Sentinel-2 bands B04, B03 and B02 as red, green and blue.")
    add(ms, "Multispectral image (Sentinel-2, false colour, 10 m)", rgb=(7, 3, 2), vmin=0.02, vmax=0.5, opacity=1.0,
        info="Sentinel-2 bands B08, B04 and B03 as red, green and blue. Vegetation is red.")

    # year: one raster for the whole area; per-building rasters only as a fallback
    ydir = work / "year"
    yr = None
    try:
        from building_year import year_raster

        yr = year_raster(ydir / "cache", ydir / "cache" / "year" / "year_raster.tif")
    except Exception as exc:  # no WSF/GHSL cache (every building had a cadaster or survey year) or old package
        warnings.warn(f"whole-area year raster not available ({exc}); rasterising the building years instead")
    if yr is not None:
        add(yr, "Year (latest of construction and modification, 30 m)", cmap=fm.presets.YEAR_RAMP, vmin=1985, vmax=2025,
            nodata=0, opacity=0.75, unit="year")
    elif gdf is not None:
        for col, label in (("rs_firstConstructionYear", "First construction year"),
                           ("rs_lastModificationYear", "Last modification year"), ("year", "Year")):
            add(_rasterize(gdf, col, ydir / f"{col}.tif", res_m), f"{label} (buildings, {res_m:g} m)",
                cmap="viridis", vmin=1975, vmax=2025, opacity=0.8, unit="year")
    add(ydir / "cache" / "wsf" / "wsf_evolution_aoi.tif", "Settlement year (WSF, 30 m)",
        cmap="viridis", vmin=1985, vmax=2015, nodata=0, opacity=0.7, unit="year")
    return layers


# -- topics ----------------------------------------------------------------------------------
def _has(cols, *names):
    return [n for n in names if n in cols]


def _layer_names(rasters) -> list[str]:
    return [getattr(r, "name", str(r)) for r in (rasters or [])]


def _pick(names: list[str], *fragments: str) -> list[str]:
    """The fragments that match at least one layer name (a topic only lists rasters that exist)."""
    return [f for f in fragments if any(f in n for n in names)]


def thematic_topics(gdf: gpd.GeoDataFrame, rasters=None):
    """The thematic Topic presets for the columns present in ``gdf``.

    Topics: Footprints, Height (3D), Roof, Year, Building sizes (2D, light gray, arrows), Shape (3D, per norm)
    and Block position (2D, force arrows). A topic is left out when its columns are missing.
    Choosing a topic switches every raster off and then only the topic's default rasters on:
    Height -> DTM elevation, Roof -> roof class, Year -> the whole-area year raster;
    the other topics start without rasters.

    Args:
        gdf: Exposure GeoDataFrame (after :func:`derive_columns`).
        rasters: Raster layers from :func:`thematic_rasters` (defaults are only set for layers that exist).

    Returns:
        List of ``fancymaps.Topic``.
    """
    from fancymaps import Arrow, Topic

    cols = list(gdf.columns)
    cset = set(cols)
    names = _layer_names(rasters)
    topics = []

    # 1. footprints
    if "geometrySource" in cset:
        counts = gdf["geometrySource"].value_counts()
        desc = "Footprints per source: " + ", ".join(f"{k} {v}" for k, v in counts.items())
        srcs = [c for c in cols if c.endswith("_height") or c.endswith("_nFloors")]
        topics.append(Topic("Footprints", "geometrySource", ["geometrySource"], "3d", [],
                            popup=["id", "geometrySource", *srcs[:6]], default_rasters=[], description=desc))

    # 2. height: the DTM comes up with the topic
    hsrc = [f"{s}_height" for s in HEIGHT_SOURCES if f"{s}_height" in cset]
    fsrc = [c for c in cols if c.endswith("_nFloors")]
    diffs = [c for c in cols if c.startswith("diff_") and c.endswith(tuple(_cap(_camel(h)) for h in hsrc)) or c == "heightSourceRange"]
    if "height" in cset:
        attrs = _has(cset, "height", "nFloors", "heightSource", "heightColumn", "nFloorsSource", "nFloorsColumn",
                     *hsrc, *fsrc, *diffs)
        topics.append(Topic("Height", "height", attrs, "3d", [],
                            available_rasters=_pick(names, "DTM", "GBA", "Consolidated height"),
                            default_rasters=_pick(names, "DTM elevation"),
                            popup=attrs, description="Height per building, height rasters (GBA, consolidated), "
                            "DTM and the differences between height sources."))

    # 3. roof: class raster and a remote-sensing index raster
    roof = [c for c in cols if c.startswith("rs_roof")]
    if "rs_roof" in cset:
        attrs = _has(cset, "rs_roof", "rs_roofShare", "rs_clayRatio")
        indices = [c for c in cols if c in attrs and c not in ("rs_roof", "rs_roofShare")]
        topics.append(Topic("Roof", "rs_roof", attrs, "3d", [],
                            available_rasters=_pick(names, "Multispectral image", "Roof class", "Clay ratio"),
                            default_rasters=_pick(names, "Multispectral image (Sentinel-2, true colour") or _pick(names, "Roof class"),
                            popup=list(dict.fromkeys([*roof, *indices])),
                            description="Roof material per building, the multispectral image, the roof class raster "
                            "and the clay-ratio raster."))

    # 4. year: the combined whole-area raster
    ys = _has(cset, "year", "yearSource", "rs_firstConstructionYear", "rs_lastModificationYear",
              "modificationSpanYears", *YEAR_SOURCES.values(), "rs_firstConstructionConsensus",
              "rs_constructionDateAgreement", "rs_firstConstructionDifference")
    ydiff = [c for c in cols if c.startswith("diff_year")]
    if ys:
        attrs = list(dict.fromkeys(ys + ydiff))
        year_layers = _pick(names, "Year (latest", "Year (buildings", "First construction year", "Last modification year")
        topics.append(Topic("Year", attrs[0], attrs, "3d", [],
                            available_rasters=year_layers + _pick(names, "Settlement year"),
                            default_rasters=year_layers[:1],
                            popup=attrs, description="Year per building (cadaster > survey > remote sensing), "
                            "per-source years and their differences, with the whole-area year raster."))

    # 4a. structural system: categorical colours, grey where empty
    ss = _has(cset, "structuralSystemDetail", "structuralSystem", "structuralSystemSource", "cadaster_structuralSystem",
              "survey_structuralSystem", "ml_structuralSystem")
    if "structuralSystem" in cset or "structuralSystemDetail" in cset:
        first = "structuralSystemDetail" if "structuralSystemDetail" in cset else "structuralSystem"
        truth = [c for c in TRUTH_COLUMNS if c in cset]
        dist = {PROB_COLUMN: truth} if PROB_COLUMN in cset else None
        topics.append(Topic("Structural system", first, ss, "3d", [], default_rasters=[],
                            popup=[*ss, *([PROB_COLUMN] if dist else [])], distributions=dist,
                            description="Specific structural system (survey > cadaster > ml), the broad category and the source. "
                            "Grey where empty."))
        if "ml_structuralSystemEntropy" in cset:
            unc = _has(cset, "ml_structuralSystemEntropy", "ml_structuralSystemMargin", "mlAgreement", "structuralSystem")
            topics.append(Topic("Structural system model", unc[0], unc, "3d", [], default_rasters=[],
                                popup=[*ss, *_has(cset, "ml_structuralSystemModel", "ml_structuralSystemEntropy",
                                                  "ml_structuralSystemMargin", "mlAgreement"), *([PROB_COLUMN] if dist else [])],
                                distributions=dist,
                                description="How sure the structural system model is. High entropy and a low margin mean "
                                "the model is unsure. With true labels, the agreement of the model with them."))

    # 4b. quality: categorical colours, grey where empty
    qs = _has(cset, "codeQuality", "constructionQuality", "year")
    if "codeQuality" in cset or "constructionQuality" in cset:
        first = "codeQuality" if "codeQuality" in cset else "constructionQuality"
        topics.append(Topic("Quality", first, qs, "3d", [], default_rasters=[], popup=qs,
                            description="Code quality (from the year) and construction quality (from your polygons). "
                            "Grey where empty."))

    # 5. building sizes: light gray buildings (no colour); L1/L2 are thick arrows, a/b/c thin dimension lines with an
    #    end tick (no head) at the main shape (a, solid) and at the setback (b, c, dotted)
    sz = [c for c in cols if c.startswith("size")]
    if "sizeL1" in cset and "_arr_L1" in cset:
        arrows = [
            Arrow(segments="_arr_L1", label="L1 (long side)", style="arrow", bidirectional=True, width=3.0),
            Arrow(segments="_arr_L2", label="L2 (short side)", style="arrow", bidirectional=True, width=3.0),
            Arrow(segments="_arr_a1", label="a1 (main shape)", style="dimension", width=1.4),
            Arrow(segments="_arr_a2", label="a2 (main shape, other axis)", style="dimension", width=1.4),
            Arrow(segments="_arr_b", label="b (setback)", style="dimension", width=1.4, dash=(0.4, 2.2)),
            Arrow(segments="_arr_c", label="c (setback depth)", style="dimension", width=1.4, dash=(0.4, 2.2)),
        ]
        topics.append(Topic("Building sizes", "sizeL1", [c for c in sz if "Dir" not in c], "2d", [], arrows=arrows,
                            fixed_color=NEUTRAL_GRAY, default_rasters=[],
                            popup=sz, description="Plan dimensions: L1, L2, a, setback b/c (at their true place and length)."))

    # 6. shape
    norms = [c for c in cols if c.split("_")[0] in ("EC8", "GNDTII", "ASCE7", "NTC23", "CSCR2010")
             or c.startswith("compliance_")]
    extra = _has(cset, "polsbyPopper", "convexHullIrregularity", "inertiaCircleRatio",
                 "slendernessBbox", "slendernessInertia")
    if norms or extra:
        attrs = [c for c in norms + extra if not c.startswith("compliance_")] + [c for c in norms if c.startswith("compliance_")]
        topics.append(Topic("Shape", attrs[0], attrs, "3d", [], popup=attrs, default_rasters=[],
                            description="Shape regularity parameters by norm (EC8, GNDT-II, ASCE 7, NTC 23, "
                            "CSCR 2010) and their compliance."))

    # 7. block position: black arrows; individual contact forces thin and grey, the resultant thick and black
    pos = [c for c in cols if c == "blockPosition" or c.startswith("contact")]
    if "blockPosition" in cset:
        arrows = []
        if "_arr_forces" in cset:
            arrows = [
                Arrow(segments="_arr_forces", label="Contact forces", style="arrow", width=1.5, gray=0.55),
                Arrow(segments="_arr_resultant", label="Resultant force", style="arrow", width=3.4, gray=0.0),
            ]
        topics.append(Topic("Block position", "blockPosition", _has(cset, "blockPosition", "contactForce",
                            "contactConfinementRatio", "contactAngularAcc", "contactAngle"), "2d", [],
                            arrows=arrows, popup=pos, default_rasters=[],
                            description="Position in the block and wall-contact forces (arrow length ~ force)."))
    order = ["Footprints", "Height", "Roof", "Year", "Building sizes", "Shape", "Block position",
             "Structural system", "Structural system model", "Quality"]
    return sorted(topics, key=lambda t: order.index(t.name) if t.name in order else len(order))


def _warn_skip(step: str, exc: Exception) -> None:
    warnings.warn(f"{step} skipped: {exc}", stacklevel=2)
