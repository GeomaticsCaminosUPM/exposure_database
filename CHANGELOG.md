# Changelog

## Unreleased

- Documents the EC8 radius and eccentricity ratios of `footprint_attributes` 1.1.1 (perimeter-wall
  stiffness, mass of slab + walls); `EC8_radiusRatio` is regular when >= 1. Re-run `run_attributes` to refresh them.
- Thematic final map (`ed.map(gdf, work=WORK)`): Topic dropdown with Footprints, Height (3D, GBA/consolidated
  height rasters, DTM, differences between height sources), Roof (roof class raster), Year (first
  construction / last modification rasters, per-source years and differences), Building sizes (2D arrows
  L1, L2, a, b, c), Shape (3D, EC8 / GNDT-II / ASCE 7 / NTC 23 / CSCR 2010) and Block position (2D contact-force
  arrows). A click shows the topic's columns; every other column sits behind an "All columns" expander.
- `run_attributes` also writes `size_*` and `contact_resultant*` columns and the ASCE7, NTC23, CSCR2010,
  slenderness and inertia_circle_ratio shape columns; `run_year` keeps the WSF/GHSL per-source years.
- New: `exposure_database.thematic` (`derive_columns`, `size_attributes`, `force_attributes`,
  `thematic_rasters`, `thematic_topics`). The 4 m orthophoto / Sentinel-2 map layers were removed (use the
  satellite basemaps).

- Full workflow: AOI -> footprints (user file + prioritized sources, no overlaps) -> heights
  (`height`, `n_floors`) -> year -> roof (interactive cluster map) -> attributes -> gpkg -> 3D map.
- New step functions: `run_height`, `run_year`, `roof_prepare`, `roof_match`, `roof_finish`,
  `run_attributes`, `add_columns`; `build` gained `vantor`, `fill_gaps`, `column_map`,
  `floor_height`, `height_sources`, `use_cadaster_year`.
- `run_attributes` repairs geometries after projecting to UTM and tolerates buildings without height (median used only for the position step, with a warning).
- Rewrote the example notebook; it runs headless with `FANCYMAPS_AUTO_ACCEPT=1`.

## 0.1.0

- Initial release.
