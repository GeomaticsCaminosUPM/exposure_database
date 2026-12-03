Concepts
========

Workflow
--------

.. code-block:: text

      -> footprints   your layer > cadaster > overture > osm > vantor > gba > microsoft (no overlaps)
      -> heights      photo_height > cadaster_height > vantor_height > cadaster_nFloors > survey_height > survey_nFloors > overture_height/nFloors > osm_height/nFloors > gba_height > microsoft_height
                      => height, heightSource, nFloors
      -> year         cadaster > survey > remote sensing => year, yearSource (+ rs_firstConstructionYear, rs_lastModificationYear)
      -> roof         K-means ids 0..3 matched to labels on an interactive map => rs_roof, rs_roofShare, rs_clayRatio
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

Cadaster hooks (not implemented yet): ``footprint_downloaders.register_cadaster``
and ``building_year.register_cadaster_year_provider``.

Output
------

One row per footprint in a single GeoPackage: ``id, geometrySource``, source height
columns, ``height, heightSource, heightColumn, nFloors, nFloorsSource, nFloorsColumn``,
``year, yearSource, rs_firstConstructionYear, rs_lastModificationYear``,
``rs_roof, rs_roofShare, rs_clayRatio`` and footprint attributes. Work files and caches go to
``<out stem>_work/`` (or ``cache_dir``).

EC8 shape columns
-----------------

``EC8_radiusRatio`` is ``r_t / l_s`` (regular when at least 1, as in EN 1998-1) and
``EC8_eccentricityRatio`` is ``e / r_t`` (regular when at most 0.30). They come from the hollow-box
model of ``footprint_attributes`` (version 1.1.1 or later): a slab plus 3 m perimeter walls of the
same thickness. The torsional radius ``r_t`` from the stiffness of the walls (proportional to their
length), and the centre of mass and the radius of gyration ``l_s`` from the slab and the walls. Both
ratios are dimensionless. Older versions used an area-moment proxy whose radius ratio fell with
building size. ``shape.EC8(gdf, ec8_model="legacy")`` reproduces it. See the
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
