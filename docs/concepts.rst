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

One row per footprint in a single GeoPackage: ``id, source``, source height
columns, ``height, height_source, n_floors, n_floors_source``,
``first_construction_year, last_modification_year, year, year_source``,
``roof_material`` and footprint attributes. Work files and caches go to
``<out stem>_work/`` (or ``cache_dir``).

Roof cluster labels
-------------------

The unsupervised roof classification yields clusters that must be matched to
labels. In a notebook call ``roof_match(cfg)``: the clusters are drawn on a map
with one dropdown per id (preselected with a brightness guess); confirm, then
``roof_finish``. ``build`` uses ``cluster_labels`` or the guess unless
``interactive=True`` (terminal). Set ``FANCYMAPS_AUTO_ACCEPT=1`` for headless runs.

.. code-block:: python

    ed.build(aoi, cluster_labels={0: "asphalt", 1: "metalic", 2: "light_concrete", 3: "dark_shadow"})
