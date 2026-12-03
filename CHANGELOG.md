# Changelog

## Unreleased (roof indices)

- **Breaking:** the database keeps one roof index, `rs_clayRatio` (median per-pixel SWIR1/SWIR2). Removed `rs_swirAlbedo`, `rs_ndbi`, `rs_ndvi`, `rs_brightness`, `rs_spectralFlatness` and `rs_<band>`: they depend on paint, sun/shade, moisture or nearby vegetation. `roof_finish` drops them even from an older roof_material. The Roof topic raster default is the roof class raster only. The clay-ratio raster is optional.

## Unreleased

- **Breaking: new column naming convention.** camelCase words, `_` only after a prefix, `rs_` for remote sensing: `geometry_source` -> `geometrySource`, `n_floors` -> `nFloors`, `<source>_n_floors` -> `<source>_nFloors`, `height_source` / `n_floors_source` / `year_source` -> `heightSource` / `nFloorsSource` / `yearSource` (and `heightColumn`, `nFloorsColumn`), `first_construction_year` / `last_modification_year` -> `rs_firstConstructionYear` / `rs_lastModificationYear` (remote-sensing values only, the final value is `year`), `first_construction_wsf/ghsl` -> `wsf_` / `ghsl_firstConstructionYear`, `roof_material` -> `rs_roof`, `roof_majority_fraction` -> `rs_roofShare`, `roof_swir_albedo` ... -> `rs_swirAlbedo` ..., `polsby_popper` -> `polsbyPopper`, `size_L1` -> `sizeL1`, `contact_force` -> `contactForce`, `diff_<a>_minus_<b>` -> `diff_overtureHeightMinusGbaHeight`. The full table is on the Naming conventions page.
- `docs/naming.rst` is the single complete convention page: rules, prefixes, footprint source priority (and how to change it), height and floor priority lists, custom prefixes, year tiers, old names.
- The **Column reference** page moved under *Naming conventions* in the sidebar. It finds a column by its old name too. `exposure_database.columns` gains `legacy_to_new` and `describe()` resolves old names (result has `renamed_to`). New `NTC23_heightSlenderness` columns catalogued.
- New docs page **Column reference**: searchable, clickable list of every column with its meaning, possible values, origin and the packages that generate it. Data in `exposure_database.columns` (`CATALOG`, `describe`, `columns_table`). `docs/build_column_reference.py` regenerates `columns.json` on every docs build.

- BREAKING: `source` is now `geometry_source` (your layer: its own `geometry_source`/`source` values, else `user_survey`, `user_source=` renames it, `vantor=` is `vantor`). `height_source` / `n_floors_source` now hold the source NAME (`photo`, `cadaster`, `vantor`, `user_survey`, `overture`, `osm`, `gba`, `microsoft`, `height` for derived counts, `source_names=` names your own prefixes) and the new `height_column` / `n_floors_column` hold the column.

- New docs page **Naming conventions** (`docs/naming.rst`, top-level in the sidebar) and a `## Naming conventions` cell in the example notebook: source prefixes (`survey_`, `cadaster_`, `photo_`, `vantor_`, `overture_`, `osm_`, `gba_`, `microsoft_`), quantities (`_height`, `_n_floors`, `_year`), result columns, priority lists and ids.

- `ed.build` / `ed.run_height` take `height_priority` and `n_floors_priority`. `ed.get_footprints` / `ed.build` take `id_column`. Only repeated ids are suffixed (the old code renamed every id when one repeated). Naming convention documented.

- Example notebook: the first code cell after the install defines `OUTPUT = Path("output")` and every file the notebook writes (`work/`, `exposure.gpkg`, `exposure_map.html`) goes below it, so a new project only needs that one name changed. No hard-coded output paths or city names in file names.
- Documents the EC8 radius and eccentricity ratios of `footprint_attributes` 1.1.1 (perimeter-wall
  stiffness, mass of slab + walls). `EC8_radiusRatio` is regular when >= 1. Re-run `run_attributes` to refresh them.
- Thematic final map (`ed.map(gdf, work=WORK)`): Topic dropdown with Footprints, Height (3D, GBA/consolidated
  height rasters, DTM, differences between height sources), Roof (roof class raster), Year (first
  construction / last modification rasters, per-source years and differences), Building sizes (2D arrows
  L1, L2, a, b, c), Shape (3D, EC8 / GNDT-II / ASCE 7 / NTC 23 / CSCR 2010) and Block position (2D contact-force
  arrows). A click shows the topic's columns. Every other column sits behind an "All columns" expander.
- `run_attributes` also writes `size_*` and `contact_resultant*` columns and the ASCE7, NTC23, CSCR2010,
  slenderness and inertia_circle_ratio shape columns. `run_year` keeps the WSF/GHSL per-source years.
- New: `exposure_database.thematic` (`derive_columns`, `size_attributes`, `force_attributes`,
  `thematic_rasters`, `thematic_topics`). The 4 m orthophoto / Sentinel-2 map layers were removed (use the
  satellite basemaps).

- Full workflow: AOI -> footprints (user file + prioritized sources, no overlaps) -> heights
  (`height`, `n_floors`) -> year -> roof (interactive cluster map) -> attributes -> gpkg -> 3D map.
- New step functions: `run_height`, `run_year`, `roof_prepare`, `roof_match`, `roof_finish`,
  `run_attributes`, `add_columns`. `build` gained `vantor`, `fill_gaps`, `column_map`,
  `floor_height`, `height_sources`, `use_cadaster_year`.
- `run_attributes` repairs geometries after projecting to UTM and tolerates buildings without height (median used only for the position step, with a warning).
- Rewrote the example notebook. It runs headless with `FANCYMAPS_AUTO_ACCEPT=1`.

## 0.1.0

- Initial release.
