exposure_database
=================

|colab|

**A complete building exposure database from an area of interest in one
call: footprints, height, roof material, construction year and seismic
footprint attributes, saved as a single GeoPackage.**

.. |colab| image:: https://colab.research.google.com/assets/colab-badge.svg
   :target: https://colab.research.google.com/github/GeomaticsCaminosUPM/exposure_database/blob/main/examples/san_francisco_panama.ipynb

.. list-table::
   :header-rows: 1
   :widths: 15 30 55

   * - Module
     - Package
     - Columns
   * - footprints
     - `footprint_downloaders <https://github.com/GeomaticsCaminosUPM/footprint_downloaders>`_
     - ``id``, ``geometrySource`` and the per-source ``<source>_height`` / ``<source>_nFloors`` (see :doc:`naming`)
   * - height
     - `building_height <https://github.com/GeomaticsCaminosUPM/building_height>`_
     - ``height``, ``heightSource``, ``heightColumn``, ``nFloors``, ``nFloorsSource``, ``nFloorsColumn``
   * - roof
     - `roof_material <https://github.com/GeomaticsCaminosUPM/roof_material>`_
     - ``rs_roof`` (dark_shadow, metalic, light_concrete, asphalt), ``rs_roofShare``, ``rs_clayRatio``, ``rs_ndbi``, ``rs_spectralFlatness``
   * - year
     - `building_year <https://github.com/GeomaticsCaminosUPM/building_year>`_
     - ``year``, ``yearSource``, ``rs_firstConstructionYear``, ``rs_lastModificationYear``
   * - structural system (optional)
     - ``exposure_database.structural_systems``
     - ``structuralSystemDetail``, ``structuralSystem``, ``structuralSystemSource``, ``structuralSystemDistribution`` (see :doc:`structural_systems`)
   * - quality (optional)
     - ``building_year.code_quality`` and your polygons
     - ``codeQuality``, ``constructionQuality``
   * - attributes
     - `footprint_attributes <https://github.com/GeomaticsCaminosUPM/footprint_attributes>`_
     - EC8, GNDTII, position, bearing, shape indices

Maps use `fancymaps <https://github.com/GeomaticsCaminosUPM/fancymaps>`_.

.. toctree::
   :maxdepth: 2
   :hidden:

   installation
   concepts
   naming
   structural_systems
   examples
   api/index
   license
   citation
