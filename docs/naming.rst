Naming conventions
==================

How the columns of the exposure database are named, what they hold and where they come from. The same
convention is used by every package of the project.

The pattern
-----------

Source columns are named ``<source>_<quantity>``.

.. list-table::
   :header-rows: 1
   :widths: 24 76

   * - Prefix (source)
     - Where the value comes from
   * - ``survey_``
     - your own **field survey**
   * - ``cadaster_``
     - the **cadaster** / land registry
   * - ``photo_``
     - photogrammetry: drone or aerial photos, DSM, point cloud, lidar (old name ``drone_``)
   * - ``vantor_``
     - Vantor; you provide the footprints or heights
   * - ``overture_``, ``osm_``, ``gba_``, ``microsoft_``
     - open datasets that are downloaded (Overture Maps, OpenStreetMap, Global Building Atlas, Microsoft)

.. list-table::
   :header-rows: 1
   :widths: 30 70

   * - Suffix (quantity)
     - Meaning
   * - ``_height``
     - height in metres (values below 2 m are invalid)
   * - ``_n_floors``
     - count of floors (values below 1 are invalid)
   * - ``_year``
     - year of construction or last change
   * - ``_first_construction_year``, ``_last_modification_year``
     - first construction and last modification (cadaster)

Examples: ``survey_height``, ``survey_n_floors``, ``cadaster_n_floors``, ``cadaster_year``, ``photo_height``,
``vantor_height``. A prefix of your own works too (``lidar_height``): put it in a priority list and the package
uses it.

**Old and ambiguous names.** Old names are renamed with a warning: ``drone_height`` to ``photo_height``,
``catastro_*`` and ``cadastre_*`` to ``cadaster_*``, ``overture_num_floors`` to ``overture_n_floors``, ``osm_levels``
to ``osm_n_floors``. Ambiguous names such as ``height`` or ``num_floors`` are never guessed: map them, for example
``column_map={"height": "survey_height"}``.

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
     - ``id``, ``geometry_source``
     - unique id; the source of the footprint: ``cadaster``, ``overture``, ``osm``, ``vantor``, ``gba``,
       ``microsoft``. For your own layer: the values of its ``geometry_source`` (or ``source``) column, else
       ``user_survey`` (``user_source=``); a layer passed as ``vantor=`` is ``vantor``
   * - heights
     - ``<source>_height``, ``<source>_n_floors``
     - the values each source gave (kept so that sources can be compared)
   * -
     - ``height``, ``height_source``
     - final height (m) and the NAME OF THE SOURCE: ``photo``, ``cadaster``, ``vantor``, ``user_survey``,
       ``overture``, ``osm``, ``gba``, ``microsoft`` (an unknown column prefix is ``user_survey``; see ``source_names=``)
   * -
     - ``height_column``
     - the column ``height`` came from (for example ``overture_n_floors``)
   * -
     - ``n_floors``, ``n_floors_source``
     - final count of floors and the source name of that count (``height`` when derived from the height)
   * -
     - ``n_floors_column``
     - the count column it came from, or ``height`` when derived
   * - year
     - ``first_construction_year``, ``last_modification_year``
     - cadaster year if there is one, else the survey year, else remote sensing
   * -
     - ``year``, ``year_source``
     - the more recent of the two; ``cadaster``, ``survey``, ``remote_sensing`` or ``none``
   * -
     - ``cadaster_year``, ``survey_year``, ``first_construction_wsf``, ``first_construction_ghsl``
     - the year each source gave
   * -
     - ``first_construction_difference``, ``construction_date_agreement``
     - years apart between WSF and GHSL; ``strong``, ``moderate``, ``weak`` or ``unavailable``
   * - roof
     - ``roof_material``
     - ``dark_shadow``, ``metalic``, ``light_concrete`` or ``asphalt``
   * -
     - ``roof_swir_albedo``, ``roof_ndbi``, ``roof_clay_ratio``, ``roof_spectral_flatness``
     - material-oriented spectral indices of the roof pixels
   * -
     - ``roof_majority_fraction``, ``roof_classification_status``, ...
     - quality of the classification (all columns start with ``roof_``)
   * - attributes
     - ``{NORM}_{parameter}``, e.g. ``EC8_radiusRatio``, ``GNDTII_beta2_setbackRatio``
     - shape indices by code (``EC8``, ``GNDTII``, ``ASCE7``, ``NTC23``, ``CSCR2010``)
   * -
     - ``compliance_{NORM}_{parameter}``
     - score 0 to 100 against the code limit
   * -
     - ``polsby_popper``, ``convex_hull_irregularity``, ``inertia_circle_ratio``, ``slenderness_*``
     - code-independent shape indices
   * -
     - ``blockPosition``, ``contact_*``, ``bearing``
     - position in the block (``isolated``, ``lateral``, ``corner``, ``confined``, ``torque``), wall-contact
       forces, building direction (degrees clockwise from north)
   * -
     - ``size_L1``, ``size_L2``, ``size_a1``, ``size_a2``, ``size_b``, ``size_c`` (m), ``size_setback_ratio``,
       ``size_dir1``, ``size_dir2``, ``size_b_dir``, ``size_c_dir`` (degrees)
     - plan dimensions: the two sides, the main shape, the setback

Derived and hidden columns
--------------------------

- ``diff_<a>_minus_<b>`` (e.g. ``diff_overture_height_minus_gba_height``) and ``height_source_range``: differences
  between height sources; ``diff_year_<a>_minus_<b>`` and ``modification_span_years``: between year sources.
  They are added when the map is built.
- Names starting with ``_`` (``_arr_L1``, ``_arr_forces``, ...) hold the geometry of the arrows of the map. They
  exist only in the map, are not saved in the GeoPackage and never appear in the popup.

Priority lists
--------------

Two lists decide the result, **best source first**, and both can be replaced (``height_priority=``,
``n_floors_priority=``):

.. code-block:: text

   height_priority   = photo_height, cadaster_height, vantor_height, cadaster_n_floors, survey_height,
                       survey_n_floors, overture_height, overture_n_floors, osm_height, osm_n_floors,
                       gba_height, microsoft_height
   n_floors_priority = cadaster_n_floors, survey_n_floors, overture_n_floors, osm_n_floors

- A column in ``n_floors_priority`` **is a count of floors**; a column only in ``height_priority`` **is a height in
  metres**.
- ``height`` is the first valid column of ``height_priority``; a floor count that ranks there is multiplied by the
  floor height. ``height_source`` is the source name of the column used and ``height_column`` the column itself
  (``source_names={"lidar": "vantor"}`` names your own prefixes; otherwise they are ``user_survey``).
- ``n_floors`` is the first valid count of ``n_floors_priority``, else ``round(height / floor height)``
  (``n_floors_source = n_floors_column = "height"``).
- The floor height is 2.9 m, or the median ``height / n_floors`` of at least 50 buildings with a reliable count and
  a reliable height (``good_n_floors``, ``good_heights``; never GBA, Microsoft, Overture or OSM).

Ids
---

A footprint layer you provide can have an ``id`` column (or name it with ``id_column="refcat"``; an existing
``id`` is then kept as ``id_original``). Your ids are kept as strings; blanks become ``user/<row>`` and repeated
ids get a ``_2``, ``_3`` suffix. Downloaded footprints get ``<source>/<number>``. Ids stay unique after merging.

Files and folders
-----------------

The first cell of the notebook sets ``OUTPUT = Path("output")``; everything is written below it:
``work/`` (downloads and caches), ``exposure.gpkg`` (layer ``exposure``) and ``exposure_map.html``. Change that
one name to start another project.
