# Build a database

## Workflow

```text
  -> footprints   your layer > cadaster > overture > osm > vantor > gba > microsoft (no overlaps)
  -> heights      survey_height > survey_nFloors > cadaster_height > photo_height > cadaster_nFloors > overture_height > osm_height > overture_nFloors > osm_nFloors > vantor_height > gem15_height > gba_height > microsoft_height > ghsl_height
                  => height, heightSource, nFloors
  -> year         survey > cadaster > remote sensing => year, yearSource (+ rs_firstConstructionYear, rs_lastModificationYear)
  -> structural system  optional: survey > cadaster > ml => structuralSystemDetail, structuralSystem, structuralSystemSource, structuralSystemDistribution
  -> quality      optional: codeQuality from year + year table, constructionQuality from your polygons
  -> roof         K-means ids 0..3 matched to labels on an interactive map => rs_roof, rs_roofShare, rs_clayRatio, rs_ndbi, rs_spectralFlatness
  -> attributes   footprint_attributes shape columns (EC8, GNDTII, position, ...)
  -> exposure.gpkg + thematic 3D/2D map (topics: footprints, height, roof, year, sizes, shape, block position)
```

Each step is a function (`get_footprints`, `run_height`, `run_year`, `run_structural_system`, `roof_prepare` / `roof_match` / `roof_finish`, `run_attributes`) and `build` chains them. A failing step only issues a warning.

The steps and their order are in the [how it works](../theory/index.md#the-order-of-the-steps) page. The package does not change the footprint geometry after the footprint step.

## Build in one call

```python
import exposure_database as ed

ed.build(aoi, footprints="mine.gpkg")                              # only your footprints, nothing is downloaded
ed.build(aoi, footprints="mine.gpkg", sources=["overture", "osm"]) # yours first, gaps filled
ed.build(aoi, sources=["overture", "osm"])                         # priority-ordered sources
ed.build(aoi, floor_height=3.0)                                    # nFloors = height / floor_height
ed.build(aoi, roof=False, year=False)                              # switch steps off
```

Further options:

| Option | Effect |
|---|---|
| `footprints=` | your layer. It ranks first |
| `sources=` | the download sources and their order |
| `vantor=` | a Vantor file you own. It enables the `vantor` source |
| `floor_height=` | fixed floor height in metres |
| `height_priority=`, `n_floors_priority=` | replace the priority lists, see [heights and years](heights-years.md) |
| `cluster_labels=` | roof labels, so that no map is shown |
| `country=`, `code_years=`, `construction_polygons=` | quality, see [construction quality](quality.md) |
| `structural_system_ml=` | ml prediction for structural systems, see [structural systems](structural-systems.md) |
| `roof=False`, `year=False`, `attributes=[...]` | switch steps on or off, or choose the attribute codes |

Step by step, the same functions run one after the other: `get_footprints`, `run_height`, `run_year`, `run_structural_system`, `roof_prepare` then `roof_match` (a map) then `roof_finish`, and `run_attributes`. Each result is joined with `add_columns`.

## Output

One row per footprint in a single GeoPackage: `id, geometrySource`, source height columns, `height, heightSource, heightColumn, nFloors, nFloorsSource, nFloorsColumn`, `year, yearSource, rs_firstConstructionYear, rs_lastModificationYear`, `structuralSystemDetail, structuralSystem, structuralSystemSource, structuralSystemDistribution` (optional), `codeQuality, constructionQuality` (optional), `rs_roof, rs_roofShare, rs_clayRatio, rs_ndbi, rs_spectralFlatness` and footprint attributes. Work files and caches go to `<out stem>_work/` (or `cache_dir`).

The `save` function writes the GeoPackage. A failing step does not stop the others, so check the warnings in the log.

## Files and folders

The first cell of the example notebook sets `OUTPUT = Path("output")`. Everything is written below it, including `work/` (downloads and caches), `exposure.gpkg` (layer `exposure`) and `exposure_map.html`. Change that one name to start another project.

## Command line

```bash
exposure-database aoi.gpkg -o exposure.gpkg --no-year
```

The `--no-year` flag skips the year step. Run `exposure-database --help` for all options.
