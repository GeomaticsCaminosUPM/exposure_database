"""Footprints of ``pygeofeatures.buildings`` with the columns of this package.

pygeofeatures reads, joins and matches the sources. Here the user layers are passed to it and the value of
every source is written to ``<source>_height`` and ``<source>_nFloors``.
"""

from __future__ import annotations

import warnings
from pathlib import Path

import geopandas as gpd
import pandas as pd
from building_height.consolidate import normalize_height_columns
from geohierarchy.geocoding import get_country_region
from pygeofeatures import buildings
from pygeofeatures.buildings import OwnLayer, list_sources, load_footprints, true_area_m2
from pygeofeatures.osm.areas import as_area

_WORLDWIDE = ("overture", "osm", "vantor", "gba", "microsoft")
_USER = "user"
_MIN_AREA_M2 = 1.0


def area_of(aoi) -> gpd.GeoDataFrame:
    """The area of interest as a GeoDataFrame in EPSG:4326.

    Args:
        aoi: A form of :func:`pygeofeatures.osm.areas.as_area`, a vector file or a ``fancymaps.AreaPicker``.

    Returns:
        The area.
    """
    if isinstance(aoi, (str, Path)):
        aoi = gpd.read_file(aoi)
    elif not isinstance(aoi, (gpd.GeoDataFrame, gpd.GeoSeries)) and not hasattr(aoi, "bounds") and hasattr(aoi, "area"):
        aoi = aoi.area
    return as_area(aoi)


def _unique(ids: pd.Series) -> pd.Series:
    """Repeated ids get ``_2``, ``_3``... so that your own ids stay recognisable."""
    count = ids.groupby(ids).cumcount()
    return ids.where(count == 0, ids + "_" + (count + 1).astype(str))


def _read(data) -> gpd.GeoDataFrame:
    """A table or a file, in EPSG:4326."""
    table = data.copy() if isinstance(data, gpd.GeoDataFrame) else gpd.read_file(data)
    return table.set_crs(4326) if table.crs is None else table.to_crs(4326)


def _user_table(data, column_map: dict | None, id_column: str, user_source: str) -> gpd.GeoDataFrame:
    """Your layer with normalized column names, unique ``id`` and ``geometrySource``."""
    table = _read(data).rename(columns=column_map or {})
    table = normalize_height_columns(table.rename(columns={"geometry_source": "geometrySource"}))
    if id_column != "id":
        if id_column not in table:
            raise ValueError(f"id_column {id_column!r} not found; columns: {list(table.columns)}")
        table = table.rename(columns={"id": "id_original"}).assign(id=lambda t: t[id_column])
    table = table[table.geometry.geom_type.isin(["Polygon", "MultiPolygon"])].reset_index(drop=True)
    ids = table["id"] if "id" in table else pd.Series(None, index=table.index, dtype=object)
    blank = ids.isna() | ids.astype(str).str.strip().isin(["", "nan", "None", "<NA>"])
    table["id"] = _unique(ids.astype(str).where(~blank, "user/" + table.index.astype(str)))
    source = pd.Series(None, index=table.index, dtype=object)
    for column in ("geometrySource", "source"):
        if column in table:
            given = table[column].astype(object)
            source = source.fillna(given.where(given.notna() & (given.astype(str).str.strip() != "")))
    table["geometrySource"] = source.fillna(user_source)
    return table.drop(columns="source", errors="ignore")


def _vantor_layer(data) -> OwnLayer:
    """The Vantor file as a layer of pygeofeatures; ``height`` or ``vantor_height`` is its height."""
    table = _read(data)
    column = next((c for c in ("vantor_height", "height") if c in table), None)
    return OwnLayer(table, columns={column: "height_m"} if column else None)


def _official(area: gpd.GeoDataFrame) -> list[str]:
    """Official footprint sources of the country of the area; the country is asked only when one can cover it."""
    catalog = list_sources()
    catalog = catalog[catalog["footprints"] & (catalog["source"] != "eu_overture") & catalog["countries"].astype(bool)]
    near = [(s, c) for s, c in zip(catalog["source"], catalog["countries"]) if buildings.covers(s, area)]
    if not near:
        return []
    point = area.union_all().representative_point()
    try:
        country = get_country_region(point.y, point.x, "alpha_3", get_region=False)
    except Exception as exc:  # noqa: BLE001  (without a country the other sources still work)
        warnings.warn(f"Country not found, no cadaster used: {exc}", stacklevel=2)
        return []
    found = {s for s, countries in near if country in countries}
    return [s for s in buildings.BY_COUNTRY.get(country, []) if s in found]


def _order(area, sources, user: bool, vantor: bool) -> list[str]:
    """Keys of the sources to read, best first; ``cadaster`` stands for the official ones."""
    if sources is None:
        names = ["vantor"] if user else ["cadaster", *_WORLDWIDE]
        names = [n for n in names if n != "vantor" or vantor]
    else:
        names = [sources] if isinstance(sources, str) else list(sources)
    if "vantor" in names and not vantor:
        raise ValueError("vantor needs your data: pass vantor=<file or GeoDataFrame>")
    order = [k for n in names for k in (_official(area) if n == "cadaster" else [n])]
    return [_USER, *order] if user else order


def _call(area, names: list[str], own: dict, cache_dir, **options) -> gpd.GeoDataFrame:
    """:func:`pygeofeatures.buildings.load_footprints` of some sources."""
    mine = {n: own[n] for n in names if n in own}
    return load_footprints(area, sources=names, cache_dir=cache_dir, own=mine or None, **options)


def _values(out: gpd.GeoDataFrame, result: gpd.GeoDataFrame, order: list[str]) -> gpd.GeoDataFrame:
    """``<source>_height``, ``<source>_nFloors`` and ``cadaster_year`` from the source values of pygeofeatures; the best cadaster wins."""
    for name in order:
        prefix = "cadaster" if name not in _WORLDWIDE else name
        for theirs, ours in (("height_m", "height"), ("floors_above", "nFloors"), ("year_built", "year")):
            if name == _USER or f"{name}_{theirs}" not in result or (ours == "year" and prefix != "cadaster"):
                continue
            values, column = result[f"{name}_{theirs}"], f"{prefix}_{ours}"
            out[column] = out[column].fillna(values) if column in out else values
    return out


def download_footprints(area: gpd.GeoDataFrame, sources=None, user: gpd.GeoDataFrame | None = None, vantor=None,
                        fill_gaps: bool | str = "auto", cache_dir: str | Path | None = None) -> gpd.GeoDataFrame:
    """Footprints of an area with the value of every source.

    Args:
        area: Area of interest (EPSG:4326).
        sources: Source keys in order of priority (``cadaster``, ``overture``, ``osm``, ``vantor``, ``gba``,
            ``microsoft``); ``None`` = all, or only your layers when you give ``user``.
        user: Your footprints, from :func:`read_user_footprints`; ranked first.
        vantor: Vantor footprints (file or GeoDataFrame).
        fill_gaps: With ``user``: ``"auto"`` adds other footprints only where yours seem incomplete, ``True``
            wherever they do not touch a better one. ``False`` keeps the footprints of the best source only.
        cache_dir: Download cache.

    Returns:
        ``id, geometrySource``, your columns, the source values and ``geometry``.
    """
    order = _order(area, sources, user is not None, vantor is not None)
    own = {}
    if user is not None:
        own[_USER] = OwnLayer(user[["id", "geometry"]], id_column="id")
    if vantor is not None and "vantor" in order:
        own["vantor"] = _vantor_layer(vantor)
    if not order:
        return gpd.GeoDataFrame({"id": [], "geometrySource": []}, geometry=[], crs=4326)
    gaps = user is not None and fill_gaps == "auto" and len(order) > 1
    result = _call(area, order, own, cache_dir, veto=True, gaps=gaps, keep_source_values=True)
    report = result.attrs["sources"]
    for name, row in report.items():
        if "error" in row or "areas_error" in row:
            warnings.warn(f"Source {name!r} failed: {row.get('error') or row['areas_error']}", stacklevel=3)
    if fill_gaps is False and len(result):
        result = result[result["source"] == next(n for n in order if (result["source"] == n).any())]
    return _columns(result.reset_index(drop=True), order, user)


def _columns(result: gpd.GeoDataFrame, order: list[str], user: gpd.GeoDataFrame | None) -> gpd.GeoDataFrame:
    """The table of pygeofeatures with the columns of this package."""
    if len(result):
        result = result[true_area_m2(result.geometry) >= _MIN_AREA_M2].reset_index(drop=True)
    mine = result["source"] == _USER
    official = ~result["source"].isin((*_WORLDWIDE, _USER))
    out = gpd.GeoDataFrame(
        {"id": buildings.unique_ids(result).where(~mine, result["building_id"]),
         "geometrySource": result["source"].where(~official, "cadaster")}, geometry=result.geometry, crs=4326)
    if official.any():
        out["info"] = ("Cadaster: " + result["source"]).where(official)
    if user is not None:
        rows = user.drop(columns="geometry").set_index("id").reindex(result["building_id"].where(mine))
        for column in rows.columns:
            values = pd.Series(rows[column].to_numpy(), index=out.index)
            out[column] = values.where(mine, out[column]) if column in out else values
    out["id"] = _unique(out["id"].astype(str))
    out = _values(out, result, order)
    return out[[*(c for c in out.columns if c != "geometry"), "geometry"]]


def read_user_footprints(footprints, column_map: dict | None = None, id_column: str = "id",
                         user_source: str = "user_survey") -> gpd.GeoDataFrame:
    """Your footprint layer.

    Args:
        footprints: Path or GeoDataFrame with polygons.
        column_map: ``{old: new}`` column renames. Old height names (``drone_height``...) are renamed too.
        id_column: Column with your building id when it is not ``id``. Repeats get a ``_2`` suffix, blanks
            ``user/<row>``.
        user_source: ``geometrySource`` where the layer has no ``geometrySource`` or ``source``.

    Returns:
        ``id, geometrySource``, your other columns and ``geometry`` in EPSG:4326.
    """
    table = _user_table(footprints, column_map, id_column, user_source)
    first = ["id", "geometrySource"]
    return table[[*first, *(c for c in table.columns if c not in (*first, "geometry")), "geometry"]]
