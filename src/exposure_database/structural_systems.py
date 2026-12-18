"""The fixed list of structural systems.

Codes follow the GEM Building Taxonomy at the level of material and lateral load
resisting system. This list is the standard for the columns ``structuralSystem``,
``survey_structuralSystem``, ``cadaster_structuralSystem`` and ``ml_structuralSystem``. Any value that is
not in the list (or in :data:`ALIASES`) is invalid and is never guessed.

``M`` is a coarse class. It means masonry of unknown reinforcement (GEM code
``M99``) and expands to ``MCF`` and ``MR``. A specific class is better. Use ``M``
only when the data cannot tell more.

Rare GEM variants are grouped into one entry. The field ``covers`` lists the GEM codes of an entry
and they are accepted as aliases. Every system belongs to one broad group of :data:`GROUPS`.
Source of the codes: see :data:`SOURCE`.

To add a system, add one :class:`StructuralSystem` to :data:`SYSTEMS`.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass

import numpy as np
import pandas as pd

#: Source of the codes. Every code below was checked in this glossary.
SOURCE = (
    "GEM Building Taxonomy v2.0 (Brzev et al. 2013, GEM Technical Report 2013-02, "
    "https://doi.org/10.13117/GEM.EXP-MOD.TR2013.02, Tables 2 and 3 and Appendix D) and its glossary, "
    "https://taxonomy.openquake.org (repository gem/oq-taxonomy, file taxonomy.sql). The strings use the v2.0 "
    "syntax such as CR+CIP/LFM. No version 3.0 exists. Version 4.0.1 is the current release and is not mapped here."
)


@dataclass(frozen=True)
class StructuralSystem:
    """One structural system.

    Args:
        code (str): Code, such as ``CR``.
        label (str): Short label.
        description (str): One sentence description.
        gem_taxonomy (str | None): GEM taxonomy string, material and lateral system. ``None`` for the
            package extension ``I``, which is not a GEM class.
        parent (str | None): Parent class of a variant.
        expands_to (tuple[str, ...]): For a coarse class, the systems it stands for.
        covers (tuple[str, ...]): GEM codes or strings that are grouped into this entry. Their
            lower case spelling is accepted by :func:`normalise`.
        group (str): Code of the group in :data:`GROUPS`.
        source (str): Where the GEM code was checked.
    """

    code: str
    label: str
    description: str
    gem_taxonomy: str | None
    parent: str | None = None
    expands_to: tuple[str, ...] = ()
    covers: tuple[str, ...] = ()
    group: str = ""
    source: str = "GEM glossary"


@dataclass(frozen=True)
class Group:
    """A broad group of structural systems.

    Args:
        code (str): Short code, such as ``RC``.
        label (str): Short label.
        description (str): One sentence description.
        default (str): Member used when only the group is known, such as ``MR`` for ``MRC``.
    """

    code: str
    label: str
    description: str
    default: str = ""

    @property
    def members(self) -> tuple[str, ...]:
        """Codes of the systems in this group.

        Returns:
            tuple[str, ...]: Member codes in the order of :data:`SYSTEMS`.
        """
        return tuple(s.code for s in SYSTEMS if s.group == self.code)


_S = StructuralSystem

SYSTEMS: tuple[StructuralSystem, ...] = (
    # Reinforced concrete
    _S("CR", "Reinforced concrete", "Cast in place reinforced concrete moment frame.", "CR+CIP/LFM", group="RC",
        covers=("CR_LFLS", "PC", "CR+PC/LFM", "CR/LFLS", "CR+CIP/LFLS", "CR/LFLSINF", "CR+CIP/LFLSINF", "LFLS", "LFLSINF"),
        source="Flat slab (LFLS, LFLSINF) and precast (PC) are folded into CR. Their old codes CR_LFLS and PC are accepted names.",
    ),
    _S("CR_LWAL", "RC wall", "Reinforced concrete structural wall.", "CR+CIP/LWAL", "CR", group="RC"),
    _S("CR_LDUAL", "RC dual", "Reinforced concrete dual frame and wall.", "CR+CIP/LDUAL", "CR", group="RC"),
    _S("CR_LFINF", "RC infilled frame", "Reinforced concrete frame with infill.", "CR+CIP/LFINF", "CR", group="RC"),
    # Steel and composite
    _S(
        "S_LFM", "Steel moment frame", "Hot rolled steel moment frame. Also the class of steel buildings of unspecified system, portal frames and cold formed light steel.", "S+SR/LFM",
        None, covers=("SR", "SR/LFM", "SO", "ME", "S_PF", "S_SL", "SL", "S+SL/LFM"), group="S",
        source="SR hot rolled steel members, SO steel other, ME metal except steel, cold formed light steel (SL) and industrial portal frames are covered here. The old codes S_PF and S_SL are accepted names. The plain text S is the group S, not this code.",
    ),
    _S("S_LFBR", "Steel braced frame", "Steel braced frame.", "S+SR/LFBR", group="S"),
    _S(
        "SRC", "Composite steel and concrete", "Concrete composite with a steel section.", "SRC",
        covers=("SRC",), group="S",
    ),
    # Wood
    _S(
        "W", "Wood", "Wood buildings of any kind, such as light frame, heavy timber, bamboo or wattle and daub.",
        "W+WLI/LWAL",
        covers=(
            "W_HE", "W_OTH", "WLI", "WHE", "WS", "WWD", "WBB", "WO", "W+WLI/LPB", "W+WHE/LPB", "W+WS/LWAL",
            "W+WHE/LWAL", "W+WHE/LFM", "W+WWD/LWAL", "W+WBB/LWAL", "W+WO/LWAL",
        ),
        group="W",
        source="One wood class. WLI light wood, WHE heavy wood, WS solid wood, WWD wattle and daub, WBB bamboo and WO wood other are covered. The old codes W_HE and W_OTH are accepted names.",
    ),
    # Masonry
    _S(
        "MUR", "Unreinforced masonry", "Masonry bearing walls without reinforcement, brick, block or stone.", "MUR/LWAL",
        covers=("MUR_ST", "MUR+ST99/LWAL", "STDRE", "STRUB", "ST99"), group="MUR",
        source="Stone masonry (STDRE dressed, STRUB rubble, ST99 unknown) is folded into MUR. The old code MUR_ST is an accepted name.",
    ),
    _S(
        "MCF", "Confined masonry", "Masonry walls confined by concrete tie columns and beams.", "MCF/LWAL",
        group="MRC",
    ),
    _S("MR", "Reinforced masonry", "Masonry walls with embedded reinforcement.", "MR/LWAL", group="MRC"),
    _S(
        "M", "Masonry, coarse", "Masonry of unknown reinforcement. Avoid it. Use MCF, MR or MUR when known.",
        "M99", expands_to=("MCF", "MR"), covers=("M99",), group="MRC",
        source="M99 is Masonry, unknown reinforcement. It maps to group MRC with a warning.",
    ),
    # Earth
    _S("ADO", "Adobe", "Sun dried earth blocks in bearing walls.", "MUR+ADO/LWAL", covers=("ADO",), group="E"),
    _S(
        "EU", "Earth, other", "Earth construction that is not adobe blocks, such as rammed earth, cob or reinforced earth.",
        "EU/LWAL", "ADO", covers=("ER", "ETR", "ETC", "ETO", "ET99", "E99", "ER/LWAL", "EU+ETR/LWAL", "EU+ETC/LWAL"),
        group="E",
        source="GEM glossary Earth, unreinforced [EU] (includes rammed earth ETR and cob ETC, not adobe). ER Earth, reinforced is folded into EU. ETO, ET99 and E99 are covered here.",
    ),
    # Package extension, not a GEM class
    _S(
        "I", "Informal building", "Informal building, self built without engineering. Package extension.",
        None, group="I",
        source="Not a GEM taxonomy class. It is an extension of this package. It never combines with other codes.",
    ),
)  # fmt: skip

#: Broad groups. Every system is in exactly one group.
GROUPS: tuple[Group, ...] = (
    Group("RC", "Reinforced concrete", "Reinforced concrete frames, walls, dual systems, flat slab and precast.", default="CR"),
    Group(
        "S", "Steel",
        "Steel and composite frames. The text S means this group. Where one detail is needed it resolves to the default member S_LFM.",
        default="S_LFM",
    ),
    Group("W", "Wood", "Light frame, heavy timber, bamboo and wattle and daub.", default="W"),
    Group(
        "MUR", "Unreinforced masonry",
        "Masonry without reinforcement, brick, block or stone. Kept alone because it dominates seismic damage.",
        default="MUR",
    ),
    Group(
        "MRC", "Reinforced and confined masonry",
        "Masonry with reinforcement or confining elements. The coarse class M maps here with a warning.",
        default="MR",
    ),
    Group("E", "Earth", "Adobe blocks, rammed earth, cob and other earth construction.", default="ADO"),
    Group(
        "I", "Informal",
        "Informal buildings. Package extension, not a GEM taxonomy class. Never combined with other codes.",
        default="I",
    ),
)  # fmt: skip

#: Systems by code.
BY_CODE: dict[str, StructuralSystem] = {s.code: s for s in SYSTEMS}

#: Groups by code.
GROUP_BY_CODE: dict[str, Group] = {g.code: g for g in GROUPS}

#: Spellings accepted besides the codes. Keys are lower case.
ALIASES: dict[str, str] = {
    "rc": "CR",
    "reinforced concrete": "CR",
    "concrete": "CR",
    "steel": "S",
    "wood": "W",
    "timber": "W",
    "heavy timber": "W",
    "adobe": "ADO",
    "earth": "ADO",
    "unreinforced earth": "EU",
    "reinforced earth": "EU",
    "urm": "MUR",
    "unreinforced masonry": "MUR",
    "confined masonry": "MCF",
    "reinforced masonry": "MR",
    "precast": "CR",
    "precast concrete": "CR",
    "rammed earth": "EU",
    "cob": "EU",
    "wet construction": "EU",
    "bamboo": "W",
    "wattle and daub": "W",
    "light frame": "W",
    "flat slab": "CR",
    "composite": "SRC",
    "stone masonry": "MUR",
    # No GEM code exists for a portal frame. These names map to the steel moment frame.
    "portal frame": "S_LFM",
    "steel portal frame": "S_LFM",
    # Old names of the joined model classes. They are input aliases only.
    "sl/w": "S/W",
    "w/sl": "S/W",
    "e/i/mur": "MUR/E/I",
    "industrial steel": "S_LFM",
    "steel warehouse": "S_LFM",
    # Codes of earlier versions of this list.
    "s_sr_lfm": "S_LFM",
    "s_sr_lfbr": "S_LFBR",
    "s_sl_lfm": "S_LFM",
    "w_lpb": "W",
    "w_ws": "W",
    # GEM strings written without the technology, as in earlier versions of this list.
    "cr/lfm": "CR",
    "cr/lwal": "CR_LWAL",
    "cr/ldual": "CR_LDUAL",
    "cr/lfinf": "CR_LFINF",
    "pc/lfm": "CR",
    "sr/lbfr": "S_LFBR",
    "sr/lfbr": "S_LFBR",
    "sl/lfm": "S_LFM",
    "w/lfm": "W",
    "ws/lwal": "W",
    "w/lpb": "W",
}
# The GEM codes and strings an entry covers, and its own GEM string, are accepted too.
for _s in SYSTEMS:
    for _g in (*_s.covers, *([_s.gem_taxonomy] if _s.gem_taxonomy else [])):
        if _g.upper() not in BY_CODE:
            ALIASES.setdefault(_g.lower(), _s.code)


def group_of(code: object) -> str:
    """Return the group code of a structural system.

    Args:
        code (object): Code or alias. See :func:`normalise`.

    Returns:
        str: A code in :data:`GROUP_BY_CODE`.

    Raises:
        ValueError: If the value is missing or not in the list.
    """
    return to_group(code)


def groups() -> tuple[str, ...]:
    """Codes of all groups.

    Returns:
        tuple[str, ...]: The group codes, in the order of :data:`GROUPS`.
    """
    return tuple(GROUP_BY_CODE)


def to_group(value: object) -> str:
    """Return the group code of a code, an alias or a group.

    Args:
        value (object): Code, alias or group code.

    Returns:
        str: A code in :data:`GROUP_BY_CODE`. A combined system gives the groups of both parts,
        such as ``S/W``, or one group if both parts share it.

    Raises:
        ValueError: If the value is missing or not valid.
    """
    c = normalise(value, allow_group=True)
    if "/" in c:
        gs = list(dict.fromkeys(to_group(p) for p in c.split("/")))
        return "/".join(gs)
    return c if c in GROUP_BY_CODE else BY_CODE[c].group


def members(group: str) -> tuple[str, ...]:
    """Codes of the systems in a group.

    Args:
        group (str): Group code.

    Returns:
        tuple[str, ...]: Member codes in the order of :data:`SYSTEMS`.

    Raises:
        ValueError: If the group does not exist.
    """
    if group not in GROUP_BY_CODE:
        raise ValueError(f"group {group!r} is not valid. Use one of {sorted(GROUP_BY_CODE)}.")
    return GROUP_BY_CODE[group].members


def default_member(group: str) -> str:
    """Member used when only the group is known.

    Args:
        group (str): Group code.

    Returns:
        str: The default code, such as ``MR`` for ``MRC``.

    Raises:
        ValueError: If the group does not exist.
    """
    members(group)
    return GROUP_BY_CODE[group].default


def expand_group(group: str) -> tuple[str, ...]:
    """List the specific systems of a group, default member first.

    Args:
        group (str): Group code.

    Returns:
        tuple[str, ...]: Member codes. The first one is :func:`default_member`.

    Raises:
        ValueError: If the group does not exist.
    """
    d = default_member(group)
    return (d, *(c for c in members(group) if c != d))


def aggregate_distribution(
    distribution: dict[str, float] | str | None,
    level: str = "group",
    weights: Mapping[str, float] | None = None,
) -> dict[str, float] | None:
    """Sum a distribution to group level.

    Args:
        distribution (dict[str, float] | str | None): ``{code: probability}`` or its JSON text. Group
            codes are accepted as keys.
        level (str): ``"group"`` sums the probabilities per group. ``"code"`` returns the
            keys after :func:`normalise`, so aliases are merged. A combined key is split over its
            two parts by the weights first.
        weights (Mapping[str, float] | None): Weights of combined keys, see :func:`expand_combined`.

    Returns:
        dict[str, float] | None: ``{group: probability}`` (or ``{code: probability}``), or ``None``
        for an empty distribution.

    Raises:
        ValueError: If ``level`` is unknown or a key is not valid.
    """
    if level not in ("group", "code"):
        raise ValueError("level must be 'group' or 'code'")
    d = distribution_from_json(distribution)
    if not d:
        return None
    out: dict[str, float] = {}
    for k, p in d.items():
        for part, w in expand_combined(k, weights).items():
            key = to_group(part) if level == "group" else part
            out[key] = out.get(key, 0.0) + float(p) * w
    return out


def classes_to_groups(classes: tuple[str, ...] = ("ADO", "CR", "MR", "S")) -> dict[str, str]:
    """Show classifier classes at group level.

    Args:
        classes (tuple[str, ...]): Codes of a classifier. Default the three city model classes.

    Returns:
        dict[str, str]: ``{class: group}``. Invert it with :func:`members`.
    """
    return {normalise(c, allow_group=True): group_of(c) for c in classes}


def codes() -> tuple[str, ...]:
    """Codes of all valid structural systems.

    Returns:
        tuple[str, ...]: The codes, in the order of :data:`SYSTEMS`.
    """
    return tuple(BY_CODE)


def normalise(value: object, allow_group: bool = False) -> str:
    """Return the code of a structural system.

    Case and surrounding spaces are ignored. The names in :data:`ALIASES` are
    accepted. Anything else raises an error. The coarse class ``M`` is valid.
    Two different systems joined by a slash, such as ``w / s``, are a combined system.
    The result is the canonical form such as ``S/W``, with the parts in the order of :data:`SYSTEMS`.
    The informal class ``I`` never combines. A part is a detail code, an alias or a group code. ``M`` is not
    allowed as a part. Each part is validated and kept as written, so ``S/W`` stays ``S/W``. The old names
    ``SL/W`` and ``E/I/MUR`` are input aliases of ``S/W`` and ``MUR/E/I``.
    The text ``S`` (and ``steel``) is the group ``S``. It is valid only with ``allow_group``. ``W`` and ``MUR`` are
    both a detail code and a group, and count as the detail code.

    Args:
        value (object): Code or alias.
        allow_group (bool): Also accept a group code of :data:`GROUPS` and return it.

    Returns:
        str: A code in :data:`BY_CODE`, a combined code ``A/B``, or a group code if ``allow_group``.

    Raises:
        ValueError: If the value is missing or not in the list.
    """
    if value is None or (not isinstance(value, str) and pd.isna(value)):
        raise ValueError("structuralSystem is missing")
    text = str(value).strip()
    if text.upper() in BY_CODE:
        return text.upper()
    if allow_group and text.upper() in GROUP_BY_CODE:
        return text.upper()
    if text.lower() in ALIASES:
        hit = ALIASES[text.lower()]
        if "/" not in hit and hit not in BY_CODE and not allow_group:
            raise ValueError(f"structuralSystem {value!r} is the group {hit!r}. Use a detail code or allow_group.")
        return hit
    if "/" in text:
        return _combined(text, allow_group)
    raise ValueError(
        f"structuralSystem {value!r} is not valid. Use one of {sorted(BY_CODE)} "
        f"or an alias from {sorted(ALIASES)}."
    )


def _rank(code: str) -> int:
    """Sort position of a code or group code in :data:`SYSTEMS`."""
    if code in BY_CODE:
        return list(BY_CODE).index(code)
    return min(i for i, c in enumerate(BY_CODE) if BY_CODE[c].group == code)


def _combined(text: str, allow_group: bool = False) -> str:
    """Canonical form of a combined system. Parts are codes, aliases or group codes, at least two, never ``M``."""
    parts = [p.strip() for p in text.split("/")]
    if len(parts) < 2:
        raise ValueError(f"structuralSystem {text!r} is not valid. A combined system has at least two parts.")
    codes_ = []
    for part in parts:
        try:
            code = normalise(part, allow_group=True)
        except ValueError:
            raise ValueError(
                f"structuralSystem {text!r} is not valid. {part!r} is not a system of the list."
            ) from None
        if "/" in code:
            raise ValueError(f"structuralSystem {text!r} is not valid. Parts cannot be combined themselves.")
        if code == "M":
            raise ValueError(
                f"structuralSystem {text!r} is not valid. The coarse class M cannot be part of a combination."
            )
        codes_.append(code)
    if len(set(codes_)) != len(codes_):
        raise ValueError(f"structuralSystem {text!r} is not valid. The parts must differ.")
    return "/".join(sorted(codes_, key=_rank))


#: A group part of a combined code stands for this detail code when no member shares are given.
COARSE_PART: dict[str, str] = {"S": "S_LFM"}

#: Weight of the first part of a combined code, ``{"S/W": 0.7}``. Parts count equally by default.
#: Edit it to change the default for a combination. A call can override it with ``weights``.
COMBINED_FIRST_WEIGHT: dict[str, float] = {}


def is_combined(value: object) -> bool:
    """Tell whether a value is a combined system such as ``S/W``.

    Args:
        value (object): Code or alias. See :func:`normalise`.

    Returns:
        bool: True for a valid combined system. False for a single system, a group or a
        value that is not valid.
    """
    try:
        return "/" in normalise(value)
    except ValueError:
        return False


#: Default member weights of combined classes, ``{"MUR/E/I": {"MUR": 0.08, "ADO": 0.87, ...}}``. Empty, so members
#: count equally. ``ml_structural_system_models`` gives the weights of its three city model through
#: ``StructuralSystemModel.default_member_weights()`` and ``member_weights()``. A call of
#: :func:`expand_combined` can override them with its ``weights`` argument. Edit this dict to change the default.
COMBINED_WEIGHTS: dict[str, dict[str, float]] = {}


def members_of(value: object) -> tuple[str, ...]:
    """Detail codes a system stands for. A group stands for its members, a combined system for the members of its parts.

    Args:
        value (object): Code, alias, group or combined code.

    Returns:
        tuple[str, ...]: Detail codes, without repeats.

    Raises:
        ValueError: If the value is not valid.
    """
    code = normalise(value, allow_group=True)
    out: list[str] = []
    for part in code.split("/"):
        for m in (members(part) if part in GROUP_BY_CODE else (part,)):
            if m not in out:
                out.append(m)
    return tuple(out)


def _default_members(code: str) -> list[str]:
    """Detail codes of a combined code without member shares. The group ``S`` counts as ``S_LFM``."""
    out: list[str] = []
    for part in code.split("/"):
        if part in COARSE_PART:
            ms = (COARSE_PART[part],)
        else:
            ms = members(part) if part in GROUP_BY_CODE and part not in BY_CODE else (part,)
        out.extend(m for m in ms if m not in out)
    return out


def _clean_member_weights(key: str, raw: Mapping[str, float]) -> dict[str, float]:
    """Member weights of a combined code, keys normalised, scaled to sum to 1. Members not in the code are an error."""
    allowed = members_of(key)
    out: dict[str, float] = {}
    for k, w in raw.items():
        c = normalise(k, allow_group=True)
        if c in COARSE_PART:
            parts = (COARSE_PART[c],)
        else:
            parts = members(c) if c in GROUP_BY_CODE and c not in BY_CODE else (c,)
        parts = [p for p in parts if p in allowed]
        if not parts:
            raise ValueError(f"{k!r} is not a member of {key!r}. Members: {list(allowed)}")
        w = float(w)
        if w < 0:
            raise ValueError(f"weight of {k!r} must not be negative")
        for p in parts:
            out[p] = out.get(p, 0.0) + w / len(parts)
    total = sum(out.values())
    if total <= 0:
        raise ValueError(f"weights of {key!r} sum to zero")
    return {p: w / total for p, w in out.items() if w > 0}


def expand_combined(value: object, weights: Mapping[str, object] | None = None) -> dict[str, float]:
    """Split a system into its members with weights.

    A combined system means one member or another, unknown which. Its members are the detail codes
    of its parts. A group part stands for its members, so ``MUR/E/I`` has ``MUR``, ``ADO``, ``EU`` and ``I``. The group ``S``
    stands for ``S_LFM`` unless the shares name ``S_LFBR`` or ``SRC``, so ``S/W`` has ``S_LFM`` and ``W`` by default.

    Weights, first match wins: ``weights[code]`` of this call, then :data:`COMBINED_WEIGHTS`, then
    :data:`COMBINED_FIRST_WEIGHT` (two parts only), then equal weights. ``weights[code]`` is either a dict of
    member shares (any positive numbers, scaled to sum to 1, such as ``{"S": 0.02, "W": 0.06}``) or, for two
    members, the weight of the first part.

    Args:
        value (object): Code, alias, combined code or group code.
        weights (Mapping[str, object] | None): ``{combined code: member shares or weight of the first part}``.

    Returns:
        dict[str, float]: ``{code: weight}``. A single system gives ``{code: 1.0}``, a group gives
        ``{group: 1.0}``. A combined system gives its members. The weights sum to 1.

    Raises:
        ValueError: If the value is not valid or a weight is not valid.
    """
    code = normalise(value, allow_group=True)
    if "/" not in code:
        return {code: 1.0}
    given = {normalise(k, allow_group=True): w for k, w in (weights or {}).items()}
    w = given.get(code, COMBINED_WEIGHTS.get(code))
    if isinstance(w, Mapping):
        return _clean_member_weights(code, w)
    mem = _default_members(code)
    parts = code.split("/")
    if w is None and len(parts) == 2 and code in COMBINED_FIRST_WEIGHT:
        w = COMBINED_FIRST_WEIGHT[code]
    if w is not None and len(parts) == 2 and len(mem) == 2:
        w = float(w)
        if not 0.0 <= w <= 1.0:
            raise ValueError(f"weight of {code!r} must be between 0 and 1")
        return {mem[0]: w, mem[1]: 1.0 - w}
    if w is not None:
        raise ValueError(f"weights of {code!r} must be a dict of member shares")
    return {m: 1.0 / len(mem) for m in mem}


def validate(value: object) -> StructuralSystem:
    """Return the table row of a structural system.

    Args:
        value (object): Code or alias. See :func:`normalise`.

    Returns:
        StructuralSystem: The row.

    Raises:
        ValueError: If the value is missing or not in the list, or is a combined
            system. Use :func:`expand_combined` for those.
    """
    code = normalise(value)
    if "/" in code:
        raise ValueError(f"{code!r} is a combined system. Use expand_combined.")
    return BY_CODE[code]


def apply_label_map(series: pd.Series, mapping: Mapping[str, str]) -> pd.Series:
    """Replace the legacy labels of a dataset by valid codes.

    Use it when your dataset uses its own labels, such as ``M`` for ``MRC``. Keys are matched
    ignoring case and surrounding spaces. Other values are kept as they are, so an unmapped
    ``M`` still gets the usual warning in :func:`run_structural_system`. Every mapped value
    must be valid, a group code is allowed.

    Args:
        series (pd.Series): Labels of the dataset.
        mapping (Mapping[str, str]): ``{legacy label: code}``, such as ``{"M": "MRC"}``.

    Returns:
        pd.Series: A copy with the mapped labels replaced by the normalised code.

    Raises:
        ValueError: If a target is not a valid code or group.
    """
    table = {str(k).strip().lower(): normalise(v, allow_group=True) for k, v in mapping.items()}

    def swap(v):
        if isinstance(v, str):
            return table.get(v.strip().lower(), v)
        return v

    return series.map(swap).astype(object)


def normalise_series(values: pd.Series, allow_group: bool = False) -> tuple[pd.Series, list[str]]:
    """Normalise a column. Invalid values become missing.

    Args:
        values (pd.Series): Codes or aliases. Empty values are allowed.
        allow_group (bool): Also accept group codes.

    Returns:
        tuple[pd.Series, list[str]]: The codes (``None`` where missing or invalid), and
        the sorted distinct invalid values as text. Empty values are not invalid.
    """
    out, bad = [], {}
    for v in values:
        if v is None or (not isinstance(v, str) and pd.isna(v)) or (isinstance(v, str) and not v.strip()):
            out.append(None)
            continue
        try:
            out.append(normalise(v, allow_group))
        except ValueError:
            out.append(None)
            bad[str(v)] = bad.get(str(v), 0) + 1
    return pd.Series(out, index=values.index, dtype=object), sorted(bad)


#: Prefix of the wide probability columns, one per class, such as ``ml_structuralSystemProbabilities_CR``.
PROBABILITY_PREFIX = "ml_structuralSystemProbabilities"

#: Extra names of ml classes and the code they stand for. Empty. The classes ``S/W`` and ``MUR/E/I`` of the shipped
#: model are joined classes and valid as they are.
ML_CLASS_CODES: dict[str, str] = {}


def ml_class_code(value: object) -> object:
    """Map an extra ml class name to a code of the list. Other values are returned unchanged."""
    return ML_CLASS_CODES.get(value.strip().upper(), value) if isinstance(value, str) else value


def ml_predictor(model=None, **kwargs):
    """Build a ``predictor`` for :func:`exposure_database.modules.run_structural_system` from the three city model.

    The private package ``ml_structural_system_models`` is imported here, when you call this function.
    The predictor calls ``model.predict(fp, **kwargs)`` and adds the member weights of the joined classes. The model picks the variant of every row from
    the columns of ``fp`` (``codeQuality``, ``rs_clayRatio``, ``rs_ndbi``, ``rs_spectralFlatness``).

    Args:
        model: A loaded ``StructuralSystemModel``. Default ``StructuralSystemModel.load("three_city")``.
        **kwargs: Passed to ``model.predict`` (for example ``variant="no_roof"`` or ``priors=``). With ``priors=``
            the model also returns ``ml_structuralSystemPrior`` (``none``, ``area``, ``estimated`` or
            ``region:<name>``), ``ml_structuralSystemEntropy`` and ``ml_structuralSystemMargin``. They are kept
            as columns and raise no warning.

    Returns:
        Callable[[pd.DataFrame], pd.DataFrame]: Returns ``ml_structuralSystem``, ``ml_structuralSystemModel`` and one
        probability column per code.
    """
    if model is None:
        from ml_structural_system_models import StructuralSystemModel

        model = StructuralSystemModel.load("three_city")

    def predictor(fp):
        out = model.predict(fp, **kwargs)
        out["ml_structuralSystemMemberWeights"] = pd.Series(
            model.member_weights(fp, priors=kwargs.get("priors")), index=out.index, dtype=object
        )
        return out

    return predictor


expand_combined_ = expand_combined


def clean_probabilities(
    table: pd.DataFrame, expand_combined: bool = False, weights: Mapping[str, object] | None = None
) -> tuple[pd.DataFrame, list[str]]:
    """Normalise a wide probability table with the fixed list.

    Column names go through :func:`normalise`, so aliases work. Columns with the same
    code are added. A combined column such as ``S/W`` or ``MUR/E/I`` is a valid class and stays one column.
    With ``expand_combined`` it is split over its members by the weights (see :func:`expand_combined`). Columns that are not valid are dropped and reported. Negative and
    missing values count as zero. Each row is scaled to sum to 1. A row with a zero
    sum stays all zero.

    Args:
        table (pd.DataFrame): One column per class, one row per building.
        expand_combined (bool): Split combined columns into member columns.
        weights (Mapping[str, object] | None): Member weights for the split, see :func:`expand_combined`.

    Returns:
        tuple[pd.DataFrame, list[str]]: The table with one column per valid code that
        was given, and the sorted invalid column names.
    """
    cols: dict[str, pd.Series] = {}
    bad: list[str] = []
    for name in table.columns:
        try:
            code = normalise(name, allow_group=True)
        except ValueError:
            bad.append(str(name))
            continue
        code = ML_CLASS_CODES.get(code, code)
        values = pd.to_numeric(table[name], errors="coerce").fillna(0.0).clip(lower=0.0)
        parts = expand_combined_(code, weights) if expand_combined else {code: 1.0}
        for part, w in parts.items():
            cols[part] = cols[part] + values * w if part in cols else values * w
    out = pd.DataFrame(cols, index=table.index, dtype=float)
    total = out.sum(axis=1)
    out = out.div(total.where(total > 0), axis=0).fillna(0.0)
    return out, sorted(bad)


def frame_to_distribution(table: pd.DataFrame, normalised: bool = False) -> pd.Series:
    """Turn a wide table into one dict per building.

    Args:
        table (pd.DataFrame): One column per class, one row per building.
        normalised (bool): Set to True when ``table`` already went through
            :func:`clean_probabilities`.

    Returns:
        pd.Series: Same index as ``table``. Each value is ``{code: probability}`` with
        the codes of the fixed list, zeros left out and the sum equal to 1. A row
        without any probability is ``None``.
    """
    clean = table if normalised else clean_probabilities(table)[0]
    out = []
    for row in clean.to_numpy(dtype=float):
        d = {c: float(p) for c, p in zip(clean.columns, row) if p > 0}
        out.append(d or None)
    return pd.Series(out, index=table.index, dtype=object)


def distribution_to_frame(distribution: pd.Series, codes_: tuple[str, ...] | None = None) -> pd.DataFrame:
    """Turn a column of dicts into a wide table.

    Args:
        distribution (pd.Series): Dicts ``{code: probability}`` or ``None``. JSON
            strings are accepted.
        codes_ (tuple[str, ...] | None): Columns of the table. Default all codes of the
            fixed list, in the order of :data:`SYSTEMS`.

    Returns:
        pd.DataFrame: One column per class. Missing classes are 0. A building without a
        distribution is all ``NaN``.
    """
    rows = []
    for v in distribution:
        d = distribution_from_json(v) if isinstance(v, str) else v
        rows.append(None if not isinstance(d, dict) else d)
    cols = list(codes_ or codes())
    data = [[np.nan] * len(cols) if d is None else [float(d.get(c, 0.0)) for c in cols] for d in rows]
    return pd.DataFrame(data, index=distribution.index, columns=cols, dtype=float)


def distribution_to_json(distribution: pd.Series) -> pd.Series:
    """Write a column of dicts as JSON strings, for GeoPackage and parquet.

    Args:
        distribution (pd.Series): Dicts or ``None``.

    Returns:
        pd.Series: JSON text such as ``{"CR": 0.7, "MUR": 0.3}``. ``None`` stays ``None``.
    """
    texts = [json.dumps(d, sort_keys=True) if isinstance(d, dict) else None for d in distribution]
    return pd.Series(texts, index=distribution.index, dtype=object)


def distribution_from_json(value: object) -> dict[str, float] | None:
    """Read one JSON string written by :func:`distribution_to_json`.

    Args:
        value (object): JSON text, a dict or an empty value.

    Returns:
        dict[str, float] | None: The dict, or ``None`` if empty.
    """
    if isinstance(value, dict):
        return value
    if value is None or not isinstance(value, str) or not value.strip():
        return None
    return {str(k): float(v) for k, v in json.loads(value).items()}


#: Columns that hold one dict per building. They are written as JSON text.
DISTRIBUTION_COLUMNS = ("structuralSystemDistribution", PROBABILITY_PREFIX, "constructionQualityDistribution")


def encode_for_storage(gdf: pd.DataFrame) -> pd.DataFrame:
    """Copy a table with every distribution column as JSON text.

    GeoPackage and parquet cannot hold dicts. Columns named ``structuralSystemDistribution``,
    ``ml_structuralSystemProbabilities`` or ``constructionQualityDistribution`` are converted.

    Args:
        gdf (pd.DataFrame): Table that may hold dict columns.

    Returns:
        pd.DataFrame: A copy, or ``gdf`` itself when there is nothing to convert.
    """
    names = [c for c in DISTRIBUTION_COLUMNS if c in gdf.columns]
    if not names:
        return gdf
    out = gdf.copy()
    for c in names:
        out[c] = distribution_to_json(out[c])
    return out


def decode_from_storage(gdf: pd.DataFrame) -> pd.DataFrame:
    """Read the JSON text columns of a saved file back into dicts.

    Args:
        gdf (pd.DataFrame): Table read from GeoPackage or parquet.

    Returns:
        pd.DataFrame: A copy with dict columns, or ``gdf`` when there is nothing to convert.
    """
    names = [c for c in DISTRIBUTION_COLUMNS if c in gdf.columns]
    if not names:
        return gdf
    out = gdf.copy()
    for c in names:
        out[c] = pd.Series([distribution_from_json(v) for v in out[c]], index=out.index, dtype=object)
    return out
