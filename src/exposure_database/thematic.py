"""Columns derived for the maps: differences between sources, building sizes and contact forces."""

from __future__ import annotations

import itertools

import geopandas as gpd
import numpy as np
import pandas as pd

#: Height sources, best first (``<name>_height`` columns).
HEIGHT_SOURCES = ["photo", "cadaster", "vantor", "survey", "overture", "osm", "gem15", "gba", "microsoft", "ghsl"]
#: Per-source year columns, best first: ``{short name: column}``.
YEAR_SOURCES = {
    "survey": "survey_year", "cadaster": "cadaster_year",
    "wsf": "wsf_firstConstructionYear", "ghsl": "ghsl_firstConstructionYear",
}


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
    modification minus first construction, each taken from the best source that has it: survey, cadaster,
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
        first = _first_available(out, ["survey_firstConstructionYear", "survey_year", "cadaster_firstConstructionYear",
                                       "cadaster_year", "rs_firstConstructionYear"])
        last = _first_available(out, ["survey_lastModificationYear", "cadaster_lastModificationYear",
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
