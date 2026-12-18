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


def save(gdf: gpd.GeoDataFrame, path: str | Path, layer: str | None = None) -> Path:
    """Write a table to GeoPackage or GeoParquet.

    GeoPackage and parquet cannot hold dicts. The columns ``structuralSystemDistribution``,
    ``ml_structuralSystemProbabilities`` and ``constructionQualityDistribution`` are stored as JSON text such as ``{"CR": 0.7, "MUR": 0.3}``. Read them
    back with :func:`exposure_database.structural_systems.decode_from_storage`.

    Args:
        gdf (gpd.GeoDataFrame): The table.
        path (str | Path): Output file. ``.parquet`` writes GeoParquet. Anything else writes GeoPackage.
        layer (str | None): Layer name of a GeoPackage.

    Returns:
        Path: The file written.
    """
    from .structural_systems import encode_for_storage

    path = Path(path)
    data = encode_for_storage(gdf)
    if path.suffix == ".parquet":
        data.to_parquet(path)
    else:
        data.to_file(path, layer=layer, driver="GPKG")
    return path


def get_footprints(
    footprints=None,
    aoi=None,
    sources=None,
    cache_dir=None,
    *,
    vantor=None,
    fill_gaps="auto",
    column_map=None,
    id_column: str = "id",
    user_source: str = "user_survey",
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
        id_column: Column of your layer with the building id when it is not called ``id``. Your ids are
            kept (repeats get a ``_2`` suffix, blanks ``user/<row>``).
        user_source: ``geometrySource`` of your footprints when your layer has no ``geometrySource`` /
            ``source`` column naming it (default ``"user_survey"``). A layer passed as ``vantor=`` is ``vantor``.

    Returns:
        GeoDataFrame with a unique string ``id``, ``geometrySource``, the source value
        columns that exist and ``geometry``.
    """
    from footprint_downloaders import download_footprints, load_user_footprints

    if footprints is None and aoi is None:
        raise ValueError("Provide `aoi` or `footprints`")
    if aoi is None:  # user footprints only: nothing to download
        gdf = load_user_footprints(footprints, column_map=column_map, id_column=id_column, user_source=user_source)
    else:
        gdf = download_footprints(
            _aoi_geometry(aoi), sources, user_footprints=footprints, vantor=vantor,
            fill_gaps=fill_gaps, user_column_map=column_map, user_id_column=id_column, user_source=user_source, attributes=True, cache_dir=cache_dir,
        )
    gdf = gdf.to_crs(4326)
    if "id" not in gdf.columns:
        gdf["id"] = [f"fp/{i}" for i in range(len(gdf))]
    from footprint_downloaders.schema import unique_ids

    gdf["id"] = unique_ids(gdf["id"]).to_numpy()  # keeps your ids, suffixes only the repeats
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
    structural_system: bool | None = None,
    attributes: bool | list[str] = True,
    sources=None,
    vantor=None,
    fill_gaps="auto",
    column_map=None,
    id_column: str = "id",
    user_source: str = "user_survey",
    floor_height: float | None = None,
    height_sources=("gba", "microsoft"),
    height_priority: list[str] | None = None,
    n_floors_priority: list[str] | None = None,
    structural_system_priority: list[str] | None = None,
    structural_system_ml=None,
    source_names: dict[str, str] | None = None,
    cluster_labels: dict[int, str] | None = None,
    interactive: bool = False,
    use_cadaster_year: bool = True,
    country: str | None = None,
    code_years: dict | str | Path | None = None,
    construction_polygons=None,
    cache_dir: str | Path | None = None,
    crs=None,
    layer: str = "exposure",
    height_kwargs: dict | None = None,
    roof_kwargs: dict | None = None,
    year_kwargs: dict | None = None,
    structural_system_kwargs: dict | None = None,
    quality_kwargs: dict | None = None,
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
        out: Output GeoPackage (``None`` to skip writing). Dict columns are stored as JSON text, see :func:`save`. Work files go to
            ``<out stem>_work`` unless ``cache_dir`` is given.
        height, roof, year: Switch each step.
        structural_system: Switch the structural system step. ``None`` (default) runs it when a
            ``*_structuralSystem`` column or ``structural_system_ml`` is present.
        structural_system_priority: Columns that decide ``structuralSystemDetail``, best first (default
            ``survey_structuralSystem``, ``cadaster_structuralSystem``, ``ml_structuralSystem``).
        structural_system_ml: Optional ml result. A callable that takes the footprints and returns codes or a
            probability table, a probability DataFrame (one column per class), a Series of codes indexed by
            ``id``, or the name of a column that holds codes.
        attributes: ``True`` (default columns), ``False`` or a list of columns.
        sources: Footprint sources in priority order (cadaster, overture, osm, vantor, gba, microsoft).
        vantor: Your own Vantor footprints (path or GeoDataFrame).
        id_column: Column of your footprints with the building id when it is not called ``id``.
        user_source: ``geometrySource`` of your footprints when your layer has no ``geometrySource`` /
            ``source`` column naming it (default ``"user_survey"``).
        source_names: ``{column_or_prefix: source name}`` for your own height columns (``{"lidar": "vantor"}``);
            an unknown prefix is ``user_survey``. ``heightSource`` / ``nFloorsSource`` hold these names.
        height_priority: Columns that decide ``height``, best first (default: photo, cadaster, vantor,
            cadaster counts, survey, ... gba, microsoft). A column also listed in ``n_floors_priority``
            is a floor count and is multiplied by the floor height.
        n_floors_priority: Floor-count columns, best first (default: cadaster, survey, overture, osm).
        fill_gaps: Add lower-priority footprints where yours seem missing.
        column_map: Rename ambiguous user columns, e.g. ``{"height": "survey_height"}``.
        floor_height: Metres per floor (default 2.9, or the median of cadaster/survey data when >= 50).
        height_sources: Sources to complete missing heights (``("gba", "microsoft")``; ``()`` to skip).
        cluster_labels: ``{0: "asphalt", ...}`` roof cluster labels. If None a brightness suggestion is used.
        interactive: Ask the roof labels on the map/terminal instead of using the suggestion.
        use_cadaster_year: Use ``cadaster_year`` / registered cadaster providers for years.
        country: Country of the buildings (``"costa_rica"``, ``"dominican_republic"``, ``"guatemala"`` have
            default code years). Optional step: ``codeQuality`` and ``constructionQuality`` are added only when
            ``country``, ``code_years`` or ``construction_polygons`` is given.
        code_years: Your own start year per ``codeQuality`` category, ``{"low-code": 1974, "medium-code": 1986,
            "high-code": 2003}``, a dict per country or a JSON file. Wins over the defaults. Needed for other countries.
        construction_polygons: GeoDataFrame or file with a ``constructionQuality`` column (``poor``, ``medium``,
            ``good``, ``very good``) or a distribution (column ``constructionQualityDistribution`` or the four
            columns ``poor``, ``medium``, ``good``, ``very_good``). A building takes the polygon holding its
            centroid, the lowest quality wins where polygons overlap. With distributions the column
            ``constructionQualityDistribution`` is added too. Buildings without information get ``good``
            (``quality_kwargs={"default_construction_quality": None}`` keeps them empty) and
            ``constructionQualitySource`` says ``user`` or ``default``.
        cache_dir: Directory for downloads and step outputs.
        crs: Output CRS (default EPSG:4326).
        layer: GeoPackage layer name.
        height_kwargs, roof_kwargs, year_kwargs, structural_system_kwargs, quality_kwargs, attributes_kwargs: Extra arguments for each step.

    Returns:
        GeoDataFrame, one row per footprint: ``id, geometrySource``, source value columns,
        ``height, heightSource, heightColumn, nFloors, nFloorsSource, nFloorsColumn``,
        ``structuralSystemDetail, structuralSystem, structuralSystemSource, structuralSystemDistribution`` (optional),
        ``year, yearSource, rs_firstConstructionYear, rs_lastModificationYear``,
        ``codeQuality``, ``constructionQuality`` and ``constructionQualitySource`` (optional), ``rs_roof``, ``rs_roofShare`` and the ``rs_*`` spectral indices and footprint-attribute columns.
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
                        fill_gaps=fill_gaps, column_map=column_map, id_column=id_column, user_source=user_source)
    result = fp

    def step(name, fn, *args, **kw):
        try:
            return fn(*args, **kw)
        except Exception as exc:  # noqa: BLE001  (one step must not kill the rest)
            warnings.warn(f"exposure_database: step {name!r} failed: {exc}", stacklevel=3)

    if height:
        r = step("height", modules.run_height, result, work, floor_height, height_sources,
                 **{k: v for k, v in {"height_priority": height_priority,
                                      "n_floors_priority": n_floors_priority,
                                      "source_names": source_names}.items() if v is not None},
                 **(height_kwargs or {}))
        if r is not None:
            result = r
    if year:
        df = step("year", modules.run_year, result, work, use_cadaster_year, **(year_kwargs or {}))
        if df is not None:
            result = add_columns(result, df)
    if country or code_years or construction_polygons is not None:
        df = step("quality", modules.run_quality, result, country, code_years, construction_polygons,
                  **(quality_kwargs or {}))
        if df is not None:
            result = add_columns(result, df)
    if roof:
        def _roof():
            cfg = modules.roof_prepare(result, work, aoi=aoi, **(roof_kwargs or {}))
            m = modules.roof_match(cfg, cluster_labels, auto_accept=not interactive)
            mapping = m.mapping
            if mapping is None:  # interactive outside a notebook: ask in the terminal
                import roof_material as rm

                mapping = rm.assign_clusters(cfg, None, interactive=True)
            return modules.roof_finish(cfg, result, mapping)

        df = step("roof", _roof)
        if df is not None:
            result = add_columns(result, df)
    # after quality and roof, so the ml model sees codeQuality and the roof columns
    has_ss = any(str(c).endswith("_structuralSystem") for c in result.columns)
    if structural_system or (structural_system is None and (has_ss or structural_system_ml is not None)):
        model = {}
        if callable(structural_system_ml):
            model["predictor"] = structural_system_ml
        elif isinstance(structural_system_ml, pd.DataFrame):
            model["ml_probabilities"] = structural_system_ml
        elif structural_system_ml is not None:
            model["ml_predictions"] = structural_system_ml
        df = step("structural_system", modules.run_structural_system, result, structural_system_priority,
                  **model, **(structural_system_kwargs or {}))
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
        save(result, out, layer=layer)
    return result
