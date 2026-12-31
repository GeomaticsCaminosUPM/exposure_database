# Quickstart

```python
import exposure_database as ed

gdf = ed.build((-79.52, 8.988, -79.493, 9.006), out="exposure.gpkg")  # bbox, polygon or file
ed.map(gdf)                                                           # 3D map, colour-by dropdown
```

From the terminal:

```bash
exposure-database aoi.gpkg -o exposure.gpkg --no-year
exposure-database --help
```

The notebook [San Francisco, Panama City](../examples/san_francisco_panama.ipynb) runs the same steps one by one, with the interactive maps.
