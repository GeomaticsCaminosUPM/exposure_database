"""One thin adapter per workflow step. Each takes/returns data keyed by footprint ``id``."""

from __future__ import annotations

import json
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
_NOISY = ("building_year", "building_height", "roof_material", "pygeofeatures", "footprint_attributes")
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
def run_height(fp: gpd.GeoDataFrame, cache: Path, floor_height=None, sources=("gem15", "gba", "microsoft"),
               height_priority=None, n_floors_priority=None, source_names=None, dsm=None, ground_method="cloth"):
    """Heights, with :func:`building_height.assign_heights`.

    Column names are ``<source>_height`` (metres) and ``<source>_nFloors`` (floors), with ``survey_`` for
    field surveys and ``cadaster_`` for the cadaster. ``height_priority`` and ``n_floors_priority`` (best
    first) replace the defaults; a column in ``n_floors_priority`` is a floor count (multiplied by the
    floor height when it ranks in ``height_priority``), the others are heights in metres.
    ``heightSource`` / ``nFloorsSource`` are source names (``photo``, ``cadaster``, ``vantor``, ``user_survey``,
    ``overture``, ``osm``, ``gem15``, ``gba``, ``microsoft``); a column with an unknown prefix is ``user_survey`` unless
    ``source_names={column_or_prefix: name}`` says otherwise.

    ``dsm`` is a surface model of yours (drone or LiDAR, a raster). ``building_height`` takes the ground from it with
    ``ground_method`` and measures ``photo_height``. A ``photo_height`` already in ``fp`` is kept.

    Returns ``fp`` plus ``gem15_height``/``gba_height``/``microsoft_height`` (when looked up),
    ``height``, ``heightSource``, ``heightColumn``, ``nFloors``, ``nFloorsSource`` and ``nFloorsColumn``.
    """
    from building_height import assign_heights

    out = assign_heights(fp, cache / "height", dsm=dsm, ground_method=ground_method, sources=tuple(sources or ()),
                         floor_height=floor_height, height_priority=height_priority,
                         n_floors_priority=n_floors_priority, source_names=source_names)
    print(floor_height_note(out), flush=True)
    return out


def floor_height_note(gdf) -> str:
    """One line saying which floor height was used and why (user value, mean of the data or default)."""
    fh, src, n = gdf.attrs.get("floor_height"), gdf.attrs.get("floor_height_source"), gdf.attrs.get("floor_height_n", 0)
    if fh is None:
        return "Floor height: not available"
    why = {"user": "given by you",
           "mean": f"mean height per floor of {n} buildings with both values in good sources",
           "default": f"default: only {n} buildings have height and floors in good sources, the mean needs more than 50"}.get(src, str(src))
    return f"Floor height used: {fh:.2f} m ({why})"


@_quiet
def run_year(fp: gpd.GeoDataFrame, out: Path, use_cadaster=True, config=None) -> pd.DataFrame:
    """Years (building_year.assign_years): ``year`` and ``yearSource`` plus the remote-sensing ``rs_*`` years.

    ``rs_firstConstructionYear`` / ``rs_lastModificationYear`` hold only remote-sensing values (empty where a
    cadaster or survey year decided); ``year`` and ``yearSource`` carry the survey > cadaster > remote sensing rule.
    """
    from building_year import assign_years

    res = assign_years(fp, output_dir=out / "year", id_field="id", use_cadaster=use_cadaster, config=config)
    keep = ["year", "yearSource", "rs_firstConstructionYear", "rs_lastModificationYear"]
    # per-source years (WSF, GHSL, cadaster, survey) and their agreement feed the Year topic
    extra = ["wsf_firstConstructionYear", "ghsl_firstConstructionYear", "rs_firstConstructionDifference",
             "rs_constructionDateAgreement", "cadaster_year", "survey_year"]
    df = _align(res, fp)
    return df[keep + [c for c in extra if c in df.columns and c not in keep]]


#: Default priority of the structural system columns, best first. A survey is checked in the field, so it
#: comes before the cadaster. The ml prediction is last.
#: Extra output columns of the ml step. They are passed through and are not probability columns.
#: ``ml_structuralSystemPrior`` is ``none``, ``area``, ``estimated`` or ``region:<name>``.
ML_EXTRA_COLUMNS = ("ml_structuralSystemPrior", "ml_structuralSystemEntropy", "ml_structuralSystemMargin")

STRUCTURAL_SYSTEM_PRIORITY = ["survey_structuralSystem", "cadaster_structuralSystem", "ml_structuralSystem"]
#: Source names of the default columns.
STRUCTURAL_SYSTEM_SOURCES = {"cadaster_structuralSystem": "cadaster", "survey_structuralSystem": "user_survey",
                             "ml_structuralSystem": "ml"}


#: Most distinct unknown values named in one warning.
MAX_UNKNOWN_SHOWN = 10


def _align_ml(obj, ids: pd.Index):
    """Reindex a Series or DataFrame to ``ids`` by id, or by row order when no id matches."""
    return obj.reindex(ids) if obj.index.astype(str).isin(ids).any() else obj.set_axis(ids)


def _ml_probabilities(fp: gpd.GeoDataFrame, ids: pd.Index, ml_probabilities) -> pd.DataFrame | None:
    """Wide, cleaned ml probabilities from an argument or from the columns of ``fp`` (None if there are none)."""
    from .structural_systems import PROBABILITY_PREFIX, clean_probabilities, distribution_to_frame

    table = None
    if ml_probabilities is not None:
        table = _align_ml(pd.DataFrame(ml_probabilities), ids)
    elif PROBABILITY_PREFIX in fp.columns:
        table = distribution_to_frame(pd.Series(fp[PROBABILITY_PREFIX].to_numpy(), index=ids), None)
        table = table.loc[:, table.notna().any()]
    else:
        wide = [c for c in fp.columns if str(c).startswith(PROBABILITY_PREFIX + "_")]
        if wide:
            table = pd.DataFrame({c[len(PROBABILITY_PREFIX) + 1:]: fp[c].to_numpy() for c in wide}, index=ids)
    if table is None:
        return None
    has_row = table.notna().any(axis=1)
    clean, bad = clean_probabilities(table)
    if bad:
        warnings.warn(f"ml probabilities: columns {bad} are not valid structural systems and are ignored.",
                      stacklevel=3)
    return clean.where(has_row & (clean.sum(axis=1) > 0))


@_quiet
def run_structural_system(fp: gpd.GeoDataFrame, structural_system_priority: list[str] | None = None,
                          ml_predictions=None, ml_probabilities=None, predictor=None,
                          source_names: dict[str, str] | None = None,
                          label_map: dict[str, str] | None = None,
                          expand_combined: bool = False) -> pd.DataFrame:
    """Consolidate ``structuralSystemDetail``, ``structuralSystem``, ``structuralSystemSource`` and ``structuralSystemDistribution``.

    The valid values are the fixed list of :mod:`exposure_database.structural_systems` (GEM taxonomy based).
    Your file must have ``survey_structuralSystem`` and a cadaster must have ``cadaster_structuralSystem``
    already in that format. Case and the documented aliases are accepted. An invalid value is never guessed.
    One warning names the column and gives the count and the distinct values (at most 10), and the value is treated as missing. The row falls back to the next source. The prefixed
    columns are kept unchanged.

    The default priority is the survey, then the cadaster, then the ml prediction. A survey is checked in
    the field.

    The ml part is optional. The class can come from ``ml_structuralSystem`` in ``fp`` or from
    ``ml_predictions``. The probabilities can come from ``ml_probabilities`` (a wide table with one column
    per class), from the column ``ml_structuralSystemProbabilities`` of ``fp`` (dicts or JSON), or from wide
    columns ``ml_structuralSystemProbabilities_<code>``. ``predictor`` is a callable that takes ``fp``. It
    returns codes, or a probability table in the style of ``predict_proba``. If no class is given,
    ``ml_structuralSystem`` is the most likely class of the probabilities. The private model package is
    not imported here. :func:`exposure_database.structural_systems.ml_predictor` builds the predictor of the
    shipped three city model.

    The shipped model has the classes ``RC``, ``S/W``, ``MRC`` and ``MUR/E/I``. They are valid and stay in the
    distribution. A combined class means one of its members, unknown which.
    The predictor can give the member weights in a column ``ml_structuralSystemMemberWeights`` (``ml_predictor`` does).
    They go to ``structuralSystemMemberWeights``. Without them members count equally. ``expand_combined=True``
    splits the combined classes into members with these weights. If the predictor returns
    a table with the columns ``ml_structuralSystem`` and ``ml_structuralSystemModel``, they are used as the class
    and as the variant. The distribution is the honest output. The class of ``S/W`` and ``MUR/E/I`` is weak
    because their probability rarely reaches the top.
    The predictor receives ``fp`` with every column present, so ``build`` runs this step after the quality and
    roof steps. The model uses ``codeQuality``, ``rs_clayRatio``, ``rs_ndbi`` and ``rs_spectralFlatness`` and
    chooses the variant of every row.

    ``structuralSystemDetail`` and the distribution also accept group codes (``MRC``). ``structuralSystem`` is the
    broad group of ``structuralSystemDetail`` (the 8 groups). An input column ``structuralSystem`` is ignored.

    ``I`` (informal building) is accepted. It is an extension of this package and not a GEM class. It never
    combines with other codes. The shipped three city model predicts it only inside its class ``MUR/E/I``. A survey or cadaster ``I`` stays ``I`` with
    distribution ``{I: 1.0}``.

    ``label_map`` loads a legacy label set from the survey and cadaster columns, such as ``{"M": "MRC"}``
    when ``M`` means ``MRC`` in your dataset. Mapped labels give no warning. An unmapped ``M`` still warns.
    See :func:`exposure_database.structural_systems.apply_label_map`.

    ``structuralSystemDistribution`` holds one dict ``{code: probability}`` per building. Where the chosen
    value comes from the survey or the cadaster (any column that does not start with ``ml_``), it is
    ``{code: 1.0}``. Where it comes from the ml model, it is the ml probabilities, scaled to sum to 1. The
    columns of the table go through the fixed list. A building with no probabilities gets ``None``.

    Args:
        fp (gpd.GeoDataFrame): Footprints with ``id`` and the structural system columns.
        structural_system_priority (list[str] | None): Columns that decide the value, best first. Default
            ``survey_structuralSystem``, ``cadaster_structuralSystem``, ``ml_structuralSystem``.
            Columns that do not exist are skipped.
        ml_predictions (pd.Series | str | None): ml classes, a Series indexed by ``id`` or by row order, or
            the name of a column of ``fp``.
        ml_probabilities (pd.DataFrame | None): ml probabilities, one column per class, indexed by ``id`` or
            by row order.
        predictor (Callable[[gpd.GeoDataFrame], Sequence[str] | pd.DataFrame] | None): Called with ``fp``
            when no ml argument is given.
        source_names (dict[str, str] | None): ``{column_or_prefix: source name}``. Defaults are
            ``cadaster``, ``user_survey`` and ``ml``. Another prefix is its own name.
        label_map (dict[str, str] | None): ``{legacy label: code}`` applied to the columns that do not start
            with ``ml_`` before the check.
        expand_combined (bool): Default False. A combined class (``S/W``, ``MUR/E/I``) stays in the
            distribution as one key. True splits it into its members with the member weights.

    Returns:
        pd.DataFrame: Indexed by ``id`` with ``structuralSystemDetail`` (specific code), ``structuralSystem`` (group), ``structuralSystemSource`` (``none`` where
        empty), ``structuralSystemDistribution`` and, when ml data was given as an argument,
        ``ml_structuralSystem``, ``ml_structuralSystemModel`` (variant, when the predictor gives it) and
        ``ml_structuralSystemProbabilities``.
    """
    from .structural_systems import (
        apply_label_map,
        frame_to_distribution,
        ml_class_code,
        normalise_series,
        to_group,
    )
    from .structural_systems import expand_combined as split_combined

    ids = pd.Index(fp["id"].astype(str).to_numpy(), name="id")
    work = pd.DataFrame(index=ids)
    ml_variant = None
    if "structuralSystem" in fp.columns:
        old, _ = normalise_series(fp["structuralSystem"], allow_group=True)
        specific = fp["structuralSystem"][old.notna() & old.map(lambda v: isinstance(v, str) and to_group(v) != v)]
        if len(specific):
            warnings.warn(
                f"The input column structuralSystem holds specific codes ({sorted(set(specific.astype(str)))[:MAX_UNKNOWN_SHOWN]}) "
                "that are not group codes. Since this version structuralSystem is the broad group and the specific "
                "code is structuralSystemDetail. The input column is ignored and replaced. Use survey_structuralSystem "
                "or cadaster_structuralSystem for your own values.",
                stacklevel=2,
            )
    for col in fp.columns:
        if col.endswith("_structuralSystem"):
            work[col] = fp[col].to_numpy()
            if label_map and not col.startswith("ml_"):
                work[col] = apply_label_map(pd.Series(work[col].to_numpy(), index=ids), label_map).to_numpy()
    ml_extra: dict = {}
    ml_weights = None
    if predictor is not None and ml_predictions is None and ml_probabilities is None:
        got = predictor(fp)
        if isinstance(got, pd.DataFrame):
            # the shipped model returns its class and the variant next to the probabilities
            if "ml_structuralSystem" in got.columns and "ml_structuralSystem" not in fp.columns:
                ml_predictions = pd.Series(got["ml_structuralSystem"].to_numpy())
            if "ml_structuralSystemModel" in got.columns:
                ml_variant = pd.Series(got["ml_structuralSystemModel"].to_numpy(), index=ids, dtype=object)
            ml_extra = {c: got[c].to_numpy() for c in ML_EXTRA_COLUMNS if c in got.columns and c not in fp.columns}
            if "ml_structuralSystemMemberWeights" in got.columns:
                ml_weights = pd.Series(got["ml_structuralSystemMemberWeights"].to_numpy(), index=ids, dtype=object)
            ml_probabilities = got.drop(columns=[c for c in ("ml_structuralSystem", "ml_structuralSystemModel",
                                                             "ml_structuralSystemMemberWeights",
                                                             *ML_EXTRA_COLUMNS) if c in got.columns])
        else:
            ml_predictions = pd.Series(list(got))
    if isinstance(ml_predictions, str):
        work["ml_structuralSystem"] = fp[ml_predictions].to_numpy()
    elif ml_predictions is not None:
        work["ml_structuralSystem"] = _align_ml(pd.Series(ml_predictions), ids).to_numpy()
    if "ml_structuralSystem" in work:
        work["ml_structuralSystem"] = work["ml_structuralSystem"].map(ml_class_code)
    probs = _ml_probabilities(fp, ids, ml_probabilities)
    if probs is not None and ("ml_structuralSystem" not in work or ml_predictions is None and "ml_structuralSystem" not in fp):
        top = probs.fillna(0.0).idxmax(axis=1) if probs.shape[1] else pd.Series(None, index=ids, dtype=object)
        work["ml_structuralSystem"] = pd.Series(
            [t if ok else None for t, ok in zip(top, probs.notna().any(axis=1))], index=ids, dtype=object)
    order = [c for c in (structural_system_priority or STRUCTURAL_SYSTEM_PRIORITY) if c in work.columns]
    names = {**STRUCTURAL_SYSTEM_SOURCES, **(source_names or {})}

    def source(col):
        prefix = col.removesuffix("_structuralSystem")
        return names.get(col, names.get(prefix, prefix))

    value = pd.Series(None, index=ids, dtype=object)
    src = pd.Series("none", index=ids, dtype=object)
    from_ml = pd.Series(False, index=ids)
    for col in order:
        codes, bad = normalise_series(work[col], allow_group=True)
        if bad:
            counts = work[col].astype(str).value_counts()
            top = sorted(bad, key=lambda b: (-int(counts.get(b, 0)), b))
            shown = ", ".join(f"{b!r} ({int(counts.get(b, 0))})" for b in top[:MAX_UNKNOWN_SHOWN])
            more = f" and {len(top) - MAX_UNKNOWN_SHOWN} more" if len(top) > MAX_UNKNOWN_SHOWN else ""
            warnings.warn(
                f"{col}: {int(work[col].astype(str).isin(bad).sum())} values are not in the structural system list "
                f"and are treated as missing. Unknown values (count): {shown}{more}. "
                "These rows fall back to the next source (survey, then cadaster, then ml). "
                "Valid codes: see exposure_database.structural_systems.",
                stacklevel=2,
            )
        take = value.isna() & codes.notna()
        value[take] = codes[take]
        src[take] = source(col)
        from_ml[take] = col.startswith("ml_")
    known = value.notna() & ~from_ml
    dist = pd.Series(None, index=ids, dtype=object)
    if probs is not None:
        dist = frame_to_distribution(probs.fillna(0.0), normalised=True).where(from_ml)
    dist[known] = value[known].map(lambda v: {v: 1.0})
    dist = pd.Series([d if isinstance(d, dict) else None for d in dist], index=ids, dtype=object)
    weights_text = []
    for i, d in zip(ids, dist):
        keys = [k for k in (d or {}) if "/" in k]
        given = ml_weights.get(i) if ml_weights is not None else None
        given = given if isinstance(given, dict) else {}
        w = {k: (given.get(k) or split_combined(k)) for k in keys}
        weights_text.append(json.dumps(w, sort_keys=True) if w else None)
    if expand_combined:
        new = []
        for d, wt in zip(dist, weights_text):
            if not isinstance(d, dict):
                new.append(d)
                continue
            w = json.loads(wt) if wt else {}
            merged: dict[str, float] = {}
            for k, p in d.items():
                for part, q in split_combined(k, w).items():
                    merged[part] = merged.get(part, 0.0) + p * q
            new.append(merged)
        dist = pd.Series(new, index=ids, dtype=object)
    n_m = int((value == "M").sum())
    if n_m:
        warnings.warn(
            f"structuralSystemDetail M (masonry, unknown reinforcement) is used for {n_m} building(s). It maps to group "
            "MRC. Avoid it. A specific class, MCF, MR or MUR, is better.",
            stacklevel=2,
        )
    group = pd.Series([to_group(v) if isinstance(v, str) else None for v in value], index=ids, dtype=object)
    out = pd.DataFrame({"structuralSystemDetail": value, "structuralSystem": group, "structuralSystemSource": src,
                        "structuralSystemDistribution": dist})
    if "ml_structuralSystem" in work and "ml_structuralSystem" not in fp:
        out["ml_structuralSystem"] = work["ml_structuralSystem"]
    if ml_variant is not None and "ml_structuralSystemModel" not in fp:
        out["ml_structuralSystemModel"] = ml_variant
    if probs is not None and "ml_structuralSystemProbabilities" not in fp:
        out["ml_structuralSystemProbabilities"] = frame_to_distribution(probs.fillna(0.0), normalised=True)
    for col, vals in ml_extra.items():
        out[col] = pd.Series(vals, index=ids)
    if any(t is not None for t in weights_text):
        out["structuralSystemMemberWeights"] = pd.Series(weights_text, index=ids, dtype=object)
    return out


@_quiet
def run_quality(fp: gpd.GeoDataFrame, country: str | None = None, code_years=None,
                construction_polygons=None, construction_column: str = "constructionQuality",
                default_construction_quality: str | None = "good",
                construction_distribution_column: str = "constructionQualityDistribution") -> pd.DataFrame:
    """Code quality and construction quality.

    ``codeQuality`` (``pre-code``, ``low-code``, ``medium-code``, ``high-code``) comes from ``year`` and a
    year table. Costa Rica, Dominican Republic and Guatemala have defaults. Any other country needs
    ``code_years``. Without a table the column is empty. ``constructionQuality`` (``poor``, ``medium``,
    ``good``, ``very good``) comes from ``construction_polygons``: a building takes the value of the
    polygon that holds its centroid. Where polygons overlap, the lowest quality wins. A building with no
    information (no polygons, or outside them) gets ``default_construction_quality``, ``good`` unless you
    change it. ``constructionQualitySource`` is ``user`` or ``default``.

    A polygon can also carry a distribution over the four categories, in a dict or JSON column
    ``constructionQualityDistribution`` or in four columns ``poor``, ``medium``, ``good``, ``very_good``
    (fractions summing to 1 or percentages summing to 100). Then ``constructionQualityDistribution`` is
    added too and ``constructionQuality`` is its dominant category.

    Args:
        fp: Footprints with ``id`` and ``year``.
        country: Country name for the year table, for example ``"costa_rica"``.
        code_years: Your own years. ``{category: start_year}``, ``{country: {category: start_year}}`` or a
            JSON file with either. They win over the defaults.
        construction_polygons: GeoDataFrame or vector file with the quality of each area. None gives every
            building the default.
        construction_column: Column of the polygons holding the quality.
        default_construction_quality: Value for buildings without information. Default ``good``. None leaves them empty.
        construction_distribution_column: Column of the polygons holding a distribution.

    Returns:
        DataFrame indexed by ``id`` with ``codeQuality``, ``constructionQuality`` and ``constructionQualitySource``
        (both absent if there are no polygons and the default is None) and, if the polygons carry
        distributions, ``constructionQualityDistribution`` (``{good: 1.0}`` style for default rows).
    """
    from building_year.code_quality import code_quality_column

    from .quality import (
        CONSTRUCTION_QUALITY_VALUES,
        _clean,
        construction_quality,
        construction_quality_distribution,
        has_distribution,
    )

    out = pd.DataFrame(index=pd.Index(fp["id"].to_numpy(), name="id"))
    years = pd.to_numeric(fp["year"], errors="coerce") if "year" in fp else pd.Series(float("nan"), index=fp.index)
    if "year" not in fp:
        warnings.warn("No 'year' column: codeQuality is empty. Run the year step first.", stacklevel=2)
    out["codeQuality"] = code_quality_column(years, country, code_years).to_numpy()
    if out["codeQuality"].isna().all() and "year" in fp:
        warnings.warn(
            f"codeQuality is empty: no year table for country {country!r}. Pass code_years={{category: start_year}}.",
            stacklevel=2,
        )
    default = _clean(default_construction_quality)
    cq = pd.Series(None, index=fp.index, dtype=object)
    dist = None
    if construction_polygons is not None:
        cq = construction_quality(fp, construction_polygons, construction_column, None,
                                  construction_distribution_column)
        if has_distribution(construction_polygons, construction_distribution_column):
            dist = construction_quality_distribution(fp, construction_polygons, construction_column, None,
                                                     construction_distribution_column)
    missing = cq.isna().to_numpy()
    if default is not None:
        cq = cq.where(~missing, default)
        if dist is not None:
            base = {k: float(k == default) for k in CONSTRUCTION_QUALITY_VALUES}
            dist = pd.Series([base if m else d for m, d in zip(missing, dist)], index=fp.index, dtype=object)
    if construction_polygons is not None or default is not None:
        out["constructionQuality"] = cq.to_numpy()
        out["constructionQualitySource"] = pd.Series(
            ["default" if m else "user" for m in missing], dtype=object).where(cq.notna().to_numpy(), None).to_numpy()
        if dist is not None:
            out["constructionQualityDistribution"] = dist.to_numpy()
        n = int(missing.sum()) if default is not None else 0
        if n:
            logging.getLogger(__name__).warning(
                "constructionQuality: %d of %d buildings had no information and got the default %r.",
                n, len(fp), default)
    return out


@_quiet
def roof_prepare(fp: gpd.GeoDataFrame, out: Path, aoi=None, **kw):
    """Imagery, fusion and K-means for the footprints (stops before labelling).

    Args:
        fp: Footprints with ``id``.
        out: Work directory (files go to ``out/roof``).
        aoi: AOI (bbox, geometry, GeoDataFrame or selector). The imagery and the roof rasters
            (class, clay ratio) cover its bounds united with the footprints'; default the footprints.
        **kw: Extra ``roof_material.prepare`` options. ``n_classes`` defaults to 4 here (the K-means
            classes that :func:`roof_match` labels). ``columns`` (default the three spectral columns
            ``rs_clayRatio``, ``rs_ndbi``, ``rs_spectralFlatness``; ``"all"`` or a list adds albedo,
            NDVI, brightness and single bands) is passed through and kept by :func:`roof_finish`.
    """
    import roof_material as rm

    from .map_views import aoi_bounds, union_bounds

    # roof_material needs integer ids; they are mapped back in :func:`roof_finish`
    kw.setdefault("n_classes", 4)
    rfp = gpd.GeoDataFrame({"id": range(1, len(fp) + 1)}, geometry=fp.to_crs(4326).geometry.to_numpy(), crs=4326)
    bounds = union_bounds(tuple(float(v) for v in rfp.total_bounds), aoi_bounds(aoi))
    return rm.prepare(aoi=bounds, buildings=rfp, output_dir=out / "roof", **kw)


def suggest_roof_labels(cfg) -> dict[int, str]:
    """Brightness-based suggestion (dark_shadow < asphalt < light_concrete < metalic)."""
    from roof_material.assign import cluster_evidence, suggest_labels

    return suggest_labels(cluster_evidence(cfg))


def _lonlat_clusters(path: Path):
    """Cluster numbers on a longitude and latitude grid (NaN outside the buildings) and its bounds."""
    import rasterio
    from rasterio.vrt import WarpedVRT
    from rasterio.warp import Resampling

    with rasterio.open(path) as src, WarpedVRT(src, crs="EPSG:4326", resampling=Resampling.nearest, nodata=-1) as vrt:
        clusters = vrt.read(1).astype(float)
        bounds = tuple(vrt.bounds)
    clusters[clusters < 0] = float("nan")
    return clusters, bounds


def roof_match(cfg, cluster_labels: dict[int, str] | None = None, auto_accept: bool | None = None):
    """Show the K-means clusters on an interactive map to match ids 0..3 to roof labels.

    Args:
        cfg: Config from :func:`roof_prepare`.
        cluster_labels: Preset ``{id: label}`` (default: brightness suggestion).
        auto_accept: Confirm the preset immediately (default: env ``FANCYMAPS_AUTO_ACCEPT``).

    Returns:
        ``fancymaps.ClassMatcher``; read ``.mapping``, which follows the dropdowns.
    """
    import fancymaps as fm
    from roof_material.assign import CLUSTER_RASTER

    clusters, bounds = _lonlat_clusters(Path(cfg.output_directory) / CLUSTER_RASTER)
    preset = cluster_labels or suggest_roof_labels(cfg) or None
    return fm.match_classes(clusters, ROOF_LABELS, preset=preset, auto_accept=auto_accept, bounds=bounds,
                            unique=True, title="Which roof material is each cluster?")


#: Columns of roof_material that only exist to run or audit the clustering: cluster numbers are arbitrary
#: labels, the distances are in an abstract feature space and the shadow flag repeats the class.
ROOF_INTERNAL = ("rs_roofMajorityCluster", "rs_roofSecondCluster", "rs_roofSecondShare",
                 "rs_roofMajorityPixelCount", "rs_roofClusterDistanceMean",
                 "rs_roofClusterDistanceMargin", "rs_roofShadowDominated", "rs_roofTotalPixelCount",
                 "rs_roofValidPixelCount", "rs_roofNodataFraction", "rs_roofClassificationStatus")


#: Roof columns that follow paint, sun/shade, moisture or nearby vegetation. roof_material writes them only
#: when asked with ``columns``. Dropped here unless the roof config asked for them, so the database keeps
#: ``rs_clayRatio``, ``rs_ndbi`` and ``rs_spectralFlatness`` by default.
ROOF_RETIRED = ("rs_swirAlbedo", "rs_ndvi", "rs_brightness")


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
            in that class (empty when unclassified) and the spectral indices. The extra spectral columns
            (``rs_swirAlbedo``, ``rs_ndvi``, ``rs_brightness``, ``rs_<band>``) are kept only when the
            roof config was made with ``columns``.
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
    if getattr(cfg, "columns", None) is None:  # the extra columns were not asked for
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
