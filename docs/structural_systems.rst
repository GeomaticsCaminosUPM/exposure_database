Structural systems
==================

A fixed list of structural systems is the standard for the columns ``structuralSystemDetail``, ``survey_structuralSystem``
and ``cadaster_structuralSystem``. The list lives in ``exposure_database.structural_systems``. Codes follow the GEM
Building Taxonomy v2.0 at the level of material and lateral load resisting system. The strings follow the v2.0
syntax ``material+technology/system``, such as ``CR+CIP/LFM``. They were checked against Tables 2 and 3 and
Appendix D of the v2.0 report (Brzev et al. 2013, https://doi.org/10.13117/GEM.EXP-MOD.TR2013.02) and the glossary at
https://taxonomy.openquake.org. There is no version 3.0. The current release is 4.0.1 and is not mapped here. Strings
without the technology, such as ``CR/LFM``, are still accepted as aliases. Light wood frames are written ``W+WLI/LWAL``
because the glossary classes light wood framed houses as a wall system.

The rule
--------

* If a survey has a structural system, your file must have the column ``survey_structuralSystem``.
* If it comes from a cadaster, the column ``cadaster_structuralSystem`` must already be in the GEM format of this list.
* Both hold values from the list below. Case and the aliases below are accepted.
* Any other value is invalid. It is never guessed. One warning gives the count and the distinct values, and the value
  is treated as missing.

Priority
--------

``run_structural_system`` (also run by ``build``) fills ``structuralSystemDetail``, ``structuralSystem`` and ``structuralSystemSource``. The detail is the
first valid value of ``survey_structuralSystem``, ``cadaster_structuralSystem`` and the ml prediction
``ml_structuralSystem``. The survey comes first because it is checked in the field. A cadaster can be old or
copied from another source. ``structuralSystemSource`` is ``user_survey``, ``cadaster``, ``ml`` or ``none``. The
prefixed columns are kept unchanged. ``structural_system_priority`` changes the order.

``structuralSystemDetail`` stays the single most likely specific class. ``structuralSystem`` is the broad group of
the detail (``RC``, ``S``, ``W``, ``MUR``, ``MRC``, ``E``, ``I``). There is no ``structuralSystemGroup`` column.

Input values that are not in the list are logged in one warning per column. It names the column, lists the distinct
unknown values with their counts (at most 10) and says the row falls back to the next source. The value is treated as
missing. An input column ``structuralSystem`` is ignored. If it holds specific codes, a warning says so.

Workflow
--------

1. The survey and cadaster labels of an area form the labeled database.
2. The ml model is trained on that database. It lives in the private package ``ml_structural_system_models``. It is
   optional and this package never imports it.
3. The model returns ``ml_structuralSystem`` and the probabilities for the buildings that have no label.
4. This package merges everything into four final columns: ``structuralSystemDetail``, ``structuralSystem``, ``structuralSystemSource`` and
   ``structuralSystemDistribution``.

Downstream packages can use ``structuralSystemDistribution`` to mix capacity curves by probability.

The distribution
----------------

``structuralSystemDistribution`` holds one dict ``{code: probability}`` per building. Only codes of the fixed list
appear and the probabilities sum to 1.

* Where ``structuralSystemDetail`` comes from the survey or the cadaster, the distribution is 1.0 on that class.
* Where it comes from the ml model, the distribution is the ml probabilities. Column names of the table go through
  the fixed list, so aliases work. Invalid columns are ignored with a warning. Each row is scaled to sum to 1.
* A building with nothing gets ``None``. It is never guessed. A building whose ml class is known but whose
  probabilities are not also gets ``None``.

Give the ml result as a probability table (``ml_probabilities=`` or ``structural_system_ml=`` with a DataFrame, one
column per class), as a column ``ml_structuralSystemProbabilities`` (dicts or JSON), as wide columns
``ml_structuralSystemProbabilities_<code>``, or as a callable that takes the footprints and returns codes or a
table in the style of ``predict_proba``. If ``ml_structuralSystem`` is not given, it is the most likely class.

The shipped three city model
~~~~~~~~~~~~~~~~~~~~~~~~~~~~

The model has four classes: ``RC``, ``S/W`` (steel and wood), ``MRC`` and ``MUR/E/I``. It picks one of four
variants for every row from the columns it finds, and writes the variant in ``ml_structuralSystemModel``
(``full``, ``no_code_quality``, ``no_roof``, ``no_code_quality_no_roof``). The full variant needs ``codeQuality``,
``rs_clayRatio``, ``rs_ndbi`` and ``rs_spectralFlatness``. Rows with missing values use a smaller variant.
``build`` runs the structural system step after the quality and roof steps, so the model gets these columns when
the steps ran.

.. code-block:: python

    from exposure_database.structural_systems import ml_predictor

    ed.build(aoi, country="GT", structural_system_ml=ml_predictor())   # keeps the combined classes

``ml_predictor`` passes its keyword arguments to ``model.predict``, so priors work as well. With ``priors=`` the
model adds ``ml_structuralSystemPrior`` (``none``, ``area``, ``estimated`` or ``region:<name>``),
``ml_structuralSystemEntropy`` and ``ml_structuralSystemMargin``. The step keeps them and raises no warning.
Example with priors for the whole area and for one polygon (Panama style, the numbers are made up):

.. code-block:: python

    priors = {"RC": 0.2, "MRC": 0.3, "S/W": 0.1, "MUR/E/I": 0.4,      # whole area
              "regions": [{"name": "panama_city", "geometry": city_polygon, "crs": "EPSG:4326",
                           "shares": {"RC": 0.6, "MRC": 0.3, "S/W": 0.05, "MUR/E/I": 0.05}}]}
    ed.build(aoi, country="PA", structural_system_ml=ml_predictor(priors=priors))

* ``S/W`` and ``MUR/E/I`` are joined classes, made from groups. A ``/`` means one member or another, unknown which. They are
  valid values in ``structuralSystemDetail``, ``structuralSystem`` and the keys of ``structuralSystemDistribution``,
  and they stay in the distribution by default.
* ``structuralSystemMemberWeights`` holds the weight of every member inside each combined class of a building, for
  example ``{"S/W": {"S_LFM": 0.25, "W": 0.75}}``. The weights come from the model card (training shares) or from
  the member shares of the ``priors``, per area or polygon. Give the shares of single systems, never of a joined class:
  ``S`` and ``W``, or ``MUR``, ``ADO``, ``EU`` and ``I``. ``S`` means the group ``S``. ``S_LFM``, ``S_LFBR`` and ``SRC`` are accepted as detail codes inside it. The class share is their sum.
* ``run_structural_system(..., expand_combined=True)`` splits the combined classes into members with these weights.
  ``seismic_vulnerability`` reads the column and computes a curve for every member.
* Override the weights for one call with ``expand_combined(code, {"S/W": {"S": 0.02, "W": 0.06}})`` or for all calls by
  editing ``structural_systems.COMBINED_WEIGHTS``. Without weights the members count equally.
* The distribution is the honest output. The class predictions of ``S/W`` and ``MUR/E/I`` are weak, because their
  probability rarely reaches the top. Use ``structuralSystemDistribution``, not the class, for these systems.

.. code-block:: python

    ed.build(aoi, footprints="survey.gpkg")                              # survey_structuralSystem is read
    ed.build(aoi, structural_system_ml=proba_table)                      # ml fills the gaps
    ed.run_structural_system(gdf, ["cadaster_structuralSystem", "survey_structuralSystem"])

    from exposure_database import structural_systems as ss
    wide = ss.distribution_to_frame(gdf["structuralSystemDistribution"])   # one column per class
    dist = ss.frame_to_distribution(wide)                                  # back to dicts

Saving
------

GeoPackage and parquet cannot hold dicts. ``exposure_database.save`` (used by ``build``) writes
``structuralSystemDistribution`` and ``ml_structuralSystemProbabilities`` as JSON text, for example
``{"CR": 0.7, "MUR": 0.3}``. Read a saved file back with ``structural_systems.decode_from_storage``.
``distribution_to_json`` and ``distribution_from_json`` convert one column or one value.

The coarse class ``M``
----------------------

``M`` means masonry of unknown reinforcement (GEM code ``M99``). It stands for ``MCF`` and ``MR`` and maps to the group ``MRC``. A specific class is
better. Use ``M`` only when the data cannot tell more.

Valid structural systems
------------------------

The codes were checked in the GEM Building Taxonomy glossary (https://taxonomy.openquake.org, repository
``gem/oq-taxonomy``). Background is in the GEM Building Taxonomy v2.0 report
(https://pubs.usgs.gov/publication/70058718). Rare GEM variants are grouped into one entry. The column ``Covers``
lists the GEM codes of an entry. They are accepted as aliases, so ``WHE`` gives ``W``. An unknown material is an
empty value. It is never a class. GEM codes that are not in the list (for example ``MAT99``) are invalid. ``E99``, ``ETO`` and ``ET99`` give ``EU``.

Hybrid lateral load resisting systems (GEM ``LH``) are not accepted. There is no meaningful single capacity curve for a
hybrid system. The value is invalid, a warning is raised and it is treated as missing. Unreinforced concrete (``CU``)
and other masonry units (``MO``) are not in the list either.

The old codes ``S_SR_LFM``, ``S_SR_LFBR``, ``S_SL_LFM``, ``W_LPB`` and ``W_WS`` still work as aliases of ``S_LFM``,
``S_LFBR``, ``S_LFM``, ``W`` and ``W``. The detail codes ``CR_LFLS``, ``PC``, ``S_SL``, ``S_PF``, ``W_HE``,
``W_OTH``, ``MUR_ST`` and ``ER`` are not codes. They are accepted names of ``CR``, ``CR``, ``S_LFM``, ``S_LFM``,
``W``, ``W``, ``MUR`` and ``EU``. Flat slab, precast, cold formed steel, heavy timber, bamboo, wattle and
daub, stone masonry and the matching GEM terms resolve to the parent. There is one wood class, ``W``. The GEM glossary
has no code for a portal frame. The names ``portal frame``, ``industrial steel`` and ``steel warehouse`` are aliases of
``S_LFM``. The name ``steel`` is the group ``S``.

.. list-table::
   :header-rows: 1
   :widths: 10 18 30 12 8 12 10

   * - Code
     - Label
     - Description
     - GEM taxonomy
     - Parent
     - Covers
     - Group
   * - ``CR``
     - Reinforced concrete
     - Cast in place reinforced concrete moment frame.
     - ``CR+CIP/LFM``
     - 
     - ``CR_LFLS``, ``PC``, ``CR+PC/LFM``, ``CR/LFLS``, ``CR+CIP/LFLS``, ``CR/LFLSINF``, ``CR+CIP/LFLSINF``, ``LFLS``, ``LFLSINF``
     - ``RC``
   * - ``CR_LWAL``
     - RC wall
     - Reinforced concrete structural wall.
     - ``CR+CIP/LWAL``
     - ``CR``
     - 
     - ``RC``
   * - ``CR_LDUAL``
     - RC dual
     - Reinforced concrete dual frame and wall.
     - ``CR+CIP/LDUAL``
     - ``CR``
     - 
     - ``RC``
   * - ``CR_LFINF``
     - RC infilled frame
     - Reinforced concrete frame with infill.
     - ``CR+CIP/LFINF``
     - ``CR``
     - 
     - ``RC``
   * - ``S_LFM``
     - Steel moment frame
     - Hot rolled steel moment frame. Also portal frames and cold formed light steel.
     - ``S+SR/LFM``
     - ``S``
     - ``S_PF``, ``S_SL``, ``SL``, ``S+SL/LFM``, ``SR``, ``SR/LFM``, ``SO``, ``ME``
     - ``S``
   * - ``S_LFBR``
     - Steel braced frame
     - Steel braced frame.
     - ``S+SR/LFBR``
     - ``S``
     - 
     - ``S``
   * - ``SRC``
     - Composite steel and concrete
     - Concrete composite with a steel section.
     - ``SRC``
     - 
     - ``SRC``
     - ``S``
   * - ``W``
     - Wood
     - Wood buildings of any kind, such as light frame, heavy timber, bamboo or wattle and daub.
     - ``W+WLI/LWAL``
     - 
     - ``W_HE``, ``W_OTH``, ``WLI``, ``WHE``, ``WS``, ``WWD``, ``WBB``, ``WO``, ``W+WLI/LPB``, ``W+WHE/LPB``, ``W+WS/LWAL``, ``W+WHE/LWAL``, ``W+WHE/LFM``, ``W+WWD/LWAL``, ``W+WBB/LWAL``, ``W+WO/LWAL``
     - ``W``
   * - ``MUR``
     - Unreinforced masonry
     - Masonry bearing walls without reinforcement, brick, block or stone.
     - ``MUR/LWAL``
     - 
     - ``MUR_ST``, ``MUR+ST99/LWAL``, ``STDRE``, ``STRUB``, ``ST99``
     - ``MUR``
   * - ``MCF``
     - Confined masonry
     - Masonry walls confined by concrete tie columns and beams.
     - ``MCF/LWAL``
     - 
     - 
     - ``MRC``
   * - ``MR``
     - Reinforced masonry
     - Masonry walls with embedded reinforcement.
     - ``MR/LWAL``
     - 
     - 
     - ``MRC``
   * - ``M``
     - Masonry, coarse
     - Masonry of unknown reinforcement. Avoid it. Use MCF, MR or MUR when known.
     - ``M99``
     - 
     - ``M99``
     - ``MRC``
   * - ``ADO``
     - Adobe
     - Sun dried earth blocks in bearing walls.
     - ``MUR+ADO/LWAL``
     - 
     - ``ADO``
     - ``E``
   * - ``EU``
     - Earth, other
     - Earth construction that is not adobe blocks, such as rammed earth, cob or reinforced earth.
     - ``EU/LWAL``
     - ``ADO``
     - ``ER``, ``ETR``, ``ETC``, ``ETO``, ``ET99``, ``E99``, ``ER/LWAL``, ``EU+ETR/LWAL``, ``EU+ETC/LWAL``
     - ``E``
   * - ``I``
     - Informal building
     - Informal building, self built without engineering. Package extension.
     - none
     - 
     - 
     - ``I``

The informal class ``I``
------------------------

``I`` means informal building. It is not a GEM taxonomy class. It is an extension of this package and has no GEM
string (``gem_taxonomy`` is ``None``). It has its own group ``I`` with default member ``I``. It never combines with
other codes, so ``I/W`` is invalid and is treated as missing like any other invalid value. ``I`` is accepted in
``survey_structuralSystem`` and ``cadaster_structuralSystem`` without a warning. The ml models do not have this class,
so ml never predicts it. A survey or cadaster ``I`` stays ``I`` with distribution ``{"I": 1.0}``.

Legacy label sets
-----------------

Some datasets use their own labels, such as ``M`` for reinforced masonry. Say so with ``label_map`` in
``run_structural_system``, or with ``structural_systems.apply_label_map(series, mapping)``.

.. code-block:: python

   run_structural_system(fp, label_map={"M": "MRC"})

Mapped labels are replaced before the check and give no warning. Keys ignore case and spaces. Targets must be valid
codes or groups. A label that is not in the map is checked as usual, so a plain ``M`` still warns. The map applies to
the survey and cadaster columns and not to ``ml_`` columns.

Earth
-----

The glossary treats adobe blocks (``ADO``) as masonry and the other earth types as earth construction. The earth
codes were read in the glossary text. Earth, unreinforced [EU] is earthen construction without reinforcement. It
includes rammed earth (ETR) and cob (ETC) and does not include adobe. Earth, reinforced [ER] is earthen construction
with horizontal or vertical bands or posts. This list keeps two earth classes. ``ADO`` is adobe blocks. ``EU`` is any
other earth, so rammed earth, cob and reinforced earth (and ``ETR``, ``ETC``, ``ER``, ``ETO``, ``ET99``, ``E99``)
resolve to ``EU``. Unreinforced masonry stays in ``MUR``. The group ``E`` has the members ``ADO`` and ``EU`` and the
default ``ADO``. No GEM capacity curve exists for other earth. The curve package uses the adobe curve for ``EU``.

Two levels
----------

There are two levels. The specific level has 15 entries. The group level has 7 groups.

* Specific to group is many to one. Every entry has exactly one group (``group_of(code)``, ``to_group(code_or_alias)``).
* Group to specific is one to many. Each group has a list of members (``members(group)``, ``expand_group(group)``) and
  a ``default`` member (``default_member(group)``). The default is used when only the group is known, such as ``MR`` for
  ``MRC``. ``expand_group`` lists the default first.
* ``structuralSystemDetail`` and ``structuralSystemDistribution`` accept specific codes and group codes. The column
  ``structuralSystem`` is the group of ``structuralSystemDetail``.
* ``aggregate_distribution(distribution, level="group")`` sums a ``{code: probability}`` dict into
  ``{group: probability}``.
* The curve model and the structural system models work at group level.

When a text matches a group code and an alias, the group wins if groups are allowed. ``rc`` is then the group ``RC``,
not ``CR``. Both give the same curve because the default of ``RC`` is ``CR``.

Unreinforced masonry (group ``MUR``) is never in the same group as ``MR`` or ``MCF`` (group ``MRC``). It is too
important seismically. The coarse class ``M`` stays a valid input. It maps to ``MRC`` with a warning to avoid it.
There is no separate group for unspecified masonry.

Steel is one group, ``S`` (default ``S_LFM``), with the members ``S_LFM``, ``S_LFBR`` and ``SRC``. The text ``S`` and the name ``steel`` mean the group, like ``RC`` or ``E``. The old industrial portal frame ``S_PF``
and cold formed light steel ``S_SL`` are aliases of ``S_LFM``. A plain ``S`` in a survey column stays ``S`` in
``structuralSystemDetail``. Where one detail is needed, such as a capacity curve, it resolves to ``S_LFM`` with the status
``okGroupDefault``.

Stone masonry is part of ``MUR``. ``MUR_ST`` is an alias of ``MUR``.

``classes_to_groups()`` maps the classes of the three city model to groups: ``ADO`` to ``E``, ``CR`` to ``RC``, ``MR`` to
``MRC`` and ``S`` (the group) to ``S``.

.. list-table::
   :header-rows: 1
   :widths: 10 22 46 12 10

   * - Group
     - Label
     - Members
     - Default
     - Note
   * - ``RC``
     - Reinforced concrete
     - ``CR``, ``CR_LWAL``, ``CR_LDUAL``, ``CR_LFINF``
     - ``CR``
     - 
   * - ``S``
     - Steel
     - ``S_LFM``, ``S_LFBR``, ``SRC``
     - ``S_LFM``
     - ``S_PF`` maps to ``S_LFM``, ``S`` is the group
   * - ``W``
     - Wood
     - ``W``
     - ``W``
     - 
   * - ``MUR``
     - Unreinforced masonry
     - ``MUR``
     - ``MUR``
     - never with MRC
   * - ``MRC``
     - Reinforced and confined masonry
     - ``MCF``, ``MR``, ``M``
     - ``MR``
     - M maps here
   * - ``E``
     - Earth
     - ``ADO``, ``EU``
     - ``ADO``
     - 
   * - ``I``
     - Informal
     - ``I``
     - ``I``
     - extension, never combined

Combined systems
----------------

Two different systems joined by a slash, such as ``S/W``, mean that the building counts as both.

* Each part is a detail code, an alias or a group code, validated by its own name. The coarse class ``M`` and the informal class ``I`` are not allowed as parts. A joined class keeps its own name, so ``S/W`` stays ``S/W``. The old names ``SL/W`` and ``E/I/MUR`` are input aliases of ``S/W`` and ``MUR/E/I``.
* The two parts must differ. Exactly two parts are allowed. ``S/W/CR`` and ``S/S`` are invalid.
* Case and spaces are ignored. The canonical form orders the parts as in the list, so ``w / s`` gives ``S/W``.
* ``expand_combined("S/W")`` gives ``{"S_LFM": 0.5, "W": 0.5}``. Change the weight of the first part for one call with
  ``weights={"S/W": 0.7}`` or for good in ``structural_systems.COMBINED_FIRST_WEIGHT``.
* ``to_group("S/W")`` gives ``S/W``, the groups of both parts. If both parts share a group the result is that one group.
* In ``structuralSystemDistribution`` a combined system is split over its two parts by the weights, so the dict only
  holds single systems. A combined name in a probability table is split the same way.
* ``aggregate_distribution`` splits a combined key by the weights over the groups of its parts.
* ``validate`` raises for a combined system. Use ``expand_combined``.

The three city classifier cannot tell steel from light frame wood. It outputs ``S/W``, which is stored as ``S/W``. ``M`` stays
a separate coarse class and is not the same as ``MCF/MR``. ``M`` has its own mixing weights in the curve model.

Aliases
-------

Aliases are lower case and are matched ignoring case and surrounding spaces.

.. list-table::
   :header-rows: 1
   :widths: 50 50

   * - Alias
     - Code
   * - ``rc``
     - ``CR``
   * - ``reinforced concrete``
     - ``CR``
   * - ``concrete``
     - ``CR``
   * - ``steel``
     - ``S_LFM``
   * - ``wood``
     - ``W``
   * - ``timber``
     - ``W``
   * - ``adobe``
     - ``ADO``
   * - ``earth``
     - ``ADO``
   * - ``urm``
     - ``MUR``
   * - ``unreinforced masonry``
     - ``MUR``
   * - ``confined masonry``
     - ``MCF``
   * - ``reinforced masonry``
     - ``MR``
   * - ``precast``
     - ``CR``
   * - ``precast concrete``
     - ``CR``
   * - ``rammed earth``
     - ``EU``
   * - ``cob``
     - ``EU``
   * - ``bamboo``
     - ``W``
   * - ``stone masonry``
     - ``MUR``
   * - ``flat slab``
     - ``CR``
   * - ``composite``
     - ``SRC``

The GEM codes in the column ``Covers`` and the GEM taxonomy strings are also aliases.
API
---

.. automodule:: exposure_database.structural_systems
   :members: codes, normalise, validate, normalise_series, group_of, groups, members, default_member, expand_group, to_group, is_combined, expand_combined, aggregate_distribution, classes_to_groups

Combined and group forms
------------------------

Two systems joined by a slash form a combined system, such as ``S/W``. ``normalise`` returns the canonical order
of the list. With ``allow_group=True`` a part may be a group code and a group form is kept, so ``RC/W`` stays ``RC/W``.
The text ``S`` is the group ``S``. Without ``allow_group`` a single ``S`` is refused. Inside a joined class it is always accepted, so ``S/W`` is ``S/W`` in both modes. ``W`` and ``MUR`` are both a detail code and a group and count as the detail code.
