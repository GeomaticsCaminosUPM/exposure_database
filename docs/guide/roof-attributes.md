# Roof and attributes

## Roof material

The roof stage clusters remote sensing pixel features of the building roofs with K-means into 4 clusters. You match each cluster to a label (`dark_shadow`, `metalic`, `light_concrete`, `asphalt`) on a map. By default the match is a guess from the brightness of the cluster. A label is not a measured material. It is a spectral class. The formulas are in [how it works](../theory/index.md#roof-material).

The columns kept in the database are `rs_roof`, `rs_roofShare`, `rs_clayRatio`, `rs_ndbi` and `rs_spectralFlatness`. The `rs_roof...` columns that only serve the clustering (`rs_roofMajorityCluster`, `rs_roofClusterDistanceMean`, `rs_roofClassificationStatus` ...) stay in `roof_material`. `roof_finish(..., keep_internal=True)` returns all of them.

### Roof cluster labels

The unsupervised roof classification yields clusters that must be matched to labels. In a notebook call `roof_match(cfg)`. The clusters are drawn on a map with one dropdown per id (preselected with a brightness guess). Confirm, then `roof_finish`. `build` uses `cluster_labels` or the guess unless `interactive=True` (terminal). Set `FANCYMAPS_AUTO_ACCEPT=1` for headless runs.

```python
ed.build(aoi, cluster_labels={0: "asphalt", 1: "metalic", 2: "light_concrete", 3: "dark_shadow"})
```

## Footprint attributes

`run_attributes` calls `footprint_attributes` on footprints projected to a local UTM zone. Each footprint is repaired and reduced to its largest polygon. The columns are the plan irregularity indices of five seismic codes, the block position and the bearing. Their formulas are in the [footprint_attributes documentation](https://geomaticscaminosupm.github.io/footprint_attributes/formulas.html).

The attribute codes are `EC8`, `GNDTII`, `ASCE7`, `NTC23` and `CSCR2010`. The column names are described in [naming conventions](naming.md#prefixes).

### EC8 shape columns

`EC8_radiusRatio` is `r_t / l_s` (regular when at least 1, as in EN 1998-1) and `EC8_eccentricityRatio` is `e / r_t` (regular when at most 0.30). They come from the hollow-box model of `footprint_attributes`, which is a slab plus 3 m perimeter walls of the same thickness. The torsional radius `r_t` comes from the stiffness of the walls (proportional to their length), and the centre of mass and the radius of gyration `l_s` come from the slab and the walls. Both ratios are dimensionless. The formulas are in [how it works](../theory/index.md#ec8-shape-columns).

`shape.EC8(gdf, ec8_model="legacy")` uses an area-moment proxy whose radius ratio falls with building size instead.
