window.COLUMN_DATA = {
 "groups": [
  "Footprints",
  "Height",
  "Year",
  "Roof",
  "Shape",
  "Position",
  "Sizes",
  "Derived",
  "Map-only"
 ],
 "entries": [
  {
   "name": "id",
   "pattern": null,
   "group": "Footprints",
   "dtype": "string",
   "unit": "",
   "range": "",
   "description": "Unique identifier of the building footprint. It is the key that joins the results of every step.",
   "values": [],
   "produced_by": "footprint_downloaders.download_footprints / load_user_footprints (exposure_database.get_footprints)",
   "also_produced_by": [],
   "derived_from": [],
   "legacy_names": [],
   "notes": "Your own ids are kept as strings (`id_column=` names the column when it is not `id`; the old `id` is then kept as `id_original`). Blank ids become `user/<row>` and repeated ids get a `_2`, `_3` suffix. Downloaded footprints get `<source>/<number>`. Ids stay unique after merging.",
   "example": "overture/1204, user/7, 28001_2",
   "members": []
  },
  {
   "name": "id_original",
   "pattern": null,
   "group": "Footprints",
   "dtype": "string",
   "unit": "",
   "range": "",
   "description": "The `id` column of your own layer when you named a different column with `id_column=` (the chosen column becomes `id`).",
   "values": [],
   "produced_by": "footprint_downloaders.load_user_footprints",
   "also_produced_by": [],
   "derived_from": [
    "id"
   ],
   "legacy_names": [],
   "notes": "",
   "example": "0345101VK3704F",
   "members": []
  },
  {
   "name": "geometry_source",
   "pattern": null,
   "group": "Footprints",
   "dtype": "string",
   "unit": "",
   "range": "",
   "description": "Where the footprint polygon of this building comes from.",
   "values": [
    {
     "value": "cadaster",
     "meaning": "downloaded from the cadaster"
    },
    {
     "value": "overture",
     "meaning": "downloaded from Overture Maps"
    },
    {
     "value": "osm",
     "meaning": "downloaded from OpenStreetMap (the regional file, not the Overpass API)"
    },
    {
     "value": "vantor",
     "meaning": "your Vantor layer (`vantor=` argument)"
    },
    {
     "value": "gba",
     "meaning": "downloaded from the Global Building Atlas"
    },
    {
     "value": "microsoft",
     "meaning": "downloaded from the Microsoft building footprints"
    },
    {
     "value": "user_survey",
     "meaning": "your own layer that has no source column of its own"
    },
    {
     "value": "(your own values)",
     "meaning": "if your layer has a `geometry_source` (or old `source`) column its values are kept, so a layer can mix several sources"
    }
   ],
   "produced_by": "footprint_downloaders.download_footprints / load_user_footprints (schema.standardize)",
   "also_produced_by": [],
   "derived_from": [],
   "legacy_names": [
    "source"
   ],
   "notes": "Footprints are merged without overlaps in the priority order of `sources`; your own layer ranks above every download. The old column `source` held `user` for your own footprints.",
   "example": "overture",
   "members": []
  },
  {
   "name": "geometry",
   "pattern": null,
   "group": "Footprints",
   "dtype": "geometry",
   "unit": "EPSG:4326",
   "range": "",
   "description": "Footprint polygon (EPSG:4326, no overlaps; the GeoPackage can be written in another CRS with `crs=`).",
   "values": [],
   "produced_by": "footprint_downloaders.download_footprints / load_user_footprints",
   "also_produced_by": [],
   "derived_from": [],
   "legacy_names": [],
   "notes": "",
   "example": "POLYGON ((-79.53 8.98, ...))",
   "members": []
  },
  {
   "name": null,
   "pattern": "<source>_height",
   "group": "Height",
   "dtype": "float",
   "unit": "m",
   "range": "2 m or more (smaller values are invalid)",
   "description": "Height of the building given by one source. Every source keeps its own column so that sources can be compared; `height` is chosen among them.",
   "values": [],
   "produced_by": "footprint_downloaders (value columns of the footprints: schema.standardize, load_user_footprints)",
   "also_produced_by": [
    "building_height.complete_heights (adds `gba_height` and `microsoft_height` for buildings that lack a better height)",
    "exposure_database.run_height (calls building_height)"
   ],
   "derived_from": [],
   "legacy_names": [
    "drone_height, pointcloud_height, lidar_height -> photo_height",
    "catastro_height, cadastre_height, cadastral_height -> cadaster_height",
    "field_height -> survey_height"
   ],
   "notes": "Prefixes: `photo` (photogrammetry), `cadaster`, `vantor`, `survey` (field survey), `overture`, `osm`, `gba`, `microsoft`. A prefix of your own (`lidar_height`) works too once it is in a priority list. The bare names `height` and `num_floors` are ambiguous and are never guessed: use `column_map={'height': 'survey_height'}`. Default `height_priority`: photo_height, cadaster_height, vantor_height, cadaster_n_floors, survey_height, survey_n_floors, overture_height, overture_n_floors, osm_height, osm_n_floors, gba_height, microsoft_height.",
   "example": "gba_height = 11.4",
   "members": [
    "photo_height",
    "cadaster_height",
    "vantor_height",
    "survey_height",
    "overture_height",
    "osm_height",
    "gba_height",
    "microsoft_height"
   ]
  },
  {
   "name": null,
   "pattern": "<source>_n_floors",
   "group": "Height",
   "dtype": "float",
   "unit": "floors",
   "range": "1 or more (smaller values are invalid)",
   "description": "Count of floors given by one source.",
   "values": [],
   "produced_by": "footprint_downloaders (value columns of the footprints)",
   "also_produced_by": [
    "exposure_database.run_height / building_height.normalize_height_columns (renames legacy names)"
   ],
   "derived_from": [],
   "legacy_names": [
    "overture_num_floors -> overture_n_floors",
    "osm_levels -> osm_n_floors",
    "catastro_n_floors, cadastre_n_floors, cadastral_n_floors -> cadaster_n_floors",
    "field_n_floors -> survey_n_floors"
   ],
   "notes": "A column listed in `n_floors_priority` is a count of floors, not metres. Default `n_floors_priority`: cadaster_n_floors, survey_n_floors, overture_n_floors, osm_n_floors.",
   "example": "survey_n_floors = 4",
   "members": [
    "cadaster_n_floors",
    "survey_n_floors",
    "overture_n_floors",
    "osm_n_floors"
   ]
  },
  {
   "name": "height",
   "pattern": null,
   "group": "Height",
   "dtype": "float",
   "unit": "m",
   "range": "2 m or more",
   "description": "Final height of the building: the first valid column of `height_priority`. A floor count that ranks there is multiplied by the floor height.",
   "values": [],
   "produced_by": "building_height.consolidate_heights",
   "also_produced_by": [
    "exposure_database.run_height (wraps it)"
   ],
   "derived_from": [
    "<source>_height",
    "<source>_n_floors"
   ],
   "legacy_names": [],
   "notes": "The floor height is 2.9 m, or the median `height / n_floors` of at least 50 buildings with a reliable floor count and a reliable height (`good_n_floors`, `good_heights`). The value used is in `gdf.attrs['floor_height']` (with `floor_height_source` = user, median or default, and `floor_height_n`).",
   "example": "9.6",
   "members": []
  },
  {
   "name": "height_source",
   "pattern": null,
   "group": "Height",
   "dtype": "string",
   "unit": "",
   "range": "",
   "description": "NAME of the source that gave `height`.",
   "values": [
    {
     "value": "photo",
     "meaning": "photogrammetry: drone or aerial photos, DSM, point cloud, lidar (columns `photo_*`)"
    },
    {
     "value": "cadaster",
     "meaning": "the cadaster / land registry (columns `cadaster_*`)"
    },
    {
     "value": "vantor",
     "meaning": "Vantor data that you provide (columns `vantor_*`)"
    },
    {
     "value": "user_survey",
     "meaning": "your own field survey (`survey_*`) or any column with a prefix of your own (e.g. `lidar_height`), unless you map the prefix with `source_names=`"
    },
    {
     "value": "overture",
     "meaning": "Overture Maps (`overture_*`)"
    },
    {
     "value": "osm",
     "meaning": "OpenStreetMap (`osm_*`)"
    },
    {
     "value": "gba",
     "meaning": "Global Building Atlas (`gba_*`)"
    },
    {
     "value": "microsoft",
     "meaning": "Microsoft building footprints (`microsoft_*`)"
    }
   ],
   "produced_by": "building_height.consolidate_heights",
   "also_produced_by": [
    "exposure_database.run_height (wraps it)"
   ],
   "derived_from": [
    "height_column"
   ],
   "legacy_names": [
    "height_source used to hold the column name (e.g. `gba_height`); that is now `height_column`"
   ],
   "notes": "The default map is photo->photo, cadaster->cadaster, vantor->vantor, survey->user_survey, overture->overture, osm->osm, gba->gba, microsoft->microsoft. A custom prefix gives `user_survey` unless you pass `source_names=`. The exact column is in `height_column`. Empty where no height is known.",
   "example": "gba",
   "members": []
  },
  {
   "name": "height_column",
   "pattern": null,
   "group": "Height",
   "dtype": "string",
   "unit": "",
   "range": "",
   "description": "Column that gave `height` (the winner of `height_priority`).",
   "values": [
    {
     "value": "<source>_height",
     "meaning": "a height column, e.g. `gba_height`"
    },
    {
     "value": "<source>_n_floors",
     "meaning": "a floor-count column that ranks in `height_priority`; its value was multiplied by the floor height"
    }
   ],
   "produced_by": "building_height.consolidate_heights",
   "also_produced_by": [
    "exposure_database.run_height (wraps it)"
   ],
   "derived_from": [],
   "legacy_names": [],
   "notes": "Use `height_source` for the name of the source and this column for the exact column.",
   "example": "gba_height",
   "members": []
  },
  {
   "name": "n_floors",
   "pattern": null,
   "group": "Height",
   "dtype": "Int64",
   "unit": "floors",
   "range": "1 or more",
   "description": "Final count of floors: the first valid count of `n_floors_priority`, else `round(height / floor height)` (at least 1).",
   "values": [],
   "produced_by": "building_height.consolidate_heights",
   "also_produced_by": [
    "exposure_database.run_height (wraps it)"
   ],
   "derived_from": [
    "<source>_n_floors",
    "height"
   ],
   "legacy_names": [],
   "notes": "",
   "example": "3",
   "members": []
  },
  {
   "name": "n_floors_source",
   "pattern": null,
   "group": "Height",
   "dtype": "string",
   "unit": "",
   "range": "",
   "description": "NAME of the source that gave `n_floors`.",
   "values": [
    {
     "value": "photo",
     "meaning": "photogrammetry: drone or aerial photos, DSM, point cloud, lidar (columns `photo_*`)"
    },
    {
     "value": "cadaster",
     "meaning": "the cadaster / land registry (columns `cadaster_*`)"
    },
    {
     "value": "vantor",
     "meaning": "Vantor data that you provide (columns `vantor_*`)"
    },
    {
     "value": "user_survey",
     "meaning": "your own field survey (`survey_*`) or any column with a prefix of your own (e.g. `lidar_height`), unless you map the prefix with `source_names=`"
    },
    {
     "value": "overture",
     "meaning": "Overture Maps (`overture_*`)"
    },
    {
     "value": "osm",
     "meaning": "OpenStreetMap (`osm_*`)"
    },
    {
     "value": "gba",
     "meaning": "Global Building Atlas (`gba_*`)"
    },
    {
     "value": "microsoft",
     "meaning": "Microsoft building footprints (`microsoft_*`)"
    },
    {
     "value": "height",
     "meaning": "the count was not given by any source: it is `round(height / floor height)`"
    }
   ],
   "produced_by": "building_height.consolidate_heights",
   "also_produced_by": [
    "exposure_database.run_height (wraps it)"
   ],
   "derived_from": [
    "n_floors_column"
   ],
   "legacy_names": [
    "n_floors_source used to hold the column name"
   ],
   "notes": "",
   "example": "cadaster",
   "members": []
  },
  {
   "name": "n_floors_column",
   "pattern": null,
   "group": "Height",
   "dtype": "string",
   "unit": "",
   "range": "",
   "description": "Column that gave `n_floors`, or `height` when it was derived from the height.",
   "values": [
    {
     "value": "<source>_n_floors",
     "meaning": "a floor-count column, e.g. `cadaster_n_floors`"
    },
    {
     "value": "height",
     "meaning": "derived from `height`"
    }
   ],
   "produced_by": "building_height.consolidate_heights",
   "also_produced_by": [
    "exposure_database.run_height (wraps it)"
   ],
   "derived_from": [],
   "legacy_names": [],
   "notes": "",
   "example": "cadaster_n_floors",
   "members": []
  },
  {
   "name": "first_construction_year",
   "pattern": null,
   "group": "Year",
   "dtype": "float",
   "unit": "year",
   "range": "calendar year; empty if unknown",
   "description": "Year the building was first built: cadaster year if there is one, else the survey year, else the remote-sensing estimate (WSF Evolution, falling back to GHSL).",
   "values": [],
   "produced_by": "building_year.assign_years (compose_years)",
   "also_produced_by": [
    "exposure_database.run_year (calls building_year.assign_years)",
    "building_year.pipeline_urbanization (the raw remote-sensing estimate)"
   ],
   "derived_from": [
    "cadaster_year",
    "survey_year",
    "first_construction_wsf",
    "first_construction_ghsl"
   ],
   "legacy_names": [],
   "notes": "Which tier was used is in `year_source`.",
   "example": "1987",
   "members": []
  },
  {
   "name": "last_modification_year",
   "pattern": null,
   "group": "Year",
   "dtype": "float",
   "unit": "year",
   "range": "calendar year; empty if unknown",
   "description": "Year of the last modification: from the cadaster or survey if given, else the year of the change detected by remote sensing. A value not after the construction year is dropped as inconsistent.",
   "values": [],
   "produced_by": "building_year.assign_years (compose_years)",
   "also_produced_by": [
    "exposure_database.run_year (calls building_year.assign_years)"
   ],
   "derived_from": [
    "cadaster_last_modification_year",
    "change_year"
   ],
   "legacy_names": [],
   "notes": "",
   "example": "2004",
   "members": []
  },
  {
   "name": "year",
   "pattern": null,
   "group": "Year",
   "dtype": "float",
   "unit": "year",
   "range": "calendar year; empty if unknown",
   "description": "The more recent of `first_construction_year` and `last_modification_year`.",
   "values": [],
   "produced_by": "building_year.assign_years (compose_years)",
   "also_produced_by": [
    "exposure_database.run_year (calls building_year.assign_years)"
   ],
   "derived_from": [
    "first_construction_year",
    "last_modification_year"
   ],
   "legacy_names": [],
   "notes": "",
   "example": "2004",
   "members": []
  },
  {
   "name": "year_source",
   "pattern": null,
   "group": "Year",
   "dtype": "string",
   "unit": "",
   "range": "",
   "description": "Which tier of data gave the year columns.",
   "values": [
    {
     "value": "cadaster",
     "meaning": "the cadaster year (best)"
    },
    {
     "value": "survey",
     "meaning": "your field-survey year"
    },
    {
     "value": "remote_sensing",
     "meaning": "estimated from satellite data (WSF Evolution, GHSL, change detection)"
    },
    {
     "value": "none",
     "meaning": "no year is known"
    }
   ],
   "produced_by": "building_year.assign_years (compose_years)",
   "also_produced_by": [
    "exposure_database.run_year (calls building_year.assign_years)"
   ],
   "derived_from": [],
   "legacy_names": [],
   "notes": "",
   "example": "remote_sensing",
   "members": []
  },
  {
   "name": "cadaster_year",
   "pattern": null,
   "group": "Year",
   "dtype": "float",
   "unit": "year",
   "range": "calendar year",
   "description": "Year of construction given by the cadaster.",
   "values": [],
   "produced_by": "footprint_downloaders (value column of the footprints)",
   "also_produced_by": [
    "exposure_database.run_year / building_year (reads it, keeps it in the output)"
   ],
   "derived_from": [],
   "legacy_names": [
    "catastro_year, cadastre_year, cadastral_year"
   ],
   "notes": "",
   "example": "1975",
   "members": []
  },
  {
   "name": "survey_year",
   "pattern": null,
   "group": "Year",
   "dtype": "float",
   "unit": "year",
   "range": "calendar year",
   "description": "Year of construction from your own field survey.",
   "values": [],
   "produced_by": "footprint_downloaders (value column of your layer)",
   "also_produced_by": [
    "exposure_database.run_year / building_year (reads it, keeps it in the output)"
   ],
   "derived_from": [],
   "legacy_names": [],
   "notes": "",
   "example": "1990",
   "members": []
  },
  {
   "name": null,
   "pattern": "<source>_first_construction_year",
   "group": "Year",
   "dtype": "float",
   "unit": "year",
   "range": "calendar year",
   "description": "First-construction year given by the cadaster or by your survey (takes precedence over `<source>_year`).",
   "values": [],
   "produced_by": "footprint_downloaders (value columns of the footprints)",
   "also_produced_by": [
    "building_year.compose_years (reads it)"
   ],
   "derived_from": [],
   "legacy_names": [],
   "notes": "",
   "example": "cadaster_first_construction_year = 1975",
   "members": [
    "cadaster_first_construction_year",
    "survey_first_construction_year"
   ]
  },
  {
   "name": null,
   "pattern": "<source>_last_modification_year",
   "group": "Year",
   "dtype": "float",
   "unit": "year",
   "range": "calendar year",
   "description": "Last-modification year given by the cadaster or by your survey.",
   "values": [],
   "produced_by": "footprint_downloaders (value columns of the footprints)",
   "also_produced_by": [
    "building_year.compose_years (reads it)"
   ],
   "derived_from": [],
   "legacy_names": [],
   "notes": "",
   "example": "survey_last_modification_year = 2010",
   "members": [
    "cadaster_last_modification_year",
    "survey_last_modification_year"
   ]
  },
  {
   "name": "first_construction_wsf",
   "pattern": null,
   "group": "Year",
   "dtype": "float",
   "unit": "year",
   "range": "calendar year",
   "description": "First year the building location appears as built in the World Settlement Footprint (WSF) Evolution raster.",
   "values": [],
   "produced_by": "building_year.pipeline_urbanization",
   "also_produced_by": [
    "exposure_database.run_year (calls building_year.assign_years)"
   ],
   "derived_from": [],
   "legacy_names": [],
   "notes": "",
   "example": "1992",
   "members": []
  },
  {
   "name": "first_construction_ghsl",
   "pattern": null,
   "group": "Year",
   "dtype": "float",
   "unit": "year",
   "range": "calendar year (epoch)",
   "description": "First epoch in which the Global Human Settlement Layer (GHSL) shows the building location as built.",
   "values": [],
   "produced_by": "building_year.pipeline_urbanization",
   "also_produced_by": [
    "exposure_database.run_year (calls building_year.assign_years)"
   ],
   "derived_from": [],
   "legacy_names": [],
   "notes": "",
   "example": "1990",
   "members": []
  },
  {
   "name": "first_construction_difference",
   "pattern": null,
   "group": "Year",
   "dtype": "float",
   "unit": "years",
   "range": "0 or more; empty if one source is missing",
   "description": "Absolute difference in years between `first_construction_wsf` and `first_construction_ghsl`.",
   "values": [],
   "produced_by": "building_year.pipeline_urbanization",
   "also_produced_by": [
    "exposure_database.run_year (calls building_year.assign_years)"
   ],
   "derived_from": [
    "first_construction_wsf",
    "first_construction_ghsl"
   ],
   "legacy_names": [],
   "notes": "",
   "example": "3",
   "members": []
  },
  {
   "name": "construction_date_agreement",
   "pattern": null,
   "group": "Year",
   "dtype": "string",
   "unit": "",
   "range": "",
   "description": "How well WSF and GHSL agree on the first-construction year.",
   "values": [
    {
     "value": "strong",
     "meaning": "the two years differ by at most 5 years"
    },
    {
     "value": "moderate",
     "meaning": "they differ by more than 5 and at most 10 years"
    },
    {
     "value": "weak",
     "meaning": "they differ by more than 10 years"
    },
    {
     "value": "unavailable",
     "meaning": "one of the two sources has no value"
    }
   ],
   "produced_by": "building_year.pipeline_urbanization",
   "also_produced_by": [
    "exposure_database.run_year (calls building_year.assign_years)"
   ],
   "derived_from": [
    "first_construction_difference"
   ],
   "legacy_names": [],
   "notes": "",
   "example": "strong",
   "members": []
  },
  {
   "name": "first_construction_consensus",
   "pattern": null,
   "group": "Year",
   "dtype": "float",
   "unit": "year",
   "range": "calendar year",
   "description": "Earlier of the WSF and GHSL years when they agree strongly or moderately (difference of at most 10 years).",
   "values": [],
   "produced_by": "building_year.pipeline_urbanization",
   "also_produced_by": [],
   "derived_from": [
    "first_construction_wsf",
    "first_construction_ghsl"
   ],
   "legacy_names": [],
   "notes": "A diagnostic of building_year; `exposure_database.run_year` does not keep it.",
   "example": "1990",
   "members": []
  },
  {
   "name": null,
   "pattern": "wsf_* / ghsl_* diagnostics",
   "group": "Year",
   "dtype": "mixed",
   "unit": "",
   "range": "",
   "description": "Diagnostics of the WSF and GHSL sampling: validity flag and sampling method of each raster, and the GHSL epoch.",
   "values": [],
   "produced_by": "building_year.pipeline_urbanization",
   "also_produced_by": [],
   "derived_from": [],
   "legacy_names": [],
   "notes": "Not kept by `exposure_database.run_year`; available when you call building_year directly.",
   "example": "",
   "members": [
    "wsf_valid",
    "wsf_sampling_method",
    "ghsl_first_period",
    "ghsl_valid",
    "ghsl_sampling_method"
   ]
  },
  {
   "name": null,
   "pattern": "change_* (change detection)",
   "group": "Year",
   "dtype": "mixed",
   "unit": "",
   "range": "",
   "description": "Change detection from Landsat and Sentinel-2 time series: whether a building changed, in which year, how sure it is and the probable type of change.",
   "values": [],
   "produced_by": "building_year.pipeline_changes",
   "also_produced_by": [
    "building_year.compose_years (reads `change_detected` and `change_year` to set `last_modification_year`)"
   ],
   "derived_from": [],
   "legacy_names": [],
   "notes": "`change_years` is the list of all candidate years. These columns feed `last_modification_year`; `exposure_database.run_year` does not keep them.",
   "example": "",
   "members": [
    "change_detected",
    "change_year",
    "change_years",
    "change_year_status",
    "change_interval_start",
    "change_interval_end",
    "change_year_uncertainty",
    "change_confidence",
    "change_type_probable",
    "changed_pixel_fraction",
    "first_observation_year",
    "last_observation_year"
   ]
  },
  {
   "name": "roof_material",
   "pattern": null,
   "group": "Roof",
   "dtype": "string",
   "unit": "",
   "range": "",
   "description": "Roof material of the building: the class of the majority of its roof pixels after K-means clustering of the fused Sentinel-2 / orthophoto imagery.",
   "values": [
    {
     "value": "dark_shadow",
     "meaning": "dark pixels, mostly shadow or very dark surfaces (`roof_shadow_dominated_flag` is true)"
    },
    {
     "value": "metalic",
     "meaning": "metal roofs (the spelling in the data is `metalic`; the aliases `metallic` and `metal` are accepted as input)"
    },
    {
     "value": "light_concrete",
     "meaning": "bright concrete or cement roofs (alias `bright_concrete`)"
    },
    {
     "value": "asphalt",
     "meaning": "asphalt / bituminous roofs"
    },
    {
     "value": "cluster_<n>",
     "meaning": "the cluster has no label (no mapping was given)"
    }
   ],
   "produced_by": "roof_material.zonal_assignment (via exposure_database.roof_finish, which prefixes every column with `roof_`)",
   "also_produced_by": [
    "exposure_database.roof_finish (renames the output to `roof_*`)"
   ],
   "derived_from": [
    "roof_majority_cluster"
   ],
   "legacy_names": [],
   "notes": "The four K-means clusters are matched to labels on a map (`ed.roof_match`) or by the brightness suggestion (dark_shadow < asphalt < light_concrete < metalic). Check `roof_classification_status` before trusting a value.",
   "example": "light_concrete",
   "members": []
  },
  {
   "name": "roof_majority_cluster",
   "pattern": null,
   "group": "Roof",
   "dtype": "int",
   "unit": "",
   "range": "0 to 3",
   "description": "Id (0 to 3) of the K-means cluster that has most of the roof pixels.",
   "values": [],
   "produced_by": "roof_material.zonal_assignment (roof_material package only)",
   "also_produced_by": [],
   "derived_from": [],
   "legacy_names": [],
   "notes": "roof_material package only (not in the exposure database): `exposure_database.roof_finish` drops it unless `keep_internal=True`.",
   "example": "2",
   "members": []
  },
  {
   "name": "roof_majority_pixel_count",
   "pattern": null,
   "group": "Roof",
   "dtype": "int",
   "unit": "pixels",
   "range": "0 or more",
   "description": "Number of valid roof pixels in the majority cluster.",
   "values": [],
   "produced_by": "roof_material.zonal_assignment (roof_material package only)",
   "also_produced_by": [],
   "derived_from": [],
   "legacy_names": [],
   "notes": "roof_material package only (not in the exposure database): `exposure_database.roof_finish` drops it unless `keep_internal=True`.",
   "example": "42",
   "members": []
  },
  {
   "name": "roof_majority_fraction",
   "pattern": null,
   "group": "Roof",
   "dtype": "float",
   "unit": "",
   "range": "0 to 1",
   "description": "Share of the valid roof pixels that belong to the assigned class (the majority cluster). Empty when the building is unclassified.",
   "values": [],
   "produced_by": "roof_material.zonal_assignment (via exposure_database.roof_finish, which prefixes every column with `roof_`)",
   "also_produced_by": [
    "exposure_database.roof_finish (renames the output to `roof_*`)"
   ],
   "derived_from": [
    "roof_majority_pixel_count",
    "roof_valid_pixel_count"
   ],
   "legacy_names": [],
   "notes": "In roof_material, below 0.5 (`zonal_assignment.minimum_majority_fraction`) the status is `low_dominance`.",
   "example": "0.83",
   "members": []
  },
  {
   "name": "roof_second_cluster",
   "pattern": null,
   "group": "Roof",
   "dtype": "int",
   "unit": "",
   "range": "0 to 3; empty if there is no second cluster",
   "description": "Id of the second most frequent K-means cluster.",
   "values": [],
   "produced_by": "roof_material.zonal_assignment (roof_material package only)",
   "also_produced_by": [],
   "derived_from": [],
   "legacy_names": [],
   "notes": "roof_material package only (not in the exposure database): `exposure_database.roof_finish` drops it unless `keep_internal=True`.",
   "example": "1",
   "members": []
  },
  {
   "name": "roof_second_fraction",
   "pattern": null,
   "group": "Roof",
   "dtype": "float",
   "unit": "",
   "range": "0 to 1",
   "description": "Share of the valid roof pixels in the second cluster.",
   "values": [],
   "produced_by": "roof_material.zonal_assignment (roof_material package only)",
   "also_produced_by": [],
   "derived_from": [],
   "legacy_names": [],
   "notes": "roof_material package only (not in the exposure database): `exposure_database.roof_finish` drops it unless `keep_internal=True`.",
   "example": "0.12",
   "members": []
  },
  {
   "name": "roof_valid_pixel_count",
   "pattern": null,
   "group": "Roof",
   "dtype": "int",
   "unit": "pixels",
   "range": "0 or more",
   "description": "Roof pixels with valid data (not no-data, not masked).",
   "values": [],
   "produced_by": "roof_material.zonal_assignment (roof_material package only)",
   "also_produced_by": [],
   "derived_from": [],
   "legacy_names": [],
   "notes": "roof_material package only (not in the exposure database): `exposure_database.roof_finish` drops it unless `keep_internal=True`.",
   "example": "50",
   "members": []
  },
  {
   "name": "roof_total_pixel_count",
   "pattern": null,
   "group": "Roof",
   "dtype": "int",
   "unit": "pixels",
   "range": "0 or more",
   "description": "All pixels inside the footprint.",
   "values": [],
   "produced_by": "roof_material.zonal_assignment (roof_material package only)",
   "also_produced_by": [],
   "derived_from": [],
   "legacy_names": [],
   "notes": "roof_material package only (not in the exposure database): `exposure_database.roof_finish` drops it unless `keep_internal=True`.",
   "example": "64",
   "members": []
  },
  {
   "name": "roof_nodata_fraction",
   "pattern": null,
   "group": "Roof",
   "dtype": "float",
   "unit": "",
   "range": "0 to 1",
   "description": "Share of the footprint pixels without valid data.",
   "values": [],
   "produced_by": "roof_material.zonal_assignment (roof_material package only)",
   "also_produced_by": [],
   "derived_from": [
    "roof_valid_pixel_count",
    "roof_total_pixel_count"
   ],
   "legacy_names": [],
   "notes": "roof_material package only (not in the exposure database): `exposure_database.roof_finish` drops it unless `keep_internal=True`.",
   "example": "0.22",
   "members": []
  },
  {
   "name": "roof_cluster_distance_mean",
   "pattern": null,
   "group": "Roof",
   "dtype": "float",
   "unit": "",
   "range": "0 or more",
   "description": "Mean distance of the roof pixels to the centroid of the majority cluster, in the fused feature space (smaller is a cleaner match).",
   "values": [],
   "produced_by": "roof_material.zonal_assignment (roof_material package only)",
   "also_produced_by": [],
   "derived_from": [],
   "legacy_names": [],
   "notes": "roof_material package only (not in the exposure database): `exposure_database.roof_finish` drops it unless `keep_internal=True`.",
   "example": "0.31",
   "members": []
  },
  {
   "name": "roof_cluster_distance_margin",
   "pattern": null,
   "group": "Roof",
   "dtype": "float",
   "unit": "",
   "range": "0 or more",
   "description": "Mean difference between the distance to the second-nearest and to the nearest cluster centroid (larger means the pixels are clearly in one cluster).",
   "values": [],
   "produced_by": "roof_material.zonal_assignment (roof_material package only)",
   "also_produced_by": [],
   "derived_from": [],
   "legacy_names": [],
   "notes": "roof_material package only (not in the exposure database): `exposure_database.roof_finish` drops it unless `keep_internal=True`.",
   "example": "0.18",
   "members": []
  },
  {
   "name": "roof_shadow_dominated_flag",
   "pattern": null,
   "group": "Roof",
   "dtype": "bool",
   "unit": "",
   "range": "",
   "description": "True when the roof material is `dark_shadow`.",
   "values": [
    {
     "value": "True",
     "meaning": "the majority class is dark_shadow: the material may be hidden by shadow"
    },
    {
     "value": "False",
     "meaning": "any other class"
    }
   ],
   "produced_by": "roof_material.zonal_assignment (roof_material package only)",
   "also_produced_by": [],
   "derived_from": [
    "roof_material"
   ],
   "legacy_names": [],
   "notes": "roof_material package only (not in the exposure database): `exposure_database.roof_finish` drops it unless `keep_internal=True`.",
   "example": "False",
   "members": []
  },
  {
   "name": "roof_classification_status",
   "pattern": null,
   "group": "Roof",
   "dtype": "string",
   "unit": "",
   "range": "",
   "description": "Quality flag of the roof classification of the building.",
   "values": [
    {
     "value": "classified",
     "meaning": "the majority cluster holds at least 0.5 of the valid pixels and a cluster mapping exists"
    },
    {
     "value": "low_dominance",
     "meaning": "the majority cluster holds less than 0.5 of the valid pixels"
    },
    {
     "value": "insufficient_data",
     "meaning": "not enough valid pixels to classify"
    },
    {
     "value": "mapping_required",
     "meaning": "no cluster-to-label mapping was given"
    }
   ],
   "produced_by": "roof_material.zonal_assignment (roof_material package only)",
   "also_produced_by": [],
   "derived_from": [
    "roof_majority_fraction"
   ],
   "legacy_names": [],
   "notes": "roof_material package only (not in the exposure database): `exposure_database.roof_finish` drops it unless `keep_internal=True`.",
   "example": "classified",
   "members": []
  },
  {
   "name": "roof_building_id",
   "pattern": null,
   "group": "Roof",
   "dtype": "int",
   "unit": "",
   "range": "",
   "description": "Integer id roof_material used internally for the building (1..n in footprint order).",
   "values": [],
   "produced_by": "roof_material.finish (renamed by exposure_database.roof_finish)",
   "also_produced_by": [],
   "derived_from": [],
   "legacy_names": [],
   "notes": "roof_material needs integer ids; exposure_database maps them back to `id`.",
   "example": "12",
   "members": []
  },
  {
   "name": "roof_swir_albedo",
   "pattern": null,
   "group": "Roof",
   "dtype": "float",
   "unit": "reflectance",
   "range": "0 to 1",
   "description": "Mean reflectance of Sentinel-2 bands B11 and B12 (about 1.6 and 2.2 micrometres) over the roof; low for dark asphalt and wet or bituminous surfaces, high for bright concrete and bare metal.",
   "values": [],
   "produced_by": "roof_material.compute_roof_spectra",
   "also_produced_by": [],
   "derived_from": [
    "roof_B11",
    "roof_B12"
   ],
   "legacy_names": [],
   "notes": "",
   "example": "0.21",
   "members": []
  },
  {
   "name": "roof_ndbi",
   "pattern": null,
   "group": "Roof",
   "dtype": "float",
   "unit": "",
   "range": "-1 to 1",
   "description": "Normalised difference built-up index (B11 - B08) / (B11 + B08): built-up and dry-mineral surfaces versus vegetation and dark bitumen.",
   "values": [],
   "produced_by": "roof_material.compute_roof_spectra",
   "also_produced_by": [],
   "derived_from": [
    "roof_B11",
    "roof_B08"
   ],
   "legacy_names": [],
   "notes": "",
   "example": "0.05",
   "members": []
  },
  {
   "name": "roof_clay_ratio",
   "pattern": null,
   "group": "Roof",
   "dtype": "float",
   "unit": "",
   "range": "0 or more",
   "description": "B11 / B12, the clay-mineral ratio: about 1 for flat spectra (metal, asphalt) and above about 1.15 where the 2.2 micrometre absorption of fired clay, cement and concrete shows.",
   "values": [],
   "produced_by": "roof_material.compute_roof_spectra",
   "also_produced_by": [],
   "derived_from": [
    "roof_B11",
    "roof_B12"
   ],
   "legacy_names": [],
   "notes": "",
   "example": "1.2",
   "members": []
  },
  {
   "name": "roof_spectral_flatness",
   "pattern": null,
   "group": "Roof",
   "dtype": "float",
   "unit": "",
   "range": "0 or more",
   "description": "Standard deviation of the band means divided by their mean: near 0 for grey, flat spectra and larger for strongly sloped ones.",
   "values": [],
   "produced_by": "roof_material.compute_roof_spectra",
   "also_produced_by": [],
   "derived_from": [],
   "legacy_names": [],
   "notes": "",
   "example": "0.18",
   "members": []
  },
  {
   "name": "roof_brightness",
   "pattern": null,
   "group": "Roof",
   "dtype": "float",
   "unit": "0-255",
   "range": "0 to 255",
   "description": "Mean of the red, green and blue values of the roof. Optional (`include_visible`): it depends on paint and shading.",
   "values": [],
   "produced_by": "roof_material.compute_roof_spectra",
   "also_produced_by": [],
   "derived_from": [],
   "legacy_names": [],
   "notes": "",
   "example": "148",
   "members": []
  },
  {
   "name": "roof_ndvi",
   "pattern": null,
   "group": "Roof",
   "dtype": "float",
   "unit": "",
   "range": "-1 to 1",
   "description": "Vegetation index (B08 - B04) / (B08 + B04) of the roof. Optional (`include_visible`).",
   "values": [],
   "produced_by": "roof_material.compute_roof_spectra",
   "also_produced_by": [],
   "derived_from": [
    "roof_B08",
    "roof_B04"
   ],
   "legacy_names": [],
   "notes": "",
   "example": "0.02",
   "members": []
  },
  {
   "name": null,
   "pattern": "roof_<band>",
   "group": "Roof",
   "dtype": "float",
   "unit": "reflectance",
   "range": "0 to 1",
   "description": "Mean reflectance of one Sentinel-2 band over the roof. Optional (`include_bands`).",
   "values": [],
   "produced_by": "roof_material.compute_roof_spectra",
   "also_produced_by": [],
   "derived_from": [],
   "legacy_names": [],
   "notes": "",
   "example": "roof_B11 = 0.24",
   "members": [
    "roof_B02",
    "roof_B03",
    "roof_B04",
    "roof_B05",
    "roof_B06",
    "roof_B07",
    "roof_B08",
    "roof_B8A",
    "roof_B09",
    "roof_B11",
    "roof_B12"
   ]
  },
  {
   "name": "EC8_eccentricityRatio",
   "pattern": null,
   "group": "Shape",
   "dtype": "float",
   "unit": "dimensionless",
   "range": "",
   "description": "Ratio of worst-case eccentricity to torsional radius (EC8). Plan-irregularity parameter of Eurocode 8.",
   "values": [],
   "produced_by": "footprint_attributes.shape.EC8.eccentricityRatio",
   "also_produced_by": [
    "exposure_database.run_attributes (calls footprint_attributes.run)"
   ],
   "derived_from": [
    "geometry"
   ],
   "legacy_names": [],
   "notes": "Request all columns of the code with `attributes=['EC8']`. Footprints are projected to a metric CRS first.",
   "example": "EC8_eccentricityRatio = 0.12",
   "members": []
  },
  {
   "name": "compliance_EC8_eccentricityRatio",
   "pattern": null,
   "group": "Shape",
   "dtype": "float",
   "unit": "score",
   "range": "0 to 100",
   "description": "Score of `EC8_eccentricityRatio` against the limit of Eurocode 8 (100 satisfies the code limit, 0 is the worst violation).",
   "values": [
    {
     "value": "regular (score 100)",
     "meaning": "`EC8_eccentricityRatio` <= 0.3"
    },
    {
     "value": "irregular (score 0)",
     "meaning": "`EC8_eccentricityRatio` > 0.3"
    }
   ],
   "produced_by": "footprint_attributes.shape.EC8 (config.EC8_LIMITS, compliance_score)",
   "also_produced_by": [
    "exposure_database.run_attributes (calls footprint_attributes.run)"
   ],
   "derived_from": [
    "EC8_eccentricityRatio"
   ],
   "legacy_names": [],
   "notes": "The label of each range is listed in the table; the column holds the numeric score (the table shows both).",
   "example": "compliance_EC8_eccentricityRatio = 100",
   "members": []
  },
  {
   "name": "EC8_radiusRatio",
   "pattern": null,
   "group": "Shape",
   "dtype": "float",
   "unit": "dimensionless",
   "range": "",
   "description": "Ratio of torsional radius to radius of gyration, r_t / l_s (EC8, regular >= 1). Plan-irregularity parameter of Eurocode 8.",
   "values": [],
   "produced_by": "footprint_attributes.shape.EC8.radiusRatio",
   "also_produced_by": [
    "exposure_database.run_attributes (calls footprint_attributes.run)"
   ],
   "derived_from": [
    "geometry"
   ],
   "legacy_names": [],
   "notes": "Request all columns of the code with `attributes=['EC8']`. Footprints are projected to a metric CRS first.",
   "example": "EC8_radiusRatio = 0.12",
   "members": []
  },
  {
   "name": "compliance_EC8_radiusRatio",
   "pattern": null,
   "group": "Shape",
   "dtype": "float",
   "unit": "score",
   "range": "0 to 100",
   "description": "Score of `EC8_radiusRatio` against the limit of Eurocode 8 (100 satisfies the code limit, 0 is the worst violation).",
   "values": [
    {
     "value": "irregular (score 0)",
     "meaning": "`EC8_radiusRatio` <= 1"
    },
    {
     "value": "regular (score 100)",
     "meaning": "`EC8_radiusRatio` > 1"
    }
   ],
   "produced_by": "footprint_attributes.shape.EC8 (config.EC8_LIMITS, compliance_score)",
   "also_produced_by": [
    "exposure_database.run_attributes (calls footprint_attributes.run)"
   ],
   "derived_from": [
    "EC8_radiusRatio"
   ],
   "legacy_names": [],
   "notes": "The label of each range is listed in the table; the column holds the numeric score (the table shows both).",
   "example": "compliance_EC8_radiusRatio = 100",
   "members": []
  },
  {
   "name": "EC8_compactness",
   "pattern": null,
   "group": "Shape",
   "dtype": "float",
   "unit": "dimensionless",
   "range": "",
   "description": "1 – (largest convex-hull setback area / footprint area) (EC8). Plan-irregularity parameter of Eurocode 8.",
   "values": [],
   "produced_by": "footprint_attributes.shape.EC8.compactness",
   "also_produced_by": [
    "exposure_database.run_attributes (calls footprint_attributes.run)"
   ],
   "derived_from": [
    "geometry"
   ],
   "legacy_names": [],
   "notes": "Request all columns of the code with `attributes=['EC8']`. Footprints are projected to a metric CRS first.",
   "example": "EC8_compactness = 0.12",
   "members": []
  },
  {
   "name": "compliance_EC8_compactness",
   "pattern": null,
   "group": "Shape",
   "dtype": "float",
   "unit": "score",
   "range": "0 to 100",
   "description": "Score of `EC8_compactness` against the limit of Eurocode 8 (100 satisfies the code limit, 0 is the worst violation).",
   "values": [
    {
     "value": "irregular (score 0)",
     "meaning": "`EC8_compactness` <= 0.95"
    },
    {
     "value": "regular (score 100)",
     "meaning": "`EC8_compactness` > 0.95"
    }
   ],
   "produced_by": "footprint_attributes.shape.EC8 (config.EC8_LIMITS, compliance_score)",
   "also_produced_by": [
    "exposure_database.run_attributes (calls footprint_attributes.run)"
   ],
   "derived_from": [
    "EC8_compactness"
   ],
   "legacy_names": [],
   "notes": "The label of each range is listed in the table; the column holds the numeric score (the table shows both).",
   "example": "compliance_EC8_compactness = 100",
   "members": []
  },
  {
   "name": "ASCE7_setbackRatio",
   "pattern": null,
   "group": "Shape",
   "dtype": "float",
   "unit": "dimensionless",
   "range": "",
   "description": "min(b1/L1, b2/L2) dual-configuration setback ratio (ASCE 7). Plan-irregularity parameter of ASCE 7 (USA).",
   "values": [],
   "produced_by": "footprint_attributes.shape.ASCE7.setbackRatio",
   "also_produced_by": [
    "exposure_database.run_attributes (calls footprint_attributes.run)"
   ],
   "derived_from": [
    "geometry"
   ],
   "legacy_names": [],
   "notes": "Request all columns of the code with `attributes=['ASCE7']`. Footprints are projected to a metric CRS first.",
   "example": "ASCE7_setbackRatio = 0.12",
   "members": []
  },
  {
   "name": "compliance_ASCE7_setbackRatio",
   "pattern": null,
   "group": "Shape",
   "dtype": "float",
   "unit": "score",
   "range": "0 to 100",
   "description": "Score of `ASCE7_setbackRatio` against the limit of ASCE 7 (USA) (100 satisfies the code limit, 0 is the worst violation).",
   "values": [
    {
     "value": "regular (score 100)",
     "meaning": "`ASCE7_setbackRatio` <= 0.2"
    },
    {
     "value": "irregular (score 0)",
     "meaning": "`ASCE7_setbackRatio` > 0.2"
    }
   ],
   "produced_by": "footprint_attributes.shape.ASCE7 (config.ASCE7_LIMITS, compliance_score)",
   "also_produced_by": [
    "exposure_database.run_attributes (calls footprint_attributes.run)"
   ],
   "derived_from": [
    "ASCE7_setbackRatio"
   ],
   "legacy_names": [],
   "notes": "The label of each range is listed in the table; the column holds the numeric score (the table shows both).",
   "example": "compliance_ASCE7_setbackRatio = 100",
   "members": []
  },
  {
   "name": "ASCE7_holeRatio",
   "pattern": null,
   "group": "Shape",
   "dtype": "float",
   "unit": "dimensionless",
   "range": "",
   "description": "Max interior hole area / filled area (ASCE 7). Plan-irregularity parameter of ASCE 7 (USA).",
   "values": [],
   "produced_by": "footprint_attributes.shape.ASCE7.holeRatio",
   "also_produced_by": [
    "exposure_database.run_attributes (calls footprint_attributes.run)"
   ],
   "derived_from": [
    "geometry"
   ],
   "legacy_names": [],
   "notes": "Request all columns of the code with `attributes=['ASCE7']`. Footprints are projected to a metric CRS first.",
   "example": "ASCE7_holeRatio = 0.12",
   "members": []
  },
  {
   "name": "compliance_ASCE7_holeRatio",
   "pattern": null,
   "group": "Shape",
   "dtype": "float",
   "unit": "score",
   "range": "0 to 100",
   "description": "Score of `ASCE7_holeRatio` against the limit of ASCE 7 (USA) (100 satisfies the code limit, 0 is the worst violation).",
   "values": [
    {
     "value": "regular (score 100)",
     "meaning": "`ASCE7_holeRatio` <= 0.25"
    },
    {
     "value": "irregular (score 0)",
     "meaning": "`ASCE7_holeRatio` > 0.25"
    }
   ],
   "produced_by": "footprint_attributes.shape.ASCE7 (config.ASCE7_LIMITS, compliance_score)",
   "also_produced_by": [
    "exposure_database.run_attributes (calls footprint_attributes.run)"
   ],
   "derived_from": [
    "ASCE7_holeRatio"
   ],
   "legacy_names": [],
   "notes": "The label of each range is listed in the table; the column holds the numeric score (the table shows both).",
   "example": "compliance_ASCE7_holeRatio = 100",
   "members": []
  },
  {
   "name": "ASCE7_parallelityAngle",
   "pattern": null,
   "group": "Shape",
   "dtype": "float",
   "unit": "degrees",
   "range": "",
   "description": "Length-weighted deviation of a building's own edges from a rectilinear (two-perpendicular-directions) frame (ASCE 7). Plan-irregularity parameter of ASCE 7 (USA).",
   "values": [],
   "produced_by": "footprint_attributes.shape.ASCE7.parallelityAngle",
   "also_produced_by": [
    "exposure_database.run_attributes (calls footprint_attributes.run)"
   ],
   "derived_from": [
    "geometry"
   ],
   "legacy_names": [],
   "notes": "Request all columns of the code with `attributes=['ASCE7']`. Footprints are projected to a metric CRS first.",
   "example": "ASCE7_parallelityAngle = 0.12",
   "members": []
  },
  {
   "name": "compliance_ASCE7_parallelityAngle",
   "pattern": null,
   "group": "Shape",
   "dtype": "float",
   "unit": "score",
   "range": "0 to 100",
   "description": "Score of `ASCE7_parallelityAngle` against the limit of ASCE 7 (USA) (100 satisfies the code limit, 0 is the worst violation).",
   "values": [
    {
     "value": "regular (score 100)",
     "meaning": "`ASCE7_parallelityAngle` <= 5"
    },
    {
     "value": "skewed (score 50)",
     "meaning": "`ASCE7_parallelityAngle` > 5 and <= 10"
    },
    {
     "value": "triangular (score 0)",
     "meaning": "`ASCE7_parallelityAngle` > 10"
    }
   ],
   "produced_by": "footprint_attributes.shape.ASCE7 (config.ASCE7_LIMITS, compliance_score)",
   "also_produced_by": [
    "exposure_database.run_attributes (calls footprint_attributes.run)"
   ],
   "derived_from": [
    "ASCE7_parallelityAngle"
   ],
   "legacy_names": [],
   "notes": "The label of each range is listed in the table; the column holds the numeric score (the table shows both).",
   "example": "compliance_ASCE7_parallelityAngle = 100",
   "members": []
  },
  {
   "name": "GNDTII_beta1_mainShapeSlenderness",
   "pattern": null,
   "group": "Shape",
   "dtype": "float",
   "unit": "dimensionless",
   "range": "",
   "description": "a / L, dominant (L, a) configuration by max(L*a) (GNDTII). Plan-irregularity parameter of GNDT Level II (Italy).",
   "values": [],
   "produced_by": "footprint_attributes.shape.GNDTII.beta1_mainShapeSlenderness",
   "also_produced_by": [
    "exposure_database.run_attributes (calls footprint_attributes.run)"
   ],
   "derived_from": [
    "geometry"
   ],
   "legacy_names": [],
   "notes": "Request all columns of the code with `attributes=['GNDTII']`. Footprints are projected to a metric CRS first.",
   "example": "GNDTII_beta1_mainShapeSlenderness = 0.12",
   "members": []
  },
  {
   "name": "compliance_GNDTII_beta1_mainShapeSlenderness",
   "pattern": null,
   "group": "Shape",
   "dtype": "float",
   "unit": "score",
   "range": "0 to 100",
   "description": "Score of `GNDTII_beta1_mainShapeSlenderness` against the limit of GNDT Level II (Italy) (100 satisfies the code limit, 0 is the worst violation).",
   "values": [
    {
     "value": "D (score 0)",
     "meaning": "`GNDTII_beta1_mainShapeSlenderness` <= 0.4"
    },
    {
     "value": "C (score 33)",
     "meaning": "`GNDTII_beta1_mainShapeSlenderness` > 0.4 and <= 0.6"
    },
    {
     "value": "B (score 66)",
     "meaning": "`GNDTII_beta1_mainShapeSlenderness` > 0.6 and <= 0.8"
    },
    {
     "value": "A (score 100)",
     "meaning": "`GNDTII_beta1_mainShapeSlenderness` > 0.8"
    }
   ],
   "produced_by": "footprint_attributes.shape.GNDTII (config.GNDTII_LIMITS, compliance_score)",
   "also_produced_by": [
    "exposure_database.run_attributes (calls footprint_attributes.run)"
   ],
   "derived_from": [
    "GNDTII_beta1_mainShapeSlenderness"
   ],
   "legacy_names": [],
   "notes": "The label of each range is listed in the table; the column holds the numeric score (the table shows both).",
   "example": "compliance_GNDTII_beta1_mainShapeSlenderness = 100",
   "members": []
  },
  {
   "name": "GNDTII_beta2_setbackRatio",
   "pattern": null,
   "group": "Shape",
   "dtype": "float",
   "unit": "dimensionless",
   "range": "",
   "description": "min(b1/L1, b2/L2) dual-configuration setback ratio (GNDTII). Plan-irregularity parameter of GNDT Level II (Italy).",
   "values": [],
   "produced_by": "footprint_attributes.shape.GNDTII.beta2_setbackRatio",
   "also_produced_by": [
    "exposure_database.run_attributes (calls footprint_attributes.run)"
   ],
   "derived_from": [
    "geometry"
   ],
   "legacy_names": [],
   "notes": "Request all columns of the code with `attributes=['GNDTII']`. Footprints are projected to a metric CRS first.",
   "example": "GNDTII_beta2_setbackRatio = 0.12",
   "members": []
  },
  {
   "name": "compliance_GNDTII_beta2_setbackRatio",
   "pattern": null,
   "group": "Shape",
   "dtype": "float",
   "unit": "score",
   "range": "0 to 100",
   "description": "Score of `GNDTII_beta2_setbackRatio` against the limit of GNDT Level II (Italy) (100 satisfies the code limit, 0 is the worst violation).",
   "values": [
    {
     "value": "A (score 100)",
     "meaning": "`GNDTII_beta2_setbackRatio` <= 0.1"
    },
    {
     "value": "B (score 66)",
     "meaning": "`GNDTII_beta2_setbackRatio` > 0.1 and <= 0.2"
    },
    {
     "value": "C (score 33)",
     "meaning": "`GNDTII_beta2_setbackRatio` > 0.2 and <= 0.3"
    },
    {
     "value": "D (score 0)",
     "meaning": "`GNDTII_beta2_setbackRatio` > 0.3"
    }
   ],
   "produced_by": "footprint_attributes.shape.GNDTII (config.GNDTII_LIMITS, compliance_score)",
   "also_produced_by": [
    "exposure_database.run_attributes (calls footprint_attributes.run)"
   ],
   "derived_from": [
    "GNDTII_beta2_setbackRatio"
   ],
   "legacy_names": [],
   "notes": "The label of each range is listed in the table; the column holds the numeric score (the table shows both).",
   "example": "compliance_GNDTII_beta2_setbackRatio = 100",
   "members": []
  },
  {
   "name": "GNDTII_beta4_eccentricityRatio",
   "pattern": null,
   "group": "Shape",
   "dtype": "float",
   "unit": "dimensionless",
   "range": "",
   "description": "Eccentricity / dominant-configuration a (GNDTII). Plan-irregularity parameter of GNDT Level II (Italy).",
   "values": [],
   "produced_by": "footprint_attributes.shape.GNDTII.beta4_eccentricityRatio",
   "also_produced_by": [
    "exposure_database.run_attributes (calls footprint_attributes.run)"
   ],
   "derived_from": [
    "geometry"
   ],
   "legacy_names": [],
   "notes": "Request all columns of the code with `attributes=['GNDTII']`. Footprints are projected to a metric CRS first.",
   "example": "GNDTII_beta4_eccentricityRatio = 0.12",
   "members": []
  },
  {
   "name": "compliance_GNDTII_beta4_eccentricityRatio",
   "pattern": null,
   "group": "Shape",
   "dtype": "float",
   "unit": "score",
   "range": "0 to 100",
   "description": "Score of `GNDTII_beta4_eccentricityRatio` against the limit of GNDT Level II (Italy) (100 satisfies the code limit, 0 is the worst violation).",
   "values": [
    {
     "value": "A (score 100)",
     "meaning": "`GNDTII_beta4_eccentricityRatio` <= 0.2"
    },
    {
     "value": "B (score 50)",
     "meaning": "`GNDTII_beta4_eccentricityRatio` > 0.2 and <= 0.4"
    },
    {
     "value": "C (score 0)",
     "meaning": "`GNDTII_beta4_eccentricityRatio` > 0.4"
    }
   ],
   "produced_by": "footprint_attributes.shape.GNDTII (config.GNDTII_LIMITS, compliance_score)",
   "also_produced_by": [
    "exposure_database.run_attributes (calls footprint_attributes.run)"
   ],
   "derived_from": [
    "GNDTII_beta4_eccentricityRatio"
   ],
   "legacy_names": [],
   "notes": "The label of each range is listed in the table; the column holds the numeric score (the table shows both).",
   "example": "compliance_GNDTII_beta4_eccentricityRatio = 100",
   "members": []
  },
  {
   "name": "GNDTII_beta6_setbackSlenderness",
   "pattern": null,
   "group": "Shape",
   "dtype": "float",
   "unit": "dimensionless",
   "range": "",
   "description": "Protrusion depth c / winning-configuration setback width b (GNDTII). Plan-irregularity parameter of GNDT Level II (Italy).",
   "values": [],
   "produced_by": "footprint_attributes.shape.GNDTII.beta6_setbackSlenderness",
   "also_produced_by": [
    "exposure_database.run_attributes (calls footprint_attributes.run)"
   ],
   "derived_from": [
    "geometry"
   ],
   "legacy_names": [],
   "notes": "Request all columns of the code with `attributes=['GNDTII']`. Footprints are projected to a metric CRS first.",
   "example": "GNDTII_beta6_setbackSlenderness = 0.12",
   "members": []
  },
  {
   "name": "compliance_GNDTII_beta6_setbackSlenderness",
   "pattern": null,
   "group": "Shape",
   "dtype": "float",
   "unit": "score",
   "range": "0 to 100",
   "description": "Score of `GNDTII_beta6_setbackSlenderness` against the limit of GNDT Level II (Italy) (100 satisfies the code limit, 0 is the worst violation).",
   "values": [
    {
     "value": "C (score 0)",
     "meaning": "`GNDTII_beta6_setbackSlenderness` <= 0.25"
    },
    {
     "value": "B (score 50)",
     "meaning": "`GNDTII_beta6_setbackSlenderness` > 0.25 and <= 0.5"
    },
    {
     "value": "A (score 100)",
     "meaning": "`GNDTII_beta6_setbackSlenderness` > 0.5"
    }
   ],
   "produced_by": "footprint_attributes.shape.GNDTII (config.GNDTII_LIMITS, compliance_score)",
   "also_produced_by": [
    "exposure_database.run_attributes (calls footprint_attributes.run)"
   ],
   "derived_from": [
    "GNDTII_beta6_setbackSlenderness"
   ],
   "legacy_names": [],
   "notes": "The label of each range is listed in the table; the column holds the numeric score (the table shows both).",
   "example": "compliance_GNDTII_beta6_setbackSlenderness = 100",
   "members": []
  },
  {
   "name": "CSCR2010_eccentricityRatio",
   "pattern": null,
   "group": "Shape",
   "dtype": "float",
   "unit": "dimensionless",
   "range": "",
   "description": "Worst-case eccentricity / building dimension (CSCR 2010). Plan-irregularity parameter of CSCR 2010 (Costa Rica).",
   "values": [],
   "produced_by": "footprint_attributes.shape.CSCR2010.eccentricityRatio",
   "also_produced_by": [
    "exposure_database.run_attributes (calls footprint_attributes.run)"
   ],
   "derived_from": [
    "geometry"
   ],
   "legacy_names": [],
   "notes": "Request all columns of the code with `attributes=['CSCR2010']`. Footprints are projected to a metric CRS first.",
   "example": "CSCR2010_eccentricityRatio = 0.12",
   "members": []
  },
  {
   "name": "compliance_CSCR2010_eccentricityRatio",
   "pattern": null,
   "group": "Shape",
   "dtype": "float",
   "unit": "score",
   "range": "0 to 100",
   "description": "Score of `CSCR2010_eccentricityRatio` against the limit of CSCR 2010 (Costa Rica) (100 satisfies the code limit, 0 is the worst violation).",
   "values": [
    {
     "value": "regular (score 100)",
     "meaning": "`CSCR2010_eccentricityRatio` <= 0.05"
    },
    {
     "value": "moderate (score 50)",
     "meaning": "`CSCR2010_eccentricityRatio` > 0.05 and <= 0.25"
    },
    {
     "value": "high (score 0)",
     "meaning": "`CSCR2010_eccentricityRatio` > 0.25"
    }
   ],
   "produced_by": "footprint_attributes.shape.CSCR2010 (config.CSCR2010_LIMITS, compliance_score)",
   "also_produced_by": [
    "exposure_database.run_attributes (calls footprint_attributes.run)"
   ],
   "derived_from": [
    "CSCR2010_eccentricityRatio"
   ],
   "legacy_names": [],
   "notes": "The label of each range is listed in the table; the column holds the numeric score (the table shows both).",
   "example": "compliance_CSCR2010_eccentricityRatio = 100",
   "members": []
  },
  {
   "name": "NTC23_setbackRatio",
   "pattern": null,
   "group": "Shape",
   "dtype": "float",
   "unit": "dimensionless",
   "range": "",
   "description": "min(b1/L1, b2/L2) dual-configuration setback ratio (NTC-23). Plan-irregularity parameter of NTC-23 (Mexico).",
   "values": [],
   "produced_by": "footprint_attributes.shape.NTC23.setbackRatio",
   "also_produced_by": [
    "exposure_database.run_attributes (calls footprint_attributes.run)"
   ],
   "derived_from": [
    "geometry"
   ],
   "legacy_names": [],
   "notes": "Request all columns of the code with `attributes=['NTC23']`. Footprints are projected to a metric CRS first.",
   "example": "NTC23_setbackRatio = 0.12",
   "members": []
  },
  {
   "name": "compliance_NTC23_setbackRatio",
   "pattern": null,
   "group": "Shape",
   "dtype": "float",
   "unit": "score",
   "range": "0 to 100",
   "description": "Score of `NTC23_setbackRatio` against the limit of NTC-23 (Mexico) (100 satisfies the code limit, 0 is the worst violation).",
   "values": [
    {
     "value": "regular (score 100)",
     "meaning": "`NTC23_setbackRatio` <= 0.4"
    },
    {
     "value": "irregular (score 0)",
     "meaning": "`NTC23_setbackRatio` > 0.4"
    }
   ],
   "produced_by": "footprint_attributes.shape.NTC23 (config.NTC23_LIMITS, compliance_score)",
   "also_produced_by": [
    "exposure_database.run_attributes (calls footprint_attributes.run)"
   ],
   "derived_from": [
    "NTC23_setbackRatio"
   ],
   "legacy_names": [],
   "notes": "The label of each range is listed in the table; the column holds the numeric score (the table shows both).",
   "example": "compliance_NTC23_setbackRatio = 100",
   "members": []
  },
  {
   "name": "NTC23_holeRatio",
   "pattern": null,
   "group": "Shape",
   "dtype": "float",
   "unit": "dimensionless",
   "range": "",
   "description": "Worst hole's own-MBB width / through-centroid footprint length (NTC-23). Plan-irregularity parameter of NTC-23 (Mexico).",
   "values": [],
   "produced_by": "footprint_attributes.shape.NTC23.holeRatio",
   "also_produced_by": [
    "exposure_database.run_attributes (calls footprint_attributes.run)"
   ],
   "derived_from": [
    "geometry"
   ],
   "legacy_names": [],
   "notes": "Request all columns of the code with `attributes=['NTC23']`. Footprints are projected to a metric CRS first.",
   "example": "NTC23_holeRatio = 0.12",
   "members": []
  },
  {
   "name": "compliance_NTC23_holeRatio",
   "pattern": null,
   "group": "Shape",
   "dtype": "float",
   "unit": "score",
   "range": "0 to 100",
   "description": "Score of `NTC23_holeRatio` against the limit of NTC-23 (Mexico) (100 satisfies the code limit, 0 is the worst violation).",
   "values": [
    {
     "value": "regular (score 100)",
     "meaning": "`NTC23_holeRatio` <= 0.4"
    },
    {
     "value": "irregular (score 0)",
     "meaning": "`NTC23_holeRatio` > 0.4"
    }
   ],
   "produced_by": "footprint_attributes.shape.NTC23 (config.NTC23_LIMITS, compliance_score)",
   "also_produced_by": [
    "exposure_database.run_attributes (calls footprint_attributes.run)"
   ],
   "derived_from": [
    "NTC23_holeRatio"
   ],
   "legacy_names": [],
   "notes": "The label of each range is listed in the table; the column holds the numeric score (the table shows both).",
   "example": "compliance_NTC23_holeRatio = 100",
   "members": []
  },
  {
   "name": "polsby_popper",
   "pattern": null,
   "group": "Shape",
   "dtype": "float",
   "unit": "dimensionless",
   "range": "(0, 1]",
   "description": "Polsby-Popper compactness index 4 pi A / P^2: near 1 for compact (near-circular) shapes, lower for elongated or irregular footprints. Courtyards are ignored.",
   "values": [],
   "produced_by": "footprint_attributes.shape.polsby_popper",
   "also_produced_by": [
    "exposure_database.run_attributes (calls footprint_attributes.run)"
   ],
   "derived_from": [
    "geometry"
   ],
   "legacy_names": [],
   "notes": "",
   "example": "polsby_popper = 0.7",
   "members": []
  },
  {
   "name": "convex_hull_irregularity",
   "pattern": null,
   "group": "Shape",
   "dtype": "float",
   "unit": "dimensionless",
   "range": "0 or more",
   "description": "(hull area - footprint area) / footprint area: 0 for a convex shape, higher for deeper or larger setbacks. Interior holes are filled.",
   "values": [],
   "produced_by": "footprint_attributes.shape.convex_hull_irregularity",
   "also_produced_by": [
    "exposure_database.run_attributes (calls footprint_attributes.run)"
   ],
   "derived_from": [
    "geometry"
   ],
   "legacy_names": [],
   "notes": "",
   "example": "convex_hull_irregularity = 0.7",
   "members": []
  },
  {
   "name": "inertia_circle_ratio",
   "pattern": null,
   "group": "Shape",
   "dtype": "float",
   "unit": "dimensionless",
   "range": "(0, 1]",
   "description": "Polar inertia of the circle with the same area divided by that of the footprint: 1 for a circle, lower for irregular shapes.",
   "values": [],
   "produced_by": "footprint_attributes.shape.inertia_circle_ratio",
   "also_produced_by": [
    "exposure_database.run_attributes (calls footprint_attributes.run)"
   ],
   "derived_from": [
    "geometry"
   ],
   "legacy_names": [],
   "notes": "",
   "example": "inertia_circle_ratio = 0.7",
   "members": []
  },
  {
   "name": "slenderness_inertia",
   "pattern": null,
   "group": "Shape",
   "dtype": "float",
   "unit": "dimensionless",
   "range": "1 or more",
   "description": "Plan slenderness L1/L2 via inertia method: long side over short side of the plan.",
   "values": [],
   "produced_by": "footprint_attributes.shape.slenderness.inertia",
   "also_produced_by": [
    "exposure_database.run_attributes (calls footprint_attributes.run)"
   ],
   "derived_from": [
    "geometry"
   ],
   "legacy_names": [],
   "notes": "`inertia` takes the sides from the principal axes of inertia.",
   "example": "slenderness_inertia = 1.8",
   "members": []
  },
  {
   "name": "compliance_EC8_slenderness_inertia",
   "pattern": null,
   "group": "Shape",
   "dtype": "float",
   "unit": "score",
   "range": "0 to 100",
   "description": "Score of `slenderness_inertia` against the Eurocode 8 plan slenderness limit.",
   "values": [
    {
     "value": "regular (score 100)",
     "meaning": "`slenderness_inertia` <= 4"
    },
    {
     "value": "irregular (score 0)",
     "meaning": "`slenderness_inertia` > 4"
    }
   ],
   "produced_by": "footprint_attributes.shape.slenderness.inertia (config.SLENDERNESS_LIMITS['EC8'])",
   "also_produced_by": [
    "exposure_database.run_attributes (calls footprint_attributes.run)"
   ],
   "derived_from": [
    "slenderness_inertia"
   ],
   "legacy_names": [],
   "notes": "",
   "example": "compliance_EC8_slenderness_inertia = 100",
   "members": []
  },
  {
   "name": "slenderness_bbox",
   "pattern": null,
   "group": "Shape",
   "dtype": "float",
   "unit": "dimensionless",
   "range": "1 or more",
   "description": "Plan slenderness L1/L2 via bbox method: long side over short side of the plan.",
   "values": [],
   "produced_by": "footprint_attributes.shape.slenderness.bbox",
   "also_produced_by": [
    "exposure_database.run_attributes (calls footprint_attributes.run)"
   ],
   "derived_from": [
    "geometry"
   ],
   "legacy_names": [],
   "notes": "`bbox` takes the sides from the minimum bounding box.",
   "example": "slenderness_bbox = 1.8",
   "members": []
  },
  {
   "name": "compliance_EC8_slenderness_bbox",
   "pattern": null,
   "group": "Shape",
   "dtype": "float",
   "unit": "score",
   "range": "0 to 100",
   "description": "Score of `slenderness_bbox` against the Eurocode 8 plan slenderness limit.",
   "values": [
    {
     "value": "regular (score 100)",
     "meaning": "`slenderness_bbox` <= 4"
    },
    {
     "value": "irregular (score 0)",
     "meaning": "`slenderness_bbox` > 4"
    }
   ],
   "produced_by": "footprint_attributes.shape.slenderness.bbox (config.SLENDERNESS_LIMITS['EC8'])",
   "also_produced_by": [
    "exposure_database.run_attributes (calls footprint_attributes.run)"
   ],
   "derived_from": [
    "slenderness_bbox"
   ],
   "legacy_names": [],
   "notes": "",
   "example": "compliance_EC8_slenderness_bbox = 100",
   "members": []
  },
  {
   "name": "blockPosition",
   "pattern": null,
   "group": "Position",
   "dtype": "string",
   "unit": "",
   "range": "",
   "description": "Position of the building in its urban block, from the walls it shares with neighbours (decreasing priority: torque, confined, corner, lateral, isolated).",
   "values": [
    {
     "value": "isolated",
     "meaning": "touches no neighbour"
    },
    {
     "value": "lateral",
     "meaning": "touches neighbours on one side (resultant contact force above 0.166)"
    },
    {
     "value": "corner",
     "meaning": "touches on two perpendicular sides (weighted angle between forces above 0.78 rad, about 45 deg)"
    },
    {
     "value": "confined",
     "meaning": "touches on two opposite sides (confinement ratio above 0.2)"
    },
    {
     "value": "torque",
     "meaning": "confined or corner building with high angular acceleration (above 2.133): potentially damaging torsional response"
    }
   ],
   "produced_by": "footprint_attributes.position.block_position (position())",
   "also_produced_by": [
    "exposure_database.run_attributes (calls footprint_attributes.run)"
   ],
   "derived_from": [
    "contact_force",
    "contact_confinementRatio",
    "contact_angularAcc",
    "contact_angle",
    "height"
   ],
   "legacy_names": [],
   "notes": "Walls closer than 0.1 m count as shared (digitisation noise). The thresholds can be changed in `footprint_attributes.config.POSITION_DEFAULTS`. Footprints need a height: missing heights are filled with the median for this step only.",
   "example": "lateral",
   "members": []
  },
  {
   "name": "contact_force",
   "pattern": null,
   "group": "Position",
   "dtype": "float",
   "unit": "dimensionless",
   "range": "0 or more",
   "description": "Magnitude of the resultant contact force of the neighbours' walls, normalised by the square root of the footprint area. A virtual unit pressure acts on every shared wall; force is proportional to wall length times height.",
   "values": [],
   "produced_by": "footprint_attributes.position.contact_forces_df",
   "also_produced_by": [
    "exposure_database.run_attributes (calls footprint_attributes.run)"
   ],
   "derived_from": [
    "geometry",
    "height"
   ],
   "legacy_names": [],
   "notes": "0 for isolated buildings.",
   "example": "0.42",
   "members": []
  },
  {
   "name": "contact_confinementRatio",
   "pattern": null,
   "group": "Position",
   "dtype": "float",
   "unit": "dimensionless",
   "range": "0 to 1",
   "description": "Share of the total wall force that is opposed by other wall forces: 0 for no opposed walls, 1 for two equal opposite walls.",
   "values": [],
   "produced_by": "footprint_attributes.position.contact_forces_df",
   "also_produced_by": [
    "exposure_database.run_attributes (calls footprint_attributes.run)"
   ],
   "derived_from": [
    "geometry",
    "height"
   ],
   "legacy_names": [],
   "notes": "",
   "example": "0.35",
   "members": []
  },
  {
   "name": "contact_angularAcc",
   "pattern": null,
   "group": "Position",
   "dtype": "float",
   "unit": "dimensionless",
   "range": "0 or more",
   "description": "Angular-acceleration proxy of the contact forces: momentum times area over the polar inertia I_z.",
   "values": [],
   "produced_by": "footprint_attributes.position.contact_forces_df",
   "also_produced_by": [
    "exposure_database.run_attributes (calls footprint_attributes.run)"
   ],
   "derived_from": [
    "geometry",
    "height"
   ],
   "legacy_names": [],
   "notes": "",
   "example": "1.1",
   "members": []
  },
  {
   "name": "contact_angle",
   "pattern": null,
   "group": "Position",
   "dtype": "float",
   "unit": "radians",
   "range": "0 or more",
   "description": "Force-weighted mean angle between the individual wall forces and the resultant.",
   "values": [],
   "produced_by": "footprint_attributes.position.contact_forces_df",
   "also_produced_by": [
    "exposure_database.run_attributes (calls footprint_attributes.run)"
   ],
   "derived_from": [
    "geometry",
    "height"
   ],
   "legacy_names": [],
   "notes": "",
   "example": "0.6",
   "members": []
  },
  {
   "name": "contact_height",
   "pattern": null,
   "group": "Position",
   "dtype": "float",
   "unit": "m",
   "range": "",
   "description": "Height of the building used in the contact-force calculation (missing heights are replaced by the median).",
   "values": [],
   "produced_by": "footprint_attributes.position.position",
   "also_produced_by": [
    "exposure_database.run_attributes (calls footprint_attributes.run)"
   ],
   "derived_from": [
    "height"
   ],
   "legacy_names": [],
   "notes": "Kept by footprint_attributes so a later call can undo the height scaling.",
   "example": "9.6",
   "members": []
  },
  {
   "name": "bearing",
   "pattern": null,
   "group": "Position",
   "dtype": "float",
   "unit": "degrees clockwise from north",
   "range": "0 to 360",
   "description": "Direction of the building from the principal axes of inertia of the footprint.",
   "values": [],
   "produced_by": "footprint_attributes.direction.inertia",
   "also_produced_by": [
    "exposure_database.run_attributes (calls footprint_attributes.run)"
   ],
   "derived_from": [
    "geometry"
   ],
   "legacy_names": [],
   "notes": "",
   "example": "87.5",
   "members": []
  },
  {
   "name": "contact_resultant",
   "pattern": null,
   "group": "Position",
   "dtype": "float",
   "unit": "dimensionless",
   "range": "0 or more; empty without contacts",
   "description": "Magnitude of the net wall-contact force of buildings that touch another (the same vector as the arrows of the map).",
   "values": [],
   "produced_by": "exposure_database.thematic.force_attributes",
   "also_produced_by": [
    "exposure_database.run_attributes (sizes=True)",
    "footprint_attributes.position.contact_force_vectors (the vectors)"
   ],
   "derived_from": [
    "geometry",
    "height"
   ],
   "legacy_names": [],
   "notes": "",
   "example": "3.2",
   "members": []
  },
  {
   "name": "contact_resultant_dir",
   "pattern": null,
   "group": "Position",
   "dtype": "float",
   "unit": "degrees clockwise from north",
   "range": "0 to 360; empty without contacts",
   "description": "Bearing of the resultant wall-contact force, pointing towards the side where the neighbours touch the building (equal and opposite to the force they exert on it).",
   "values": [],
   "produced_by": "exposure_database.thematic.force_attributes",
   "also_produced_by": [
    "exposure_database.run_attributes (sizes=True)"
   ],
   "derived_from": [
    "geometry",
    "height"
   ],
   "legacy_names": [],
   "notes": "",
   "example": "90",
   "members": []
  },
  {
   "name": "size_L1",
   "pattern": null,
   "group": "Sizes",
   "dtype": "float",
   "unit": "metres",
   "range": "0 or more",
   "description": "Long side of the minimum bounding box of the footprint.",
   "values": [],
   "produced_by": "exposure_database.thematic.size_attributes",
   "also_produced_by": [
    "exposure_database.run_attributes (sizes=True)",
    "footprint_attributes.geometry.min_bounding_box (L1, L2)"
   ],
   "derived_from": [
    "geometry"
   ],
   "legacy_names": [],
   "notes": "The map draws L1, L2, a1, a2, b and c as arrows (Building sizes topic).",
   "example": "size_L1 = 12.4",
   "members": []
  },
  {
   "name": "size_L2",
   "pattern": null,
   "group": "Sizes",
   "dtype": "float",
   "unit": "metres",
   "range": "0 or more",
   "description": "Short side of the minimum bounding box.",
   "values": [],
   "produced_by": "exposure_database.thematic.size_attributes",
   "also_produced_by": [
    "exposure_database.run_attributes (sizes=True)",
    "footprint_attributes.geometry.min_bounding_box (L1, L2)"
   ],
   "derived_from": [
    "geometry"
   ],
   "legacy_names": [],
   "notes": "",
   "example": "size_L2 = 12.4",
   "members": []
  },
  {
   "name": "size_a1",
   "pattern": null,
   "group": "Sizes",
   "dtype": "float",
   "unit": "metres",
   "range": "0 or more",
   "description": "Length of the main rectangle of the footprint along axis 1 (the setback-free body).",
   "values": [],
   "produced_by": "exposure_database.thematic.size_attributes",
   "also_produced_by": [
    "exposure_database.run_attributes (sizes=True)",
    "footprint_attributes.geometry.min_bounding_box (L1, L2)"
   ],
   "derived_from": [
    "geometry"
   ],
   "legacy_names": [],
   "notes": "",
   "example": "size_a1 = 12.4",
   "members": []
  },
  {
   "name": "size_a2",
   "pattern": null,
   "group": "Sizes",
   "dtype": "float",
   "unit": "metres",
   "range": "0 or more",
   "description": "Length of the main rectangle along axis 2.",
   "values": [],
   "produced_by": "exposure_database.thematic.size_attributes",
   "also_produced_by": [
    "exposure_database.run_attributes (sizes=True)",
    "footprint_attributes.geometry.min_bounding_box (L1, L2)"
   ],
   "derived_from": [
    "geometry"
   ],
   "legacy_names": [],
   "notes": "",
   "example": "size_a2 = 12.4",
   "members": []
  },
  {
   "name": "size_b",
   "pattern": null,
   "group": "Sizes",
   "dtype": "float",
   "unit": "metres",
   "range": "0 or more",
   "description": "Width of the dominant setback, measured along its axis.",
   "values": [],
   "produced_by": "exposure_database.thematic.size_attributes",
   "also_produced_by": [
    "exposure_database.run_attributes (sizes=True)",
    "footprint_attributes.geometry.min_bounding_box (L1, L2)"
   ],
   "derived_from": [
    "geometry"
   ],
   "legacy_names": [],
   "notes": "",
   "example": "size_b = 12.4",
   "members": []
  },
  {
   "name": "size_c",
   "pattern": null,
   "group": "Sizes",
   "dtype": "float",
   "unit": "metres",
   "range": "0 or more",
   "description": "Depth of the dominant setback, across its axis.",
   "values": [],
   "produced_by": "exposure_database.thematic.size_attributes",
   "also_produced_by": [
    "exposure_database.run_attributes (sizes=True)",
    "footprint_attributes.geometry.min_bounding_box (L1, L2)"
   ],
   "derived_from": [
    "geometry"
   ],
   "legacy_names": [],
   "notes": "",
   "example": "size_c = 12.4",
   "members": []
  },
  {
   "name": "size_setback_ratio",
   "pattern": null,
   "group": "Sizes",
   "dtype": "float",
   "unit": "dimensionless",
   "range": "0 or more",
   "description": "`size_b` divided by the side of the bounding box it is measured along.",
   "values": [],
   "produced_by": "exposure_database.thematic.size_attributes",
   "also_produced_by": [
    "exposure_database.run_attributes (sizes=True)",
    "footprint_attributes.geometry.min_bounding_box (L1, L2)"
   ],
   "derived_from": [
    "geometry"
   ],
   "legacy_names": [],
   "notes": "",
   "example": "size_setback_ratio = 12.4",
   "members": []
  },
  {
   "name": "size_dir1",
   "pattern": null,
   "group": "Sizes",
   "dtype": "float",
   "unit": "degrees clockwise from north",
   "range": "0 to 360",
   "description": "Bearing of the long side (axis 1).",
   "values": [],
   "produced_by": "exposure_database.thematic.size_attributes",
   "also_produced_by": [
    "exposure_database.run_attributes (sizes=True)",
    "footprint_attributes.geometry.min_bounding_box (L1, L2)"
   ],
   "derived_from": [
    "geometry"
   ],
   "legacy_names": [],
   "notes": "",
   "example": "size_dir1 = 12.4",
   "members": []
  },
  {
   "name": "size_dir2",
   "pattern": null,
   "group": "Sizes",
   "dtype": "float",
   "unit": "degrees clockwise from north",
   "range": "0 to 360",
   "description": "Bearing of the short side (axis 2).",
   "values": [],
   "produced_by": "exposure_database.thematic.size_attributes",
   "also_produced_by": [
    "exposure_database.run_attributes (sizes=True)",
    "footprint_attributes.geometry.min_bounding_box (L1, L2)"
   ],
   "derived_from": [
    "geometry"
   ],
   "legacy_names": [],
   "notes": "",
   "example": "size_dir2 = 12.4",
   "members": []
  },
  {
   "name": "size_b_dir",
   "pattern": null,
   "group": "Sizes",
   "dtype": "float",
   "unit": "degrees clockwise from north",
   "range": "0 to 360",
   "description": "Bearing of the dominant setback width `b`.",
   "values": [],
   "produced_by": "exposure_database.thematic.size_attributes",
   "also_produced_by": [
    "exposure_database.run_attributes (sizes=True)",
    "footprint_attributes.geometry.min_bounding_box (L1, L2)"
   ],
   "derived_from": [
    "geometry"
   ],
   "legacy_names": [],
   "notes": "",
   "example": "size_b_dir = 12.4",
   "members": []
  },
  {
   "name": "size_c_dir",
   "pattern": null,
   "group": "Sizes",
   "dtype": "float",
   "unit": "degrees clockwise from north",
   "range": "0 to 360",
   "description": "Bearing of the dominant setback depth `c`.",
   "values": [],
   "produced_by": "exposure_database.thematic.size_attributes",
   "also_produced_by": [
    "exposure_database.run_attributes (sizes=True)",
    "footprint_attributes.geometry.min_bounding_box (L1, L2)"
   ],
   "derived_from": [
    "geometry"
   ],
   "legacy_names": [],
   "notes": "",
   "example": "size_c_dir = 12.4",
   "members": []
  },
  {
   "name": null,
   "pattern": "diff_<a>_minus_<b>",
   "group": "Derived",
   "dtype": "float",
   "unit": "m",
   "range": "",
   "description": "Difference in height between two sources, `a - b`, rounded to 2 decimals, for every pair of available `<source>_height` columns (better source first).",
   "values": [],
   "produced_by": "exposure_database.thematic.derive_columns (added when the map is built)",
   "also_produced_by": [],
   "derived_from": [
    "<a>",
    "<b>"
   ],
   "legacy_names": [],
   "notes": "Both names are full height columns, e.g. `diff_overture_height_minus_gba_height`. Empty where one source has no value.",
   "example": "diff_overture_height_minus_gba_height = 2.0",
   "members": [
    "diff_photo_height_minus_cadaster_height",
    "diff_photo_height_minus_vantor_height",
    "diff_photo_height_minus_survey_height",
    "diff_photo_height_minus_overture_height",
    "diff_photo_height_minus_osm_height",
    "diff_photo_height_minus_gba_height",
    "diff_photo_height_minus_microsoft_height",
    "diff_cadaster_height_minus_vantor_height",
    "diff_cadaster_height_minus_survey_height",
    "diff_cadaster_height_minus_overture_height",
    "diff_cadaster_height_minus_osm_height",
    "diff_cadaster_height_minus_gba_height",
    "diff_cadaster_height_minus_microsoft_height",
    "diff_vantor_height_minus_survey_height",
    "diff_vantor_height_minus_overture_height",
    "diff_vantor_height_minus_osm_height",
    "diff_vantor_height_minus_gba_height",
    "diff_vantor_height_minus_microsoft_height",
    "diff_survey_height_minus_overture_height",
    "diff_survey_height_minus_osm_height",
    "diff_survey_height_minus_gba_height",
    "diff_survey_height_minus_microsoft_height",
    "diff_overture_height_minus_osm_height",
    "diff_overture_height_minus_gba_height",
    "diff_overture_height_minus_microsoft_height",
    "diff_osm_height_minus_gba_height",
    "diff_osm_height_minus_microsoft_height",
    "diff_gba_height_minus_microsoft_height"
   ]
  },
  {
   "name": "height_source_range",
   "pattern": null,
   "group": "Derived",
   "dtype": "float",
   "unit": "m",
   "range": "0 or more; empty with fewer than two sources",
   "description": "Largest minus smallest height among the available `<source>_height` columns: how much the sources disagree.",
   "values": [],
   "produced_by": "exposure_database.thematic.derive_columns (added when the map is built)",
   "also_produced_by": [],
   "derived_from": [
    "<source>_height"
   ],
   "legacy_names": [],
   "notes": "",
   "example": "4.5",
   "members": []
  },
  {
   "name": null,
   "pattern": "diff_year_<a>_minus_<b>",
   "group": "Derived",
   "dtype": "float",
   "unit": "years",
   "range": "",
   "description": "Difference between two year sources, `a - b`. The sources are cadaster (`cadaster_year`), survey (`survey_year`), wsf (`first_construction_wsf`) and ghsl (`first_construction_ghsl`).",
   "values": [],
   "produced_by": "exposure_database.thematic.derive_columns (added when the map is built)",
   "also_produced_by": [],
   "derived_from": [
    "cadaster_year",
    "survey_year",
    "first_construction_wsf",
    "first_construction_ghsl"
   ],
   "legacy_names": [],
   "notes": "",
   "example": "diff_year_cadaster_minus_wsf = 5",
   "members": [
    "diff_year_cadaster_minus_survey",
    "diff_year_cadaster_minus_wsf",
    "diff_year_cadaster_minus_ghsl",
    "diff_year_survey_minus_wsf",
    "diff_year_survey_minus_ghsl",
    "diff_year_wsf_minus_ghsl"
   ]
  },
  {
   "name": "modification_span_years",
   "pattern": null,
   "group": "Derived",
   "dtype": "float",
   "unit": "years",
   "range": "",
   "description": "`last_modification_year - first_construction_year`: how long ago the building was last changed after it was built.",
   "values": [],
   "produced_by": "exposure_database.thematic.derive_columns (added when the map is built)",
   "also_produced_by": [],
   "derived_from": [
    "first_construction_year",
    "last_modification_year"
   ],
   "legacy_names": [],
   "notes": "",
   "example": "15",
   "members": []
  },
  {
   "name": "_arr_L1",
   "pattern": null,
   "group": "Map-only",
   "dtype": "list of int",
   "unit": "",
   "range": "",
   "description": "Arrow of the long plan dimension, through the centroid along the box axis.",
   "values": [],
   "produced_by": "exposure_database.thematic.arrow_columns",
   "also_produced_by": [],
   "derived_from": [
    "geometry",
    "height"
   ],
   "legacy_names": [],
   "notes": "Hidden column used only by the interactive map: it is not saved in the GeoPackage and never shown in the popup. Each value is a flat list `[x1, y1, x2, y2, ...]` of segments in integer decimetres east/north of the centre of the building's bounding box.",
   "example": "[0, 0, 120, 0]",
   "members": []
  },
  {
   "name": "_arr_L2",
   "pattern": null,
   "group": "Map-only",
   "dtype": "list of int",
   "unit": "",
   "range": "",
   "description": "Arrow of the short plan dimension.",
   "values": [],
   "produced_by": "exposure_database.thematic.arrow_columns",
   "also_produced_by": [],
   "derived_from": [
    "geometry",
    "height"
   ],
   "legacy_names": [],
   "notes": "Hidden column used only by the interactive map: it is not saved in the GeoPackage and never shown in the popup. Each value is a flat list `[x1, y1, x2, y2, ...]` of segments in integer decimetres east/north of the centre of the building's bounding box.",
   "example": "[0, 0, 120, 0]",
   "members": []
  },
  {
   "name": "_arr_a1",
   "pattern": null,
   "group": "Map-only",
   "dtype": "list of int",
   "unit": "",
   "range": "",
   "description": "Dimension line of the main rectangle along axis 1.",
   "values": [],
   "produced_by": "exposure_database.thematic.arrow_columns",
   "also_produced_by": [],
   "derived_from": [
    "geometry",
    "height"
   ],
   "legacy_names": [],
   "notes": "Hidden column used only by the interactive map: it is not saved in the GeoPackage and never shown in the popup. Each value is a flat list `[x1, y1, x2, y2, ...]` of segments in integer decimetres east/north of the centre of the building's bounding box.",
   "example": "[0, 0, 120, 0]",
   "members": []
  },
  {
   "name": "_arr_a2",
   "pattern": null,
   "group": "Map-only",
   "dtype": "list of int",
   "unit": "",
   "range": "",
   "description": "Dimension line of the main rectangle along axis 2.",
   "values": [],
   "produced_by": "exposure_database.thematic.arrow_columns",
   "also_produced_by": [],
   "derived_from": [
    "geometry",
    "height"
   ],
   "legacy_names": [],
   "notes": "Hidden column used only by the interactive map: it is not saved in the GeoPackage and never shown in the popup. Each value is a flat list `[x1, y1, x2, y2, ...]` of segments in integer decimetres east/north of the centre of the building's bounding box.",
   "example": "[0, 0, 120, 0]",
   "members": []
  },
  {
   "name": "_arr_b",
   "pattern": null,
   "group": "Map-only",
   "dtype": "list of int",
   "unit": "",
   "range": "",
   "description": "Dimension line of the dominant setback width, drawn at the setback itself.",
   "values": [],
   "produced_by": "exposure_database.thematic.arrow_columns",
   "also_produced_by": [],
   "derived_from": [
    "geometry",
    "height"
   ],
   "legacy_names": [],
   "notes": "Hidden column used only by the interactive map: it is not saved in the GeoPackage and never shown in the popup. Each value is a flat list `[x1, y1, x2, y2, ...]` of segments in integer decimetres east/north of the centre of the building's bounding box.",
   "example": "[0, 0, 120, 0]",
   "members": []
  },
  {
   "name": "_arr_c",
   "pattern": null,
   "group": "Map-only",
   "dtype": "list of int",
   "unit": "",
   "range": "",
   "description": "Dimension line of the dominant setback depth.",
   "values": [],
   "produced_by": "exposure_database.thematic.arrow_columns",
   "also_produced_by": [],
   "derived_from": [
    "geometry",
    "height"
   ],
   "legacy_names": [],
   "notes": "Hidden column used only by the interactive map: it is not saved in the GeoPackage and never shown in the popup. Each value is a flat list `[x1, y1, x2, y2, ...]` of segments in integer decimetres east/north of the centre of the building's bounding box.",
   "example": "[0, 0, 120, 0]",
   "members": []
  },
  {
   "name": "_arr_forces",
   "pattern": null,
   "group": "Map-only",
   "dtype": "list of int",
   "unit": "",
   "range": "",
   "description": "One arrow per touching wall, at the wall's midpoint; all arrows share one scale.",
   "values": [],
   "produced_by": "exposure_database.thematic.arrow_columns",
   "also_produced_by": [],
   "derived_from": [
    "geometry",
    "height"
   ],
   "legacy_names": [],
   "notes": "Hidden column used only by the interactive map: it is not saved in the GeoPackage and never shown in the popup. Each value is a flat list `[x1, y1, x2, y2, ...]` of segments in integer decimetres east/north of the centre of the building's bounding box.",
   "example": "[0, 0, 120, 0]",
   "members": []
  },
  {
   "name": "_arr_resultant",
   "pattern": null,
   "group": "Map-only",
   "dtype": "list of int",
   "unit": "",
   "range": "",
   "description": "The net contact force, at the building centroid, on the same scale as `_arr_forces`.",
   "values": [],
   "produced_by": "exposure_database.thematic.arrow_columns",
   "also_produced_by": [],
   "derived_from": [
    "geometry",
    "height"
   ],
   "legacy_names": [],
   "notes": "Hidden column used only by the interactive map: it is not saved in the GeoPackage and never shown in the popup. Each value is a flat list `[x1, y1, x2, y2, ...]` of segments in integer decimetres east/north of the centre of the building's bounding box.",
   "example": "[0, 0, 120, 0]",
   "members": []
  }
 ],
 "columns": [
  {
   "name": "id",
   "entry": 0
  },
  {
   "name": "id_original",
   "entry": 1
  },
  {
   "name": "geometry_source",
   "entry": 2
  },
  {
   "name": "geometry",
   "entry": 3
  },
  {
   "name": "photo_height",
   "entry": 4
  },
  {
   "name": "cadaster_height",
   "entry": 4
  },
  {
   "name": "vantor_height",
   "entry": 4
  },
  {
   "name": "survey_height",
   "entry": 4
  },
  {
   "name": "overture_height",
   "entry": 4
  },
  {
   "name": "osm_height",
   "entry": 4
  },
  {
   "name": "gba_height",
   "entry": 4
  },
  {
   "name": "microsoft_height",
   "entry": 4
  },
  {
   "name": "cadaster_n_floors",
   "entry": 5
  },
  {
   "name": "survey_n_floors",
   "entry": 5
  },
  {
   "name": "overture_n_floors",
   "entry": 5
  },
  {
   "name": "osm_n_floors",
   "entry": 5
  },
  {
   "name": "height",
   "entry": 6
  },
  {
   "name": "height_source",
   "entry": 7
  },
  {
   "name": "height_column",
   "entry": 8
  },
  {
   "name": "n_floors",
   "entry": 9
  },
  {
   "name": "n_floors_source",
   "entry": 10
  },
  {
   "name": "n_floors_column",
   "entry": 11
  },
  {
   "name": "first_construction_year",
   "entry": 12
  },
  {
   "name": "last_modification_year",
   "entry": 13
  },
  {
   "name": "year",
   "entry": 14
  },
  {
   "name": "year_source",
   "entry": 15
  },
  {
   "name": "cadaster_year",
   "entry": 16
  },
  {
   "name": "survey_year",
   "entry": 17
  },
  {
   "name": "cadaster_first_construction_year",
   "entry": 18
  },
  {
   "name": "survey_first_construction_year",
   "entry": 18
  },
  {
   "name": "cadaster_last_modification_year",
   "entry": 19
  },
  {
   "name": "survey_last_modification_year",
   "entry": 19
  },
  {
   "name": "first_construction_wsf",
   "entry": 20
  },
  {
   "name": "first_construction_ghsl",
   "entry": 21
  },
  {
   "name": "first_construction_difference",
   "entry": 22
  },
  {
   "name": "construction_date_agreement",
   "entry": 23
  },
  {
   "name": "first_construction_consensus",
   "entry": 24
  },
  {
   "name": "wsf_valid",
   "entry": 25
  },
  {
   "name": "wsf_sampling_method",
   "entry": 25
  },
  {
   "name": "ghsl_first_period",
   "entry": 25
  },
  {
   "name": "ghsl_valid",
   "entry": 25
  },
  {
   "name": "ghsl_sampling_method",
   "entry": 25
  },
  {
   "name": "change_detected",
   "entry": 26
  },
  {
   "name": "change_year",
   "entry": 26
  },
  {
   "name": "change_years",
   "entry": 26
  },
  {
   "name": "change_year_status",
   "entry": 26
  },
  {
   "name": "change_interval_start",
   "entry": 26
  },
  {
   "name": "change_interval_end",
   "entry": 26
  },
  {
   "name": "change_year_uncertainty",
   "entry": 26
  },
  {
   "name": "change_confidence",
   "entry": 26
  },
  {
   "name": "change_type_probable",
   "entry": 26
  },
  {
   "name": "changed_pixel_fraction",
   "entry": 26
  },
  {
   "name": "first_observation_year",
   "entry": 26
  },
  {
   "name": "last_observation_year",
   "entry": 26
  },
  {
   "name": "roof_material",
   "entry": 27
  },
  {
   "name": "roof_majority_cluster",
   "entry": 28
  },
  {
   "name": "roof_majority_pixel_count",
   "entry": 29
  },
  {
   "name": "roof_majority_fraction",
   "entry": 30
  },
  {
   "name": "roof_second_cluster",
   "entry": 31
  },
  {
   "name": "roof_second_fraction",
   "entry": 32
  },
  {
   "name": "roof_valid_pixel_count",
   "entry": 33
  },
  {
   "name": "roof_total_pixel_count",
   "entry": 34
  },
  {
   "name": "roof_nodata_fraction",
   "entry": 35
  },
  {
   "name": "roof_cluster_distance_mean",
   "entry": 36
  },
  {
   "name": "roof_cluster_distance_margin",
   "entry": 37
  },
  {
   "name": "roof_shadow_dominated_flag",
   "entry": 38
  },
  {
   "name": "roof_classification_status",
   "entry": 39
  },
  {
   "name": "roof_building_id",
   "entry": 40
  },
  {
   "name": "roof_swir_albedo",
   "entry": 41
  },
  {
   "name": "roof_ndbi",
   "entry": 42
  },
  {
   "name": "roof_clay_ratio",
   "entry": 43
  },
  {
   "name": "roof_spectral_flatness",
   "entry": 44
  },
  {
   "name": "roof_brightness",
   "entry": 45
  },
  {
   "name": "roof_ndvi",
   "entry": 46
  },
  {
   "name": "roof_B02",
   "entry": 47
  },
  {
   "name": "roof_B03",
   "entry": 47
  },
  {
   "name": "roof_B04",
   "entry": 47
  },
  {
   "name": "roof_B05",
   "entry": 47
  },
  {
   "name": "roof_B06",
   "entry": 47
  },
  {
   "name": "roof_B07",
   "entry": 47
  },
  {
   "name": "roof_B08",
   "entry": 47
  },
  {
   "name": "roof_B8A",
   "entry": 47
  },
  {
   "name": "roof_B09",
   "entry": 47
  },
  {
   "name": "roof_B11",
   "entry": 47
  },
  {
   "name": "roof_B12",
   "entry": 47
  },
  {
   "name": "EC8_eccentricityRatio",
   "entry": 48
  },
  {
   "name": "compliance_EC8_eccentricityRatio",
   "entry": 49
  },
  {
   "name": "EC8_radiusRatio",
   "entry": 50
  },
  {
   "name": "compliance_EC8_radiusRatio",
   "entry": 51
  },
  {
   "name": "EC8_compactness",
   "entry": 52
  },
  {
   "name": "compliance_EC8_compactness",
   "entry": 53
  },
  {
   "name": "ASCE7_setbackRatio",
   "entry": 54
  },
  {
   "name": "compliance_ASCE7_setbackRatio",
   "entry": 55
  },
  {
   "name": "ASCE7_holeRatio",
   "entry": 56
  },
  {
   "name": "compliance_ASCE7_holeRatio",
   "entry": 57
  },
  {
   "name": "ASCE7_parallelityAngle",
   "entry": 58
  },
  {
   "name": "compliance_ASCE7_parallelityAngle",
   "entry": 59
  },
  {
   "name": "GNDTII_beta1_mainShapeSlenderness",
   "entry": 60
  },
  {
   "name": "compliance_GNDTII_beta1_mainShapeSlenderness",
   "entry": 61
  },
  {
   "name": "GNDTII_beta2_setbackRatio",
   "entry": 62
  },
  {
   "name": "compliance_GNDTII_beta2_setbackRatio",
   "entry": 63
  },
  {
   "name": "GNDTII_beta4_eccentricityRatio",
   "entry": 64
  },
  {
   "name": "compliance_GNDTII_beta4_eccentricityRatio",
   "entry": 65
  },
  {
   "name": "GNDTII_beta6_setbackSlenderness",
   "entry": 66
  },
  {
   "name": "compliance_GNDTII_beta6_setbackSlenderness",
   "entry": 67
  },
  {
   "name": "CSCR2010_eccentricityRatio",
   "entry": 68
  },
  {
   "name": "compliance_CSCR2010_eccentricityRatio",
   "entry": 69
  },
  {
   "name": "NTC23_setbackRatio",
   "entry": 70
  },
  {
   "name": "compliance_NTC23_setbackRatio",
   "entry": 71
  },
  {
   "name": "NTC23_holeRatio",
   "entry": 72
  },
  {
   "name": "compliance_NTC23_holeRatio",
   "entry": 73
  },
  {
   "name": "polsby_popper",
   "entry": 74
  },
  {
   "name": "convex_hull_irregularity",
   "entry": 75
  },
  {
   "name": "inertia_circle_ratio",
   "entry": 76
  },
  {
   "name": "slenderness_inertia",
   "entry": 77
  },
  {
   "name": "compliance_EC8_slenderness_inertia",
   "entry": 78
  },
  {
   "name": "slenderness_bbox",
   "entry": 79
  },
  {
   "name": "compliance_EC8_slenderness_bbox",
   "entry": 80
  },
  {
   "name": "blockPosition",
   "entry": 81
  },
  {
   "name": "contact_force",
   "entry": 82
  },
  {
   "name": "contact_confinementRatio",
   "entry": 83
  },
  {
   "name": "contact_angularAcc",
   "entry": 84
  },
  {
   "name": "contact_angle",
   "entry": 85
  },
  {
   "name": "contact_height",
   "entry": 86
  },
  {
   "name": "bearing",
   "entry": 87
  },
  {
   "name": "contact_resultant",
   "entry": 88
  },
  {
   "name": "contact_resultant_dir",
   "entry": 89
  },
  {
   "name": "size_L1",
   "entry": 90
  },
  {
   "name": "size_L2",
   "entry": 91
  },
  {
   "name": "size_a1",
   "entry": 92
  },
  {
   "name": "size_a2",
   "entry": 93
  },
  {
   "name": "size_b",
   "entry": 94
  },
  {
   "name": "size_c",
   "entry": 95
  },
  {
   "name": "size_setback_ratio",
   "entry": 96
  },
  {
   "name": "size_dir1",
   "entry": 97
  },
  {
   "name": "size_dir2",
   "entry": 98
  },
  {
   "name": "size_b_dir",
   "entry": 99
  },
  {
   "name": "size_c_dir",
   "entry": 100
  },
  {
   "name": "diff_photo_height_minus_cadaster_height",
   "entry": 101
  },
  {
   "name": "diff_photo_height_minus_vantor_height",
   "entry": 101
  },
  {
   "name": "diff_photo_height_minus_survey_height",
   "entry": 101
  },
  {
   "name": "diff_photo_height_minus_overture_height",
   "entry": 101
  },
  {
   "name": "diff_photo_height_minus_osm_height",
   "entry": 101
  },
  {
   "name": "diff_photo_height_minus_gba_height",
   "entry": 101
  },
  {
   "name": "diff_photo_height_minus_microsoft_height",
   "entry": 101
  },
  {
   "name": "diff_cadaster_height_minus_vantor_height",
   "entry": 101
  },
  {
   "name": "diff_cadaster_height_minus_survey_height",
   "entry": 101
  },
  {
   "name": "diff_cadaster_height_minus_overture_height",
   "entry": 101
  },
  {
   "name": "diff_cadaster_height_minus_osm_height",
   "entry": 101
  },
  {
   "name": "diff_cadaster_height_minus_gba_height",
   "entry": 101
  },
  {
   "name": "diff_cadaster_height_minus_microsoft_height",
   "entry": 101
  },
  {
   "name": "diff_vantor_height_minus_survey_height",
   "entry": 101
  },
  {
   "name": "diff_vantor_height_minus_overture_height",
   "entry": 101
  },
  {
   "name": "diff_vantor_height_minus_osm_height",
   "entry": 101
  },
  {
   "name": "diff_vantor_height_minus_gba_height",
   "entry": 101
  },
  {
   "name": "diff_vantor_height_minus_microsoft_height",
   "entry": 101
  },
  {
   "name": "diff_survey_height_minus_overture_height",
   "entry": 101
  },
  {
   "name": "diff_survey_height_minus_osm_height",
   "entry": 101
  },
  {
   "name": "diff_survey_height_minus_gba_height",
   "entry": 101
  },
  {
   "name": "diff_survey_height_minus_microsoft_height",
   "entry": 101
  },
  {
   "name": "diff_overture_height_minus_osm_height",
   "entry": 101
  },
  {
   "name": "diff_overture_height_minus_gba_height",
   "entry": 101
  },
  {
   "name": "diff_overture_height_minus_microsoft_height",
   "entry": 101
  },
  {
   "name": "diff_osm_height_minus_gba_height",
   "entry": 101
  },
  {
   "name": "diff_osm_height_minus_microsoft_height",
   "entry": 101
  },
  {
   "name": "diff_gba_height_minus_microsoft_height",
   "entry": 101
  },
  {
   "name": "height_source_range",
   "entry": 102
  },
  {
   "name": "diff_year_cadaster_minus_survey",
   "entry": 103
  },
  {
   "name": "diff_year_cadaster_minus_wsf",
   "entry": 103
  },
  {
   "name": "diff_year_cadaster_minus_ghsl",
   "entry": 103
  },
  {
   "name": "diff_year_survey_minus_wsf",
   "entry": 103
  },
  {
   "name": "diff_year_survey_minus_ghsl",
   "entry": 103
  },
  {
   "name": "diff_year_wsf_minus_ghsl",
   "entry": 103
  },
  {
   "name": "modification_span_years",
   "entry": 104
  },
  {
   "name": "_arr_L1",
   "entry": 105
  },
  {
   "name": "_arr_L2",
   "entry": 106
  },
  {
   "name": "_arr_a1",
   "entry": 107
  },
  {
   "name": "_arr_a2",
   "entry": 108
  },
  {
   "name": "_arr_b",
   "entry": 109
  },
  {
   "name": "_arr_c",
   "entry": 110
  },
  {
   "name": "_arr_forces",
   "entry": 111
  },
  {
   "name": "_arr_resultant",
   "entry": 112
  }
 ]
};
