# exposure_database

[![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/GeomaticsCaminosUPM/exposure_database/blob/main/examples/san_francisco_panama/san_francisco_panama.ipynb) [![Docs](https://img.shields.io/badge/docs-GitHub%20Pages-blue)](https://geomaticscaminosupm.github.io/exposure_database/)

One call builds a complete building exposure database for any area of interest
and saves it as a single GeoPackage: footprints, heights, roof material,
construction year and seismic footprint attributes.

## Workflow

```
AOI (fancymaps.AreaPicker: file | place | bbox, checked on a map)
  -> footprints   your layer > cadaster > overture > osm > vantor > gba > microsoft (no overlaps)
  -> heights      survey_height > survey_nFloors > cadaster_height > photo_height > cadaster_nFloors > overture_height > osm_height > overture_nFloors > osm_nFloors > vantor_height > gem15_height > gba_height > microsoft_height > ghsl_height
                  => height, heightSource, nFloors
  -> year         survey > cadaster > remote sensing => year, yearSource (+ rs_firstConstructionYear, rs_lastModificationYear)
  -> structural system  optional: survey > cadaster > ml => structuralSystemDetail, structuralSystem (group), structuralSystemSource, structuralSystemDistribution (fixed list)
  -> quality      optional: codeQuality (year + year table), constructionQuality (your polygons)
  -> roof         K-means ids 0..3 matched to labels on an interactive map => rs_roof, rs_roofShare, rs_clayRatio, rs_ndbi, rs_spectralFlatness
  -> attributes   footprint_attributes shape columns (EC8, GNDTII, position, ...)
  -> exposure.gpkg + thematic 3D/2D map (topics: footprints, height, roof, year, sizes, shape, block position)
```

| Step | Package | Columns |
|---|---|---|
| AOI | [fancymaps](https://github.com/CityScope/fancymaps) `AreaPicker` | accepted polygon |
| footprints | `exposure_database.footprints` and [pygeofeatures](https://github.com/CityScope/pyGeoFeatures) | `id, geometrySource`, source value columns |
| heights | [building_height](https://github.com/GeomaticsCaminosUPM/building_height) | `height, heightSource, heightColumn, nFloors, nFloorsSource, nFloorsColumn` |
| year | [building_year](https://github.com/GeomaticsCaminosUPM/building_year) | `year, yearSource, rs_firstConstructionYear, rs_lastModificationYear` |
| structural system (optional) | `exposure_database.structural_systems` | `structuralSystemDetail` (specific code), `structuralSystem` (broad group), `structuralSystemSource`, `structuralSystemDistribution` (a dict of probabilities, stored as JSON text in files). Inputs `survey_structuralSystem` and `cadaster_structuralSystem` (GEM format) use the fixed list, see the docs page Structural systems. `M` is a coarse class, a specific class is better. The survey comes first, it is checked in the field. An ml prediction is optional (`structural_system_ml=`). `I` (informal building) is a package extension, not a GEM class, and never combines. `label_map=` maps legacy labels such as `{"M": "MRC"}` without a warning. Unknown values are logged and treated as missing. The row falls back to the next source. |
| quality (optional) | `building_year.code_quality` and your polygons | `codeQuality` (`pre-code`, `low-code`, `medium-code`, `high-code`), `constructionQuality` (`poor`, `medium`, `good`, `very good`, default `good`), `constructionQualitySource` (`user`, `default`) |
| roof | [roof_material](https://github.com/GeomaticsCaminosUPM/roof_material) | `rs_roof` (dark_shadow, metalic, light_concrete, asphalt), `rs_roofShare`, `rs_clayRatio` (SWIR1/SWIR2), `rs_ndbi` ((SWIR1 - NIR)/(SWIR1 + NIR)), `rs_spectralFlatness` (spread of the band reflectances over their mean). The three do not follow brightness. Albedo, NDVI, brightness and single bands are opt-in with `columns` |
| attributes | [footprint_attributes](https://github.com/GeomaticsCaminosUPM/footprint_attributes) | EC8, GNDTII, ASCE7, NTC23, CSCR2010, `polsbyPopper`, `blockPosition`, `sizeL1` ... |

Maps use [fancymaps](https://github.com/CityScope/fancymaps).

## Install

```bash
pip install git+https://github.com/GeomaticsCaminosUPM/exposure_database
# or: uv add git+https://github.com/GeomaticsCaminosUPM/exposure_database
```

Python >= 3.11.

## Usage

The notebook `examples/san_francisco_panama/san_francisco_panama.ipynb` runs the steps one by one with
interactive maps (AOI, roof clusters). Headless: set `FANCYMAPS_AUTO_ACCEPT=1`.

```python
import fancymaps as fm, exposure_database as ed

aoi = fm.AreaPicker.choose(bbox=(-79.52, 8.988, -79.493, 9.006))   # or file=... / place="..."
gdf = ed.build(aoi, out="exposure.gpkg")                     # all steps, no questions asked
ed.map(gdf, color_by="height").save("map.html")              # 3D map, colour-by dropdown
```

```python
ed.build(aoi, footprints="mine.gpkg")                    # only your footprints (nothing is downloaded)
ed.build(aoi, footprints="mine.gpkg", sources=["overture", "osm"])   # yours first, gaps filled from downloads
ed.build(aoi, sources=["overture", "osm"])               # priority-ordered download sources
ed.build(aoi, vantor="vantor.gpkg")                      # your own Vantor footprints
ed.build(aoi, floor_height=3.0, height_sources=())      # floor height; skip GEM-15, GBA and Microsoft completion
ed.build(aoi, cluster_labels={0: "asphalt", 1: "metalic", 2: "light_concrete", 3: "dark_shadow"})
ed.build(aoi, roof=False, year=False, attributes=["EC8"])
```

Step by step (what the notebook does): `get_footprints`, `run_height`, `run_year`, `run_structural_system`,
`roof_prepare` -> `roof_match` (map) -> `roof_finish`, `run_attributes`. Each
result is joined with `add_columns`.

EC8 columns use the hollow-box model of `footprint_attributes` >= 1.1.1: `EC8_radiusRatio = r_t / l_s` (regular >= 1) and `EC8_eccentricityRatio = e / r_t` (<= 0.30), both dimensionless. See its Formulas page.

Heights: the best available source per building wins (`heightSource`). Values below 2 m are invalid.
A floor-count column that outranks the best height is converted with the floor height. `nFloors` comes from the
trusted counts (survey, cadaster, Overture, OSM), else `height / floor height` (the mean of the buildings with
both values in good sources when they are more than 50, else 3 m). Quality is optional: `ed.build(aoi, country="costa_rica")` adds `codeQuality` from `year` (defaults for Costa Rica, Dominican Republic and Guatemala, `code_years={"low-code": 1970, ...}` for your own years or other countries, empty without a table). `constructionQuality` comes from `construction_polygons=` (lowest quality wins where they overlap). Buildings without information get `good` and `constructionQualitySource` is `default` (`quality_kwargs={"default_construction_quality": None}` keeps them empty). Years: `year` is the more recent of the first construction and the last modification year of the best
tier (survey > cadaster > remote sensing, `yearSource`).

## Naming conventions

Words are camelCase and an underscore only separates a prefix (`rs_` remote sensing, `survey_`, `cadaster_`,
`photo_`, `vantor_`, `overture_`, `osm_`, `gba_`, `microsoft_`, `wsf_`, `ghsl_`, a norm such as `EC8_`) from the
quantity: `survey_nFloors`, `gba_height`, `rs_roof`, `EC8_radiusRatio`. Final values have no prefix (`height`,
`nFloors`, `year`, `geometrySource`).

- [Naming conventions](https://geomaticscaminosupm.github.io/exposure_database/guide/naming/): the full rules, the footprint source priority,
  the height and floor priority lists, how a column with your own prefix (`lidar_height`) is handled, the year tiers and the old-name table.
- [Column reference](https://geomaticscaminosupm.github.io/exposure_database/guide/columns/): every column with its values and origin
  (under Naming conventions in the docs).

Both priority lists can be replaced:

```python
ed.run_height(fp, WORK, height_priority=["lidar_height", "pisos_catastro", "survey_height"],
                    n_floors_priority=["pisos_catastro"])
```

The same lists go to `ed.build(..., height_priority=..., n_floors_priority=..., id_column=..., source_names=...)`. Old
snake_case names of your own columns are renamed with a warning.

Official cadasters are those of `pygeofeatures.buildings` for the country of the area. Use
`building_year.register_cadaster_year_provider(fn)` for years.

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

`[tool.uv.sources]` points to sibling checkouts (`../footprint_attributes`, ...)
for local development. Pip/Colab installs use the GitHub URLs.

License: EUPL-1.2.
