"""One thin adapter per workflow step. Each takes/returns data keyed by footprint ``id``."""

from __future__ import annotations

import functools
import logging
import warnings
from pathlib import Path

import geopandas as gpd
import pandas as pd
import shapely

#: Default footprint_attributes columns (shorthands accepted by footprint_attributes.run).
DEFAULT_ATTRIBUTES = [
    "EC8", "GNDTII", "ASCE7", "NTC23", "CSCR2010", "position", "bearing", "polsbyPopper",
    "convexHullIrregularity", "inertiaCircleRatio",
]
#: Roof labels the K-means cluster ids 0..3 must be matched to.
ROOF_LABELS = ["dark_shadow", "metalic", "light_concrete", "asphalt"]


#: Logger prefixes of the sibling packages; quietened to WARNING inside the step functions.
_NOISY = ("building_year", "building_height", "roof_material", "footprint_downloaders", "footprint_attributes")
#: Set to True (or call :func:`set_verbose`) to see every INFO message of the pipelines.
VERBOSE = False


def set_verbose(flag: bool = True) -> None:
    """Show (True) or hide (False, default) the INFO logs of the underlying pipelines."""
    global VERBOSE
    VERBOSE = bool(flag)


def _quiet(fn):
    """Run ``fn`` with INFO logs and deprecation noise hidden, printing one line per step.

    WARNING-level logs and other warnings (each shown once) are kept.
    """

    @functools.wraps(fn)
    def wrapper(*a, **k):
        if VERBOSE:
            return fn(*a, **k)
        import time

        label = fn.__name__.replace("_", " ")
        print(f"{label}: running ...", flush=True)
        t0 = time.time()
        logging.disable(logging.INFO)  # also covers loggers created during the call
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("once")
                for cat in (DeprecationWarning, PendingDeprecationWarning, FutureWarning, RuntimeWarning):
                    warnings.simplefilter("ignore", cat)
                return fn(*a, **k)
        finally:
            logging.disable(logging.NOTSET)
            print(f"{label}: done in {time.time() - t0:.0f} s", flush=True)

    return wrapper


def _largest_polygon(geom):
    """Largest Polygon of a (repaired) geometry; the geometry itself if it is one polygon."""
    if geom.geom_type == "Polygon":
        return geom
    parts = [p for g in getattr(geom, "geoms", [geom]) for p in (g.geoms if g.geom_type == "MultiPolygon" else [g]) if p.geom_type == "Polygon"]
    return max(parts, key=lambda p: p.area) if parts else geom


def _align(result: pd.DataFrame, base: gpd.GeoDataFrame) -> pd.DataFrame:
    """Return ``result`` without geometry, indexed by the ids of ``base``."""
    df = pd.DataFrame(result.drop(columns="geometry", errors="ignore"))
    for key in ("id", "building_id"):
        if key in df.columns:
            df = df.drop_duplicates(key).set_index(key)
            df.index = df.index.astype(str)
            df.index.name = "id"
            return df
    if len(df) == len(base):  # same order as the input
        df.index = base["id"].to_numpy()
        df.index.name = "id"
        return df
    raise ValueError("Cannot align module output with the footprints (no id column)")


@_quiet
def run_height(fp: gpd.GeoDataFrame, cache: Path, floor_height=None, sources=("gba", "microsoft"),
               height_priority=None, n_floors_priority=None, good_heights=None, good_n_floors=None, source_names=None):
    """Heights: normalize names, complete from GBA/Microsoft, consolidate.

    Column names are ``<source>_height`` (metres) and ``<source>_nFloors`` (floors), with ``survey_`` for
    field surveys and ``cadaster_`` for the cadaster. ``height_priority`` and ``n_floors_priority`` (best
    first) replace the defaults; a column in ``n_floors_priority`` is a floor count (multiplied by the
    floor height when it ranks in ``height_priority``), the others are heights in metres.
    ``good_heights`` / ``good_n_floors`` name the reliable columns for the floor-height statistics.
    ``heightSource`` / ``nFloorsSource`` are source names (``photo``, ``cadaster``, ``vantor``, ``user_survey``,
    ``overture``, ``osm``, ``gba``, ``microsoft``); a column with an unknown prefix is ``user_survey`` unless
    ``source_names={column_or_prefix: name}`` says otherwise.

    Returns ``fp`` plus ``gba_height``/``microsoft_height`` (when looked up),
    ``height``, ``heightSource``, ``heightColumn``, ``nFloors``, ``nFloorsSource`` and ``nFloorsColumn``.
    """
    from building_height import complete_heights, consolidate_heights, normalize_height_columns

    g = normalize_height_columns(fp, columns=[*(height_priority or []), *(n_floors_priority or [])])
    if sources:
        g = complete_heights(g, cache_dir=cache / "height", sources=tuple(sources),
                             height_priority=height_priority, n_floors_priority=n_floors_priority)
    out = consolidate_heights(g, floor_height=floor_height, height_priority=height_priority,
                              n_floors_priority=n_floors_priority, good_heights=good_heights,
                              good_n_floors=good_n_floors,
                              **({"source_names": source_names} if source_names else {}))
    print(floor_height_note(out), flush=True)
    return out


def floor_height_note(gdf) -> str:
    """One line saying which floor height was used and why (user value, data median or default)."""
    fh, src, n = gdf.attrs.get("floor_height"), gdf.attrs.get("floor_height_source"), gdf.attrs.get("floor_height_n", 0)
    if fh is None:
        return "Floor height: not available"
    why = {"user": "given by you",
           "median": f"median height per floor of {n} buildings with a trusted floor count and a trusted height "
                     "(cadaster, survey, Overture or OSM counts)",
           "default": f"default: only {n} buildings have both a trusted floor count and a trusted height; "
                      "the median needs at least 50"}.get(src, str(src))
    return f"Floor height used: {fh:.2f} m ({why})"


@_quiet
def run_year(fp: gpd.GeoDataFrame, out: Path, use_cadaster=True, config=None) -> pd.DataFrame:
    """Years (building_year.assign_years): ``year`` and ``yearSource`` plus the remote-sensing ``rs_*`` years.

    ``rs_firstConstructionYear`` / ``rs_lastModificationYear`` hold only remote-sensing values (empty where a
    cadaster or survey year decided); ``year`` and ``yearSource`` carry the cadaster > survey > remote sensing rule.
    """
    from building_year import assign_years

    res = assign_years(fp, output_dir=out / "year", id_field="id", use_cadaster=use_cadaster, config=config)
    keep = ["year", "yearSource", "rs_firstConstructionYear", "rs_lastModificationYear"]
    # per-source years (WSF, GHSL, cadaster, survey) and their agreement feed the Year topic
    extra = ["wsf_firstConstructionYear", "ghsl_firstConstructionYear", "rs_firstConstructionDifference",
             "rs_constructionDateAgreement", "cadaster_year", "survey_year"]
    df = _align(res, fp)
    return df[keep + [c for c in extra if c in df.columns and c not in keep]]


@_quiet
def roof_prepare(fp: gpd.GeoDataFrame, out: Path, aoi=None, **kw):
    """Imagery, fusion and K-means for the footprints (stops before labelling).

    Args:
        fp: Footprints with ``id``.
        out: Work directory (files go to ``out/roof``).
        aoi: AOI (bbox, geometry, GeoDataFrame or selector). The imagery and the roof rasters
            (class, clay ratio) cover its bounds united with the footprints'; default the footprints.
        **kw: Extra ``roof_material.prepare`` options.
    """
    import roof_material as rm

    from .thematic import _union_bounds, aoi_bounds

    # roof_material needs integer ids; they are mapped back in :func:`roof_finish`
    rfp = gpd.GeoDataFrame({"id": range(1, len(fp) + 1)}, geometry=fp.to_crs(4326).geometry.to_numpy(), crs=4326)
    bounds = _union_bounds(tuple(float(v) for v in rfp.total_bounds), aoi_bounds(aoi))
    return rm.prepare(aoi=bounds, buildings=rfp, output_dir=out / "roof", **kw)


def suggest_roof_labels(cfg) -> dict[int, str]:
    """Brightness-based suggestion (dark_shadow < asphalt < light_concrete < metalic)."""
    from roof_material.assign import cluster_evidence, suggest_labels

    return suggest_labels(cluster_evidence(cfg))


def roof_match(cfg, cluster_labels: dict[int, str] | None = None, auto_accept: bool | None = None):
    """Show the K-means clusters on an interactive map to match ids 0..3 to roof labels.

    Args:
        cfg: Config from :func:`roof_prepare`.
        cluster_labels: Preset ``{id: label}`` (default: brightness suggestion).
        auto_accept: Confirm the preset immediately (default: env ``FANCYMAPS_AUTO_ACCEPT``).

    Returns:
        ``fancymaps.ClassMatcher``; read ``.mapping`` after the user confirms.
    """
    import fancymaps as fm
    from roof_material.assign import CLUSTER_RASTER

    raster = fm.RasterLayer(str(Path(cfg.output_directory) / CLUSTER_RASTER), "roof clusters")
    preset = cluster_labels or suggest_roof_labels(cfg) or None
    return fm.match_classes(raster, ROOF_LABELS, preset=preset, auto_accept=auto_accept,
                            title="Which roof material is each cluster?", unique=True)


#: Columns of roof_material that only exist to run or audit the clustering: cluster numbers are arbitrary
#: labels, the distances are in an abstract feature space and the shadow flag repeats the class.
ROOF_INTERNAL = ("rs_roofMajorityCluster", "rs_roofSecondCluster", "rs_roofSecondShare",
                 "rs_roofMajorityPixelCount", "rs_roofClusterDistanceMean",
                 "rs_roofClusterDistanceMargin", "rs_roofShadowDominated", "rs_roofTotalPixelCount",
                 "rs_roofValidPixelCount", "rs_roofNodataFraction", "rs_roofClassificationStatus")


#: Roof indices that depend on paint, sun/shade, moisture or nearby vegetation. Removed from roof_material;
#: dropped here too so an older roof_material install does not put them back in the database.
ROOF_RETIRED = ("rs_swirAlbedo", "rs_ndbi", "rs_ndvi", "rs_brightness", "rs_spectralFlatness")


@_quiet
def roof_finish(cfg, fp: gpd.GeoDataFrame, mapping: dict[int, str] | None = None,
                keep_internal: bool = False) -> pd.DataFrame:
    """Label every footprint with ``mapping``; returns ``rs_*`` roof columns by id. Never opens a map.

    Args:
        cfg: Config from :func:`roof_prepare`.
        fp: Footprints.
        mapping: ``{cluster_id: label}`` from :func:`roof_match`. If None or incomplete, the
            brightness-based suggestion is used (with a warning).
        keep_internal: Also keep the clustering internals (``ROOF_INTERNAL``). By default only columns
            that mean something on their own are returned: the material, the share of roof pixels
            in that class (empty when unclassified) and the spectral indices.
    """
    import roof_material as rm

    if not mapping or len(mapping) < 4:
        warnings.warn("No complete roof cluster mapping confirmed: using the brightness-based suggestion.")
        mapping = suggest_roof_labels(cfg)
    rm.assign_clusters(cfg, mapping, interactive=False)
    res = rm.finish(cfg)
    df = pd.DataFrame(res.drop(columns="geometry", errors="ignore"))
    df["id"] = fp["id"].to_numpy()[df["id"].astype(int).to_numpy() - 1]
    df = df.drop_duplicates("id").set_index("id").drop(columns="building_id", errors="ignore")
    df = df.rename(columns=lambda c: c if c.startswith("rs_") else f"rs_{c}")
    df = df.drop(columns=[c for c in df.columns if c in ROOF_RETIRED or (c.startswith("rs_B") and c[3:].rstrip("A").isdigit())])
    if not keep_internal:
        if "rs_roofShare" in df and "rs_roof" in df:  # no label -> no share
            df.loc[df["rs_roof"].isna(), "rs_roofShare"] = float("nan")
        df = df.drop(columns=[c for c in ROOF_INTERNAL if c in df.columns])
    return df


@_quiet
def run_attributes(fp: gpd.GeoDataFrame, columns=None, height_column: str | None = None, sizes: bool = True, **kw) -> pd.DataFrame:
    """Seismic footprint attributes (footprint_attributes), plus plan sizes and contact-force vectors.

    Args:
        fp: Footprints with ``id`` (and the height column if given).
        columns: footprint_attributes columns/norms (default :data:`DEFAULT_ATTRIBUTES`).
        height_column: Height column used by the position step.
        sizes: Also add ``sizeL1``, ``sizeL2``, ``sizeA1``... (plan dimensions) and ``contactResultant*`` columns.
    """
    import footprint_attributes

    gdf = fp[["id", "geometry"]].copy()
    # footprint_attributes works in a metric CRS and needs valid, simple polygons: project
    # first (reprojection can break a few geometries), repair, then keep the largest part
    gdf = gdf.to_crs(gdf.estimate_utm_crs())
    gdf["geometry"] = [_largest_polygon(g) for g in shapely.make_valid(gdf.geometry.to_numpy())]
    cfg = {"columns": list(columns or DEFAULT_ATTRIBUTES)}
    if height_column is not None and height_column in fp:
        h = pd.to_numeric(fp[height_column], errors="coerce")
        if h.isna().any():  # position/contact forces need a height for every building
            fill = float(h.median()) if h.notna().any() else 3.0
            warnings.warn(
                f"{int(h.isna().sum())} buildings have no height: the median ({fill:.1f} m) is used "
                "only to compute the position attributes; the 'height' column stays empty.",
                stacklevel=2,
            )
            h = h.fillna(fill)
        gdf[height_column] = h.to_numpy()
        cfg["position"] = {"height_column": height_column}
        gdf["height"] = h.to_numpy()  # NTC23_heightSlenderness reads the height from a column called "height"
    res = footprint_attributes.run(gdf, config=cfg, **kw)
    df = _align(res, fp).drop(columns=[c for c in (height_column, "height") if c], errors="ignore")
    if sizes:  # plan dimensions and contact-force vectors for the thematic map (arrows)
        from .thematic import force_attributes, size_attributes

        for step, fn in (("building sizes", lambda: size_attributes(fp)),
                         ("contact-force vectors", lambda: force_attributes(
                             fp.assign(**{height_column: h}) if height_column and height_column in fp else fp,
                             height_column or "height"))):
            try:
                extra = fn()
                extra.index = df.index
                df = pd.concat([df, extra.drop(columns=[c for c in extra if c in df], errors="ignore")], axis=1)
            except Exception as exc:  # optional extras must not break the pipeline
                warnings.warn(f"{step} skipped: {exc}", stacklevel=2)
    return df
