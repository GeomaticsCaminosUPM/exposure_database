# How it works

This page states how the stages combine and how each column is chosen. Names match the code in `exposure_database`. The stage packages (`pygeofeatures`, `building_height`, `building_year`, `roof_material`, `footprint_attributes`) document their own algorithms. Here only the rules of the combination are given.

## Stages and the shared key

Every stage reads the footprint layer and returns a table indexed by the footprint `id`. `build` joins the tables on that key. The geometry is never changed after the footprint stage. A stage that raises an error only issues a warning, and its columns stay empty.

## The order of the steps

1. footprints (ranked merge, see [footprints](../guide/footprints.md))
2. heights and floors
3. years
4. structural system (optional) and quality (optional)
5. roof material
6. footprint attributes

The structural system step runs after quality and roof because the model uses `codeQuality`, `rs_clayRatio`, `rs_ndbi` and `rs_spectralFlatness`.

## Choosing a value from several sources

For most columns the rule is the first valid value in a priority list. For a list of columns $c_1, c_2, \dots, c_m$ (best first) the chosen value of building $i$ is

$$
x_i = x_{i,k}, \qquad k = \min\{\, j : x_{i,c_j} \text{ is valid} \,\}
$$

and the name of $c_k$ goes to the `...Column` or `...Source` column. If no column is valid the value stays empty. Nothing is averaged. The priority lists are

| Output | Default priority, best first |
|---|---|
| `height` | `survey_height`, `survey_nFloors`, `cadaster_height`, `photo_height`, `cadaster_nFloors`, `overture_height`, `osm_height`, `overture_nFloors`, `osm_nFloors`, `vantor_height`, `gem15_height`, `gba_height`, `microsoft_height`, `ghsl_height` |
| `nFloors` | `survey_nFloors`, `cadaster_nFloors`, `overture_nFloors`, `osm_nFloors`, else derived from `height` |
| `year` | survey, cadaster, remote sensing |
| `structuralSystemDetail` | `survey_structuralSystem`, `cadaster_structuralSystem`, `ml_structuralSystem` |

The exact list is in the [column reference](../guide/columns.md). You replace a list with `height_priority`, `n_floors_priority` or `structural_system_priority`. The rule favours measured data (survey, cadaster, photogrammetry) over modelled data (global datasets). It does not weigh how reliable one source is in your area.

## Height and floors

A column in `n_floors_priority` that ranks in `height_priority` is a floor count. Its height is

$$
h = n \, h_f
$$

with $n$ the floor count and $h_f$ the floor height. When no count is valid, the number of floors is derived from the height as

$$
n = \max\left(1, \operatorname{round}\left(\frac{h}{h_f}\right)\right)
$$

and `nFloorsSource` and `nFloorsColumn` say `height`. The floor height is chosen in this order.

1. `floor_height` if you pass it (`user`).
2. The mean of $h / n$ over the buildings that have both values in a source of the same rank as the floor count or better, when they are more than 50 (`mean`). Values outside 2 to 6 m and modelled heights are not used.
3. A default of 3 m (`default`).

`floor_height_note` prints which one was used. A mean of a city can hide buildings with tall ground floors. It is a simple choice.

## Year

`year` is the first valid value of the survey, the cadaster and the remote sensing estimate. `rs_firstConstructionYear` and `rs_lastModificationYear` hold only remote sensing values and stay empty where a cadaster or survey year decided. `yearSource` names the winner.

## Code quality

`codeQuality` maps `year` to an era. With start years $y_{\mathrm{low}} < y_{\mathrm{medium}} < y_{\mathrm{high}}$ of a country table

$$
\text{codeQuality} =
\begin{cases}
\text{pre-code} & y < y_{\mathrm{low}} \\
\text{low-code} & y_{\mathrm{low}} \le y < y_{\mathrm{medium}} \\
\text{medium-code} & y_{\mathrm{medium}} \le y < y_{\mathrm{high}} \\
\text{high-code} & y \ge y_{\mathrm{high}}
\end{cases}
$$

Default tables exist for Costa Rica, the Dominican Republic and Guatemala. For other countries you pass `code_years`. Without a table the column is empty. No year is guessed. The era is a proxy. It says which code was in force, not whether the building followed it.

## Construction quality

`constructionQuality` is one of `poor`, `medium`, `good` and `very good`, with the ranks 0 to 3. It comes from polygons you supply or from rules.

**Polygons.** A building takes the label of the polygon that holds its centroid. Where polygons overlap the lowest quality wins. A building outside all polygons gets `default_construction_quality` (`good` by default) and `constructionQualitySource` is `default`.

**Distributions.** A polygon can carry probabilities $p_k$ over the four categories. They must sum to 1 or to 100. The label is the dominant category

$$
\text{label} = \arg\max_k p_k
$$

A tie goes to the lower quality. The distribution is kept in `constructionQualityDistribution`.

**Rules.** `construction_quality_from_rules` takes rules `{code, system, height, distribution}`. `height` is the index of a height class from the break heights $b_1 < b_2 < \dots$

$$
\text{class}(h) = \sum_j [\, h \ge b_j \,]
$$

A missing key matches any value. Of the rules that match a building, the one with the most keys set wins, and the later rule wins a tie. A region (a polygon with its own rules) is tried first, by the building centroid. `constructionQualitySource` is `rule`, `area` or `default`.

## Structural system

Values come from a fixed list based on the GEM building taxonomy, in `exposure_database.structural_systems`. Case and documented aliases are accepted. An unknown value is never guessed. It counts as missing and the row falls back to the next column of the priority list. `structuralSystem` is the broad group of `structuralSystemDetail`.

`structuralSystemDistribution` is a probability distribution $\{ \text{code} : p \}$.

- From a survey or the cadaster it is $\{\text{code} : 1\}$.
- From the model it is the model probabilities, scaled to sum to 1.
- A combined class (`S/W`, `MUR/E/I`) means one of its members. With member weights $w_m$, summing to 1, the probability goes to each member as $p \, w_m$. Without weights the members count equally.

The group distribution sums the member probabilities per group. The model is an optional input. This package does not train it.

The list and its rules are on the [structural systems](../guide/structural-systems.md) page.

## Roof material

The roof stage clusters remote sensing pixel features of the building roofs with K-means into 4 clusters. You match each cluster to a label (`dark_shadow`, `metalic`, `light_concrete`, `asphalt`) on a map. By default the match is a guess from the brightness of the cluster. A label is not a measured material. It is a spectral class.

## Footprint attributes

`run_attributes` calls `footprint_attributes` on footprints projected to a local UTM zone. Each footprint is repaired and reduced to its largest polygon. The columns are the plan irregularity indices of five seismic codes, the block position and the bearing. Their formulas are in the [footprint_attributes documentation](https://geomaticscaminosupm.github.io/footprint_attributes/formulas.html).

## EC8 shape columns

`EC8_radiusRatio` is $r_t / l_s$ (regular when at least 1, as in EN 1998-1) and `EC8_eccentricityRatio` is $e / r_t$ (regular when at most 0.30). They come from the hollow-box model of `footprint_attributes`, which is a slab plus 3 m perimeter walls of the same thickness. The torsional radius $r_t$ comes from the stiffness of the walls (proportional to their length), and the centre of mass and the radius of gyration $l_s$ come from the slab and the walls. Both ratios are dimensionless. `shape.EC8(gdf, ec8_model="legacy")` uses an area-moment proxy whose radius ratio falls with building size instead. See the [footprint_attributes formulas](https://geomaticscaminosupm.github.io/footprint_attributes/formulas.html).

## Map columns

`map` adds columns for display. They are computed from the footprints, with no extra input.

- `sizeL1`, `sizeL2`, `sizeA1`, `sizeA2`, `sizeB`, `sizeC` and `sizeSetbackRatio` from the minimum bounding box axes. The ratio is $b$ divided by the side of the box along which $b$ is measured.
- `contactResultant` and `contactResultantDir`, the magnitude and bearing of the resultant wall contact force. Missing heights use the median height, or 3 m when there are none.
- `diff_<a>Minus<B>` and `heightSourceRange` (the maximum minus the minimum of the source heights), and `modificationSpanYears` (last modification minus first construction).
- `mlAgreement`, whether the model class equals the survey or cadaster class.

## Limits

- Priority lists choose by source order. The package does not estimate error.
- A value from a global dataset can differ much from the real one. The `...Source` columns let you filter by origin.
- Heights, years and roof classes come from modelled sources. Treat them as estimates in a risk model.

## References

See the [references](references.md).
