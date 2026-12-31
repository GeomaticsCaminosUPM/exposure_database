"""3D map of an exposure database (fancymaps) and its distribution figures."""

from __future__ import annotations

import json

import geopandas as gpd

#: ``color_by`` shorthands -> first existing column.
ALIASES = {
    "year": ["year", "rs_firstConstructionYear"],
    "roof": ["rs_roof"],
    "position": ["blockPosition"],
}


#: Colours of the compliance grades (score 100 = the norm is met, 0 = worst, in between = intermediate grade).
GRADE_COLORS = {"good": "#1a9641", "mid": "#fdb515", "bad": "#d7191c"}


def norm_limits(column: str):
    """Compliance table (``[{"max", "label", "score"}, ...]``) of a footprint_attributes column, or None.

    Read from the package's own parameter registry (the same tables that write the ``compliance_*``
    columns), so the plots can never disagree with the data. ``compliance_<column>`` resolves to the
    table of ``<column>``.

    Args:
        column: Column name, e.g. ``EC8_radiusRatio`` or ``slendernessBbox``.

    Returns:
        The table, or None for columns without a norm limit.
    """
    try:
        from footprint_attributes.runner import _NORMS_BY_NAME
        from footprint_attributes.shape import slenderness
    except Exception:  # footprint_attributes not installed: plain plots
        return None
    column = column[len("compliance_"):] if column.startswith("compliance_") else column
    for norm in _NORMS_BY_NAME.values():
        for param in norm.parameters.values():
            if param.column_name == column and param.limits is not None:
                return param.limits
    for m in slenderness._methods.values():
        if m.column_name == column and m._compliance_limits is not None:
            return m._compliance_limits
    return None


def grade_color(score) -> str:
    """Green for a fully compliant score (100), red for 0, yellow for the grades in between."""
    return GRADE_COLORS["good"] if score >= 100 else GRADE_COLORS["bad"] if score <= 0 else GRADE_COLORS["mid"]


def _value_color(x: float, limits) -> str:
    """Colour of the compliance grade a value falls in."""
    from footprint_attributes.config import compliance_score

    return grade_color(compliance_score(float(x), limits)[0])


def _bars(ax, values, bins, limits, color):
    """Histogram bars, each coloured by the compliance grade of its centre when ``limits`` is given."""
    import numpy as np

    counts, edges = np.histogram(values, bins=bins)
    centres = (edges[:-1] + edges[1:]) / 2
    colors = [_value_color(c, limits) for c in centres] if limits else color
    ax.bar(edges[:-1], counts, width=np.diff(edges), align="edge", color=colors, alpha=0.9, linewidth=0)
    return counts


def _limit_lines(ax, limits):
    """Dashed black vertical line at every finite grade boundary of the norm, widening the axis to show them."""
    import math

    lo, hi = ax.get_xlim()
    pad = 0.04 * (hi - lo)
    for lim in [t["max"] for t in limits if math.isfinite(t["max"])]:
        ax.axvline(lim, color="black", lw=1.8, ls=(0, (4, 2)), zorder=5)
        lo, hi = min(lo, lim - pad), max(hi, lim + pad)
        ax.text(lim, 1.0, f" {lim:g}", transform=ax.get_xaxis_transform(), ha="left", va="top", fontsize=7,
                fontweight="bold", zorder=6)
    ax.set_xlim(lo, hi)


def _tail_limit(x, ratio: float = 1.5):
    """``(upper_limit, n_above)``: cap a histogram at the 99th percentile when a few extreme values
    would stretch the axis (max above ``ratio`` times that percentile)."""
    import numpy as np

    q99 = float(np.quantile(x, 0.99))
    if q99 > x.min() and float(x.max()) > ratio * q99:
        return q99, int((x > q99).sum())
    return float(x.max()), 0


def _dominant_value(x, min_share: float = 0.10):
    """``(centre, tolerance)`` of a value holding at least ``min_share`` of ``x``, else None.

    The tolerance is 0.5% of the 1-99% range (at least 1e-6), so values that are numerically
    equal or just a hair apart (e.g. 1e-9 versus 0) count as the same value. If all values
    are the same there is nothing left to plot, so None is returned.
    """
    import numpy as np

    q1, q99 = np.quantile(x, [0.01, 0.99])
    tol = max(1e-6, 0.005 * float(q99 - q1))
    codes = np.floor((x.to_numpy() - float(x.min())) / tol).astype(np.int64)
    values, counts = np.unique(codes, return_counts=True)
    top = values[counts.argmax()]
    if counts.max() / len(x) < min_share or counts.max() == len(x):
        return None
    center = float(x[codes == top].median())
    return center, tol


def plot_summary(gdf, columns, title: str | None = None, ncols: int = 3, colors: dict | None = None):
    """Compact distribution figure instead of a table of statistics.

    Text/categorical columns (and integer columns with at most 12 values) become count bars,
    numeric columns become histograms with the median marked. Columns with a norm limit in
    footprint_attributes (EC8, GNDT-II, ASCE 7, NTC 23, CSCR 2010, slenderness) draw every bar in
    the colour of its compliance grade (green = meets the norm, yellow = intermediate grade,
    red = fails) and a dashed black line at each limit; ``compliance_*`` count bars use the same
    colours. When one value holds at least 10% of
    a numeric column (0 for setback indices, 1 for EC8 compactness of square buildings) it gets its
    own cropped bar at the low or high end (with count and share) and the histogram shows only the
    other values, so the spike does not squash the rest. Missing values are counted and
    shown in the panel title. Colours are colourblind safe.

    Args:
        gdf: DataFrame / GeoDataFrame with the columns.
        columns: Column names to plot (missing ones are skipped).
        title: Figure title.
        ncols: Panels per row.
        colors: Optional ``{category: colour}`` for categorical panels.

    Returns:
        The matplotlib Figure (displayed by Jupyter when it is the last expression of a cell).
    """
    import matplotlib.pyplot as plt
    import numpy as np
    import pandas as pd

    cols = [c for c in columns if c in gdf.columns and gdf[c].notna().any()]
    if not cols:
        return None
    n = len(cols)
    nrows = -(-n // ncols)
    fig, axes = plt.subplots(nrows, min(n, ncols), figsize=(4.2 * min(n, ncols), 2.7 * nrows), squeeze=False)
    blue, grey = "#0072B2", "#9aa7b3"
    median_color = "#1b1b1b"
    for ax, col in zip(axes.ravel(), cols):
        limits = norm_limits(col) if not col.startswith("compliance_") else None
        s = gdf[col]
        missing = int(s.isna().sum())
        s = s.dropna()
        numeric = pd.api.types.is_numeric_dtype(s) and not pd.api.types.is_bool_dtype(s)
        extra = ""
        is_year = numeric and "year" in col.lower() and s.between(1500, 2200).all()
        if is_year:  # whole-year bars, no median line
            from matplotlib.ticker import MaxNLocator

            lo, hi = int(s.min()), int(s.max())
            step = 1 if hi - lo <= 40 else 5
            ax.hist(s.astype(float), bins=np.arange(lo, hi + step + 1, step) - 0.5, color=blue, alpha=0.9)
            ax.xaxis.set_major_locator(MaxNLocator(integer=True, nbins=6))
        elif numeric and s.nunique() > 12:
            x = s.astype(float)
            spike = _dominant_value(x)
            if spike is not None:  # one value holds a big share: cropped bar + histogram of the rest
                center, tol = spike
                mask = (x - center).abs() <= tol
                rest, n0 = x[~mask], int(mask.sum())
                hi, n_cut = _tail_limit(rest)
                shown = rest[rest <= hi]
                bins = np.linspace(shown.min(), hi, 25)
                bw = bins[1] - bins[0]
                heights, _ = np.histogram(rest, bins=bins)
                _bars(ax, shown, bins, limits, blue)
                cap = max(heights.max(), 1) * 1.25
                left = center <= (float(shown.min()) + hi) / 2
                x0 = shown.min() - 1.5 * bw if left else hi + 1.5 * bw
                if n_cut:
                    ax.text(0.99, 0.62, f"{n_cut:,} above {hi:.3g}\nnot shown", transform=ax.transAxes, ha="right",
                            fontsize=7, color="#555")
                ax.bar(x0, cap, width=0.9 * bw, color=_value_color(center, limits) if limits else "#E69F00",
                       edgecolor="#8a5a00")
                for dy in (0.80, 0.86):  # break marks: the bar is taller than shown
                    ax.plot([x0 - 0.55 * bw, x0 + 0.55 * bw], [cap * (dy - 0.03), cap * (dy + 0.03)], color="white", lw=3)
                ax.text(x0, cap * 1.03, f"{n0:,}\n{100 * n0 / len(x):.0f}%", ha="center", va="bottom", fontsize=8,
                        fontweight="bold")
                ax.set_ylim(0, cap * 1.32)
                ax.axvline(float(rest.median()), color=median_color, lw=1.2)
                ticks = [t for t in ax.get_xticks() if shown.min() <= t <= hi]
                ax.set_xticks([x0, *ticks] if left else [*ticks, x0])
                lab = "≈0" if abs(center) <= tol else f"{center:.3g}"
                ax.set_xticklabels([lab, *[f"{t:g}" for t in ticks]] if left else [*[f"{t:g}" for t in ticks], lab])
                extra = f"  · median of the rest {rest.median():.3g}"
            else:
                hi, n_cut = _tail_limit(x)
                _bars(ax, x[x <= hi], np.linspace(x.min(), hi, 25) if hi > x.min() else 24, limits, blue)
                ax.axvline(float(x.median()), color=median_color, lw=1.2)
                if n_cut:
                    ax.text(0.99, 0.62, f"{n_cut:,} above {hi:.3g}\nnot shown", transform=ax.transAxes, ha="right",
                            fontsize=7, color="#555")
                extra = f"  · median {x.median():.3g}"
        else:
            counts = s.astype(str).value_counts().sort_values()
            if col.startswith("compliance_"):  # scores 0 / 33 / 50 / 66 / 100: red, yellow, green
                cc = [grade_color(float(k)) if k.replace(".", "", 1).isdigit() else blue for k in counts.index]
            else:
                cc = [(colors or {}).get(k, blue) for k in counts.index]
            ax.barh(counts.index, counts.values, color=cc)
            for y, v in enumerate(counts.values):
                ax.text(v, y, f" {v}", va="center", fontsize=8)
        if limits and numeric and not is_year:
            _limit_lines(ax, limits)
        sub = extra.replace("  · ", "") + (f"  ({missing} missing)" if missing else "")
        ax.set_title(col.replace("_", " ") + (f"\n{sub}" if sub else ""), fontsize=9, linespacing=1.3)
        ax.tick_params(labelsize=8)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
    for ax in axes.ravel()[n:]:
        ax.axis("off")
    if title:
        fig.suptitle(title, fontsize=11)
    fig.tight_layout()
    plt.close(fig)
    return fig


def _max_pixels(path, min_pixel_m: float, cap: int = 250_000) -> int:
    """Pixel budget so the displayed resolution is never finer than ``min_pixel_m``."""
    import math

    import rasterio
    from rasterio.warp import transform_bounds

    with rasterio.open(path) as src:
        w, s_, e, n = src.bounds
        if src.crs is not None and src.crs.to_epsg() != 4326:
            w, s_, e, n = transform_bounds(src.crs, "EPSG:4326", w, s_, e, n)
    m_per_deg = 111_320.0
    area = (e - w) * m_per_deg * math.cos(math.radians((s_ + n) / 2)) * (n - s_) * m_per_deg
    return int(max(1, min(cap, area / min_pixel_m**2)))


def _dtm(bounds, work):
    """Bare-earth DTM of the bounds (FABDEM, non commercial licence), else the Copernicus GLO-30 surface model."""
    from pygeofeatures import terrain
    from pygeofeatures.osm.areas import as_area

    for src in ("fabdem", "copernicus"):
        try:
            return terrain.load(as_area(tuple(bounds)), work / "height" / "dem", source=src, margin=0), src
        except Exception as e:  # network / coverage: try the next source
            import warnings

            warnings.warn(f"DTM source {src} unavailable: {e}")
    return None, None


def add_arrow_columns(gdf: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """Add the hidden ``_arr_*`` columns that the Building sizes and Block position views draw.

    The arrow geometry comes from the footprints and is not saved with the table. Tables that already
    have the columns, or have no ``sizeL1``, are returned as they are.
    """
    from .thematic import arrow_columns, derive_columns

    gdf = derive_columns(gdf)
    if "sizeL1" not in gdf.columns or any(c.startswith("_arr_") for c in gdf.columns):
        return gdf
    try:
        arrows = arrow_columns(gdf)
        force_scale = arrows.attrs.get("force_scale", 0.0)
        gdf = gdf.join(arrows)
        gdf.attrs["force_scale"] = force_scale
    except Exception as exc:  # footprint_attributes missing or failing: maps still work without arrows
        import warnings

        warnings.warn(f"arrow geometry skipped: {exc}")
    return gdf


def _distribution(value):
    """A distribution (dict or its stored JSON) as a dict, drawn as bars in the popup; other values unchanged."""
    if isinstance(value, str) and value.startswith("{"):
        try:
            return json.loads(value)
        except ValueError:
            return value
    return value


def _rasters_below(rasters) -> str | None:
    """Script that draws the rasters under the buildings."""
    if not rasters:
        return None
    ids = json.dumps([f"fm:{r.name}" for r in rasters]).replace("</", "<\\/")
    return f"fancymap.ready.then(()=>{ids}.forEach(id=>fancymap.map.moveLayer(id,'fm:Buildings')));"


def map(gdf: gpd.GeoDataFrame | str, color_by: str | None = None, columns=None, rasters=None, work=None,
        views="auto", aoi=None, title: str = "Buildings", **options):
    """Interactive 3D map with colour-by and view dropdowns, a column chart and a vertical section.

    Args:
        gdf: Exposure GeoDataFrame or path to the gpkg.
        color_by: Initial attribute (default: ``height`` if present). Shorthands: ``year``, ``roof``, ``position``.
        columns: Columns to embed (default: every column).
        rasters: Optional list of ``fancymaps.Raster``.
        work: Pipeline work folder; when given (and ``rasters`` is None) its rasters are added
            (:func:`~exposure_database.map_views.map_rasters`).
        views: ``"auto"`` for an overview and :func:`~exposure_database.map_views.default_views`, a list of
            ``fancymaps.View`` (the first is shown at start) or ``None``.
        aoi: AOI the rasters should cover; default the footprint extent.
        title: Page title.
        **options: Passed to ``fancymaps.Map`` (``basemap``, ``three_d``, ``terrain``...).

    Returns:
        ``fancymaps.Map``. It is shown in notebooks; write it with ``save``.
    """
    import fancymaps as fm
    from fancymaps.panels import ColumnChart, Section

    from .map_views import arrow_layers, default_views, map_rasters
    from .styles import color_scales
    from .thematic import derive_columns

    if isinstance(gdf, str):
        gdf = gpd.read_file(gdf)
    if rasters is None and work is not None:
        rasters = map_rasters(work, gdf, aoi=aoi)
    gdf = derive_columns(gdf)
    if views == "auto":
        gdf = add_arrow_columns(gdf)
    if columns not in (None, "all"):
        keep = [c for c in columns if c in gdf.columns] + [c for c in gdf.columns if c.startswith("_arr_")]
        keep = ["id", *keep] if "id" in gdf else keep
        gdf = gdf[[*dict.fromkeys(keep), "geometry"]]
    color_by = color_by or ("height" if "height" in gdf else None)
    if color_by is not None and color_by not in gdf.columns:
        color_by = next((c for c in ALIASES.get(color_by, []) if c in gdf.columns), color_by)
        if color_by not in gdf.columns:
            raise ValueError(f"no column {color_by!r} to colour by")
    table = gdf[[c for c in gdf.columns if not str(c).startswith("_arr_")]].copy()
    bars = []
    for c in table.columns.drop("geometry"):
        if table[c].dtype == object:
            table[c] = table[c].map(_distribution)
            if table[c].map(lambda v: isinstance(v, dict)).any():
                bars.append(c)
    scales = color_scales(table.drop(columns=bars))
    if color_by is not None:
        scales = {color_by: scales.get(color_by) or fm.ColorBy(color_by), **scales}
    buildings = fm.Buildings(table, height="height", default_height=8.0, name="Buildings",
                             color=scales[color_by] if color_by else "#b8b0a8", popup_all=True)
    if views == "auto":
        overview = fm.View("Overview", color=color_by, rasters=[], arrows=[], three_d=True)
        views = [overview, *default_views(gdf, rasters)]
    options = {"three_d": True, "terrain": True, "hillshade": "off", "extra_js": _rasters_below(rasters), **options}
    page = fm.Map(title=title, **options).add(buildings, *(rasters or []), *arrow_layers(gdf), *(views or []))
    page.controls({"Buildings": list(scales.values())})
    return page.add(ColumnChart(), Section())
