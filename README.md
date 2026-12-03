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
| footprints | [footprint_downloaders](https://github.com/GeomaticsCaminosUPM/footprint_downloaders) | `id, geometry_source`, source value columns |
| heights | [building_height](https://github.com/GeomaticsCaminosUPM/building_height) | `height, height_source, height_column, n_floors, n_floors_source, n_floors_column` |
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

## Naming conventions

Full page: [Naming conventions](https://geomaticscaminosupm.github.io/exposure_database/naming.html).
Every column with its values and origin: [Column reference](https://geomaticscaminosupm.github.io/exposure_database/column_reference.html).

Source columns are named `<source>_<quantity>`:

| Prefix | Where the value comes from |
|---|---|
| `survey_` | your own **field survey** |
| `cadaster_` | the **cadaster** / land registry |
| `photo_` | photogrammetry: drone or aerial photos, point clouds, lidar (old name `drone_`) |
| `vantor_` | Vantor (you provide the footprints or heights) |
| `overture_`, `osm_`, `gba_`, `microsoft_` | open datasets that are downloaded |

| Suffix | Meaning |
|---|---|
| `_height` | height in metres (values below 2 m are invalid) |
| `_n_floors` | count of floors (values below 1 are invalid) |
| `_year`, `_first_construction_year`, `_last_modification_year` | years |

Examples: `survey_height`, `survey_n_floors`, `cadaster_n_floors`, `cadaster_year`, `photo_height`. Old names
are renamed with a warning (`drone_height` to `photo_height`, `catastro_*` and `cadastre_*` to `cadaster_*`);
ambiguous ones such as `height` or `num_floors` are never guessed: map them, for example
`column_map={"height": "survey_height"}`.

**Two priority lists, best source first, both configurable.** The defaults are

```
height_priority   = photo_height, cadaster_height, vantor_height, cadaster_n_floors, survey_height, survey_n_floors,
                    overture_height, overture_n_floors, osm_height, osm_n_floors, gba_height, microsoft_height
n_floors_priority = cadaster_n_floors, survey_n_floors, overture_n_floors, osm_n_floors
```

- A column listed in `n_floors_priority` **is a count of floors**. A column listed only in `height_priority` **is a
  height in metres**.
- `height` is the first valid column of `height_priority`; a floor count that ranks there is multiplied by the
  floor height. `height_source` is the source name (`photo`, `cadaster`, `vantor`, `user_survey`, `overture`, `osm`, `gba`,
  `microsoft`; unknown prefixes are `user_survey`, or pass `source_names=`) and `height_column` the column used.
- `n_floors` is the first valid count of `n_floors_priority`; if there is none it is `round(height / floor height)`
  and `n_floors_source` / `n_floors_column` are `height`.
- The floor height is 2.9 m, or the median `height / n_floors` of the buildings that have a reliable count and a
  reliable height (at least 50 of them; never GBA, Microsoft, Overture or OSM). The reliable columns are
  `good_n_floors` (default `cadaster_n_floors`, `survey_n_floors`) and `good_heights` (default `photo_height`,
  `cadaster_height`, `vantor_height`, `survey_height`).

Use your own columns or order by passing the lists:

```python
ed.run_height(fp, WORK, height_priority=["lidar_height", "pisos_catastro", "survey_height"],
                    n_floors_priority=["pisos_catastro"],
                    good_heights=["lidar_height", "survey_height"], good_n_floors=["pisos_catastro"])
```

**Ids.** A footprint layer you provide can have an `id` column (or name it with `id_column="refcat"`). Your ids
are kept as strings; blanks become `user/<row>` and repeated ids get a `_2`, `_3` suffix. Downloaded footprints
get `<source>/<number>`.

The same lists go to `ed.build(..., height_priority=..., n_floors_priority=..., id_column=...)`.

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
