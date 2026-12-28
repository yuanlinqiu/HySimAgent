# GRDC export fields and statistical support

Tier: reference; source: O14.
This page retains format and threshold details moved from the [output/balance topic](../topics/outputs-observations-and-balance.md).
Documented identifies captured portal/FAQ statements; Inference identifies statistical/support consequences; Unresolved preserves a missing definition.
The evidence is the GRDC portal and FAQ captured on 2026-11-04.
[O14 source and review context](../provenance/extracts/source_cards/O14.md#context-and-decision-question).

## Station and series provenance

**Documented:** export metadata include station name/number, water body, coordinates, upstream catchment size, time-series metadata and provenance.
These fields identify the observation's support.
[O14 portal, lines 42–45 (locator)](../provenance/normalized/O14/page_01.md).

**Documented:** some station identifiers have historical corrections.
Station catchment polygons are unavailable for some stations.
[O14 FAQ, lines 78–81 and 132–135 (locator)](../provenance/normalized/O14/page_02.md); [portal, lines 86–90 (locator)](../provenance/normalized/O14/page_01.md).

**Inference:** a missing polygon or a changed identifier is a provenance issue distinct from a discharge value.
Model/station comparison retains identity, location, upstream area and period together.
[O14 same station/series locators (locator)](../provenance/normalized/O14/page_01.md).

## Monthly fields

**Documented:** GRDC-calculated monthly discharge is the mean of available daily values in the calendar month, with missing days omitted.
At least 20 valid daily values are required in the described calculation.
[O14 portal, lines 47–48 (locator)](../provenance/normalized/O14/page_01.md); [FAQ, lines 99–120 (locator)](../provenance/normalized/O14/page_02.md).

| Monthly field | Documented meaning | Locator |
|---|---|---|
| Original | Submitted monthly series | [FAQ, lines 99–114 (locator)](../provenance/normalized/O14/page_02.md) |
| Calculated | Mean derived from available daily values after missing days are excluded | [FAQ, lines 99–114 (locator)](../provenance/normalized/O14/page_02.md) |
| Flag | Completeness: available days relative to days in the month | [FAQ, lines 99–114 (locator)](../provenance/normalized/O14/page_02.md) |

**Documented:** a completeness flag can exist when fewer than 20 days leave the described monthly field at -999.000.
That sentinel is missing data in this specific context.
[O14 FAQ, lines 116–117 (locator)](../provenance/normalized/O14/page_02.md).

**Documented:** other export formats merge monthly series and prioritize the daily-derived series when available.
Original and Calculated therefore retain separate provenance even if a merged series presents one monthly value.
[O14 FAQ, lines 119–120 (locator)](../provenance/normalized/O14/page_02.md).

**Inference:** the documented sentinel is not a discharge measurement or a universal sentinel for every GRDC product.
The actual field and format determine its interpretation.
[O14 FAQ, lines 99–120 (locator)](../provenance/normalized/O14/page_02.md).

## Annual characteristics and extrema

**Documented:** annual Q_YVD and Q_YVM characteristics require at least 10 monthly means in the year.
Daily-based and monthly-based extrema are distinct statistics.
[O14 Statistics Format, FAQ lines 90–96 (locator)](../provenance/normalized/O14/page_02.md).

**Inference:** a highest daily discharge, a highest monthly mean and an instantaneous flood peak represent different support.
The 20-day and 10-month thresholds describe the products rather than universal sufficiency for calibration or trend analysis.
[O14 FAQ, lines 90–120 (locator)](../provenance/normalized/O14/page_02.md).

## Missing-day support

**Inference:** multiplying an available-day monthly mean by the whole month's duration assumes that observed days represent omitted days.
Missing floods or low flows can violate that representativeness assumption.
The core [observation-support discussion](../topics/outputs-observations-and-balance.md#observation-support) retains this conceptual issue.
[O14 FAQ, lines 99–120 (locator)](../provenance/normalized/O14/page_02.md).

## Reference epoch and observation day

**Documented:** the NetCDF description uses days since 1700-01-01.
**Unresolved — X14:** the epoch does not define a universal station observation-day boundary or time zone.
Station/product interval metadata are a separate evidence need.
[O14 portal, lines 57–66 (locator)](../provenance/normalized/O14/page_01.md); [X14](../provenance/extracts/cross_source_evidence_20261104.md#x14).

## Captured access and evidence scope

**Documented:** the portal attaches use/redistribution conditions to original discharge data.
This page retains their source location and contains no station observations.
[O14 portal, Terms of Use, lines 18–30 (locator)](../provenance/normalized/O14/page_01.md).

## Read next

[Outputs and balance](../topics/outputs-observations-and-balance.md) · [Routing support](../topics/routing-interpretation.md) · [Calibration interpretation](../topics/calibration-and-diagnostic-reasoning.md) · [Data-context index](index.md).
