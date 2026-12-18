"""Code quality and construction quality columns.

``codeQuality`` comes from the building ``year`` and a year table per country
(``building_year.code_quality``). ``constructionQuality`` comes only from
polygons you supply. A polygon holds either one label or a distribution over the four
categories (``constructionQualityDistribution``). The dominant category of the
distribution is ``constructionQuality``.
"""

from __future__ import annotations

import json
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd

#: Values of ``constructionQuality``, worst first.
CONSTRUCTION_QUALITY_VALUES = ("poor", "medium", "good", "very good")


def _clean(value) -> str | None:
    """Return a valid construction quality label, or None for an empty value.

    Args:
        value: Raw label. Case, ``_`` and ``-`` are ignored (``Very_Good`` is ``very good``).

    Returns:
        A label of :data:`CONSTRUCTION_QUALITY_VALUES` or None.

    Raises:
        ValueError: If the value is not a valid label.
    """
    if value is None or (not isinstance(value, str) and pd.isna(value)):
        return None
    text = str(value).strip().lower().replace("_", " ").replace("-", " ")
    if not text:
        return None
    if text not in CONSTRUCTION_QUALITY_VALUES:
        raise ValueError(f"invalid constructionQuality {value!r}. Use {list(CONSTRUCTION_QUALITY_VALUES)}.")
    return text


#: Column of the polygons that holds a distribution, a dict or JSON text ``{"poor": 0.5, "medium": 0.5}``.
DISTRIBUTION_COLUMN = "constructionQualityDistribution"

#: Tolerance of the sum check of a distribution.
_TOL = 1e-6


def _wide_names(polygons: gpd.GeoDataFrame) -> dict[str, str]:
    """Find the four share columns of a polygon table.

    Args:
        polygons: Polygon table.

    Returns:
        ``{label: column}`` for the columns named after a category (``very_good`` is ``very good``).
        Empty unless all four exist.
    """
    found = {}
    for c in polygons.columns:
        if c == "geometry":
            continue
        t = str(c).strip().lower().replace("_", " ").replace("-", " ")
        if t in CONSTRUCTION_QUALITY_VALUES:
            found[t] = c
    return found if len(found) == len(CONSTRUCTION_QUALITY_VALUES) else {}


def check_distribution(value) -> dict[str, float]:
    """Validate a distribution over the four categories.

    Shares are fractions that sum to 1, or percentages that sum to 100. Nothing else is accepted
    and nothing is rescaled by guess.

    Args:
        value: Dict ``{label: share}`` or its JSON text. Labels follow :func:`_clean`.

    Returns:
        ``{label: fraction}`` for the four categories in order, missing ones 0, summing to 1.

    Raises:
        ValueError: If a label is invalid, a share is negative or missing, or the sum is not 1 or 100.
    """
    if isinstance(value, str):
        value = json.loads(value)
    if not isinstance(value, dict) or not value:
        raise ValueError(f"invalid construction quality distribution {value!r}. Give a dict {{label: share}}.")
    out = dict.fromkeys(CONSTRUCTION_QUALITY_VALUES, 0.0)
    for k, v in value.items():
        label = _clean(k)
        if label is None or v is None or pd.isna(v) or float(v) < 0:
            raise ValueError(f"invalid construction quality distribution {value!r}. Shares must be 0 or more.")
        out[label] += float(v)
    total = sum(out.values())
    if abs(total - 1.0) <= _TOL:
        return out
    if abs(total - 100.0) <= _TOL * 100:
        return {k: v / 100.0 for k, v in out.items()}
    raise ValueError(
        f"construction quality distribution {value!r} sums to {total}. It must sum to 1 or to 100."
    )


def dominant(distribution: dict[str, float]) -> str:
    """Return the most likely category. A tie goes to the lower quality.

    Args:
        distribution: Output of :func:`check_distribution`.

    Returns:
        A label of :data:`CONSTRUCTION_QUALITY_VALUES`.
    """
    return max(CONSTRUCTION_QUALITY_VALUES, key=lambda k: (distribution[k], -CONSTRUCTION_QUALITY_VALUES.index(k)))


def _mean_rank(distribution: dict[str, float]) -> float:
    """Expected category index, 0 for poor and 3 for very good."""
    return sum(distribution[k] * i for i, k in enumerate(CONSTRUCTION_QUALITY_VALUES))


def has_distribution(polygons: gpd.GeoDataFrame | str | Path, distribution_column: str = DISTRIBUTION_COLUMN) -> bool:
    """Tell whether a polygon table carries distributions.

    Args:
        polygons: GeoDataFrame or vector file.
        distribution_column: Name of the dict or JSON column.

    Returns:
        True if the distribution column or the four share columns exist.
    """
    if not isinstance(polygons, gpd.GeoDataFrame):
        polygons = gpd.read_file(polygons)
    return distribution_column in polygons.columns or bool(_wide_names(polygons))


def _polygon_distributions(polygons: gpd.GeoDataFrame, column: str, distribution_column: str) -> gpd.GeoDataFrame:
    """Give every polygon a validated distribution in the column ``_dist``. Empty polygons are dropped."""
    wide = _wide_names(polygons)
    if column not in polygons.columns and distribution_column not in polygons.columns and not wide:
        raise KeyError(
            f"construction polygons have no column {column!r}, {distribution_column!r} or the four share "
            f"columns {list(CONSTRUCTION_QUALITY_VALUES)}. Columns: {list(polygons.columns)}"
        )
    dists = []
    for _, row in polygons.iterrows():
        d = None
        if distribution_column in polygons.columns:
            v = row[distribution_column]
            if isinstance(v, dict) or (isinstance(v, str) and v.strip()):
                d = check_distribution(v)
        if d is None and wide:
            vals = {k: row[c] for k, c in wide.items()}
            if not all(pd.isna(x) for x in vals.values()):
                d = check_distribution({k: (0.0 if pd.isna(x) else x) for k, x in vals.items()})
        if d is None and column in polygons.columns:
            label = _clean(row[column])
            if label is not None:
                d = {k: float(k == label) for k in CONSTRUCTION_QUALITY_VALUES}
        dists.append(d)
    polys = polygons[["geometry"]].copy()
    polys["_dist"] = pd.Series(dists, index=polygons.index, dtype=object)
    return polys[polys["_dist"].notna()]


def construction_quality_distribution(
    fp: gpd.GeoDataFrame,
    polygons: gpd.GeoDataFrame | str | Path,
    column: str = "constructionQuality",
    default: str | None = None,
    distribution_column: str = DISTRIBUTION_COLUMN,
) -> pd.Series:
    """Give each building the quality distribution of the polygon that holds its centroid.

    A polygon holds a distribution in ``distribution_column`` (dict or JSON text), in the four columns
    ``poor``, ``medium``, ``good`` and ``very_good`` (fractions or percentages), or a single label in
    ``column`` (all weight on that category). The first one found per polygon wins in that order.
    If several polygons overlap a centroid, the one with the lowest expected quality wins.

    Args:
        fp: Footprints with ``id``.
        polygons: GeoDataFrame or vector file.
        column: Column holding a single label.
        default: Label for buildings in no polygon, given as all weight on that label. None leaves them empty.
        distribution_column: Column holding a distribution.

    Returns:
        Series named ``constructionQualityDistribution``, indexed like ``fp``. Each value is
        ``{label: fraction}`` over the four categories, or None.

    Raises:
        KeyError: If the polygons hold no label, distribution or share columns.
        ValueError: If a label is invalid or a distribution does not sum to 1 or 100.
    """
    if not isinstance(polygons, gpd.GeoDataFrame):
        polygons = gpd.read_file(polygons)
    polys = _polygon_distributions(polygons, column, distribution_column)
    default = _clean(default)
    base = {k: float(k == default) for k in CONSTRUCTION_QUALITY_VALUES} if default else None
    out = pd.Series([base] * len(fp), index=fp.index, name=DISTRIBUTION_COLUMN, dtype=object)
    if polys.empty or fp.empty:
        return out
    if polys.crs is None:
        polys = polys.set_crs(fp.crs)
    metric = fp.estimate_utm_crs() if (fp.crs is not None and fp.crs.is_geographic) else fp.crs
    cent = gpd.GeoDataFrame(geometry=fp.to_crs(metric).geometry.centroid, crs=metric).to_crs(polys.crs)
    polys["_rank"] = [_mean_rank(d) for d in polys["_dist"]]
    joined = gpd.sjoin(cent, polys, how="inner", predicate="within")
    best = joined.sort_values("_rank", kind="stable").groupby(level=0)["_dist"].first()
    for idx, d in best.items():
        out.at[idx] = d
    return out


def construction_quality(
    fp: gpd.GeoDataFrame,
    polygons: gpd.GeoDataFrame | str | Path,
    column: str = "constructionQuality",
    default: str | None = None,
    distribution_column: str = DISTRIBUTION_COLUMN,
) -> pd.Series:
    """Give each building the construction quality of the polygon that holds its centroid.

    With single labels this is the label of the polygon. With distributions it is the dominant category,
    see :func:`dominant` and :func:`construction_quality_distribution`. If several polygons overlap a
    centroid, the one with the lowest quality wins.

    Args:
        fp: Footprints with ``id``.
        polygons: GeoDataFrame or vector file with a quality column or distributions.
        column: Column of ``polygons`` holding the quality (``poor``, ``medium``, ``good``, ``very good``).
        default: Value for buildings in no polygon. None leaves them empty.
        distribution_column: Column holding a distribution, see :func:`construction_quality_distribution`.

    Returns:
        Series named ``constructionQuality``, indexed like ``fp``.

    Raises:
        KeyError: If the polygons hold no label, distribution or share columns.
        ValueError: If a value is not valid.
    """
    dist = construction_quality_distribution(fp, polygons, column, default, distribution_column)
    labels = [dominant(d) if isinstance(d, dict) else None for d in dist]
    return pd.Series(labels, index=fp.index, name="constructionQuality", dtype=object)


# -- rules by code era, structural system and height ----------------------------------------------
def height_class(height: pd.Series, breaks: list[float]) -> pd.Series:
    """Index of the height class of each building.

    Class 0 is below the first break, class ``i`` runs from break ``i - 1`` up to break ``i`` and the
    last class starts at the last break. Buildings without a height are NaN.

    Args:
        height: Heights in m.
        breaks: Ascending break heights in m. Empty gives one class.

    Returns:
        Float series with the class index.
    """
    h = pd.to_numeric(height, errors="coerce")
    cls = pd.Series(0.0, index=h.index)
    for b in sorted(breaks):
        cls = cls + (h >= b).astype(float)
    return cls.where(h.notna())


def _matches(rule: dict, code: pd.Series, system: pd.Series, hcls: pd.Series) -> pd.Series:
    ok = pd.Series(True, index=code.index)
    if rule.get("code") is not None:
        ok &= code == rule["code"]
    if rule.get("system") is not None:
        ok &= system == rule["system"]
    if rule.get("height") is not None:
        ok &= hcls == float(rule["height"])
    return ok


def _specificity(rule: dict) -> int:
    return sum(rule.get(k) is not None for k in ("code", "system", "height"))


def _apply_rules(rules, code, system, hcls, chosen, spec, allowed):
    """Fill ``chosen`` (list of distributions) where a rule matches and is at least as specific as the held one."""
    for rule in rules:
        dist = check_distribution(rule["distribution"])
        s = _specificity(rule)
        hit = _matches(rule, code, system, hcls).to_numpy() & allowed & (spec <= s)
        for i in np.flatnonzero(hit):
            chosen[i] = dist
            spec[i] = s


def construction_quality_from_rules(
    fp: gpd.GeoDataFrame,
    rules: list[dict],
    height_breaks: list[float] | None = None,
    regions: list[dict] | None = None,
    code_column: str = "codeQuality",
    system_column: str = "structuralSystem",
    height_column: str = "height",
    default: str | None = "good",
) -> pd.DataFrame:
    """Distribution of the construction quality of each building from rules.

    A rule is ``{"code", "system", "height", "distribution"}``. ``code`` is a code quality, ``system``
    a structural system, ``height`` the index of a height class (see :func:`height_class`). A missing
    key matches any value. Of the rules that match a building, the most specific wins (most keys set).
    On a tie the later rule wins.

    A region is ``{"geometry", "rules"}`` (GeoJSON geometry in EPSG:4326). A building whose centroid is in a
    region uses the rules of the first such region that matches it, before the citywide ones.

    Args:
        fp: Buildings with the code, system and height columns.
        rules: Citywide rules.
        height_breaks: Break heights in m.
        regions: Areas with their own rules.
        code_column: Column with the code quality.
        system_column: Column with the structural system.
        height_column: Column with the height in m.
        default: Label for buildings that no rule matches. None leaves them empty.

    Returns:
        DataFrame indexed like ``fp`` with ``constructionQualityDistribution`` (JSON text),
        ``constructionQuality`` (dominant class) and ``constructionQualitySource`` (``rule``, ``area`` or ``default``).
    """
    n = len(fp)
    col = lambda name: fp[name] if name in fp else pd.Series(None, index=fp.index, dtype=object)  # noqa: E731
    code, system = col(code_column), col(system_column)
    hcls = height_class(col(height_column), height_breaks or [])
    chosen: list = [None] * n
    spec = np.full(n, -1)
    _apply_rules(rules or [], code, system, hcls, chosen, spec, np.ones(n, dtype=bool))
    source = np.where(spec >= 0, "rule", "")
    done = np.zeros(n, dtype=bool)
    if regions:
        import shapely

        metric = fp.estimate_utm_crs() if (fp.crs is not None and fp.crs.is_geographic) else fp.crs
        cent = fp.to_crs(metric).geometry.centroid.to_crs(4326)
        for reg in regions:
            inside = np.asarray(shapely.contains(shapely.geometry.shape(reg["geometry"]), cent.values)) & ~done
            if not inside.any():
                continue
            r_chosen: list = [None] * n
            r_spec = np.full(n, -1)
            _apply_rules(reg.get("rules") or [], code, system, hcls, r_chosen, r_spec, inside)
            took = r_spec >= 0
            for i in np.flatnonzero(took):
                chosen[i] = r_chosen[i]
            source = np.where(took, "area", source)
            done |= took
    default = _clean(default)
    base = {k: float(k == default) for k in CONSTRUCTION_QUALITY_VALUES} if default else None
    out_d, out_q, out_s = [], [], []
    for i in range(n):
        d = chosen[i] if chosen[i] is not None else base
        out_d.append(json.dumps(d) if d else None)
        out_q.append(dominant(d) if d else None)
        out_s.append(source[i] or ("default" if d else None))
    return pd.DataFrame({"constructionQualityDistribution": out_d, "constructionQuality": out_q,
                         "constructionQualitySource": out_s}, index=fp.index)
