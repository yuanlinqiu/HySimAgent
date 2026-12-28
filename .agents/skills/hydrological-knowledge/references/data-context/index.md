# Data-context references

These pages hold product details needed only after a physical interpretation identifies a product/support question.
They preserve source identity, locators and unresolved issues from the existing synthesis.
Documented denotes a source statement; Inference denotes a support/provenance deduction; Unresolved denotes a retained gap.
They contain references, not datasets.
Return to the [topic index](../topics/index.md) for mechanisms and diagnostic reasoning.

## Reference map

| Reference | Retained detail | Evidence |
|---|---|---|
| [ECMWF accumulation and daily statistics](ecmwf-accumulation-and-daily-statistics.md) | Product-specific precipitation/energy intervals, daily processing and X22 | O13 |
| [CF encoding](cf-encoding.md) | Physical names, missing/packed values, coordinates, bounds and cell methods | O15; O12 unit-spelling comparison |
| [GRDC export and statistics](grdc-export-and-statistics.md) | Station/series metadata, monthly fields, completeness, annual thresholds and X14 | O14 |
| [MERIT and VICGlobal products](merit-and-vicglobal-products.md) | Product roles, release/seasonality, height/area support, thresholds and X04/X05/X20/X21 | O16/P13–P15 |
| [MSWEP and MSWX products](mswep-mswx-products.md) | Variables, branch time support, correction/evaluation conditions and X36/X37/X38/X40 | O17/O18/P48/P52 |
| [ERA5 products](era5-products.md) | ERA5 versus ERA5-Land identity, production context and source-unit issues | P17/P18; explicitly reference tier |

## ECMWF: which interval is represented?

Use [ECMWF detail](ecmwf-accumulation-and-daily-statistics.md) when distinguishing raw hourly amounts, forecast-cumulative values and already processed daily statistics.
The precipitation and radiation tables retain their separate source rows.
Monthly mean daily precipitation keeps the restricted IR03 interpretation.
[O13 lines 47–52 and 63–68](../provenance/normalized/O13/page_01.md#block-0013); [daily guide, lines 44–51](../provenance/normalized/O13/page_02.md#block-0013).

## CF: what does the representation mean?

Use [CF detail](cf-encoding.md) for the distinction between stored values, decoded physical values and their coordinates/statistic.
This is reference information about CF 1.13, not a certification of consumer support.
[O15 missing/packing definitions, lines 669–684](../provenance/normalized/O15/page_02.md#block-0218); [lines 4039–4054](../provenance/normalized/O15/page_02.md#block-0835).

## GRDC: what is the statistic's support?

Use [GRDC detail](grdc-export-and-statistics.md) for Original/Calculated/Flag, product completeness thresholds and the reference-epoch distinction.
The [output topic](../topics/outputs-observations-and-balance.md#observation-support) retains missing-day, area-mismatch and day-boundary reasoning.
[O14 FAQ, lines 90–120 (locator)](../provenance/normalized/O14/page_02.md); [portal, lines 57–66 (locator)](../provenance/normalized/O14/page_01.md).

## MERIT and VICGlobal: which physical object?

Use [product detail](merit-and-vicglobal-products.md) to distinguish parameter estimates, terrain elevation, adjusted hydrography and local/cumulative catchment area.
The [spatial topic](../topics/spatial-parameters.md#provenance-check) retains current-value provenance and parameter interpretation.
[O16 VICGlobal, lines 30–51](../provenance/normalized/O16/page_01.md); [Basins, lines 21–51 and 66–75 (locator)](../provenance/normalized/O16/page_04.md).

## MSWEP/MSWX: which branch and version?

Use [product detail](mswep-mswx-products.md) for quantity tables, time support and retained source issues.
The [forcing topic](../topics/meteorological-forcing.md) retains how estimated meteorology and product uncertainty propagate to hydrology.
[O17 p. 5 (locator)](../provenance/normalized/O17/MSWEP_Documentation_V3.16.md#pdf-page-05); [P52 pp. 4/17–18 (locator)](../provenance/normalized/P52/paper.md#pdf-page-04).

## ERA5: reference tier

[P17/P18 detail](era5-products.md) keeps reanalysis identity separate from accumulation/daily-service semantics.
ERA5 daily statistics and MSWEP/MSWX remain parallel reading routes in the forcing topic; ERA5-Land is a contrast reference.
[P17 pp. 5/8/10](../provenance/normalized/P17/paper.md#pdf-page-05); [P18 pp. 2–3](../provenance/normalized/P18/paper.md#pdf-page-03).

## Evidence use

Captured pages retain their date/version context; historical papers retain the production/evaluation context recorded in their source cards.
The linked conflict identifiers stay attached to the quantity or interpretation they limit.
[Conflict policy](../provenance/extracts/cross_source_evidence_20261104.md#conflict-handling-and-implementation-authority).

Product identity does not itself establish local forcing accuracy, observation independence or basin-area agreement.
The relevant conditional interpretations remain in the [forcing](../topics/meteorological-forcing.md), [spatial](../topics/spatial-parameters.md) and [evaluation](../topics/calibration-and-diagnostic-reasoning.md) topics.
Use [core equations](../core-equations.md) and [parameter cards](../parameters/README.md) when the question returns to a physical mechanism.
