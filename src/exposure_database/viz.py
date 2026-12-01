"""3D map of an exposure database (fancymaps)."""

from __future__ import annotations

import geopandas as gpd

#: Columns shown by default (keeps the embedded HTML light); others are dropped.
MAP_COLUMNS = [
    "id", "source", "height", "height_source", "n_floors", "year", "year_source",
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


def plot_summary(gdf, columns, title: str | None = None, ncols: int = 3, colors: dict | None = None):
    """Compact distribution figure instead of a table of statistics.

    Text/categorical columns (and integer columns with at most 12 values) become count bars,
    numeric columns become histograms with the median marked. When at least 5% of a numeric
    column is exactly 0 (e.g. setback indices) the zeros get their own cropped bar at the left
    (with count and share) and the histogram shows only the non-zero values, so the zeros do not
    squash the rest. Missing values are counted and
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
            n0 = int((s == 0).sum())
            if n0 >= 0.05 * len(s):  # many exact zeros: a cropped "0" bar, histogram of the rest
                nz = s[s != 0].astype(float)
                bins = np.linspace(nz.min(), nz.max(), 25)
                bw = bins[1] - bins[0]
                heights, _ = np.histogram(nz, bins=bins)
                ax.hist(nz, bins=bins, color=blue, alpha=0.85)
                cap = max(heights.max(), 1) * 1.25
                x0 = nz.min() - 1.5 * bw
                ax.bar(x0, cap, width=0.9 * bw, color="#E69F00", edgecolor="#8a5a00")
                for dy in (0.80, 0.86):  # break marks: the bar is taller than shown
                    ax.plot([x0 - 0.55 * bw, x0 + 0.55 * bw], [cap * (dy - 0.03), cap * (dy + 0.03)], color="white", lw=3)
                ax.text(x0, cap * 1.03, f"{n0:,}\n{100 * n0 / len(s):.0f}%", ha="center", va="bottom", fontsize=8,
                        fontweight="bold")
                ax.set_ylim(0, cap * 1.32)
                ax.axvline(float(nz.median()), color="#D55E00", lw=1.6)
                ticks = [t for t in ax.get_xticks() if nz.min() <= t <= nz.max()]
                ax.set_xticks([x0, *ticks])
                ax.set_xticklabels(["0", *[f"{t:g}" for t in ticks]])
                extra = f"  · non-zero median {nz.median():.3g}"
            else:
                ax.hist(s.astype(float), bins=24, color=blue, alpha=0.85)
                ax.axvline(float(s.median()), color="#D55E00", lw=1.6)
                extra = f"  · median {s.median():.3g}"
        else:
            counts = s.astype(str).value_counts().sort_values()
            cc = [(colors or {}).get(k, blue) for k in counts.index]
            ax.barh(counts.index, counts.values, color=cc)
            for y, v in enumerate(counts.values):
                ax.text(v, y, f" {v}", va="center", fontsize=8)
        ax.set_title(col.replace("_", " ") + extra + (f"  ({missing} missing)" if missing else ""), fontsize=9)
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
    from .thematic import derive_columns

    gdf = derive_columns(gdf)
    if columns not in (None, "all"):
        keep = [c for c in columns if c in gdf.columns]
        gdf = gdf[[*dict.fromkeys(["id", *keep]), "geometry"]] if "id" in gdf else gdf[[*keep, "geometry"]]
    color_by = color_by or ("height" if "height" in gdf else None)
    if color_by is not None and color_by not in gdf.columns:
        color_by = next((c for c in ALIASES.get(color_by, []) if c in gdf.columns), color_by)
    if isinstance(topics, str) and topics == "auto":
        topics = default_topics(gdf, rasters)
    return fm.map_buildings(gdf, color_by=color_by, rasters=rasters, topics=topics or None, **{"all_columns": True, **kw})
