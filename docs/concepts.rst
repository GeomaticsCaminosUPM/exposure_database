Concepts
========

Workflow
--------

.. code-block:: text

      -> footprints   user file > cadaster > overture > osm > vantor > gba > microsoft (no overlaps, gaps filled)
      -> heights      photo_height > cadaster_height > vantor_height > cadaster_n_floors > survey_height > survey_n_floors > overture_height/n_floors > osm_height/n_floors > gba_height > microsoft_height
                      => height, height_source, n_floors
      -> year         cadaster_year, else remote sensing => first_construction_year, last_modification_year, year
      -> roof         K-means ids 0..3 matched to labels on an interactive map => roof_material
      -> attributes   footprint_attributes shape columns (EC8, GNDTII, position, ...)
      -> exposure.gpkg + thematic 3D/2D map (topics: footprints, height, roof, year, sizes, shape, block position)

Each step is a function (``get_footprints``, ``run_height``, ``run_year``,
``roof_prepare`` / ``roof_match`` / ``roof_finish``, ``run_attributes``) and
``build`` chains them. A failing step only issues a warning.

.. code-block:: python

    ed.build(aoi, footprints="mine.gpkg")              # own footprints first, gaps filled
    ed.build(aoi, sources=["overture", "osm"])         # priority-ordered sources
    ed.build(aoi, floor_height=3.0)                    # n_floors = height / floor_height
    ed.build(aoi, roof=False, year=False)              # switch steps off

Cadaster hooks (not implemented yet): ``footprint_downloaders.register_cadaster``
and ``building_year.register_cadaster_year_provider``.

Output
------

One row per footprint in a single GeoPackage: ``id, geometry_source``, source height
columns, ``height, height_source, height_column, n_floors, n_floors_source, n_floors_column``,
``first_construction_year, last_modification_year, year, year_source``,
``roof_material`` and footprint attributes. Work files and caches go to
``<out stem>_work/`` (or ``cache_dir``).

EC8 shape columns
-----------------

``EC8_radiusRatio`` is ``r_t / l_s`` (regular when at least 1, as in EN 1998-1) and
``EC8_eccentricityRatio`` is ``e / r_t`` (regular when at most 0.30). They come from the hollow-box
model of ``footprint_attributes`` (version 1.1.1 or later): a slab plus 3 m perimeter walls of the
same thickness; the torsional radius ``r_t`` from the stiffness of the walls (proportional to their
length), and the centre of mass and the radius of gyration ``l_s`` from the slab and the walls. Both
ratios are dimensionless. Older versions used an area-moment proxy whose radius ratio fell with
building size; ``shape.EC8(gdf, ec8_model="legacy")`` reproduces it. See the
`Formulas page <https://geomaticscaminosupm.github.io/footprint_attributes/formulas.html>`_.

Naming conventions
------------------

Column names, prefixes (``survey_``, ``cadaster_``, ...), priority lists and ids are described on the
:doc:`naming` page.

Roof cluster labels
-------------------

The unsupervised roof classification yields clusters that must be matched to
labels. In a notebook call ``roof_match(cfg)``: the clusters are drawn on a map
with one dropdown per id (preselected with a brightness guess); confirm, then
``roof_finish``. ``build`` uses ``cluster_labels`` or the guess unless
``interactive=True`` (terminal). Set ``FANCYMAPS_AUTO_ACCEPT=1`` for headless runs.

.. code-block:: python

    ed.build(aoi, cluster_labels={0: "asphalt", 1: "metalic", 2: "light_concrete", 3: "dark_shadow"})
