# Heights and years

## Height priority

Two lists decide the result, **best source first**. Both can be replaced with `height_priority=` and `n_floors_priority=`.

```text
height_priority   = survey_height, survey_nFloors, cadaster_height, photo_height, cadaster_nFloors,
                    overture_height, osm_height, overture_nFloors, osm_nFloors, vantor_height,
                    gem15_height, gba_height, microsoft_height, ghsl_height
n_floors_priority = survey_nFloors, cadaster_nFloors, overture_nFloors, osm_nFloors
```

- A column in `n_floors_priority` **is a count of floors**. A column only in `height_priority` **is a height in metres**. That is how the code knows the unit.
- `height` is the first valid column of `height_priority`. A floor count that ranks there is multiplied by the floor height.
- `nFloors` is the first valid count of `n_floors_priority`, else `round(height / floor height)` (`nFloorsSource = nFloorsColumn = "height"`).
- The floor height is the mean `height / nFloors` of the buildings that have both values in a source of the same rank or better, when they are more than 50. Otherwise it is 3 m. GEM-15, GBA, Microsoft and GHS-BUILT-H heights are never used for it. Pass `floor_height=` to fix it.
- `heightSource` is the source name of the column used (`survey_height` gives `user_survey`).
- `ghsl_height` is GHS-BUILT-H, the average of a cell of about 100 m. It is only used with `height_sources=("gem15", "gba", "microsoft", "ghsl")`.
- Values below 2 m are invalid for a height, and values below 1 are invalid for a count of floors.

The formulas are in [how it works](../theory/index.md#height-and-floors).

```python
ed.run_height(fp, WORK, height_priority=["lidar_height", "pisos_catastro", "survey_height"],
                    n_floors_priority=["pisos_catastro"])
```

The same lists go to `ed.build(..., height_priority=..., n_floors_priority=..., id_column=..., source_names=...)`. Old snake_case names of your own columns are renamed with a warning.

### A surface model of your own

`ed.build(..., dsm="drone_dsm.tif")` measures the heights on your drone or LiDAR surface model with `building_height` and writes them to `photo_height`. Only the cadaster height and a survey rank above it.

### A column with your own prefix { #custom-prefixes }

A `*_height` or `*_nFloors` column that is in neither list, such as `lidar_height`, is your own data. It goes **first**, with one warning that names it. A `*_nFloors` column is a count and a `*_height` column is metres. To choose another rank, list it, as in `height_priority=["cadaster_height", "lidar_height", ...]`. Its source name is `user_survey` unless you map it, as in `source_names={"lidar": "photo"}`.

## Year

`year` and `yearSource` follow three tiers. The first tier that has a value wins for that building:

| Tier | Columns | `yearSource` |
|---|---|---|
| 1 | `survey_year`, `survey_firstConstructionYear`, `survey_lastModificationYear` | `survey` |
| 2 | `cadaster_year`, `cadaster_firstConstructionYear`, `cadaster_lastModificationYear` | `cadaster` |
| 3 | remote sensing: `rs_firstConstructionYear` (WSF Evolution, else GHSL) and `rs_lastModificationYear` (change detection) | `remote_sensing` |

If no tier has a value, `yearSource` is `none`. Remote sensing runs only for buildings without a cadaster or survey year, so `rs_firstConstructionYear` and `rs_lastModificationYear` are empty where a cadaster or survey year decided.

`year` is the more recent of the first construction and the last modification year of the best tier.

The cadaster hooks are not implemented yet. They are `pygeofeatures.buildings` and `building_year.register_cadaster_year_provider`.

```python
ed.build(aoi, year=False)   # no year step
```
