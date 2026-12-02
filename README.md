# exposure_database

[![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/GeomaticsCaminosUPM/exposure_database/blob/main/examples/san_francisco_panama.ipynb) [![Docs](https://img.shields.io/badge/docs-GitHub%20Pages-blue)](https://geomaticscaminosupm.github.io/exposure_database/)

One call builds a complete building exposure database for any area of interest
and saves it as a single GeoPackage: footprints, heights, roof material,
construction year and seismic footprint attributes.

## Workflow

```
AOI (fancymaps.select_aoi: file | place | bbox, accepted on a map)
  -> footprints   user file > cadaster > overture > osm > vantor > gba > microsoft (no overlaps, gaps filled)
  -> heights      photo_height > cadaster_height > vantor_height > cadaster_n_floors > survey_height > survey_n_floors > overture_height/n_floors > osm_height/n_floors > gba_height > microsoft_height
                  => height, height_source, n_floors
  -> year         cadaster_year, else remote sensing => first_construction_year, last_modification_year, year
  -> roof         K-means ids 0..3 matched to labels on an interactive map => roof_material
  -> attributes   footprint_attributes shape columns (EC8, GNDTII, position, ...)
  -> exposure.gpkg + thematic 3D/2D map (topics: footprints, height, roof, year, sizes, shape, block position)
```

| Step | Package | Columns |
|---|---|---|
| AOI | [fancymaps](https://github.com/GeomaticsCaminosUPM/fancymaps) `select_aoi` | accepted polygon |
| footprints | [footprint_downloaders](https://github.com/GeomaticsCaminosUPM/footprint_downloaders) | `id, source`, source value columns |
| heights | [building_height](https://github.com/GeomaticsCaminosUPM/building_height) | `height, height_source, n_floors, n_floors_source` |
| year | [building_year](https://github.com/GeomaticsCaminosUPM/building_year) | `first_construction_year, last_modification_year, year, year_source` |
| roof | [roof_material](https://github.com/GeomaticsCaminosUPM/roof_material) | `roof_material` (dark_shadow, metalic, light_concrete, asphalt) |
| attributes | [footprint_attributes](https://github.com/GeomaticsCaminosUPM/footprint_attributes) | EC8, GNDTII, position, bearing, shape indices |

Maps use [fancymaps](https://github.com/GeomaticsCaminosUPM/fancymaps).

## Install

```bash
pip install git+https://github.com/GeomaticsCaminosUPM/exposure_database
# or: uv add git+https://github.com/GeomaticsCaminosUPM/exposure_database
```

Python >= 3.11.

## Usage

The notebook `examples/san_francisco_panama.ipynb` runs the steps one by one with
interactive maps (AOI, roof clusters). Headless: set `FANCYMAPS_AUTO_ACCEPT=1`.

```python
import fancymaps as fm, exposure_database as ed

aoi = fm.select_aoi(bbox=(-79.52, 8.988, -79.493, 9.006))   # or file=... / place="..."
gdf = ed.build(aoi, out="exposure.gpkg")                     # all steps, no questions asked
ed.map(gdf, color_by="height")                               # 3D map, colour-by dropdown
```

```python
ed.build(aoi, footprints="mine.gpkg")                    # own footprints first, gaps filled from downloads
ed.build(aoi, sources=["overture", "osm"])               # priority-ordered download sources
ed.build(aoi, vantor="vantor.gpkg")                      # your own Vantor footprints
ed.build(aoi, floor_height=3.0, height_sources=())      # floor height; skip GBA/Microsoft completion
ed.build(aoi, cluster_labels={0: "asphalt", 1: "metalic", 2: "light_concrete", 3: "dark_shadow"})
ed.build(aoi, roof=False, year=False, attributes=["EC8"])
```

Step by step (what the notebook does): `get_footprints`, `run_height`, `run_year`,
`roof_prepare` -> `roof_match` (map) -> `roof_finish`, `run_attributes`; each
result is joined with `add_columns`.

EC8 columns use the hollow-box model of `footprint_attributes` >= 1.1.1: `EC8_radiusRatio = r_t / l_s` (regular >= 1) and `EC8_eccentricityRatio = e / r_t` (<= 0.30), both dimensionless; see its Formulas page.

Heights: the best available source per building wins (`height_source`); values
below 2 m are invalid; a floor-count column that outranks the best height (e.g. `survey_n_floors` above
`gba_height`) is converted with `floor_height`; `n_floors` comes from
cadaster/survey/overture/osm floors, else `height / floor_height` (2.9 m, or the median
of good-quality data, never GBA/Microsoft, when >= 50 buildings have it). Years: `year` is the more recent of `first_construction_year` and
`last_modification_year`.

Cadaster plug-in (e.g. Spain): `footprint_downloaders.register_cadaster(...)` for
footprints/heights and `building_year.register_cadaster_year_provider(fn)` for years.

```bash
exposure-database aoi.gpkg -o exposure.gpkg --no-year
```

A failing step only emits a warning and the others still run. Work files and
caches go to `<out stem>_work/` (or `cache_dir`).

## Development

```bash
uv sync
uv run pytest
```

`[tool.uv.sources]` points to sibling checkouts (`../footprint_downloaders`, ...)
for local development; pip/Colab installs use the GitHub URLs.

License: EUPL-1.2.
