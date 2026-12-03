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
   "name": "geometrySource",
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
     "meaning": "your own layer that has no source column of its own (`user_source=` renames it)"
    },
    {
     "value": "(your own values)",
     "meaning": "if your layer has a `geometrySource` (or old `source`) column its values are kept, so a layer can mix several sources"
    }
   ],
   "produced_by": "footprint_downloaders.download_footprints / load_user_footprints (schema.standardize)",
   "also_produced_by": [],
   "derived_from": [],
   "legacy_names": [
    "source",
    "geometry_source"
   ],
   "notes": "Footprints are merged without overlaps in the priority order of `sources` (default cadaster, overture, osm, vantor, gba, microsoft); your own layer ranks above every download and, on its own, nothing is downloaded unless you pass `sources=[...]` (see `fill_gaps`). The old column `source` held `user` for your own footprints.",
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
   "produced_by": "footprint_downloaders.download_footprints(attributes=True) (raw attribute columns of the sources; also the value columns of your own layer)",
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
   "notes": "Prefixes: `photo` (photogrammetry), `cadaster`, `vantor`, `survey` (field survey), `overture`, `osm`, `gba`, `microsoft`. A prefix of your own (`lidar_height`) is appended after the listed ones with a warning, or ranked where you list it in `height_priority`. The bare names `height` and `num_floors` are ambiguous and are never guessed: use `column_map={'height': 'survey_height'}`. Default `height_priority`: photo_height, cadaster_height, vantor_height, cadaster_nFloors, survey_height, survey_nFloors, overture_height, overture_nFloors, osm_height, osm_nFloors, gba_height, microsoft_height.",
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
   "pattern": "<source>_nFloors",
   "group": "Height",
   "dtype": "float",
   "unit": "floors",
   "range": "1 or more (smaller values are invalid)",
   "description": "Count of floors given by one source.",
   "values": [],
   "produced_by": "footprint_downloaders.download_footprints(attributes=True) (raw attribute columns of the sources; also the value columns of your own layer)",
   "also_produced_by": [
    "exposure_database.run_height / building_height.normalize_height_columns (renames legacy names)"
   ],
   "derived_from": [],
   "legacy_names": [
    "<source>_n_floors (every prefix)",
    "overture_num_floors -> overture_nFloors",
    "osm_levels -> osm_nFloors",
    "catastro_n_floors, cadastre_n_floors, cadastral_n_floors -> cadaster_nFloors",
    "field_n_floors -> survey_nFloors"
   ],
   "notes": "A column listed in `n_floors_priority` is a count of floors, not metres. Default `n_floors_priority`: cadaster_nFloors, survey_nFloors, overture_nFloors, osm_nFloors.",
   "example": "survey_nFloors = 4",
   "members": [
    "cadaster_nFloors",
    "survey_nFloors",
    "overture_nFloors",
    "osm_nFloors"
   ]
  },
  {
   "name": null,
   "pattern": "<prefix>_height (your own prefix)",
   "group": "Height",
   "dtype": "float",
   "unit": "m",
   "range": "2 m or more",
   "description": "A height column with a prefix of your own (for example `lidar_height`). The code never guesses its rank: it is appended after the listed columns with one warning, or ranked where you list it in `height_priority`.",
   "values": [],
   "produced_by": "building_height.normalize_height_columns (reads the column of your own layer)",
   "also_produced_by": [],
   "derived_from": [],
   "legacy_names": [],
   "notes": "`heightSource` is `user_survey` for an unknown prefix unless you map it with `source_names=`.",
   "example": "lidar_height = 8.7",
   "members": [
    "lidar_height"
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
    "<source>_nFloors"
   ],
   "legacy_names": [],
   "notes": "The floor height is 2.9 m, or the median `height / nFloors` of at least 50 buildings with a trusted floor count (cadaster, survey, Overture, OSM) and a trusted height (photo, cadaster, vantor, survey, Overture, OSM; never GBA or Microsoft). The value used is in `gdf.attrs['floor_height']` (with `floor_height_source` = user, median or default, and `floor_height_n`).",
   "example": "9.6",
   "members": []
  },
  {
   "name": "heightSource",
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
    "heightColumn"
   ],
   "legacy_names": [
    "height_source (it held the column name, e.g. `gba_height`; that is now `heightColumn`)"
   ],
   "notes": "The default map is photo->photo, cadaster->cadaster, vantor->vantor, survey->user_survey, overture->overture, osm->osm, gba->gba, microsoft->microsoft. A custom prefix gives `user_survey` unless you pass `source_names=`. The exact column is in `heightColumn`. Empty where no height is known.",
   "example": "gba",
   "members": []
  },
  {
   "name": "heightColumn",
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
     "value": "<source>_nFloors",
     "meaning": "a floor-count column that ranks in `height_priority`; its value was multiplied by the floor height"
    }
   ],
   "produced_by": "building_height.consolidate_heights",
   "also_produced_by": [
    "exposure_database.run_height (wraps it)"
   ],
   "derived_from": [],
   "legacy_names": [
    "height_column"
   ],
   "notes": "Use `heightSource` for the name of the source and this column for the exact column.",
   "example": "gba_height",
   "members": []
  },
  {
   "name": "nFloors",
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
    "<source>_nFloors",
    "height"
   ],
   "legacy_names": [
    "n_floors"
   ],
   "notes": "",
   "example": "3",
   "members": []
  },
  {
   "name": "nFloorsSource",
   "pattern": null,
   "group": "Height",
   "dtype": "string",
   "unit": "",
   "range": "",
   "description": "NAME of the source that gave `nFloors`.",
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
    "nFloorsColumn"
   ],
   "legacy_names": [
    "n_floors_source (it held the column name)"
   ],
   "notes": "",
   "example": "cadaster",
   "members": []
  },
  {
   "name": "nFloorsColumn",
   "pattern": null,
   "group": "Height",
   "dtype": "string",
   "unit": "",
   "range": "",
   "description": "Column that gave `nFloors`, or `height` when it was derived from the height.",
   "values": [
    {
     "value": "<source>_nFloors",
     "meaning": "a floor-count column, e.g. `cadaster_nFloors`"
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
   "legacy_names": [
    "n_floors_column"
   ],
   "notes": "",
   "example": "cadaster_nFloors",
   "members": []
  },
  {
   "name": "year",
   "pattern": null,
   "group": "Year",
   "dtype": "float",
   "unit": "year",
   "range": "calendar year; empty if unknown",
   "description": "Final year of the building: the more recent of its first construction and last modification year, taken from the best tier that has data: cadaster, then your survey, then remote sensing.",
   "values": [],
   "produced_by": "building_year.assign_years (compose_years)",
   "also_produced_by": [
    "exposure_database.run_year (calls building_year.assign_years)"
   ],
   "derived_from": [
    "cadaster_year",
    "survey_year",
    "rs_firstConstructionYear",
    "rs_lastModificationYear"
   ],
   "legacy_names": [],
   "notes": "The tier that was used is in `yearSource`.",
   "example": "2004",
   "members": []
  },
  {
   "name": "yearSource",
   "pattern": null,
   "group": "Year",
   "dtype": "string",
   "unit": "",
   "range": "",
   "description": "Which tier of data gave `year`.",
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
   "legacy_names": [
    "year_source"
   ],
   "notes": "",
   "example": "remote_sensing",
   "members": []
  },
  {
   "name": "rs_firstConstructionYear",
   "pattern": null,
   "group": "Year",
   "dtype": "float",
   "unit": "year",
   "range": "calendar year; empty if unknown",
   "description": "Remote-sensing estimate of the year the building was first built: the WSF Evolution year, falling back to the first GHSL epoch.",
   "values": [],
   "produced_by": "building_year.assign_years (compose_years)",
   "also_produced_by": [
    "exposure_database.run_year (calls building_year.assign_years)",
    "building_year.pipeline_urbanization (the raw estimate)"
   ],
   "derived_from": [
    "wsf_firstConstructionYear",
    "ghsl_firstConstructionYear"
   ],
   "legacy_names": [
    "first_construction_year"
   ],
   "notes": "Only remote-sensing values: it is empty where a cadaster or survey year decided (see `yearSource`).",
   "example": "1987",
   "members": []
  },
  {
   "name": "rs_lastModificationYear",
   "pattern": null,
   "group": "Year",
   "dtype": "float",
   "unit": "year",
   "range": "calendar year; empty if unknown",
   "description": "Remote-sensing estimate of the last modification: the year of the change detected from Landsat and Sentinel-2 time series. A value not after the construction year is dropped as inconsistent.",
   "values": [],
   "produced_by": "building_year.assign_years (compose_years)",
   "also_produced_by": [
    "exposure_database.run_year (calls building_year.assign_years)"
   ],
   "derived_from": [
    "rs_changeYear",
    "rs_changeDetected"
   ],
   "legacy_names": [
    "last_modification_year"
   ],
   "notes": "Only remote-sensing values: empty where a cadaster or survey year decided.",
   "example": "2004",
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
   "produced_by": "footprint_downloaders.download_footprints(attributes=True) (value column of the footprints)",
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
   "produced_by": "footprint_downloaders.load_user_footprints (value column of your own layer)",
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
   "pattern": "<source>_firstConstructionYear",
   "group": "Year",
   "dtype": "float",
   "unit": "year",
   "range": "calendar year",
   "description": "First-construction year given by the cadaster or by your survey (takes precedence over `<source>_year`).",
   "values": [],
   "produced_by": "footprint_downloaders.load_user_footprints (value column of your own layer or of the cadaster)",
   "also_produced_by": [
    "building_year.compose_years (reads it)"
   ],
   "derived_from": [],
   "legacy_names": [
    "<source>_first_construction_year"
   ],
   "notes": "",
   "example": "cadaster_firstConstructionYear = 1975",
   "members": [
    "cadaster_firstConstructionYear",
    "survey_firstConstructionYear"
   ]
  },
  {
   "name": null,
   "pattern": "<source>_lastModificationYear",
   "group": "Year",
   "dtype": "float",
   "unit": "year",
   "range": "calendar year",
   "description": "Last-modification year given by the cadaster or by your survey.",
   "values": [],
   "produced_by": "footprint_downloaders.load_user_footprints (value column of your own layer or of the cadaster)",
   "also_produced_by": [
    "building_year.compose_years (reads it)"
   ],
   "derived_from": [],
   "legacy_names": [
    "<source>_last_modification_year"
   ],
   "notes": "",
   "example": "survey_lastModificationYear = 2010",
   "members": [
    "cadaster_lastModificationYear",
    "survey_lastModificationYear"
   ]
  },
  {
   "name": "wsf_firstConstructionYear",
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
   "legacy_names": [
    "first_construction_wsf"
   ],
   "notes": "",
   "example": "1992",
   "members": []
  },
  {
   "name": "ghsl_firstConstructionYear",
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
   "legacy_names": [
    "first_construction_ghsl"
   ],
   "notes": "",
   "example": "1990",
   "members": []
  },
  {
   "name": "rs_firstConstructionDifference",
   "pattern": null,
   "group": "Year",
   "dtype": "float",
   "unit": "years",
   "range": "0 or more; empty if one source is missing",
   "description": "Absolute difference in years between `wsf_firstConstructionYear` and `ghsl_firstConstructionYear`.",
   "values": [],
   "produced_by": "building_year.pipeline_urbanization",
   "also_produced_by": [
    "exposure_database.run_year (calls building_year.assign_years)"
   ],
   "derived_from": [
    "wsf_firstConstructionYear",
    "ghsl_firstConstructionYear"
   ],
   "legacy_names": [
    "first_construction_difference"
   ],
   "notes": "",
   "example": "3",
   "members": []
  },
  {
   "name": "rs_constructionDateAgreement",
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
    "rs_firstConstructionDifference"
   ],
   "legacy_names": [
    "construction_date_agreement"
   ],
   "notes": "",
   "example": "strong",
   "members": []
  },
  {
   "name": "rs_firstConstructionConsensus",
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
    "wsf_firstConstructionYear",
    "ghsl_firstConstructionYear"
   ],
   "legacy_names": [
    "first_construction_consensus"
   ],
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
   "legacy_names": [
    "wsf_sampling_method",
    "ghsl_sampling_method",
    "ghsl_first_period"
   ],
   "notes": "Not kept by `exposure_database.run_year`; available when you call building_year directly.",
   "example": "",
   "members": [
    "wsf_valid",
    "wsf_samplingMethod",
    "ghsl_firstPeriod",
    "ghsl_valid",
    "ghsl_samplingMethod"
   ]
  },
  {
   "name": null,
   "pattern": "rs_change* (change detection)",
   "group": "Year",
   "dtype": "mixed",
   "unit": "",
   "range": "",
   "description": "Change detection from Landsat and Sentinel-2 time series: whether a building changed, in which year, how sure it is and the probable type of change.",
   "values": [],
   "produced_by": "building_year.pipeline_changes",
   "also_produced_by": [
    "building_year.compose_years (reads `rs_changeDetected` and `rs_changeYear` to set `rs_lastModificationYear`)"
   ],
   "derived_from": [],
   "legacy_names": [
    "change_* -> rs_change*",
    "changed_pixel_fraction",
    "first_observation_year",
    "last_observation_year"
   ],
   "notes": "`rs_changeYears` is the list of all candidate years. These columns feed `rs_lastModificationYear`; `exposure_database.run_year` does not keep them.",
   "example": "",
   "members": [
    "rs_changeDetected",
    "rs_changeYear",
    "rs_changeYears",
    "rs_changeYearStatus",
    "rs_changeIntervalStart",
    "rs_changeIntervalEnd",
    "rs_changeYearUncertainty",
    "rs_changeConfidence",
    "rs_changeTypeProbable",
    "rs_changedPixelFraction",
    "rs_firstObservationYear",
    "rs_lastObservationYear"
   ]
  },
  {
   "name": "rs_roof",
   "pattern": null,
   "group": "Roof",
   "dtype": "string",
   "unit": "",
   "range": "",
   "description": "Roof material of the building: the class of the majority of its roof pixels after K-means clustering of the fused Sentinel-2 / orthophoto imagery.",
   "values": [
    {
     "value": "dark_shadow",
     "meaning": "dark pixels, mostly shadow or very dark surfaces"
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
   "produced_by": "roof_material.zonal_assignment",
   "also_produced_by": [
    "exposure_database.roof_finish (returns it; the clustering internals only with `keep_internal=True`)"
   ],
   "derived_from": [
    "rs_roofMajorityCluster"
   ],
   "legacy_names": [
    "roof_material"
   ],
   "notes": "The four K-means clusters are matched to labels on a map (`ed.roof_match`) or by the brightness suggestion (dark_shadow < asphalt < light_concrete < metalic). It is empty when the roof has too few valid pixels; a low `rs_roofShare` marks a mixed roof.",
   "example": "light_concrete",
   "members": []
  },
  {
   "name": "rs_roofShare",
   "pattern": null,
   "group": "Roof",
   "dtype": "float",
   "unit": "",
   "range": "0 to 1",
   "description": "Share of the valid roof pixels that belong to the assigned class (the majority cluster). Empty when the building is unclassified; low values mark mixed roofs.",
   "values": [],
   "produced_by": "roof_material.zonal_assignment",
   "also_produced_by": [
    "exposure_database.roof_finish (returns it; the clustering internals only with `keep_internal=True`)"
   ],
   "derived_from": [
    "rs_roofMajorityPixelCount",
    "rs_roofValidPixelCount"
   ],
   "legacy_names": [
    "roof_majority_fraction"
   ],
   "notes": "In roof_material, below 0.5 (`zonal_assignment.minimum_majority_fraction`) the status is `low_dominance`.",
   "example": "0.83",
   "members": []
  },
  {
   "name": "rs_clayRatio",
   "pattern": null,
   "group": "Roof",
   "dtype": "float",
   "unit": "",
   "range": "0 or more",
   "description": "Median over the roof pixels of the per-pixel B11 / B12 (about 1.61 and 2.19 micrometres, surface reflectance; pixels with B11 or B12 below 0.03 are ignored). About 1 for flat spectra (metal, asphalt) and above about 1.15 where the 2.2 micrometre absorption of fired clay, cement and concrete shows. The only roof index kept: a ratio of two shortwave-infrared bands does not follow paint colour, sun angle or shade, which is why brightness, NDBI, NDVI, SWIR albedo, spectral flatness and single-band reflectances were removed.",
   "values": [],
   "produced_by": "roof_material.compute_roof_spectra",
   "also_produced_by": [
    "exposure_database.roof_finish (returns it; the clustering internals only with `keep_internal=True`)"
   ],
   "derived_from": [
    "B11",
    "B12"
   ],
   "legacy_names": [
    "roof_clay_ratio"
   ],
   "notes": "Weaknesses: very wet roofs raise the ratio a little, and 10 to 20 m pixels mix roof and street.",
   "example": "1.2",
   "members": []
  },
  {
   "name": "rs_roofMajorityCluster",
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
   "legacy_names": [
    "roof_majority_cluster"
   ],
   "notes": "roof_material package only (not in the exposure database): `exposure_database.roof_finish` drops it unless `keep_internal=True`.",
   "example": "2",
   "members": []
  },
  {
   "name": "rs_roofMajorityPixelCount",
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
   "legacy_names": [
    "roof_majority_pixel_count"
   ],
   "notes": "roof_material package only (not in the exposure database): `exposure_database.roof_finish` drops it unless `keep_internal=True`.",
   "example": "42",
   "members": []
  },
  {
   "name": "rs_roofSecondCluster",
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
   "legacy_names": [
    "roof_second_cluster"
   ],
   "notes": "roof_material package only (not in the exposure database): `exposure_database.roof_finish` drops it unless `keep_internal=True`.",
   "example": "1",
   "members": []
  },
  {
   "name": "rs_roofSecondShare",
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
   "legacy_names": [
    "roof_second_fraction"
   ],
   "notes": "roof_material package only (not in the exposure database): `exposure_database.roof_finish` drops it unless `keep_internal=True`.",
   "example": "0.12",
   "members": []
  },
  {
   "name": "rs_roofValidPixelCount",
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
   "legacy_names": [
    "roof_valid_pixel_count"
   ],
   "notes": "roof_material package only (not in the exposure database): `exposure_database.roof_finish` drops it unless `keep_internal=True`.",
   "example": "50",
   "members": []
  },
  {
   "name": "rs_roofTotalPixelCount",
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
   "legacy_names": [
    "roof_total_pixel_count"
   ],
   "notes": "roof_material package only (not in the exposure database): `exposure_database.roof_finish` drops it unless `keep_internal=True`.",
   "example": "64",
   "members": []
  },
  {
   "name": "rs_roofNodataFraction",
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
    "rs_roofValidPixelCount",
    "rs_roofTotalPixelCount"
   ],
   "legacy_names": [
    "roof_nodata_fraction"
   ],
   "notes": "roof_material package only (not in the exposure database): `exposure_database.roof_finish` drops it unless `keep_internal=True`.",
   "example": "0.22",
   "members": []
  },
  {
   "name": "rs_roofClusterDistanceMean",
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
   "legacy_names": [
    "roof_cluster_distance_mean"
   ],
   "notes": "roof_material package only (not in the exposure database): `exposure_database.roof_finish` drops it unless `keep_internal=True`.",
   "example": "0.31",
   "members": []
  },
  {
   "name": "rs_roofClusterDistanceMargin",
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
   "legacy_names": [
    "roof_cluster_distance_margin"
   ],
   "notes": "roof_material package only (not in the exposure database): `exposure_database.roof_finish` drops it unless `keep_internal=True`.",
   "example": "0.18",
   "members": []
  },
  {
   "name": "rs_roofShadowDominated",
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
    "rs_roof"
   ],
   "legacy_names": [
    "roof_shadow_dominated_flag"
   ],
   "notes": "roof_material package only (not in the exposure database): `exposure_database.roof_finish` drops it unless `keep_internal=True`.",
   "example": "False",
   "members": []
  },
  {
   "name": "rs_roofClassificationStatus",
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
    "rs_roofShare"
   ],
   "legacy_names": [
    "roof_classification_status"
   ],
   "notes": "roof_material package only (not in the exposure database): `exposure_database.roof_finish` drops it unless `keep_internal=True`.",
   "example": "classified",
   "members": []
  },
  {
   "name": "rs_roofBuildingId",
   "pattern": null,
   "group": "Roof",
   "dtype": "int",
   "unit": "",
   "range": "",
   "description": "Integer id roof_material used internally for the building (1..n in footprint order).",
   "values": [],
   "produced_by": "roof_material.finish (roof_material package only)",
   "also_produced_by": [],
   "derived_from": [],
   "legacy_names": [
    "roof_building_id"
   ],
   "notes": "roof_material package only (not in the exposure database): `exposure_database.roof_finish` drops it unless `keep_internal=True`. roof_material needs integer ids; exposure_database maps them back to `id`.",
   "example": "12",
   "members": []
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
   "name": "NTC23_heightSlenderness",
   "pattern": null,
   "group": "Shape",
   "dtype": "float",
   "unit": "dimensionless",
   "range": "",
   "description": "Building height divided by B = max(a1, a2), the larger of the two main-shape widths (the same a1, a2 as `sizeA1` / `sizeA2`). NTC 2023 §9.3.6 aspect ratio, limit 2.5.",
   "values": [],
   "produced_by": "footprint_attributes.shape.NTC23.heightSlenderness",
   "also_produced_by": [
    "exposure_database.run_attributes (calls footprint_attributes.run)"
   ],
   "derived_from": [
    "height",
    "geometry"
   ],
   "legacy_names": [],
   "notes": "NTC 2023 §9.3.6 defines B as the smallest plan dimension of the structural system. That is the main-shape width, B = max(a1, a2). Fallback: where a1 / a2 are undefined, B is the short side L2 of the minimum bounding rectangle. Needs a height column; skipped without one.",
   "example": "NTC23_heightSlenderness = 2.4",
   "members": []
  },
  {
   "name": "compliance_NTC23_heightSlenderness",
   "pattern": null,
   "group": "Shape",
   "dtype": "float",
   "unit": "score",
   "range": "0 to 100",
   "description": "Score of `NTC23_heightSlenderness` against the limit of NTC-23 (Mexico) (100 satisfies the code limit, 0 is the worst violation).",
   "values": [
    {
     "value": "regular (score 100)",
     "meaning": "`NTC23_heightSlenderness` <= 2.5"
    },
    {
     "value": "slender (score 0)",
     "meaning": "`NTC23_heightSlenderness` > 2.5"
    }
   ],
   "produced_by": "footprint_attributes.shape.NTC23 (config.NTC23_LIMITS, compliance_score)",
   "also_produced_by": [
    "exposure_database.run_attributes (calls footprint_attributes.run)"
   ],
   "derived_from": [
    "NTC23_heightSlenderness"
   ],
   "legacy_names": [],
   "notes": "The label of each range is listed in the table; the column holds the numeric score (the table shows both).",
   "example": "compliance_NTC23_heightSlenderness = 100",
   "members": []
  },
  {
   "name": "polsbyPopper",
   "pattern": null,
   "group": "Shape",
   "dtype": "float",
   "unit": "dimensionless",
   "range": "(0, 1]",
   "description": "Polsby-Popper compactness index 4 pi A / P^2: near 1 for compact (near-circular) shapes, lower for elongated or irregular footprints. Courtyards are ignored.",
   "values": [],
   "produced_by": "footprint_attributes.shape.polsbyPopper",
   "also_produced_by": [
    "exposure_database.run_attributes (calls footprint_attributes.run)"
   ],
   "derived_from": [
    "geometry"
   ],
   "legacy_names": [
    "polsby_popper"
   ],
   "notes": "",
   "example": "polsbyPopper = 0.7",
   "members": []
  },
  {
   "name": "convexHullIrregularity",
   "pattern": null,
   "group": "Shape",
   "dtype": "float",
   "unit": "dimensionless",
   "range": "0 or more",
   "description": "(hull area - footprint area) / footprint area: 0 for a convex shape, higher for deeper or larger setbacks. Interior holes are filled.",
   "values": [],
   "produced_by": "footprint_attributes.shape.convexHullIrregularity",
   "also_produced_by": [
    "exposure_database.run_attributes (calls footprint_attributes.run)"
   ],
   "derived_from": [
    "geometry"
   ],
   "legacy_names": [
    "convex_hull_irregularity"
   ],
   "notes": "",
   "example": "convexHullIrregularity = 0.7",
   "members": []
  },
  {
   "name": "inertiaCircleRatio",
   "pattern": null,
   "group": "Shape",
   "dtype": "float",
   "unit": "dimensionless",
   "range": "(0, 1]",
   "description": "Polar inertia of the circle with the same area divided by that of the footprint: 1 for a circle, lower for irregular shapes.",
   "values": [],
   "produced_by": "footprint_attributes.shape.inertiaCircleRatio",
   "also_produced_by": [
    "exposure_database.run_attributes (calls footprint_attributes.run)"
   ],
   "derived_from": [
    "geometry"
   ],
   "legacy_names": [
    "inertia_circle_ratio"
   ],
   "notes": "",
   "example": "inertiaCircleRatio = 0.7",
   "members": []
  },
  {
   "name": "slendernessInertia",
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
   "legacy_names": [
    "slenderness_inertia"
   ],
   "notes": "`inertia` takes the sides from the principal axes of inertia.",
   "example": "slendernessInertia = 1.8",
   "members": []
  },
  {
   "name": "compliance_EC8_slendernessInertia",
   "pattern": null,
   "group": "Shape",
   "dtype": "float",
   "unit": "score",
   "range": "0 to 100",
   "description": "Score of `slendernessInertia` against the Eurocode 8 plan slenderness limit.",
   "values": [
    {
     "value": "regular (score 100)",
     "meaning": "`slendernessInertia` <= 4"
    },
    {
     "value": "irregular (score 0)",
     "meaning": "`slendernessInertia` > 4"
    }
   ],
   "produced_by": "footprint_attributes.shape.slenderness.inertia (config.SLENDERNESS_LIMITS['EC8'])",
   "also_produced_by": [
    "exposure_database.run_attributes (calls footprint_attributes.run)"
   ],
   "derived_from": [
    "slendernessInertia"
   ],
   "legacy_names": [],
   "notes": "",
   "example": "compliance_EC8_slendernessInertia = 100",
   "members": []
  },
  {
   "name": "slendernessBbox",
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
   "legacy_names": [
    "slenderness_bbox"
   ],
   "notes": "`bbox` takes the sides from the minimum bounding box.",
   "example": "slendernessBbox = 1.8",
   "members": []
  },
  {
   "name": "compliance_EC8_slendernessBbox",
   "pattern": null,
   "group": "Shape",
   "dtype": "float",
   "unit": "score",
   "range": "0 to 100",
   "description": "Score of `slendernessBbox` against the Eurocode 8 plan slenderness limit.",
   "values": [
    {
     "value": "regular (score 100)",
     "meaning": "`slendernessBbox` <= 4"
    },
    {
     "value": "irregular (score 0)",
     "meaning": "`slendernessBbox` > 4"
    }
   ],
   "produced_by": "footprint_attributes.shape.slenderness.bbox (config.SLENDERNESS_LIMITS['EC8'])",
   "also_produced_by": [
    "exposure_database.run_attributes (calls footprint_attributes.run)"
   ],
   "derived_from": [
    "slendernessBbox"
   ],
   "legacy_names": [],
   "notes": "",
   "example": "compliance_EC8_slendernessBbox = 100",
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
    "contactForce",
    "contactConfinementRatio",
    "contactAngularAcc",
    "contactAngle",
    "height"
   ],
   "legacy_names": [],
   "notes": "Walls closer than 0.1 m count as shared (digitisation noise). The thresholds can be changed in `footprint_attributes.config.POSITION_DEFAULTS`. Footprints need a height: missing heights are filled with the median for this step only.",
   "example": "lateral",
   "members": []
  },
  {
   "name": "contactForce",
   "pattern": null,
   "group": "Position",
   "dtype": "float",
   "unit": "dimensionless",
   "range": "0 or more",
   "description": "Magnitude of the resultant contact force of the neighbours' walls, normalised by the square root of the footprint area. A virtual unit pressure acts on every shared wall; force is proportional to wall length times height.",
   "values": [],
   "produced_by": "footprint_attributes.position.contactForces_df",
   "also_produced_by": [
    "exposure_database.run_attributes (calls footprint_attributes.run)"
   ],
   "derived_from": [
    "geometry",
    "height"
   ],
   "legacy_names": [
    "contact_force"
   ],
   "notes": "0 for isolated buildings.",
   "example": "0.42",
   "members": []
  },
  {
   "name": "contactConfinementRatio",
   "pattern": null,
   "group": "Position",
   "dtype": "float",
   "unit": "dimensionless",
   "range": "0 to 1",
   "description": "Share of the total wall force that is opposed by other wall forces: 0 for no opposed walls, 1 for two equal opposite walls.",
   "values": [],
   "produced_by": "footprint_attributes.position.contactForces_df",
   "also_produced_by": [
    "exposure_database.run_attributes (calls footprint_attributes.run)"
   ],
   "derived_from": [
    "geometry",
    "height"
   ],
   "legacy_names": [
    "contact_confinementRatio"
   ],
   "notes": "",
   "example": "0.35",
   "members": []
  },
  {
   "name": "contactAngularAcc",
   "pattern": null,
   "group": "Position",
   "dtype": "float",
   "unit": "dimensionless",
   "range": "0 or more",
   "description": "Angular-acceleration proxy of the contact forces: momentum times area over the polar inertia I_z.",
   "values": [],
   "produced_by": "footprint_attributes.position.contactForces_df",
   "also_produced_by": [
    "exposure_database.run_attributes (calls footprint_attributes.run)"
   ],
   "derived_from": [
    "geometry",
    "height"
   ],
   "legacy_names": [
    "contact_angularAcc"
   ],
   "notes": "",
   "example": "1.1",
   "members": []
  },
  {
   "name": "contactAngle",
   "pattern": null,
   "group": "Position",
   "dtype": "float",
   "unit": "radians",
   "range": "0 or more",
   "description": "Force-weighted mean angle between the individual wall forces and the resultant.",
   "values": [],
   "produced_by": "footprint_attributes.position.contactForces_df",
   "also_produced_by": [
    "exposure_database.run_attributes (calls footprint_attributes.run)"
   ],
   "derived_from": [
    "geometry",
    "height"
   ],
   "legacy_names": [
    "contact_angle"
   ],
   "notes": "",
   "example": "0.6",
   "members": []
  },
  {
   "name": "contactHeight",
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
   "legacy_names": [
    "contact_height"
   ],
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
   "name": "contactResultant",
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
    "footprint_attributes.position.contactForce_vectors (the vectors)"
   ],
   "derived_from": [
    "geometry",
    "height"
   ],
   "legacy_names": [
    "contact_resultant"
   ],
   "notes": "",
   "example": "3.2",
   "members": []
  },
  {
   "name": "contactResultantDir",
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
   "legacy_names": [
    "contact_resultant_dir"
   ],
   "notes": "",
   "example": "90",
   "members": []
  },
  {
   "name": "sizeL1",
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
   "legacy_names": [
    "size_L1"
   ],
   "notes": "The map draws L1, L2, a1, a2, b and c as arrows (Building sizes topic).",
   "example": "sizeL1 = 12.4",
   "members": []
  },
  {
   "name": "sizeL2",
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
   "legacy_names": [
    "size_L2"
   ],
   "notes": "",
   "example": "sizeL2 = 12.4",
   "members": []
  },
  {
   "name": "sizeA1",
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
   "legacy_names": [
    "size_a1"
   ],
   "notes": "",
   "example": "sizeA1 = 12.4",
   "members": []
  },
  {
   "name": "sizeA2",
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
   "legacy_names": [
    "size_a2"
   ],
   "notes": "",
   "example": "sizeA2 = 12.4",
   "members": []
  },
  {
   "name": "sizeB",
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
   "legacy_names": [
    "size_b"
   ],
   "notes": "",
   "example": "sizeB = 12.4",
   "members": []
  },
  {
   "name": "sizeC",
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
   "legacy_names": [
    "size_c"
   ],
   "notes": "",
   "example": "sizeC = 12.4",
   "members": []
  },
  {
   "name": "sizeSetbackRatio",
   "pattern": null,
   "group": "Sizes",
   "dtype": "float",
   "unit": "dimensionless",
   "range": "0 or more",
   "description": "`sizeB` divided by the side of the bounding box it is measured along.",
   "values": [],
   "produced_by": "exposure_database.thematic.size_attributes",
   "also_produced_by": [
    "exposure_database.run_attributes (sizes=True)",
    "footprint_attributes.geometry.min_bounding_box (L1, L2)"
   ],
   "derived_from": [
    "geometry"
   ],
   "legacy_names": [
    "size_setback_ratio"
   ],
   "notes": "",
   "example": "sizeSetbackRatio = 12.4",
   "members": []
  },
  {
   "name": "sizeDir1",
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
   "legacy_names": [
    "size_dir1"
   ],
   "notes": "",
   "example": "sizeDir1 = 12.4",
   "members": []
  },
  {
   "name": "sizeDir2",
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
   "legacy_names": [
    "size_dir2"
   ],
   "notes": "",
   "example": "sizeDir2 = 12.4",
   "members": []
  },
  {
   "name": "sizeBDir",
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
   "legacy_names": [
    "size_b_dir"
   ],
   "notes": "",
   "example": "sizeBDir = 12.4",
   "members": []
  },
  {
   "name": "sizeCDir",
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
   "legacy_names": [
    "size_c_dir"
   ],
   "notes": "",
   "example": "sizeCDir = 12.4",
   "members": []
  },
  {
   "name": null,
   "pattern": "diff_<a>Minus<B>",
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
   "legacy_names": [
    "diff_<a>_minus_<b>"
   ],
   "notes": "Both quantities are full height columns written in camelCase, e.g. `diff_overtureHeightMinusGbaHeight` (`overture_height - gba_height`). Empty where one source has no value.",
   "example": "diff_overtureHeightMinusGbaHeight = 2.0",
   "members": [
    "diff_photoHeightMinusCadasterHeight",
    "diff_photoHeightMinusVantorHeight",
    "diff_photoHeightMinusSurveyHeight",
    "diff_photoHeightMinusOvertureHeight",
    "diff_photoHeightMinusOsmHeight",
    "diff_photoHeightMinusGbaHeight",
    "diff_photoHeightMinusMicrosoftHeight",
    "diff_cadasterHeightMinusVantorHeight",
    "diff_cadasterHeightMinusSurveyHeight",
    "diff_cadasterHeightMinusOvertureHeight",
    "diff_cadasterHeightMinusOsmHeight",
    "diff_cadasterHeightMinusGbaHeight",
    "diff_cadasterHeightMinusMicrosoftHeight",
    "diff_vantorHeightMinusSurveyHeight",
    "diff_vantorHeightMinusOvertureHeight",
    "diff_vantorHeightMinusOsmHeight",
    "diff_vantorHeightMinusGbaHeight",
    "diff_vantorHeightMinusMicrosoftHeight",
    "diff_surveyHeightMinusOvertureHeight",
    "diff_surveyHeightMinusOsmHeight",
    "diff_surveyHeightMinusGbaHeight",
    "diff_surveyHeightMinusMicrosoftHeight",
    "diff_overtureHeightMinusOsmHeight",
    "diff_overtureHeightMinusGbaHeight",
    "diff_overtureHeightMinusMicrosoftHeight",
    "diff_osmHeightMinusGbaHeight",
    "diff_osmHeightMinusMicrosoftHeight",
    "diff_gbaHeightMinusMicrosoftHeight"
   ]
  },
  {
   "name": "heightSourceRange",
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
   "legacy_names": [
    "height_source_range"
   ],
   "notes": "",
   "example": "4.5",
   "members": []
  },
  {
   "name": null,
   "pattern": "diff_year<A>Minus<B>",
   "group": "Derived",
   "dtype": "float",
   "unit": "years",
   "range": "",
   "description": "Difference between two year sources, `a - b`. The sources are cadaster (`cadaster_year`), survey (`survey_year`), wsf (`wsf_firstConstructionYear`) and ghsl (`ghsl_firstConstructionYear`).",
   "values": [],
   "produced_by": "exposure_database.thematic.derive_columns (added when the map is built)",
   "also_produced_by": [],
   "derived_from": [
    "cadaster_year",
    "survey_year",
    "wsf_firstConstructionYear",
    "ghsl_firstConstructionYear"
   ],
   "legacy_names": [
    "diff_year_<a>_minus_<b>"
   ],
   "notes": "",
   "example": "diff_yearCadasterMinusWsf = 5",
   "members": [
    "diff_yearCadasterMinusSurvey",
    "diff_yearCadasterMinusWsf",
    "diff_yearCadasterMinusGhsl",
    "diff_yearSurveyMinusWsf",
    "diff_yearSurveyMinusGhsl",
    "diff_yearWsfMinusGhsl"
   ]
  },
  {
   "name": "modificationSpanYears",
   "pattern": null,
   "group": "Derived",
   "dtype": "float",
   "unit": "years",
   "range": "",
   "description": "Last modification year minus first construction year: how long after it was built the building was last changed.",
   "values": [],
   "produced_by": "exposure_database.thematic.derive_columns (added when the map is built)",
   "also_produced_by": [],
   "derived_from": [
    "rs_firstConstructionYear",
    "rs_lastModificationYear"
   ],
   "legacy_names": [
    "modification_span_years"
   ],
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
   "name": "geometrySource",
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
   "name": "cadaster_nFloors",
   "entry": 5
  },
  {
   "name": "survey_nFloors",
   "entry": 5
  },
  {
   "name": "overture_nFloors",
   "entry": 5
  },
  {
   "name": "osm_nFloors",
   "entry": 5
  },
  {
   "name": "lidar_height",
   "entry": 6
  },
  {
   "name": "height",
   "entry": 7
  },
  {
   "name": "heightSource",
   "entry": 8
  },
  {
   "name": "heightColumn",
   "entry": 9
  },
  {
   "name": "nFloors",
   "entry": 10
  },
  {
   "name": "nFloorsSource",
   "entry": 11
  },
  {
   "name": "nFloorsColumn",
   "entry": 12
  },
  {
   "name": "year",
   "entry": 13
  },
  {
   "name": "yearSource",
   "entry": 14
  },
  {
   "name": "rs_firstConstructionYear",
   "entry": 15
  },
  {
   "name": "rs_lastModificationYear",
   "entry": 16
  },
  {
   "name": "cadaster_year",
   "entry": 17
  },
  {
   "name": "survey_year",
   "entry": 18
  },
  {
   "name": "cadaster_firstConstructionYear",
   "entry": 19
  },
  {
   "name": "survey_firstConstructionYear",
   "entry": 19
  },
  {
   "name": "cadaster_lastModificationYear",
   "entry": 20
  },
  {
   "name": "survey_lastModificationYear",
   "entry": 20
  },
  {
   "name": "wsf_firstConstructionYear",
   "entry": 21
  },
  {
   "name": "ghsl_firstConstructionYear",
   "entry": 22
  },
  {
   "name": "rs_firstConstructionDifference",
   "entry": 23
  },
  {
   "name": "rs_constructionDateAgreement",
   "entry": 24
  },
  {
   "name": "rs_firstConstructionConsensus",
   "entry": 25
  },
  {
   "name": "wsf_valid",
   "entry": 26
  },
  {
   "name": "wsf_samplingMethod",
   "entry": 26
  },
  {
   "name": "ghsl_firstPeriod",
   "entry": 26
  },
  {
   "name": "ghsl_valid",
   "entry": 26
  },
  {
   "name": "ghsl_samplingMethod",
   "entry": 26
  },
  {
   "name": "rs_changeDetected",
   "entry": 27
  },
  {
   "name": "rs_changeYear",
   "entry": 27
  },
  {
   "name": "rs_changeYears",
   "entry": 27
  },
  {
   "name": "rs_changeYearStatus",
   "entry": 27
  },
  {
   "name": "rs_changeIntervalStart",
   "entry": 27
  },
  {
   "name": "rs_changeIntervalEnd",
   "entry": 27
  },
  {
   "name": "rs_changeYearUncertainty",
   "entry": 27
  },
  {
   "name": "rs_changeConfidence",
   "entry": 27
  },
  {
   "name": "rs_changeTypeProbable",
   "entry": 27
  },
  {
   "name": "rs_changedPixelFraction",
   "entry": 27
  },
  {
   "name": "rs_firstObservationYear",
   "entry": 27
  },
  {
   "name": "rs_lastObservationYear",
   "entry": 27
  },
  {
   "name": "rs_roof",
   "entry": 28
  },
  {
   "name": "rs_roofShare",
   "entry": 29
  },
  {
   "name": "rs_clayRatio",
   "entry": 30
  },
  {
   "name": "rs_roofMajorityCluster",
   "entry": 31
  },
  {
   "name": "rs_roofMajorityPixelCount",
   "entry": 32
  },
  {
   "name": "rs_roofSecondCluster",
   "entry": 33
  },
  {
   "name": "rs_roofSecondShare",
   "entry": 34
  },
  {
   "name": "rs_roofValidPixelCount",
   "entry": 35
  },
  {
   "name": "rs_roofTotalPixelCount",
   "entry": 36
  },
  {
   "name": "rs_roofNodataFraction",
   "entry": 37
  },
  {
   "name": "rs_roofClusterDistanceMean",
   "entry": 38
  },
  {
   "name": "rs_roofClusterDistanceMargin",
   "entry": 39
  },
  {
   "name": "rs_roofShadowDominated",
   "entry": 40
  },
  {
   "name": "rs_roofClassificationStatus",
   "entry": 41
  },
  {
   "name": "rs_roofBuildingId",
   "entry": 42
  },
  {
   "name": "EC8_eccentricityRatio",
   "entry": 43
  },
  {
   "name": "compliance_EC8_eccentricityRatio",
   "entry": 44
  },
  {
   "name": "EC8_radiusRatio",
   "entry": 45
  },
  {
   "name": "compliance_EC8_radiusRatio",
   "entry": 46
  },
  {
   "name": "EC8_compactness",
   "entry": 47
  },
  {
   "name": "compliance_EC8_compactness",
   "entry": 48
  },
  {
   "name": "ASCE7_setbackRatio",
   "entry": 49
  },
  {
   "name": "compliance_ASCE7_setbackRatio",
   "entry": 50
  },
  {
   "name": "ASCE7_holeRatio",
   "entry": 51
  },
  {
   "name": "compliance_ASCE7_holeRatio",
   "entry": 52
  },
  {
   "name": "ASCE7_parallelityAngle",
   "entry": 53
  },
  {
   "name": "compliance_ASCE7_parallelityAngle",
   "entry": 54
  },
  {
   "name": "GNDTII_beta1_mainShapeSlenderness",
   "entry": 55
  },
  {
   "name": "compliance_GNDTII_beta1_mainShapeSlenderness",
   "entry": 56
  },
  {
   "name": "GNDTII_beta2_setbackRatio",
   "entry": 57
  },
  {
   "name": "compliance_GNDTII_beta2_setbackRatio",
   "entry": 58
  },
  {
   "name": "GNDTII_beta4_eccentricityRatio",
   "entry": 59
  },
  {
   "name": "compliance_GNDTII_beta4_eccentricityRatio",
   "entry": 60
  },
  {
   "name": "GNDTII_beta6_setbackSlenderness",
   "entry": 61
  },
  {
   "name": "compliance_GNDTII_beta6_setbackSlenderness",
   "entry": 62
  },
  {
   "name": "CSCR2010_eccentricityRatio",
   "entry": 63
  },
  {
   "name": "compliance_CSCR2010_eccentricityRatio",
   "entry": 64
  },
  {
   "name": "NTC23_setbackRatio",
   "entry": 65
  },
  {
   "name": "compliance_NTC23_setbackRatio",
   "entry": 66
  },
  {
   "name": "NTC23_holeRatio",
   "entry": 67
  },
  {
   "name": "compliance_NTC23_holeRatio",
   "entry": 68
  },
  {
   "name": "NTC23_heightSlenderness",
   "entry": 69
  },
  {
   "name": "compliance_NTC23_heightSlenderness",
   "entry": 70
  },
  {
   "name": "polsbyPopper",
   "entry": 71
  },
  {
   "name": "convexHullIrregularity",
   "entry": 72
  },
  {
   "name": "inertiaCircleRatio",
   "entry": 73
  },
  {
   "name": "slendernessInertia",
   "entry": 74
  },
  {
   "name": "compliance_EC8_slendernessInertia",
   "entry": 75
  },
  {
   "name": "slendernessBbox",
   "entry": 76
  },
  {
   "name": "compliance_EC8_slendernessBbox",
   "entry": 77
  },
  {
   "name": "blockPosition",
   "entry": 78
  },
  {
   "name": "contactForce",
   "entry": 79
  },
  {
   "name": "contactConfinementRatio",
   "entry": 80
  },
  {
   "name": "contactAngularAcc",
   "entry": 81
  },
  {
   "name": "contactAngle",
   "entry": 82
  },
  {
   "name": "contactHeight",
   "entry": 83
  },
  {
   "name": "bearing",
   "entry": 84
  },
  {
   "name": "contactResultant",
   "entry": 85
  },
  {
   "name": "contactResultantDir",
   "entry": 86
  },
  {
   "name": "sizeL1",
   "entry": 87
  },
  {
   "name": "sizeL2",
   "entry": 88
  },
  {
   "name": "sizeA1",
   "entry": 89
  },
  {
   "name": "sizeA2",
   "entry": 90
  },
  {
   "name": "sizeB",
   "entry": 91
  },
  {
   "name": "sizeC",
   "entry": 92
  },
  {
   "name": "sizeSetbackRatio",
   "entry": 93
  },
  {
   "name": "sizeDir1",
   "entry": 94
  },
  {
   "name": "sizeDir2",
   "entry": 95
  },
  {
   "name": "sizeBDir",
   "entry": 96
  },
  {
   "name": "sizeCDir",
   "entry": 97
  },
  {
   "name": "diff_photoHeightMinusCadasterHeight",
   "entry": 98
  },
  {
   "name": "diff_photoHeightMinusVantorHeight",
   "entry": 98
  },
  {
   "name": "diff_photoHeightMinusSurveyHeight",
   "entry": 98
  },
  {
   "name": "diff_photoHeightMinusOvertureHeight",
   "entry": 98
  },
  {
   "name": "diff_photoHeightMinusOsmHeight",
   "entry": 98
  },
  {
   "name": "diff_photoHeightMinusGbaHeight",
   "entry": 98
  },
  {
   "name": "diff_photoHeightMinusMicrosoftHeight",
   "entry": 98
  },
  {
   "name": "diff_cadasterHeightMinusVantorHeight",
   "entry": 98
  },
  {
   "name": "diff_cadasterHeightMinusSurveyHeight",
   "entry": 98
  },
  {
   "name": "diff_cadasterHeightMinusOvertureHeight",
   "entry": 98
  },
  {
   "name": "diff_cadasterHeightMinusOsmHeight",
   "entry": 98
  },
  {
   "name": "diff_cadasterHeightMinusGbaHeight",
   "entry": 98
  },
  {
   "name": "diff_cadasterHeightMinusMicrosoftHeight",
   "entry": 98
  },
  {
   "name": "diff_vantorHeightMinusSurveyHeight",
   "entry": 98
  },
  {
   "name": "diff_vantorHeightMinusOvertureHeight",
   "entry": 98
  },
  {
   "name": "diff_vantorHeightMinusOsmHeight",
   "entry": 98
  },
  {
   "name": "diff_vantorHeightMinusGbaHeight",
   "entry": 98
  },
  {
   "name": "diff_vantorHeightMinusMicrosoftHeight",
   "entry": 98
  },
  {
   "name": "diff_surveyHeightMinusOvertureHeight",
   "entry": 98
  },
  {
   "name": "diff_surveyHeightMinusOsmHeight",
   "entry": 98
  },
  {
   "name": "diff_surveyHeightMinusGbaHeight",
   "entry": 98
  },
  {
   "name": "diff_surveyHeightMinusMicrosoftHeight",
   "entry": 98
  },
  {
   "name": "diff_overtureHeightMinusOsmHeight",
   "entry": 98
  },
  {
   "name": "diff_overtureHeightMinusGbaHeight",
   "entry": 98
  },
  {
   "name": "diff_overtureHeightMinusMicrosoftHeight",
   "entry": 98
  },
  {
   "name": "diff_osmHeightMinusGbaHeight",
   "entry": 98
  },
  {
   "name": "diff_osmHeightMinusMicrosoftHeight",
   "entry": 98
  },
  {
   "name": "diff_gbaHeightMinusMicrosoftHeight",
   "entry": 98
  },
  {
   "name": "heightSourceRange",
   "entry": 99
  },
  {
   "name": "diff_yearCadasterMinusSurvey",
   "entry": 100
  },
  {
   "name": "diff_yearCadasterMinusWsf",
   "entry": 100
  },
  {
   "name": "diff_yearCadasterMinusGhsl",
   "entry": 100
  },
  {
   "name": "diff_yearSurveyMinusWsf",
   "entry": 100
  },
  {
   "name": "diff_yearSurveyMinusGhsl",
   "entry": 100
  },
  {
   "name": "diff_yearWsfMinusGhsl",
   "entry": 100
  },
  {
   "name": "modificationSpanYears",
   "entry": 101
  },
  {
   "name": "_arr_L1",
   "entry": 102
  },
  {
   "name": "_arr_L2",
   "entry": 103
  },
  {
   "name": "_arr_a1",
   "entry": 104
  },
  {
   "name": "_arr_a2",
   "entry": 105
  },
  {
   "name": "_arr_b",
   "entry": 106
  },
  {
   "name": "_arr_c",
   "entry": 107
  },
  {
   "name": "_arr_forces",
   "entry": 108
  },
  {
   "name": "_arr_resultant",
   "entry": 109
  }
 ]
};
