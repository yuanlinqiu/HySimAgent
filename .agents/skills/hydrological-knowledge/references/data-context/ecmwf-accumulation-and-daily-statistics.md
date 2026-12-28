# ECMWF accumulations and daily statistics

Tier: reference; source: O13.
This page retains the product details moved from the [forcing topic](../topics/meteorological-forcing.md).
Documented denotes the preserved guide; Inference denotes dimensional/support reasoning; Unresolved marks a retained source issue.
The evidence is the captured ECMWF/C3S guide, not a statement about every subsequently derived product.
[O13 source identity and scope](../provenance/extracts/source_cards/O13.md#source-identity-and-reviewed-scope).

## Evidence versions

**Documented:** the pages were captured on 2026-11-04.
The conversion table identifies 2026-06-08 and the daily-statistics guide 2026-07-30 as update dates.
The captured versions define the statements below.
[O13 identity](../provenance/extracts/source_cards/O13.md#source-identity-and-reviewed-scope).

## Precipitation accumulation meanings

**Documented:** the following rows retain the product-specific conventions.
The monthly rows concern monthly means of daily means.
[O13 hydrological table, lines 47–52](../provenance/normalized/O13/page_01.md#block-0013).

| Preserved product | Meaning | UTC daily or monthly interpretation |
|---|---|---|
| ERA5 reanalysis hourly precipitation | Water-equivalent m over the hour ending at validity time | UTC day: 01–23 UTC plus next-day 00 UTC; m to mm factor 1000 |
| ERA5 ensemble precipitation | Three-hour amount | Eight distinct intervals ending 03, 06, 09, 12, 15, 18, 21 and next-day 00 UTC |
| ERA5-Land hourly precipitation | Cumulative amount since forecast start at 00 UTC | Next-day 00 UTC is the preceding day's total; hourly increments depend on within-forecast differences and the reset |
| ERA5/ERA5-Land monthly means of daily means | Mean daily amount in m/day | Monthly total in mm equals the mean daily amount times actual days in the month times 1000 |

**Inference:** successive ERA5 hourly values are separate amounts; differencing them again can create artificial negative precipitation.
Summing ERA5-Land cumulative values can repeatedly count the same precipitation.
The distinction follows the documented interval versus cumulative representations.
[O13 lines 47–52](../provenance/normalized/O13/page_01.md#block-0013).

**Unresolved / retained correction — IR03:** a generic monthly-averaged label does not identify the monthly statistic.
The monthly factor above is restricted to the specified monthly means of daily means.
[IR03](../provenance/extracts/cross_source_evidence_20261104.md#ir03); [O13 lines 49–52](../provenance/normalized/O13/page_01.md#block-0013).

## Radiation support and X22

**Documented:** accumulated energy in J m⁻² divided by the represented seconds gives interval-mean W m⁻².
The one-hour ERA5 example uses 3600 seconds.
ERA5-Land first requires its cumulative-to-increment interpretation.
[O13 energy table, lines 63–68](../provenance/normalized/O13/page_01.md#block-0015).

**Inference:** a temporal conversion changes amount/rate support, not the physical radiation quantity.
Net radiation and incoming shortwave/longwave remain different quantities.
[O13 scope](../provenance/extracts/source_cards/O13.md#limitations-and-unresolved-questions); [VIC O04, lines 14–26](../provenance/normalized/O04/ForcingData.md).

**Unresolved — X22:** the ensemble-radiation daily expression adds next-day midnight separately even though its listed interval set includes that midnight.
It is retained as a source ambiguity, not a conversion rule.
[O13 line 64 within lines 63–68](../provenance/normalized/O13/page_01.md#block-0015); [X22](../provenance/extracts/cross_source_evidence_20261104.md#x22).

## Already processed daily statistics

**Documented:** the captured service guide applies accumulation/mean-rate time adjustments before daily reduction.
Neighboring dates cover the requested time zone.
[O13 daily processing, lines 44–51](../provenance/normalized/O13/page_02.md#block-0013).

**Documented:** source sampling can be at 1-, 3- or 6-hour frequency.
The captured daily catalogue does not supply ERA5-Land daily accumulated variables.
[O13 sampling/scope, lines 123–156](../provenance/normalized/O13/page_02.md#block-0032).

**Inference:** a returned daily aggregate already has a processing history.
Applying the raw-hourly shift again changes the represented interval.
Retain product, statistic, source frequency, time zone and prior processing together.
[O13 lines 44–51 and 123–156](../provenance/normalized/O13/page_02.md#block-0013).

**Inference:** a maximum from discrete source samples is conditional on that sampling.
It is not automatically the continuous-time daily maximum.
[O13 lines 123–126](../provenance/normalized/O13/page_02.md#block-0032).

## Version and interpretation boundary

**Documented:** the guide records dated alignment corrections for specified daily variables and prior download dates.
That qualification remains attached to the captured service history.
[O13 lines 162–171](../provenance/normalized/O13/page_02.md#block-0045).

**Inference:** amount-to-rate conversion, forecast-reset interpretation and interval-label alignment are separate questions.
The preserved descriptions do not identify transformations already applied to a selected dataset.
[O13 diagnostic synthesis](../provenance/extracts/source_cards/O13.md#diagnostic-synthesis--extractor-inference).

## Read next

[Forcing mechanism and uncertainty](../topics/meteorological-forcing.md) · [ERA5/ERA5-Land reference tier](era5-products.md) · [CF support metadata](cf-encoding.md) · [Data-context index](index.md).
