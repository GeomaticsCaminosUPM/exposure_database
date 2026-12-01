"""Main entry point: :func:`build`."""

from __future__ import annotations

import warnings
from pathlib import Path

import geopandas as gpd
import pandas as pd

from . import modules


def _aoi_geometry(aoi):
    """Accept an ``AOISelector`` (``.aoi``), a bbox, geometry, GeoDataFrame or file."""
    if hasattr(aoi, "aoi") and not isinstance(aoi, gpd.GeoDataFrame):
        if aoi.aoi is None:
            raise ValueError("The AOI has not been accepted yet (draw, load or type an AOI on the map first).")
        return aoi.aoi
    return aoi


def get_footprints(
    footprints=None,
    aoi=None,
    sources=None,
    cache_dir=None,
    *,
    vantor=None,
    fill_gaps="auto",
    column_map=None,
) -> gpd.GeoDataFrame:
    """Footprints (EPSG:4326, no overlaps) from an uploaded file and/or prioritized downloads.

    Args:
        footprints: Own footprints (path or GeoDataFrame); ranked above every source.
            Height columns must use the normalized names (``photo_height``...);
            legacy names such as ``drone_height`` are renamed with a warning.
        aoi: AOI (bbox, geometry, GeoDataFrame, file or ``AOISelector``). Required to download.
        sources: Source names in priority order (default: cadaster, overture, osm,
            vantor, gba, microsoft). With ``footprints`` and no ``sources`` the
            downloads only fill gaps (see ``fill_gaps``).
        cache_dir: Download cache.
        vantor: Vantor footprints (path or GeoDataFrame) you provide yourself.
        fill_gaps: ``"auto"``, True or False; see ``footprint_downloaders.download_footprints``.
        column_map: Rename ambiguous user columns, e.g. ``{"height": "survey_height"}``.

    Returns:
        GeoDataFrame with a unique string ``id``, ``source``, the source value
        columns that exist and ``geometry``.
    """
    from footprint_downloaders import download_footprints, load_user_footprints

    if footprints is None and aoi is None:
        raise ValueError("Provide `aoi` or `footprints`")
    if aoi is None:  # user footprints only: nothing to download
        gdf = load_user_footprints(footprints, column_map=column_map)
    else:
        gdf = download_footprints(
            _aoi_geometry(aoi), sources, user_footprints=footprints, vantor=vantor,
            fill_gaps=fill_gaps, user_column_map=column_map, cache_dir=cache_dir,
        )
    gdf = gdf.to_crs(4326)
    if "id" not in gdf.columns:
        gdf["id"] = [f"fp/{i}" for i in range(len(gdf))]
    gdf["id"] = gdf["id"].astype(str)
    if gdf["id"].duplicated().any():
        gdf["id"] = [f"{i}_{n}" for n, i in enumerate(gdf["id"])]
    return gdf.reset_index(drop=True)


def add_columns(result: gpd.GeoDataFrame, df: pd.DataFrame) -> gpd.GeoDataFrame:
    """Left-join the new columns of ``df`` (indexed by ``id``) onto ``result``, keeping ``id`` a column."""
    result = result.set_index("id", drop=False)
    df = df[[c for c in df.columns if c not in result.columns]]
    return result.join(df, how="left").reset_index(drop=True)


def build(
    aoi=None,
    footprints=None,
    out: str | Path | None = "exposure.gpkg",
    *,
    height: bool = True,
    roof: bool = True,
    year: bool = True,
    attributes: bool | list[str] = True,
    sources=None,
    vantor=None,
    fill_gaps="auto",
    column_map=None,
    floor_height: float | None = None,
    height_sources=("gba", "microsoft"),
    cluster_labels: dict[int, str] | None = None,
    interactive: bool = False,
    use_cadaster_year: bool = True,
    cache_dir: str | Path | None = None,
    crs=None,
    layer: str = "exposure",
    height_kwargs: dict | None = None,
    roof_kwargs: dict | None = None,
    year_kwargs: dict | None = None,
    attributes_kwargs: dict | None = None,
) -> gpd.GeoDataFrame:
    """Build the exposure database, following the full workflow in order.

    footprints -> heights -> year -> roof -> footprint attributes -> gpkg.
    The AOI is chosen beforehand (``fancymaps.select_aoi``). A failing step
    only emits a warning; the others still run. In a notebook prefer the step
    functions (:func:`roof_prepare`, :func:`roof_match`, ...) so the roof map
    can wait for the user; ``interactive=True`` here falls back to the terminal.

    Args:
        aoi: AOI: bbox ``(minx, miny, maxx, maxy)`` EPSG:4326, geometry,
            GeoDataFrame, vector file or accepted ``AOISelector``.
        footprints: Own footprints (path or GeoDataFrame), ranked first.
        out: Output GeoPackage (``None`` to skip writing). Work files go to
            ``<out stem>_work`` unless ``cache_dir`` is given.
        height, roof, year: Switch each step.
        attributes: ``True`` (default columns), ``False`` or a list of columns.
        sources: Footprint sources in priority order (cadaster, overture, osm, vantor, gba, microsoft).
        vantor: Your own Vantor footprints (path or GeoDataFrame).
        fill_gaps: Add lower-priority footprints where yours seem missing.
        column_map: Rename ambiguous user columns, e.g. ``{"height": "survey_height"}``.
        floor_height: Metres per floor (default 2.9, or the median of cadaster/survey data when >= 50).
        height_sources: Sources to complete missing heights (``("gba", "microsoft")``; ``()`` to skip).
        cluster_labels: ``{0: "asphalt", ...}`` roof cluster labels. If None a brightness suggestion is used.
        interactive: Ask the roof labels on the map/terminal instead of using the suggestion.
        use_cadaster_year: Use ``cadaster_year`` / registered cadaster providers for years.
        cache_dir: Directory for downloads and step outputs.
        crs: Output CRS (default EPSG:4326).
        layer: GeoPackage layer name.
        height_kwargs, roof_kwargs, year_kwargs, attributes_kwargs: Extra arguments for each step.

    Returns:
        GeoDataFrame, one row per footprint: ``id, source``, source value columns,
        ``height, height_source, n_floors, n_floors_source``,
        ``first_construction_year, last_modification_year, year, year_source``,
        ``roof_material`` (+ ``roof_*``) and footprint-attribute columns.
    """
    work = (
        Path(cache_dir)
        if cache_dir
        else Path(out).with_suffix("").parent / (Path(out).stem + "_work")
        if out
        else Path("exposure_work")
    )
    work.mkdir(parents=True, exist_ok=True)
    fp = get_footprints(footprints, aoi, sources, work / "footprints", vantor=vantor,
                        fill_gaps=fill_gaps, column_map=column_map)
    result = fp

    def step(name, fn, *args, **kw):
        try:
            return fn(*args, **kw)
        except Exception as exc:  # noqa: BLE001  (one step must not kill the rest)
            warnings.warn(f"exposure_database: step {name!r} failed: {exc}", stacklevel=3)

    if height:
        r = step("height", modules.run_height, result, work, floor_height, height_sources,
                 **(height_kwargs or {}))
        if r is not None:
            result = r
    if year:
        df = step("year", modules.run_year, result, work, use_cadaster_year, **(year_kwargs or {}))
        if df is not None:
            result = add_columns(result, df)
    if roof:
        def _roof():
            cfg = modules.roof_prepare(result, work, **(roof_kwargs or {}))
            m = modules.roof_match(cfg, cluster_labels, auto_accept=not interactive)
            mapping = m.mapping
            if mapping is None:  # interactive outside a notebook: ask in the terminal
                import roof_material as rm

                mapping = rm.assign_clusters(cfg, None, interactive=True)
            return modules.roof_finish(cfg, result, mapping)

        df = step("roof", _roof)
        if df is not None:
            result = add_columns(result, df)
    if attributes:
        cols = None if attributes is True else attributes
        df = step("attributes", modules.run_attributes, result, cols,
                  "height" if "height" in result else None, **(attributes_kwargs or {}))
        if df is not None:
            result = add_columns(result, df)

    result = gpd.GeoDataFrame(result, geometry="geometry", crs=4326)
    if crs is not None:
        result = result.to_crs(crs)
    if out is not None:
        result.to_file(out, layer=layer, driver="GPKG")
    return result
