Naming conventions
==================

This page defines the column naming convention for the whole project. The other packages
(``footprint_downloaders``, ``building_height``, ``building_year``, ``roof_material``, ``footprint_attributes``,
``fancymaps``) list only the columns they read and write, and link here.

**One column?** The :doc:`column_reference` lists every column. Search it, then click a column to see what it is,
its values, where it comes from and which package also writes it.

.. toctree::
   :maxdepth: 1
   :hidden:

   column_reference

The rules
---------

1. **Words are joined in camelCase**: ``firstConstructionYear``, ``nFloors``, ``heightSource``. Never
   ``first_construction_year`` or ``n_floors``.
2. **An underscore only separates a prefix from the quantity**: ``rs_roof``, ``gba_height``, ``EC8_radiusRatio``,
   ``compliance_EC8_radiusRatio``, ``diff_overtureHeightMinusGbaHeight``. Anything after the underscore is camelCase.
3. **The prefix tells where a value comes from.** The final values the pipeline chooses (``height``, ``year``) have
   no prefix.

Examples: ``survey_nFloors`` (floors from your survey), ``rs_firstConstructionYear`` (first construction estimated
by remote sensing), ``wsf_firstConstructionYear`` (the WSF Evolution raster), ``rs_clayRatio`` (a material index of the
roof seen by satellite), ``nFloors`` (the chosen count).

Prefixes
--------

.. list-table::
   :header-rows: 1
   :widths: 26 74

   * - Prefix
     - Where the value comes from
   * - ``rs_``
     - **remote sensing** (satellite or aerial analysis made by this project). Used when the name alone does not say
       the source: ``rs_firstConstructionYear``, ``rs_lastModificationYear``, ``rs_roof``, ``rs_roofShare``,
       ``rs_clayRatio``, ``rs_ndbi``, ``rs_spectralFlatness``,
       ``rs_changeDetected`` ...
   * - ``survey_``
     - your own **field survey**
   * - ``cadaster_``
     - the **cadaster** / land registry
   * - ``ml_``
     - a machine learning prediction: ``ml_structuralSystem``, ``ml_structuralSystemProbabilities``
   * - ``photo_``
     - photogrammetry: drone or aerial photos, DSM, point cloud, lidar
   * - ``vantor_``
     - Vantor. You provide the footprints or heights
   * - ``overture_``, ``osm_``, ``gba_``, ``microsoft_``
     - open datasets that are downloaded (Overture Maps, OpenStreetMap, Global Building Atlas, Microsoft). The name
       already says the source, so there is no ``rs_``: ``gba_height``
   * - ``wsf_``, ``ghsl_``
     - the WSF Evolution and GHSL rasters: ``wsf_firstConstructionYear``, ``ghsl_firstConstructionYear``
   * - ``EC8_``, ``GNDTII_``, ``ASCE7_``, ``NTC23_``, ``CSCR2010_``
     - shape indices computed for one seismic code: ``EC8_radiusRatio``, ``GNDTII_beta2_setbackRatio``
   * - ``compliance_``
     - score 0 to 100 against the limit of the code: ``compliance_EC8_radiusRatio``
   * - ``diff_``
     - difference between two sources, added when the map is built: ``diff_overtureHeightMinusGbaHeight``,
       ``diff_yearCadasterMinusWsf``

A prefix of your own (``lidar_height``) is allowed. See :ref:`custom prefixes <custom-prefixes>`.

Quantities
----------

.. list-table::
   :header-rows: 1
   :widths: 30 70

   * - Name
     - Meaning
   * - ``<source>_height``
     - height in metres (values below 2 m are invalid)
   * - ``<source>_nFloors``
     - count of floors (values below 1 are invalid)
   * - ``<source>_year``
     - year of construction or last change
   * - ``<source>_firstConstructionYear``, ``<source>_lastModificationYear``
     - first construction and last modification given by that source

Columns without a prefix
------------------------

These are the **final** values the steps choose. Each one has a companion that says which source it came from.

.. list-table::
   :header-rows: 1
   :widths: 24 76

   * - Column
     - Meaning
   * - ``id``
     - unique id of the footprint (yours are kept, see :ref:`ids <ids>`)
   * - ``geometrySource``
     - where the footprint comes from: ``cadaster``, ``overture``, ``osm``, ``vantor``, ``gba``, ``microsoft``. For
       your own layer: the values of its ``geometrySource`` (or ``source``) column if it has one, else
       ``user_survey`` (``user_source=`` renames it). A layer passed as ``vantor=`` is ``vantor``
   * - ``height``
     - final height in metres
   * - ``heightSource``, ``heightColumn``
     - the NAME OF THE SOURCE of the height (``photo``, ``cadaster``, ``vantor``, ``user_survey``, ``overture``,
       ``osm``, ``gba``, ``microsoft``) and the exact column it came from (``overture_nFloors``)
   * - ``nFloors``
     - final count of floors
   * - ``nFloorsSource``, ``nFloorsColumn``
     - source name and column of the count. ``height`` in both when the count was derived from the height
   * - ``year``, ``yearSource``
     - final year (the more recent of first construction and last modification) and its tier: ``cadaster``,
       ``survey``, ``remote_sensing`` or ``none``
   * - ``structuralSystemDetail``, ``structuralSystem``, ``structuralSystemSource``, ``structuralSystemDistribution``
     - specific structural system (24 codes, plus the coarse ``S`` and ``M``), its broad group (``structuralSystem``, replaces ``structuralSystemGroup``), the source of the detail (``user_survey``, ``cadaster``, ``ml``, ``none``) and the same result as a
       probability distribution (a dict ``{code: probability}`` per building). Values come from the fixed list on
       :doc:`structural_systems`. Inputs: ``survey_structuralSystem``, ``cadaster_structuralSystem`` (already in GEM
       format) and optional ``ml_structuralSystem`` with ``ml_structuralSystemProbabilities``. Priority: survey,
       cadaster, ml
   * - ``codeQuality``
     - optional. ``pre-code``, ``low-code``, ``medium-code`` or ``high-code``, from ``year`` and a year table per country
   * - ``constructionQuality``
     - optional. ``poor``, ``medium``, ``good`` or ``very good``, from your polygons (lowest wins where they overlap)
   * - ``blockPosition``
     - position in the block: ``isolated``, ``lateral``, ``corner``, ``confined``, ``torque``

Footprint source priority
-------------------------

Footprints never overlap: where two sources draw the same building the better source keeps it and the worse one is
deleted whole (never cropped). The order, **best first**, is:

.. code-block:: text

   your own layer > cadaster > overture > osm > vantor > gba > microsoft

- ``sources=["overture", "osm"]`` sets the sources to download and their order.
- **Your own footprints rank first and are used on their own by default**: nothing is downloaded. To complete
  them with downloaded data name the sources and choose ``fill_gaps``.
- ``fill_gaps="auto"`` (default): without your footprints it behaves like ``True``. With them it adds downloaded
  footprints only in 250 m cells where the sources show clearly more buildings than your layer. ``True`` adds
  lower-ranked footprints wherever they do not overlap an accepted one. ``False`` keeps only the best layer.
- ``vantor=`` takes a Vantor file you own. It enables the ``vantor`` source.
- A better source can also **veto** worse footprints that lie in land it maps as non-building (water, park,
  parking, road, railway ...).

.. code-block:: python

   ed.get_footprints(aoi=aoi)                                                    # default order
   ed.get_footprints("mine.gpkg")                                                # only yours
   ed.get_footprints("mine.gpkg", aoi=aoi, sources=["overture", "osm"])          # yours, then gaps filled
   ed.get_footprints("mine.gpkg", aoi=aoi, sources=["overture"], fill_gaps=True) # every free spot

Height priority
---------------

Two lists decide the result, **best source first**. Both can be replaced (``height_priority=``,
``n_floors_priority=``):

.. code-block:: text

   height_priority   = photo_height, cadaster_height, vantor_height, cadaster_nFloors, survey_height,
                       survey_nFloors, overture_height, overture_nFloors, osm_height, osm_nFloors,
                       gba_height, microsoft_height
   n_floors_priority = cadaster_nFloors, survey_nFloors, overture_nFloors, osm_nFloors

- A column in ``n_floors_priority`` **is a count of floors**. A column only in ``height_priority`` **is a height in
  metres**. That is how the code knows the unit.
- ``height`` is the first valid column of ``height_priority``. A floor count that ranks there is multiplied by the
  floor height.
- ``nFloors`` is the first valid count of ``n_floors_priority``, else ``round(height / floor height)``
  (``nFloorsSource = nFloorsColumn = "height"``).
- The floor height is 2.9 m, or the median ``height / nFloors`` of at least 50 buildings that have a trusted count
  (cadaster, survey, Overture, OSM) and a trusted height (photo, cadaster, vantor, survey, Overture, OSM, never
  GBA or Microsoft). The two values may come from different sources. Pass ``floor_height=`` to fix it.
- ``heightSource`` is the source name of the column used (``survey_height`` gives ``user_survey``).

.. _custom-prefixes:

A column with your own prefix
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

The code never guesses the rank of a column such as ``lidar_height`` or ``lidar_nFloors``. The rank comes only
from the two lists. A ``*_height`` or ``*_nFloors`` column that is in neither list goes **after the listed ones**,
with one warning that names it. A ``*_nFloors`` column is a count and a ``*_height`` column is metres. To choose the
rank, list it: ``height_priority=["lidar_height", "photo_height", ...]``. Its source name is ``user_survey`` unless you
map it: ``source_names={"lidar": "photo"}``.

Year tiers
----------

``year`` and ``yearSource`` follow three tiers. The first tier that has a value wins for that building:

.. list-table::
   :header-rows: 1
   :widths: 12 30 58

   * - Tier
     - Columns
     - ``yearSource``
   * - 1
     - ``cadaster_year``, ``cadaster_firstConstructionYear``, ``cadaster_lastModificationYear``
     - ``cadaster``
   * - 2
     - ``survey_year``, ``survey_firstConstructionYear``, ``survey_lastModificationYear``
     - ``survey``
   * - 3
     - remote sensing: ``rs_firstConstructionYear`` (WSF Evolution, else GHSL) and ``rs_lastModificationYear``
       (change detection)
     - ``remote_sensing``

If no tier has a value, ``yearSource`` is ``none``. Remote sensing runs only for buildings without a cadaster or
survey year, so ``rs_firstConstructionYear`` and ``rs_lastModificationYear`` are empty where a cadaster or survey
year decided.

Quality columns
---------------

``codeQuality`` uses the building ``year`` and a table of start years. Built-in tables exist for ``costa_rica``
(1974 low, 1986 moderate, 2003 high), ``dominican_republic`` (1979 low, 2011 moderate) and ``guatemala`` (1996 low).
A building built before the first year is ``pre-code``. Your own years replace the defaults and work for any country.
Without a table the column is empty.

``constructionQuality`` comes from polygons you supply. A building takes the value of the polygon that holds its
centroid. If polygons overlap, the lowest quality wins. A building with no information gets ``good``, also when a
polygon file exists but does not cover it. ``constructionQualitySource`` is ``user`` for polygon values and ``default``
for the default. A default row gets the distribution ``{good: 1.0}`` if ``constructionQualityDistribution`` exists.
Pass ``default_construction_quality`` to change the category, or ``None`` to leave those buildings empty.

A polygon can hold a distribution over the four categories instead of one label. Give it in a dict or JSON column
``constructionQualityDistribution``, or in four columns ``poor``, ``medium``, ``good`` and ``very_good``. Shares are
fractions that sum to 1 or percentages that sum to 100. Anything else is an error. Each building then gets
``constructionQualityDistribution`` (``{label: fraction}``) and ``constructionQuality`` is its dominant category. A tie
goes to the lower quality. Where polygons overlap, the polygon with the lowest expected quality wins. A polygon with a
single label puts all weight on it, so files with only ``constructionQuality`` work as before and get no new column.

Sources of the year tables
~~~~~~~~~~~~~~~~~~~~~~~~~~

The years are the dates of the national seismic codes. The class names (low, moderate, high) are a modelling choice and
no source defines them.

* Costa Rica. Verified. The Código Sísmico de Costa Rica lists the first edition 1974, the second edition 1986 and the
  third edition 2003 (Editorial Tecnológica de Costa Rica). The third edition is the CSCR 2002, approved by the CFIA in
  November 2002 and printed in 2003. Source: CSCR 2010 Revisión 2014, edition page,
  https://iisee.kenken.go.jp/worldlist/12_CostaRica/CSCR2010-R14.pdf and the code evaluation at
  https://www.eird.org/cd/acs/English/CodeEval/SpaSpeak/Seismic/CRICAsce.pdf. The fourth edition (CSCR 2010, printed
  2011) is not a separate class.
* Dominican Republic. 1979 verified as the approval date (December 1979) of the provisional recommendations Norm M-001.
  The text is a recommendation, so its legal force is not confirmed. 2011 verified as the year of the Reglamento para
  el Diseño Sísmico R-001 of the Ministerio de Obras Públicas. Sources:
  https://www.eird.org/cd/acs/English/CodeEval/SpaSpeak/Seismic/DRsce.pdf and
  https://iisee.kenken.go.jp/worldlist/Web/14_DominicanRepublic.htm. The exact date of legal adoption of R-001 is not
  confirmed.
* Guatemala. 1996 verified as the year of the Normas Estructurales de Diseño y Construcción Recomendadas, the first
  recommended AGIES standard (https://www.eird.org/cd/acs/English/CodeEval/SpaSpeak/Seismic/GUATsce.pdf). The sources
  disagree on the year of the later editions (NR-1 2000 or 2002, NSE 2010), so no later class is set. Unverified. The
  standards are recommended, not state law.

Columns of the result
---------------------

Every column, with its values and origin, is in the :doc:`column_reference`.

.. list-table::
   :header-rows: 1
   :widths: 14 38 48

   * - Step
     - Columns
     - Meaning
   * - footprints
     - ``id``, ``geometrySource``
     - unique id and source of the footprint
   * - heights
     - ``<source>_height``, ``<source>_nFloors``
     - the values each source gave (kept so that sources can be compared)
   * -
     - ``height``, ``heightSource``, ``heightColumn``, ``nFloors``, ``nFloorsSource``, ``nFloorsColumn``
     - the final values and where they came from
   * - year
     - ``year``, ``yearSource``
     - final year and tier
   * -
     - ``rs_firstConstructionYear``, ``rs_lastModificationYear``
     - remote-sensing years
   * -
     - ``cadaster_year``, ``survey_year``, ``wsf_firstConstructionYear``, ``ghsl_firstConstructionYear``
     - the year each source gave
   * -
     - ``rs_firstConstructionDifference``, ``rs_constructionDateAgreement``
     - years apart between WSF and GHSL. ``strong``, ``moderate``, ``weak`` or ``unavailable``
   * - roof
     - ``rs_roof``
     - ``dark_shadow``, ``metalic``, ``light_concrete`` or ``asphalt``
   * -
     - ``rs_roofShare``
     - share of the roof pixels in that class (low: mixed roof, empty: unclassified)
   * -
     - ``rs_clayRatio``
     - material index: median SWIR1 / SWIR2 ratio of the roof pixels
   * -
     - ``rs_ndbi``
     - median (SWIR1 - NIR) / (SWIR1 + NIR) of the roof pixels, -1 to 1
   * -
     - ``rs_spectralFlatness``
     - median of the standard deviation of the band reflectances divided by their mean, 0 for a flat spectrum
   * - quality
     - ``codeQuality``, ``constructionQuality``
     - optional, see above
   * - attributes
     - ``{NORM}_{parameter}``, e.g. ``EC8_radiusRatio``, ``GNDTII_beta2_setbackRatio``, ``NTC23_heightSlenderness``
     - shape indices by code (``EC8``, ``GNDTII``, ``ASCE7``, ``NTC23``, ``CSCR2010``)
   * -
     - ``compliance_{NORM}_{parameter}``
     - score 0 to 100 against the code limit
   * -
     - ``polsbyPopper``, ``convexHullIrregularity``, ``inertiaCircleRatio``, ``slendernessBbox``, ``slendernessInertia``
     - code-independent shape indices
   * -
     - ``blockPosition``, ``contactForce``, ``contactConfinementRatio``, ``contactAngularAcc``, ``contactAngle``,
       ``bearing``
     - position in the block (``isolated``, ``lateral``, ``corner``, ``confined``, ``torque``), wall-contact
       forces, building direction (degrees clockwise from north)
   * -
     - ``sizeL1``, ``sizeL2``, ``sizeA1``, ``sizeA2``, ``sizeB``, ``sizeC`` (m), ``sizeSetbackRatio``,
       ``sizeDir1``, ``sizeDir2``, ``sizeBDir``, ``sizeCDir`` (degrees)
     - plan dimensions: the two sides, the main shape, the setback

The ``rs_roof...`` columns that only serve the clustering (``rs_roofMajorityCluster``,
``rs_roofClusterDistanceMean``, ``rs_roofClassificationStatus`` ...) stay in ``roof_material``: the database keeps
only ``rs_roof``, ``rs_roofShare`` and the indices (``roof_finish(..., keep_internal=True)`` returns all).

Derived and hidden columns
~~~~~~~~~~~~~~~~~~~~~~~~~~

- ``diff_overtureHeightMinusGbaHeight`` (``diff_`` + the two height columns, ``a - b``) and ``heightSourceRange``:
  differences between height sources. ``diff_yearCadasterMinusWsf`` and ``modificationSpanYears``: between year
  sources. They are added when the map is built.
- Names starting with ``_`` (``_arr_L1``, ``_arr_forces``, ...) hold the geometry of the arrows of the map. They
  exist only in the map, are not saved in the GeoPackage and never appear in the popup.

.. _ids:

Ids
---

A footprint layer you provide can have an ``id`` column (or name it with ``id_column="refcat"``, an existing
``id`` is then kept as ``id_original``). Your ids are kept as strings. Blanks become ``user/<row>`` and repeated
ids get a ``_2``, ``_3`` suffix. Downloaded footprints get ``<source>/<number>``. Ids stay unique after merging.

Old names
---------

**Old snake_case names are renamed with a warning** when you pass them in (for
example ``n_floors`` columns of your own layer, ``drone_height`` to ``photo_height``, ``catastro_*`` and
``cadastre_*`` to ``cadaster_*``, ``overture_num_floors`` to ``overture_nFloors``, ``osm_levels`` to ``osm_nFloors``).
Ambiguous names such as ``height`` or ``num_floors`` are never guessed: map them, for example
``column_map={"height": "survey_height"}``. The columns the database writes use only the new name.

.. list-table::
   :header-rows: 1
   :widths: 50 50

   * - Old name
     - New name
   * - ``geometry_source`` (and the old ``source``)
     - ``geometrySource``
   * - ``height_source``, ``height_column``
     - ``heightSource``, ``heightColumn``
   * - ``n_floors``, ``n_floors_source``, ``n_floors_column``
     - ``nFloors``, ``nFloorsSource``, ``nFloorsColumn``
   * - ``<source>_n_floors``
     - ``<source>_nFloors``
   * - ``year_source``
     - ``yearSource``
   * - ``first_construction_year``, ``last_modification_year``
     - ``rs_firstConstructionYear``, ``rs_lastModificationYear`` (remote-sensing values only, the final value is ``year``)
   * - other ``change_*`` columns of the year analysis
     - ``rs_`` + camelCase, e.g. ``change_detected`` is ``rs_changeDetected``
   * - ``first_construction_wsf``, ``first_construction_ghsl``
     - ``wsf_firstConstructionYear``, ``ghsl_firstConstructionYear``
   * - ``cadaster_first_construction_year``, ``cadaster_last_modification_year`` (also ``survey_``)
     - ``cadaster_firstConstructionYear``, ``cadaster_lastModificationYear`` (also ``survey_``)
   * - ``first_construction_difference``, ``construction_date_agreement``
     - ``rs_firstConstructionDifference``, ``rs_constructionDateAgreement``
   * - ``roof_material``
     - ``rs_roof``
   * - ``roof_majority_fraction``
     - ``rs_roofShare``
   * - ``roof_clay_ratio``
     - ``rs_clayRatio``
   * - ``roof_ndbi``
     - ``rs_ndbi``
   * - ``roof_spectral_flatness``
     - ``rs_spectralFlatness``
   * - ``roof_swir_albedo``, ``roof_ndbi``, ``roof_spectral_flatness``, ``roof_brightness``, ``roof_ndvi``, ``roof_<band>``
     - not produced (they depend on paint, sun, moisture or nearby vegetation)
   * - ``roof_majority_cluster`` and the other clustering columns
     - ``rs_roofMajorityCluster`` etc. (``roof_material`` package only)
   * - ``polsby_popper``, ``convex_hull_irregularity``, ``inertia_circle_ratio``
     - ``polsbyPopper``, ``convexHullIrregularity``, ``inertiaCircleRatio``
   * - ``slenderness_bbox``, ``slenderness_inertia``
     - ``slendernessBbox``, ``slendernessInertia``
   * - ``contact_force``, ``contact_confinementRatio``, ``contact_angularAcc``, ``contact_angle``, ``contact_height``
     - ``contactForce``, ``contactConfinementRatio``, ``contactAngularAcc``, ``contactAngle``, ``contactHeight``
   * - ``contact_resultant``, ``contact_resultant_dir``
     - ``contactResultant``, ``contactResultantDir``
   * - ``size_L1``, ``size_L2``, ``size_a1``, ``size_a2``, ``size_b``, ``size_c``
     - ``sizeL1``, ``sizeL2``, ``sizeA1``, ``sizeA2``, ``sizeB``, ``sizeC``
   * - ``size_setback_ratio``, ``size_dir1``, ``size_dir2``, ``size_b_dir``, ``size_c_dir``
     - ``sizeSetbackRatio``, ``sizeDir1``, ``sizeDir2``, ``sizeBDir``, ``sizeCDir``
   * - ``diff_<a>_minus_<b>``, ``diff_year_<a>_minus_<b>``
     - ``diff_overtureHeightMinusGbaHeight``, ``diff_yearCadasterMinusWsf`` (camelCase)
   * - ``height_source_range``, ``modification_span_years``
     - ``heightSourceRange``, ``modificationSpanYears``

The :doc:`column_reference` finds a column by its old name too: search for ``n_floors`` and it shows ``nFloors``.

Files and folders
-----------------

The first cell of the notebook sets ``OUTPUT = Path("output")``. Everything is written below it:
``work/`` (downloads and caches), ``exposure.gpkg`` (layer ``exposure``) and ``exposure_map.html``. Change that
one name to start another project.
