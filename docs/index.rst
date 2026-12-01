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
     - ``id, source, footprint_height, num_floors, building_class``
   * - height
     - `building_height <https://github.com/GeomaticsCaminosUPM/building_height>`_
     - ``height`` (fused estimate), ``height_*``
   * - roof
     - `roof_material <https://github.com/GeomaticsCaminosUPM/roof_material>`_
     - ``roof_*`` (``roof_material``: dark_shadow, metalic, light_concrete, asphalt)
   * - year
     - `building_year <https://github.com/GeomaticsCaminosUPM/building_year>`_
     - ``first_construction_*`` / ``year_*``
   * - attributes
     - `footprint_attributes <https://github.com/GeomaticsCaminosUPM/footprint_attributes>`_
     - EC8, GNDTII, position, bearing, shape indices

Maps use `fancymaps <https://github.com/GeomaticsCaminosUPM/fancymaps>`_.

.. toctree::
   :maxdepth: 2
   :hidden:

   installation
   concepts
   examples
   api/index
   license
   citation
