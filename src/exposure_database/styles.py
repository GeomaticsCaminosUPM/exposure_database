"""Labels and colours of the columns of an exposure database, as ``fancymaps.ColorBy`` scales."""

from __future__ import annotations

from typing import Any

import pandas as pd

BLUES = ["#cde2fb", "#9ec5f4", "#6da7ec", "#3987e5", "#1c5cab"]
YEAR_RAMP = ["#59305c", "#564c8c", "#568c9e", "#8cbf6e", "#e8c547"]

_ROOF = {
    "dark_shadow": "#8744ad", "metallic": "#4299e1", "light_concrete": "#f2e3b3", "asphalt": "#2f3338",
    "tile": "#c8553d", "concrete": "#b8b8b0", "unknown": "#c9c9c2",
}  # fmt: skip
#: Spellings used across the packages -> roof class of :data:`_ROOF`.
_ROOF_ALIASES = {"metalic": "metallic", "metal": "metallic", "bright_concrete": "light_concrete"}
#: One hue per structural group, shades of it for the specific codes.
_SYSTEMS = {
    "RC": "#0072b2", "S": "#e69f00", "W": "#009e73", "MUR": "#d55e00", "MRC": "#cc79a7", "E": "#8c6d4f",
    "I": "#262626", "CR": "#4299e1", "CR_LWAL": "#2f78c4", "CR_LDUAL": "#6fb0ea", "CR_LFINF": "#9cc9f0",
    "S_LFM": "#e2793f", "S_LFBR": "#c25b24", "SRC": "#f2a56f", "MCF": "#8744ad", "MR": "#b79ad1",
    "M": "#6b4a8a", "ADO": "#8c6d4f", "EU": "#b39578",
}  # fmt: skip
#: One fixed colourblind-safe colour per source (Okabe-Ito based), shared by every source column.
SOURCE_COLORS = {
    "overture": "#0072b2", "osm": "#009e73", "gem15": "#a05a2c", "gba": "#e69f00", "microsoft": "#cc79a7", "cadaster": "#56b4e9",
    "vantor": "#f0e442", "photo": "#7b3294", "user_survey": "#d55e00", "ghsl": "#5c5c5c", "height": "#9e9d94",
}  # fmt: skip
_SOURCE_LABELS = {"user_survey": "User survey", "osm": "OSM", "gem15": "GEM-15", "gba": "GBA", "ghsl": "GHS-BUILT-H"}


def _column_colors(kind: str) -> dict[str, str]:
    """Colour of each ``<source>_<kind>`` column name."""
    prefixes = {p: p for p in ("photo", "cadaster", "vantor", "overture", "osm", "gem15", "gba", "microsoft", "ghsl")}
    prefixes["survey"] = "user_survey"
    return {f"{p}_{kind}": SOURCE_COLORS[s] for p, s in prefixes.items()}


#: ``{column: (label, {value: colour}, {value: text})}``
CATEGORIES: dict[str, tuple[str, dict[str, str], dict[str, str]]] = {
    "rs_roof": ("Roof material", _ROOF, {}),
    "roofType": ("Roof type", {"flat": "#4299e1", "inclined": "#e2793f", "gable": "#e2a33f", "hip": "#4fbf8f",
                               "mixed": "#8744ad", "unknown": "#9e9d94"}, {}),
    "codeQuality": ("Code quality", {"pre-code": "#440154", "low-code": "#31688e", "medium-code": "#35b779",
                                     "high-code": "#fde725"}, {}),
    "constructionQuality": ("Construction quality", {"poor": "#440154", "medium": "#31688e", "good": "#35b779",
                                                     "very good": "#fde725"}, {}),
    "structuralSystemDetail": ("Structural system (detail)", _SYSTEMS, {}),
    "structuralSystem": ("Structural system (group)", _SYSTEMS, {}),
    "mlAgreement": ("Model against true label",
                    {"agrees": "#009e73", "differs": "#d55e00", "no true label": "#c4c2b8"}, {}),
    "relativePosition": ("Block position", {"isolated": "#E4E4E4", "lateral": "#A8CBE6", "corner": "#BCA9D8",
                                            "confined": "#7DBBAE", "torque": "#DE95A3"}, {}),
    "blockPosition": ("Block position", {"isolated": "#4299e1", "lateral": "#e2a33f", "corner": "#4fbf8f",
                                         "confined": "#8744ad", "torque": "#e57a44"}, {}),
    "geometrySource": ("Geometry source",
                       {k: v for k, v in SOURCE_COLORS.items() if k not in ("height", "photo")}, _SOURCE_LABELS),
    "heightSource": ("Height source", {k: v for k, v in SOURCE_COLORS.items() if k != "height"}, _SOURCE_LABELS),
    "heightColumn": ("Height column", {**_column_colors("height"), **_column_colors("nFloors")}, {}),
    "nFloorsSource": ("Floors source", SOURCE_COLORS, _SOURCE_LABELS),
    "nFloorsColumn": ("Floors column", {**_column_colors("nFloors"), "height": SOURCE_COLORS["height"]}, {}),
}


def _ramp(label: str, ramp: list[str] = BLUES, low: float | None = None, high: float | None = None,
          unit: str = "", digits: int | None = None) -> dict[str, Any]:
    return {"label": label, "ramp": ramp, "low": low, "high": high, "unit": unit, "digits": digits}


#: ``{column: options}`` of the continuous columns.
RAMPS: dict[str, dict[str, Any]] = {
    "ml_structuralSystemEntropy": _ramp("Model uncertainty (entropy)",
                                        ["#fff7bc", "#fec44f", "#d95f0e", "#993404"], low=0),
    "ml_structuralSystemMargin": _ramp("Model margin (first minus second class)",
                                       ["#993404", "#d95f0e", "#fec44f", "#fff7bc"], low=0, high=1),
    "height": _ramp("Height", low=0, unit="m"),
    "nFloors": _ramp("Number of floors", low=1, digits=0),
    "roofInclination": _ramp("Roof inclination", ["#cde2fb", "#f0e442", "#d55e00"], low=0, unit="°"),
    "year": _ramp("Construction year", YEAR_RAMP, 1985, 2025, digits=0),
    "rs_firstConstructionYear": _ramp("First construction year", YEAR_RAMP, 1975, 2015, digits=0),
    "wsf_firstConstructionYear": _ramp("Year (WSF Evolution)", YEAR_RAMP, 1985, 2015, digits=0),
    "ghsl_firstConstructionYear": _ramp("Year (GHS-BUILT-S)", YEAR_RAMP, 1975, 2015, digits=0),
    "rs_lastModificationYear": _ramp("Last modification year", YEAR_RAMP, 1985, 2025, digits=0),
    "decade": _ramp("Construction decade", YEAR_RAMP, digits=0),
    "sizeL1": _ramp("L1, long side", low=0, unit="m"),
    "sizeL2": _ramp("L2, short side", low=0, unit="m"),
    "sizeA1": _ramp("a1, main shape", low=0, unit="m"),
    "sizeA2": _ramp("a2, main shape other axis", low=0, unit="m"),
    "sizeB": _ramp("b, setback", low=0, unit="m"),
    "sizeC": _ramp("c, setback depth", low=0, unit="m"),
    "sizeSetbackRatio": _ramp("Setback ratio (b / side)", low=0),
    "contactForce": _ramp("Contact force", low=0),
    "contactConfinementRatio": _ramp("Confinement ratio", low=0),
    "contactAngularAcc": _ramp("Angular acceleration"),
    "contactAngle": _ramp("Contact angle", unit="deg"),
    "contactHeight": _ramp("Contact height", low=0, unit="m"),
    "contactResultant": _ramp("Resultant force", low=0),
}

#: ``(column, label, limit of the best grade, "high" or "low" is worse, unit)``
NORMS = {
    c: (label, limit, worse, unit)
    for c, label, limit, worse, unit in (
        ("EC8_eccentricityRatio", "EC8 eccentricity ratio", 0.30, "high", ""),
        ("EC8_radiusRatio", "EC8 radius ratio", 1.0, "low", ""),
        ("EC8_compactness", "EC8 compactness", 0.95, "low", ""),
        ("ASCE7_setbackRatio", "ASCE 7 setback ratio", 0.2, "high", ""),
        ("ASCE7_holeRatio", "ASCE 7 hole ratio", 0.25, "high", ""),
        ("ASCE7_parallelityAngle", "ASCE 7 parallelity angle", 5, "high", "°"),
        ("GNDTII_beta1_mainShapeSlenderness", "GNDT-II β1", 0.8, "low", ""),
        ("GNDTII_beta2_setbackRatio", "GNDT-II β2", 0.1, "high", ""),
        ("GNDTII_beta4_eccentricityRatio", "GNDT-II β4", 0.2, "high", ""),
        ("GNDTII_beta6_setbackSlenderness", "GNDT-II β6", 0.5, "low", ""),
        ("CSCR2010_eccentricityRatio", "CSCR-2010 eccentricity ratio", 0.05, "high", ""),
        ("NTC23_setbackRatio", "NTC-23 setback ratio", 0.4, "high", ""),
        ("NTC23_holeRatio", "NTC-23 hole ratio", 0.4, "high", ""),
        ("NTC23_heightSlenderness", "NTC-23 height slenderness", 2.5, "high", ""),
        ("slendernessBbox", "Slenderness (bbox)", 4.0, "high", ""),
        ("slendernessInertia", "Slenderness (inertia)", 4.0, "high", ""),
    )
}

#: Order of the "Colour by" dropdown; other columns follow.
_ORDER = [
    "ml_structuralSystemEntropy", "ml_structuralSystemMargin", "mlAgreement", "height", "nFloors", "rs_roof",
    "roofType", "roofInclination", "year", "rs_firstConstructionYear", "wsf_firstConstructionYear",
    "ghsl_firstConstructionYear", "rs_lastModificationYear", "decade", "codeQuality", "constructionQuality",
    "structuralSystemDetail", "structuralSystem", "relativePosition", "blockPosition",
    *(c for c in RAMPS if c.startswith(("size", "contact"))),
    "geometrySource", "heightSource", "heightColumn", "nFloorsSource", "nFloorsColumn", *NORMS,
]  # fmt: skip
_NOT_COLOURED = ("id", "name", "info", "geometry")
_MAX_CLASSES = 12


def _category_scale(column: str, series: pd.Series):
    """Category scale with the fixed colours of the values present; other values get automatic ones."""
    from fancymaps import ColorBy
    from fancymaps.style.colorby import CATEGORICAL, category_key

    label, colors, labels = CATEGORIES[column]
    present = {category_key(v) for v in series.dropna()}
    if column == "rs_roof":
        colors = {**colors, **{a: colors[k] for a, k in _ROOF_ALIASES.items()}}
        labels = _ROOF_ALIASES
    fixed = {k: c for k, c in colors.items() if k in present}
    extra = {k: CATEGORICAL[i % len(CATEGORICAL)] for i, k in enumerate(sorted(present - set(fixed)))}
    return ColorBy(column, categories={**fixed, **extra}, label=label,
                   labels={k: v for k, v in labels.items() if k in present} or None)


def color_scale(column: str, series: pd.Series):
    """The scale of one column.

    Args:
        column: Column name.
        series: Its values.

    Returns:
        A ``fancymaps.ColorBy``, or None for a column that is empty or not worth a colour.
    """
    from fancymaps import ColorBy

    known = series.dropna()
    if known.empty:
        return None
    if column in CATEGORIES:
        return _category_scale(column, series)
    numeric = pd.api.types.is_numeric_dtype(series) and not pd.api.types.is_bool_dtype(series)
    if numeric and column in NORMS:
        label, limit, worse, unit = NORMS[column]
        return ColorBy(column, limits=limit, worse=worse, unit=unit, label=label)
    if numeric and column.startswith("compliance_"):
        return ColorBy(column, domain=(0, 100), label=column.replace("_", " "))
    if numeric:
        opts = RAMPS.get(column) or _ramp(column.replace("_", " ").capitalize())
        low = float(known.quantile(0.02)) if opts["low"] is None else opts["low"]
        high = float(known.quantile(0.98)) if opts["high"] is None else opts["high"]
        return ColorBy(column, ramp=opts["ramp"], domain=(low, max(high, low + 1e-9)), label=opts["label"],
                       unit=opts["unit"], digits=opts["digits"])
    if known.astype(str).nunique() > _MAX_CLASSES:
        return None
    return ColorBy(column)


def color_scales(table: pd.DataFrame) -> dict[str, Any]:
    """Scales of every column of ``table`` worth a colour, in dropdown order (``_arr_*`` columns are not).

    Args:
        table: Attributes of the buildings.

    Returns:
        ``{column: fancymaps.ColorBy}``.
    """
    columns = [c for c in table.columns if c not in _NOT_COLOURED and not str(c).startswith("_")]
    columns.sort(key=lambda c: _ORDER.index(c) if c in _ORDER else len(_ORDER))
    scales = {c: color_scale(c, table[c]) for c in columns}
    return {c: s for c, s in scales.items() if s is not None}
