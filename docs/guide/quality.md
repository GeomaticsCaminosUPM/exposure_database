# Construction quality

The optional quality step runs when `country`, `code_years` or `construction_polygons` is given. The formulas are in [how it works](../theory/index.md#code-quality).

## Code quality

`codeQuality` is `pre-code`, `low-code`, `medium-code` or `high-code`. It comes from `year` and a year table. Costa Rica, Dominican Republic and Guatemala have defaults. For any other country pass your own start years. Without a table the column is empty. No years are guessed.

Built-in tables:

| Country | Start years |
|---|---|
| `costa_rica` | 1974 low, 1986 moderate, 2003 high |
| `dominican_republic` | 1979 low, 2011 moderate |
| `guatemala` | 1996 low |

A building built before the first year is `pre-code`. Your own years replace the defaults and work for any country.

## Construction quality

`constructionQuality` is `poor`, `medium`, `good` or `very good`. It comes from polygons you supply.

- A building takes the value of the polygon that holds its centroid. Where polygons overlap, the lowest quality wins.
- A building with no information gets `good`. This covers no polygons, and buildings outside them, also when a polygon file exists but does not cover them.
- `constructionQualitySource` is `user` for polygon values and `default` for the default. The log says how many buildings got the default.
- Set `default_construction_quality` to another category to change it, or to `None` to keep those buildings empty.
- A default row gets the distribution `{good: 1.0}` when `constructionQualityDistribution` exists.

A polygon may carry a distribution over the four categories instead of one label. Give it in a dict or JSON column `constructionQualityDistribution`, or in four columns `poor`, `medium`, `good` and `very_good`. Shares are fractions that sum to 1 or percentages that sum to 100. Anything else is an error. Then `constructionQualityDistribution` is added and `constructionQuality` is the dominant category. A tie goes to the lower quality. A polygon with a single label puts all weight on it, so files with only `constructionQuality` work as before and get no new column.

```python
ed.build(aoi, country="costa_rica")                                   # default years
ed.build(aoi, country="panama", code_years={"low-code": 1970, "medium-code": 1990, "high-code": 2010})
ed.build(aoi, construction_polygons="quality.gpkg",
         quality_kwargs={"default_construction_quality": "medium"})
```

See [naming conventions](naming.md#quality-columns) for the column names.

## Sources of the year tables

The years are the dates of the national seismic codes. The class names (low, moderate, high) are a modelling choice and no source defines them.

- **Costa Rica.** Verified. The Código Sísmico de Costa Rica lists the first edition 1974, the second edition 1986 and the third edition 2003 (Editorial Tecnológica de Costa Rica). The third edition is the CSCR 2002, approved by the CFIA in November 2002 and printed in 2003. Source: CSCR 2010 Revisión 2014, edition page, <https://iisee.kenken.go.jp/worldlist/12_CostaRica/CSCR2010-R14.pdf> and the code evaluation at <https://www.eird.org/cd/acs/English/CodeEval/SpaSpeak/Seismic/CRICAsce.pdf>. The fourth edition (CSCR 2010, printed 2011) is not a separate class.
- **Dominican Republic.** 1979 verified as the approval date (December 1979) of the provisional recommendations Norm M-001. The text is a recommendation, so its legal force is not confirmed. 2011 verified as the year of the Reglamento para el Diseño Sísmico R-001 of the Ministerio de Obras Públicas. Sources: <https://www.eird.org/cd/acs/English/CodeEval/SpaSpeak/Seismic/DRsce.pdf> and <https://iisee.kenken.go.jp/worldlist/Web/14_DominicanRepublic.htm>. The exact date of legal adoption of R-001 is not confirmed.
- **Guatemala.** 1996 verified as the year of the Normas Estructurales de Diseño y Construcción Recomendadas, the first recommended AGIES standard (<https://www.eird.org/cd/acs/English/CodeEval/SpaSpeak/Seismic/GUATsce.pdf>). The sources disagree on the year of the later editions (NR-1 2000 or 2002, NSE 2010), so no later class is set. Unverified. The standards are recommended, not state law.
