# MSWEP and MSWX product details

Tier: reference for product details; sources: O17/O18/P48/P52.
This page retains the variable, branch, validation and version details moved from the [forcing topic](../topics/meteorological-forcing.md).
Documented denotes the specified source; Inference denotes support/provenance reasoning; Unresolved retains source issues.
O17 describes MSWEP V3.16; O18 is the captured overview; P48 describes early MSWEP V2 and P52 the 2022 MSWX specification.
[O17](../provenance/extracts/source_cards/O17.md), [O18](../provenance/extracts/source_cards/O18.md), [P48](../provenance/extracts/source_cards/P48.md), [P52](../provenance/extracts/source_cards/P52.md).

## Product roles and time labels

**Documented:** MSWEP V3.16 supplies precipitation at 0.1 degree with hourly, three-hourly, daily and monthly products.
The manual describes accumulations and accumulation-start labels.
Precipitation alone supplies only part of the VIC meteorological information.
[O17 p. 5 (locator)](../provenance/normalized/O17/MSWEP_Documentation_V3.16.md#pdf-page-05).

**Documented:** O18 describes the MSWX family, while P52 specifies ten near-surface quantities and branch/time distinctions.
Daily temperature minima/maxima are not three-hour fields, and Long is daily.
[O18 block 0005 (locator)](../provenance/normalized/O18/MSWX_product.md#block-0005); [P52 pp. 4/17 (locator)](../provenance/normalized/P52/paper.md#pdf-page-04).

## MSWX variable table

**Documented:** P52 Table 2 supplies the variable identities below.
These are product quantities, not a claim of ready-to-use VIC/MetSim compatibility.
[P52 p. 4, Table 2 (locator)](../provenance/normalized/P52/paper.md#pdf-page-04).

| Quantity | Published unit / support |
|---|---|
| Precipitation | mm per 3 h, day or month according to the product |
| 2-m air temperature | °C |
| 2-m daily minimum temperature | °C; daily extremum |
| 2-m daily maximum temperature | °C; daily extremum |
| Surface pressure | Pa |
| 2-m relative humidity | percent |
| 2-m specific humidity | g g⁻¹ |
| 10-m wind speed | m s⁻¹ |
| Downward shortwave radiation | W m⁻² |
| Downward longwave radiation | W m⁻² |

**Documented:** temperature, daily minimum and daily maximum products share the field name air_temperature.
The monthly Tmin example averages daily minima rather than taking the month's absolute minimum.
[P52 pp. 4/18 (locator)](../provenance/normalized/P52/paper.md#pdf-page-18).

**Inference:** a field name alone cannot identify the statistic.
Humidity ratios differ from vapor pressure; surface pressure differs from sea-level pressure; wind height matters even with the same speed unit.
An existing three-hour precipitation amount retains that interval amount meaning.
[P52 p. 4 (locator)](../provenance/normalized/P52/paper.md#pdf-page-04); [VIC O04, lines 14–26](../provenance/normalized/O04/ForcingData.md).

## Branch-specific temporal support

**Documented:** Past constructs three-hour precipitation accumulations and interval means for other subdaily quantities.
NRT/Mid temperature, pressure, humidity and wind sources include instantaneous snapshots.
The authors describe possible 90-minute diurnal shifts relative to Past.
[P52 pp. 7–10 (locator)](../provenance/normalized/P52/paper.md#pdf-page-07); [p. 17 (locator)](../provenance/normalized/P52/paper.md#pdf-page-17).

**Documented:** generic UTC start-hour labels do not erase those method-specific differences.
Long has daily resolution and is intended for weekly/monthly forecast patterns.
[P52 pp. 17–18 (locator)](../provenance/normalized/P52/paper.md#pdf-page-17).

**Inference:** time support is branch- and quantity-specific.
Grid-cell distribution matching does not establish equal storm size, duration or spatial dependence.
The paper distinguishes forecast-area statistics from cell statistics and discusses reforecast context for the former.
[P52 pp. 9–10 (locator)](../provenance/normalized/P52/paper.md#pdf-page-09).

## Bias correction and validation support

**Documented:** historical Past rescaling uses monthly reference climatologies, with information sources varying by variable and region.
Air temperature is converted to kelvin before the historical multiplicative rescaling.
[P52 pp. 5–8 (locator)](../provenance/normalized/P52/paper.md#pdf-page-05).

**Documented:** Table 3 compares daily station MAE with more than 200 daily records per included station and a 5-degree terrain-slope split.
Some quantities improve, while specific humidity and some wind/radiation comparisons do not.
Reference humidity is derived from station temperature, dewpoint and pressure.
[P52 p. 14, Table 3 (locator)](../provenance/normalized/P52/paper.md#pdf-page-14); [p. 20, Appendix C (locator)](../provenance/normalized/P52/paper.md#pdf-page-20).

**Inference:** a corrected climatology and finer grid do not independently establish improved storm timing or daily variability.
Tables 4–5 compare products on specified example days; they are not independent full-period validation.
Shared inputs and correction targets make data provenance part of an independence assessment.
[P52 pp. 14–17 (locator)](../provenance/normalized/P52/paper.md#pdf-page-14); [P52 validation scope](../provenance/extracts/source_cards/P52.md#p524--validation-is-variable--and-terrain-dependent).

## Version and source issues

**Documented / Unresolved — X36:** the V3.16 documentation retains artificial low precipitation during 2000–2015 in both historical branches.
Separate gauge-correction fixes do not resolve that trend warning.
[O17 p. 7 (locator)](../provenance/normalized/O17/MSWEP_Documentation_V3.16.md#pdf-page-07); [p. 8 (locator)](../provenance/normalized/O17/MSWEP_Documentation_V3.16.md#pdf-page-08); [X36](../provenance/extracts/cross_source_evidence_20261104.md#x36).

**Documented version condition — X37:** P48 concerns early MSWEP V2.
P52 describes compatibility with non-gauge-corrected MSWEP from V2.8 onward in its 2022 context, with an accuracy/consistency trade-off.
Those historical statements do not identify every later MSWEP/MSWX pair.
[P48](../provenance/extracts/source_cards/P48.md#reading-scope-and-limitations); [P52 pp. 17–18 (locator)](../provenance/normalized/P52/paper.md#pdf-page-17); [X37](../provenance/extracts/cross_source_evidence_20261104.md#x37).

**Unresolved — X38:** the project reviewed P52's 2022 specification, while O18 does not identify an exact current release.
Current-release correspondence remains unverified.
[O18 block 0005 (locator)](../provenance/normalized/O18/MSWX_product.md#block-0005); [P52 p. 18 (locator)](../provenance/normalized/P52/paper.md#pdf-page-18); [X38](../provenance/extracts/cross_source_evidence_20261104.md#x38).

**Unresolved — X40:** P52's vapor-pressure unit chain and its stated input resolution contain source discrepancies.
The suspect printed expressions are not retained as numerical conversion rules.
[P52 p. 7 (locator)](../provenance/normalized/P52/paper.md#pdf-page-07); [pp. 8–9 (locator)](../provenance/normalized/P52/paper.md#pdf-page-08); [X40](../provenance/extracts/cross_source_evidence_20261104.md#x40).

**Inference:** product release, branch maturity, time representation and prior correction are competing explanations for an apparent hydrological discontinuity.
They do not establish a physical basin change or a preferred calibration adjustment.
[O17 pp. 7–8 (locator)](../provenance/normalized/O17/MSWEP_Documentation_V3.16.md#pdf-page-07); [P52 pp. 17–18 (locator)](../provenance/normalized/P52/paper.md#pdf-page-17).

## Read next

[Forcing and uncertainty propagation](../topics/meteorological-forcing.md) retains P25/P26 estimator limitations and P47 parameter compensation.
[Calibration and diagnostics](../topics/calibration-and-diagnostic-reasoning.md) retains observation-independence reasoning.
[Data-context index](index.md) links the other product references.
