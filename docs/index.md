---
title: exposure_database
headline: "Building exposure for an area"
lead: "Footprints, height, roof material, construction year and seismic footprint attributes of an area, saved as one GeoPackage."
start: getting-started/installation/
examples: examples/san_francisco_panama/
art: "Building footprints with heights"
---

You give an area of interest. The package builds one table with one row per building. Your own files rank first. Public sources fill what is missing. Each value has a column that says where it came from.

| Step | Package | Columns |
|---|---|---|
| footprints | [pygeofeatures](https://github.com/CityScope/pyGeoFeatures) | `id`, `geometrySource` and the source value columns |
| heights | [building_height](https://github.com/GeomaticsCaminosUPM/building_height) | `height`, `heightSource`, `nFloors` |
| year | [building_year](https://github.com/GeomaticsCaminosUPM/building_year) | `year`, `yearSource` |
| structural system (optional) | this package | `structuralSystemDetail`, `structuralSystem`, `structuralSystemDistribution` |
| quality (optional) | [building_year](https://github.com/GeomaticsCaminosUPM/building_year) and your polygons | `codeQuality`, `constructionQuality` |
| roof | [roof_material](https://github.com/GeomaticsCaminosUPM/roof_material) | `rs_roof`, `rs_roofShare`, `rs_clayRatio`, `rs_ndbi`, `rs_spectralFlatness` |
| attributes | [footprint_attributes](https://github.com/GeomaticsCaminosUPM/footprint_attributes) | EC8, GNDTII, ASCE7, NTC23, CSCR2010 and plan shape indices |

Maps use [fancymaps](https://github.com/CityScope/fancymaps).

| Start | |
|---|---|
| [Installation](getting-started/installation.md) | install |
| [Quickstart](getting-started/quickstart.md) | first exposure file |
| [Build a database](guide/build.md) | steps, options, output |
| [Naming conventions](guide/naming.md) | column names and priorities |
| [Column reference](guide/columns.md) | every column |
| [How it works](theory/index.md) | formulas |
| [API reference](api/index.md) | functions and classes |
