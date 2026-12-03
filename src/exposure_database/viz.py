"""3D map of an exposure database (fancymaps)."""

from __future__ import annotations

import geopandas as gpd

#: Columns shown by default (keeps the embedded HTML light); others are dropped.
MAP_COLUMNS = [
    "id", "geometry_source", "height", "height_source", "height_column", "n_floors", "n_floors_source", "year", "year_source",
    "first_construction_year", "last_modification_year", "roof_material", "blockPosition",
    "bearing", "EC8_eccentricityRatio", "EC8_radiusRatio", "EC8_compactness", "GNDTII_beta1_mainShapeSlenderness",
    "GNDTII_beta2_setbackRatio", "GNDTII_beta4_eccentricityRatio", "polsby_popper", "convex_hull_irregularity",
]  # fmt: skip


#: ``color_by`` shorthands -> first existing column.
ALIASES = {
    "year": ["year", "first_construction_year"],
    "roof": ["roof_material"],
    "position": ["blockPosition"],
}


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
    numeric columns become histograms with the median marked. When one value holds at least 10% of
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
    for ax, col in zip(axes.ravel(), cols):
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
                ax.hist(shown, bins=bins, color=blue, alpha=0.85)
                cap = max(heights.max(), 1) * 1.25
                left = center <= (float(shown.min()) + hi) / 2
                x0 = shown.min() - 1.5 * bw if left else hi + 1.5 * bw
                if n_cut:
                    ax.text(0.99, 0.62, f"{n_cut:,} above {hi:.3g}\nnot shown", transform=ax.transAxes, ha="right",
                            fontsize=7, color="#555")
                ax.bar(x0, cap, width=0.9 * bw, color="#E69F00", edgecolor="#8a5a00")
                for dy in (0.80, 0.86):  # break marks: the bar is taller than shown
                    ax.plot([x0 - 0.55 * bw, x0 + 0.55 * bw], [cap * (dy - 0.03), cap * (dy + 0.03)], color="white", lw=3)
                ax.text(x0, cap * 1.03, f"{n0:,}\n{100 * n0 / len(x):.0f}%", ha="center", va="bottom", fontsize=8,
                        fontweight="bold")
                ax.set_ylim(0, cap * 1.32)
                ax.axvline(float(rest.median()), color="#D55E00", lw=1.6)
                ticks = [t for t in ax.get_xticks() if shown.min() <= t <= hi]
                ax.set_xticks([x0, *ticks] if left else [*ticks, x0])
                lab = "≈0" if abs(center) <= tol else f"{center:.3g}"
                ax.set_xticklabels([lab, *[f"{t:g}" for t in ticks]] if left else [*[f"{t:g}" for t in ticks], lab])
                extra = f"  · median of the rest {rest.median():.3g}"
            else:
                hi, n_cut = _tail_limit(x)
                ax.hist(x[x <= hi], bins=24, color=blue, alpha=0.85)
                ax.axvline(float(x.median()), color="#D55E00", lw=1.6)
                if n_cut:
                    ax.text(0.99, 0.62, f"{n_cut:,} above {hi:.3g}\nnot shown", transform=ax.transAxes, ha="right",
                            fontsize=7, color="#555")
                extra = f"  · median {x.median():.3g}"
        else:
            counts = s.astype(str).value_counts().sort_values()
            cc = [(colors or {}).get(k, blue) for k in counts.index]
            ax.barh(counts.index, counts.values, color=cc)
            for y, v in enumerate(counts.values):
                ax.text(v, y, f" {v}", va="center", fontsize=8)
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


def _max_pixels(path, min_pixel_m: float, cap: int = 600_000) -> int:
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
    """Bare-earth DTM crop (FABDEM, else Copernicus GLO-30) via ``building_height.global_dem``."""
    from building_height import global_dem

    for src in ("fabdem", "copernicus"):
        try:
            return global_dem.download(bounds, source=src, cache_dir=work / "height" / "dem"), src
        except Exception as e:  # network / coverage: try the next source
            import warnings

            warnings.warn(f"DTM source {src} unavailable: {e}")
    return None, None


def map_rasters(work, gdf=None, min_pixel_m: float = 0.5):
    """Thematic low-resolution rasters (see :func:`exposure_database.thematic.thematic_rasters`)."""
    from .thematic import thematic_rasters

    return thematic_rasters(work, gdf, min_pixel_m)


def default_topics(gdf, rasters=None):
    """Thematic Topic presets (see :func:`exposure_database.thematic.thematic_topics`)."""
    from .thematic import thematic_topics

    return thematic_topics(gdf, rasters)


def map(gdf: gpd.GeoDataFrame | str, color_by: str | None = None, columns=None, rasters=None,
        work=None, topics="auto", **kw):
    """Interactive 3D map with a colour-by dropdown over the exposure attributes.

    Args:
        gdf: Exposure GeoDataFrame or path to the gpkg.
        color_by: Initial attribute (default: ``height`` if present). Shorthands: ``year``, ``roof``, ``position``.
        columns: Columns to embed (default: every column, shown behind the popup's "All columns"
            expander; pass a list to slim the HTML).
        rasters: Optional list of ``fancymaps.RasterLayer``.
        work: Pipeline work folder; when given (and ``rasters`` is None) its low-resolution rasters
            (orthophoto, settlement year, height) are added via :func:`map_rasters`.
        topics: ``"auto"`` builds a Topic dropdown from the columns (:func:`default_topics`); pass a
            list of ``fancymaps.Topic`` or ``None`` to disable.
        **kw: Passed to ``fancymaps.map_buildings``.
    """
    import fancymaps as fm

    if isinstance(gdf, str):
        gdf = gpd.read_file(gdf)
    if rasters is None and work is not None:
        rasters = map_rasters(work, gdf)
    from .thematic import arrow_columns, derive_columns

    gdf = derive_columns(gdf)
    if topics == "auto" and "size_L1" in gdf.columns and not any(c.startswith("_arr_") for c in gdf.columns):
        try:  # arrow geometry (sizes, contact forces) is drawn from the footprints; it is not saved in the gpkg
            arrows = arrow_columns(gdf)
            force_scale = arrows.attrs.get("force_scale", 0.0)
            gdf = gdf.join(arrows)
            gdf.attrs["force_scale"] = force_scale
        except Exception as exc:  # footprint_attributes missing or failing: maps still work without arrows
            import warnings

            warnings.warn(f"arrow geometry skipped: {exc}")
    if columns not in (None, "all"):
        keep = [c for c in columns if c in gdf.columns]
        keep += [c for c in gdf.columns if c.startswith("_arr_")]
        gdf = gdf[[*dict.fromkeys(["id", *keep]), "geometry"]] if "id" in gdf else gdf[[*keep, "geometry"]]
    color_by = color_by or ("height" if "height" in gdf else None)
    if color_by is not None and color_by not in gdf.columns:
        color_by = next((c for c in ALIASES.get(color_by, []) if c in gdf.columns), color_by)
    if isinstance(topics, str) and topics == "auto":
        topics = default_topics(gdf, rasters)
    return fm.map_buildings(gdf, color_by=color_by, rasters=rasters, topics=topics or None, **{"all_columns": True, **kw})
