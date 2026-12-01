Installation
============

Python >= 3.11.

.. code-block:: bash

    pip install git+https://github.com/GeomaticsCaminosUPM/exposure_database
    # or with uv
    uv add git+https://github.com/GeomaticsCaminosUPM/exposure_database

Quick start
-----------

.. code-block:: python

    import exposure_database as ed

    gdf = ed.build((-79.52, 8.988, -79.493, 9.006), out="exposure.gpkg")  # bbox, polygon or file
    ed.map(gdf)                                                           # 3D map, colour-by dropdown

.. code-block:: bash

    exposure-database aoi.gpkg -o exposure.gpkg --no-year
    exposure-database --help

Development
-----------

.. code-block:: bash

    uv sync
    uv run pytest

``[tool.uv.sources]`` points to sibling checkouts (``../footprint_downloaders``,
...) for local development; pip and Colab installs use the GitHub URLs.

Build the documentation (requires ``pandoc`` for the notebook page):

.. code-block:: bash

    uv sync --group docs
    uv run sphinx-build -b html docs site
