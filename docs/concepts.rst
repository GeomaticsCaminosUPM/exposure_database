Concepts
========

Workflow
--------

.. code-block:: text

      -> footprints   your layer > cadaster > overture > osm > vantor > gba > microsoft (no overlaps)
      -> heights      photo_height > cadaster_height > vantor_height > cadaster_nFloors > survey_height > survey_nFloors > overture_height/nFloors > osm_height/nFloors > gba_height > microsoft_height
                      => height, heightSource, nFloors
      -> year         cadaster > survey > remote sensing => year, yearSource (+ rs_firstConstructionYear, rs_lastModificationYear)
      -> quality      optional: codeQuality from year + year table, constructionQuality from your polygons
      -> roof         K-means ids 0..3 matched to labels on an interactive map => rs_roof, rs_roofShare, rs_clayRatio, rs_ndbi, rs_spectralFlatness
      -> attributes   footprint_attributes shape columns (EC8, GNDTII, position, ...)
      -> exposure.gpkg + thematic 3D/2D map (topics: footprints, height, roof, year, sizes, shape, block position)

Each step is a function (``get_footprints``, ``run_height``, ``run_year``,
``roof_prepare`` / ``roof_match`` / ``roof_finish``, ``run_attributes``) and
``build`` chains them. A failing step only issues a warning.

.. code-block:: python

    ed.build(aoi, footprints="mine.gpkg")              # only your footprints, nothing is downloaded
    ed.build(aoi, footprints="mine.gpkg", sources=["overture", "osm"])   # yours first, gaps filled
    ed.build(aoi, sources=["overture", "osm"])         # priority-ordered sources
    ed.build(aoi, floor_height=3.0)                    # nFloors = height / floor_height
    ed.build(aoi, roof=False, year=False)              # switch steps off

Structural system
-----------------

``structuralSystemDetail`` is the first valid value of ``survey_structuralSystem``, ``cadaster_structuralSystem`` and an
optional ml prediction. ``structuralSystem`` is its broad group (the simple category).
Before this version ``structuralSystem`` held the specific code and ``structuralSystemGroup`` the group. A survey comes first because it is checked in the field. Values come from a fixed list, see
:doc:`structural_systems`. Unknown values are logged and treated as missing, so the row falls back to the next source. ``structuralSystemDistribution``
gives the same information as a probability distribution.

Quality
-------

The optional quality step runs when ``country``, ``code_years`` or ``construction_polygons`` is given.
``codeQuality`` is ``pre-code``, ``low-code``, ``medium-code`` or ``high-code``. It comes from ``year`` and a year
table. Costa Rica, Dominican Republic and Guatemala have defaults. For any other country pass your own start years.
Without a table the column is empty. No years are guessed.
``constructionQuality`` is ``poor``, ``medium``, ``good`` or ``very good``. It comes from polygons you supply.
A building takes the value of the polygon that holds its centroid. Where polygons overlap, the lowest quality wins.
A building with no information gets ``good``. This covers no polygons and buildings outside them.
``constructionQualitySource`` is ``user`` or ``default`` and the log says how many buildings got the default.
Set ``default_construction_quality`` to another category to change it, or to ``None`` to keep those buildings empty.
A default row gets the distribution ``{good: 1.0}`` when ``constructionQualityDistribution`` exists.
A polygon may carry a distribution over the four categories. Then ``constructionQualityDistribution`` is added and
``constructionQuality`` is the dominant category. See :doc:`naming`.

.. code-block:: python

    ed.build(aoi, country="costa_rica")                                   # default years
    ed.build(aoi, country="panama", code_years={"low-code": 1970, "medium-code": 1990, "high-code": 2010})
    ed.build(aoi, construction_polygons="quality.gpkg",
             quality_kwargs={"default_construction_quality": "medium"})

Cadaster hooks (not implemented yet): ``footprint_downloaders.register_cadaster``
and ``building_year.register_cadaster_year_provider``.

Output
------

One row per footprint in a single GeoPackage: ``id, geometrySource``, source height
columns, ``height, heightSource, heightColumn, nFloors, nFloorsSource, nFloorsColumn``,
``year, yearSource, rs_firstConstructionYear, rs_lastModificationYear``,
``structuralSystemDetail, structuralSystem, structuralSystemSource, structuralSystemDistribution`` (optional),
``codeQuality, constructionQuality`` (optional), ``rs_roof, rs_roofShare, rs_clayRatio, rs_ndbi, rs_spectralFlatness`` and footprint attributes. Work files and caches go to
``<out stem>_work/`` (or ``cache_dir``).

EC8 shape columns
-----------------

``EC8_radiusRatio`` is ``r_t / l_s`` (regular when at least 1, as in EN 1998-1) and
``EC8_eccentricityRatio`` is ``e / r_t`` (regular when at most 0.30). They come from the hollow-box
model of ``footprint_attributes`` (version 1.1.1 or later): a slab plus 3 m perimeter walls of the
same thickness. The torsional radius ``r_t`` from the stiffness of the walls (proportional to their
length), and the centre of mass and the radius of gyration ``l_s`` from the slab and the walls. Both
ratios are dimensionless. ``shape.EC8(gdf, ec8_model="legacy")`` uses an area-moment proxy whose radius ratio falls with
building size instead. See the
`Formulas page <https://geomaticscaminosupm.github.io/footprint_attributes/formulas.html>`_.

Naming conventions
------------------

Column names (camelCase, ``rs_`` for remote sensing, ``survey_``, ``cadaster_`` ...), the priority of footprint
sources, heights and years, and ids are described on the :doc:`naming` page. Every column is listed in the
:doc:`column_reference`.

Roof cluster labels
-------------------

The unsupervised roof classification yields clusters that must be matched to
labels. In a notebook call ``roof_match(cfg)``: the clusters are drawn on a map
with one dropdown per id (preselected with a brightness guess). Confirm, then
``roof_finish``. ``build`` uses ``cluster_labels`` or the guess unless
``interactive=True`` (terminal). Set ``FANCYMAPS_AUTO_ACCEPT=1`` for headless runs.

.. code-block:: python

    ed.build(aoi, cluster_labels={0: "asphalt", 1: "metalic", 2: "light_concrete", 3: "dark_shadow"})
