# Footprints

Footprints come from [pygeofeatures](https://github.com/CityScope/pyGeoFeatures). It reads, merges and matches the sources. Your own layer ranks first. A building belongs to the area of interest when its inner point is in it.

## Source priority

Footprints never overlap. A worse footprint that comes within 5 m of a better one is deleted whole. The better one can lie just outside the area. It is never cropped. The order, **best first**, is:

```text
your own layer > cadaster > overture > osm > vantor > gba > microsoft
```

- `sources=["overture", "osm"]` sets the sources to download and their order.
- **Your own footprints rank first and are used on their own by default**. Nothing is downloaded. To complete them with downloaded data, name the sources and choose `fill_gaps`.
- `fill_gaps="auto"` is the default. Without your footprints it behaves like `True`. With them it adds downloaded footprints only in 250 m cells where the sources show clearly more buildings than your layer. This limit does not apply to a `vantor=` layer.
- `fill_gaps=True` adds lower-ranked footprints wherever they keep 5 m from the accepted ones.
- `fill_gaps=False` keeps only the best layer.
- `vantor=` takes a Vantor file you own. It enables the `vantor` source.
- Overture and OSM also **veto** worse footprints that lie mostly on land they map as non-building (water, park, parking, road, railway ...).

```python
ed.get_footprints(aoi=aoi)                                                    # default order
ed.get_footprints("mine.gpkg")                                                # only yours
ed.get_footprints("mine.gpkg", aoi=aoi, sources=["overture", "osm"])          # yours, then gaps filled
ed.get_footprints("mine.gpkg", aoi=aoi, sources=["overture"], fill_gaps=True) # every free spot
```

## Your layer

Your footprint layer can have an `id` column. Name another column with `id_column="refcat"`. An existing `id` is then kept as `id_original`.

Your ids are kept as strings. Blanks become `user/<row>` and repeated ids get a `_2`, `_3` suffix. Downloaded footprints get `<source>/<number>`. Ids stay unique after merging.

The `geometrySource` column of your layer, or its `source` column, gives the source of each footprint. If the layer has neither, the source is `user_survey`. Pass `user_source=` to rename it. A layer passed as `vantor=` has the source `vantor`.

## Ids and geometry source

| Column | Meaning |
|---|---|
| `id` | unique id of the footprint |
| `geometrySource` | where the footprint comes from: `cadaster`, `overture`, `osm`, `vantor`, `gba`, `microsoft`, or your own source |

Every source with a value for the building adds `<source>_height` and `<source>_nFloors`, also when another source gave the footprint. Cadasters use the prefix `cadaster`. The building of a source matches when it covers at least half of the footprint. `cadaster_year` follows the same rule. `info` is filled only on cadaster footprints.

The names are listed in [naming conventions](naming.md#columns-without-a-prefix).

## Cadaster

The official cadasters are those of `pygeofeatures.buildings` for the country of the area.
