---
topic_id: T03
topic: meteorological-forcing
language: en
status: documentation_and_product_paper_knowledge_draft
reviewed_on: 2026-11-10
source_ids: [O04, O11, O12, O13, O15, O17, O18]
supporting_source_ids: [O08, P25, P26, P47, P48, P50, P52]
pending_source_ids: []
---

# Meteorological forcing: physical meaning, temporal support and uncertainty

This topic combines the preserved VIC 5.1.0 Image manual, MetSim 2.4.4 documentation, dated ECMWF guides, CF 1.13 conventions, MSWEP documentation and the MSWX overview. P48 supplies historical MSWEP V2 context; the now-read P52 supplies MSWX's 2022 product specification. **Documented** statements describe those sources; **Inference** marks consistency deductions or diagnostic hypotheses. Neither category establishes local implementation behavior. Operational execution remains with the existing module Skills.

## What information does a forcing value actually contain?

**Documented.** The VIC Image forcing table requires AIR_TEMP, PREC, PRESSURE, SWDOWN, LWDOWN, VP and WIND. It gives C, mm per interval, kPa, W m^-2, W m^-2, kPa and m s^-1 respectively. The snow-model step sets the forcing interval. Some GlobalParam example comments disagree with this dedicated table; they are not a reliable basis for asserting automatic reader conversions. [O04 table and example](../../normalized/O04/ForcingData.md), lines 14–26 and 52–92; [conflicting O02 example](../../normalized/O02/GlobalParam.md), lines 355–362. [X01](../cross_source_evidence_20261104.md#x01).

**Inference.** Interpret an input through five pieces of information: physical quantity, numerical unit, spatial location/support, temporal interval/statistic, and processing history. A variable named `prec` is not fully identified until its amount-versus-rate meaning is known. A field in W m^-2 is not fully identified until incoming-versus-net and instantaneous-versus-mean are known. CF standard names, units, coordinates and cell methods address distinct parts of that description. [CF description of quantities](../../normalized/O15/page_02.md#block-0324), sections 3.1–3.3, lines 1042–1175; [cell methods](../../normalized/O15/page_02.md#block-0674), section 7.3, lines 2999–3014.

## Are MetSim outputs already in the VIC units?

**Documented.** MetSim subdaily defaults include precipitation in mm/timestep, vapor pressure in Pa and air pressure in kPa. Its configuration permits other output units. Consequently, identically meaningful pressure variables can leave MetSim at different numerical scales. The configured variable name does not resolve the unit. [MetSim output meanings](../../normalized/O11/data.md), lines 135–146; [unit options](../../normalized/O12/configuration.md), lines 235–271. [X02](../cross_source_evidence_20261104.md#x02).

**Inference.** For actual values documented in Pa, `kPa = Pa / 1000`; apply this only once and only if the data have not already been converted. If a precipitation value is an interval-mean rate in mm s^-1 over an interval lasting Δt seconds, its amount is rate × Δt. An existing amount in mm/timestep needs no additional integration. An instantaneous rate requires an integration assumption or finer observations, rather than being silently treated as an interval mean. These are dimensional consequences, not claims about a VIC or MetSim reader.

The MetSim token `KPa` appears in the preserved unit-option list, while CF unit strings are case-sensitive. Preserve the source spelling as a documentation fact; confirm the actual output metadata and module support before making an operational choice. Do not turn the token spelling into a hydrological conversion rule. [MetSim options](../../normalized/O12/configuration.md), lines 258–265; [CF units](../../normalized/O15/page_02.md#block-0328), line 1057.

## Does the time label identify the beginning or the end?

**Documented.** The VIC FAQ describes forcing and history labels as period-beginning. MetSim documents local cell time unless UTC offset is enabled; its release notes also describe a separate `period_ending` option. CF allows a representative coordinate inside a bounded interval or at an endpoint. Thus time zone/reference and position within an interval are different questions. [VIC FAQ](../../normalized/O08/FAQ.md), line 88; [MetSim local time](../../normalized/O11/data.md), lines 85–90; [period-ending option](../../normalized/O12/whats-new.md), lines 122–127; [CF bounds](../../normalized/O15/page_02.md#block-0646), lines 2828–2853.

**Inference.** A consistent comparison associates values with the same physical interval, not merely the same timestamp text. A one-hour storm displacement is a possible forcing-label explanation for timing differences, but cannot be diagnosed from a hydrograph lag alone. The documentation does not reveal which transformations a local file already received. Do not infer that `utc_offset=True` also ensures the required interval label.

VIC documentation has an unresolved conflict concerning the ordering of model/snow/runoff steps ([X18](../cross_source_evidence_20261104.md#x18)). This topic retains only the independently stated forcing-to-snow-step equality; it selects no disputed inequality.

## Which ERA5 accumulation convention applies?

**Documented.** The product distinction changes the operation:

| Preserved product description | Meaning of a value | UTC daily interpretation |
|---|---|---|
| ERA5 reanalysis hourly precipitation | One hour ending at validity time; water-equivalent m | Sum 01–23 UTC plus next-day 00 UTC, then convert m to mm |
| ERA5 ensemble precipitation | Three-hour amount | Sum eight distinct intervals ending 03, 06, …, 21 and next-day 00 UTC |
| ERA5-Land hourly precipitation | Cumulative from the forecast start at 00 UTC | Next-day 00 UTC is the previous day's total; hourly increments require the documented reset-aware differences |
| ERA5/ERA5-Land precipitation: monthly means of daily means | Mean daily water-equivalent amount in m/day | Multiply by actual days in month and by 1000 for a monthly total in mm |

Evidence: [ECMWF hydrological table](../../normalized/O13/page_01.md#block-0013), lines 47–52. These statements concern the named original product conventions, not every later derived file. The monthly conversion is restricted to the monthly means of daily means described in those rows; the phrase monthly averaged alone does not identify that aggregation.

For accumulated radiation in J m^-2, interval-mean W m^-2 requires division by the represented interval length in seconds. The hourly ERA5 example uses 3600; ERA5-Land requires its cumulative-to-increment interpretation first. A radiation parameter must also match the VIC incoming shortwave/longwave quantity; a temporal conversion cannot change net radiation into downwelling radiation. [ECMWF energy table](../../normalized/O13/page_01.md#block-0015), lines 63–68. The ensemble-radiation printed formula has a duplicate-next-midnight ambiguity and is not copied as a rule; [O13 card](../source_cards/O13.md) records the conflict. [X22](../cross_source_evidence_20261104.md#x22).

**Inference.** Differencing ERA5 hourly precipitation again can create artificial negative values; summing ERA5-Land cumulative values directly can count the same precipitation repeatedly. These are consequences of the documented representations, not diagnoses of a specific dataset. Do not clip or calibrate away such artifacts before resolving the representation.

## Has a daily product already performed the shift or aggregation?

**Documented.** The captured ECMWF daily-statistics guide already applies accumulation/mean-rate time adjustments and fetches neighboring dates to cover the requested time zone. It allows source sampling at 1-, 3- or 6-hour frequency. In this guide, ERA5-Land daily accumulated variables are not provided by that catalogue entry. [Daily-statistics processing](../../normalized/O13/page_02.md#block-0013), lines 44–51; [sampling and accumulated-variable scope](../../normalized/O13/page_02.md#block-0032), lines 123–156.

**Inference.** A returned daily aggregate cannot automatically receive the same shift as a raw hourly product. Preserve the source product, requested statistic, sampling frequency, time zone and any prior processing. Likewise, a sampled daily maximum is conditional on sampling and cannot be assumed to be the true continuous-time daily maximum. The service's dated alignment corrections affect specified variables and download dates; [O13](../source_cards/O13.md) retains that qualification.

## What is estimated rather than observed in MetSim?

**Documented.** The minimum input information is daily Tmin, Tmax and precipitation. MetSim describes shortwave allocation using solar geometry with constant within-day cloud transmissivity; temperature uses assumed extrema times and Hermite interpolation; humidity and pressure depend on the derived temperature/elevation chain. Supplied wind is constant within a day. Longwave depends on the chosen parameterization. The 90-day antecedent meteorological history supplies seasonal averages for radiation estimates. [MetSim input/state sections](../../normalized/O11/data.md), lines 23–83; [disaggregation mechanisms](../../normalized/O11/data.md), lines 110–133.

**Inference.** A high-resolution output time step is not new observed information. Daily totals and extremes can agree while the within-day storm, humidity, wind or radiation evolution remains imposed. A chosen constant wind is an explicit assumption; the configuration documentation says it overrides a mapped wind field. The 90-day history does not establish a 90-day VIC spin-up or convergence of hydrological states. [Constant inputs](../../normalized/O12/configuration.md), lines 273–292. [X15](../cross_source_evidence_20261104.md#x15).

The documented `mix` rainfall method selects uniform distribution when Tmin < 0 C and triangle otherwise; its motivation concerns rainfall/snow timing. This is a manual rationale. The absent `PtriangleMethod.pdf` leaves details unverified, and no regional performance advantage is asserted here. [prec_type](../../normalized/O12/configuration.md), lines 111–125.

## Could encoding or coordinates mimic a hydrological error?

**Documented.** CF requires missing/invalid packed values to be recognized before scale/offset transformations. Valid values decode as stored × scale_factor + add_offset, with units describing decoded values. Coordinates identify physical locations; equal array sizes do not identify equal grids. Bounds and cell_methods specify support and aggregation. [CF missing data](../../normalized/O15/page_02.md#block-0218), lines 669–684; [packing](../../normalized/O15/page_02.md#block-0835), lines 4039–4054; [coordinates](../../normalized/O15/page_02.md#block-0515), lines 1777–1877.

**Inference.** A sentinel becoming a large rainfall value, a repeated packing conversion, or a cell-location mismatch can contaminate a physical diagnosis. Check these representations before proposing a hydrological explanation. Missing precipitation is not equivalent to zero rain. CF 1.13 does not prove that VIC 5.1.0 supports every convention feature, calendar or missing-data behavior, and this topic does not prescribe a gap-filling method.

## What do MSWEP and MSWX supply?

| Product/evidence | Supported interpretation | Important condition |
|---|---|---|
| MSWEP V3.16, O17 | Precipitation at 0.1 degree; hourly/three-hourly/daily/monthly files; documented accumulation-start labels | Precipitation supplies only part of VIC forcing. Branch, vintage and trend warning [X36](../cross_source_evidence_20261104.md#x36) matter. |
| MSWX, O18 overview and P52's 2022 description | Ten near-surface quantities, with variable units and branch/time distinctions in P52 Table 2 | Tmin/Tmax are daily extrema, not three-hour fields. Long has daily resolution. The exact current provider release remains unverified under [X38](../cross_source_evidence_20261104.md#x38). |

Evidence: [MSWEP PDF p. 5 (locator)](../../normalized/O17/MSWEP_Documentation_V3.16.md#pdf-page-05); [MSWX Table 2, PDF p. 4 (locator)](../../normalized/P52/paper.md#pdf-page-04); [branch caveats, p. 17 (locator)](../../normalized/P52/paper.md#pdf-page-17). This compares retained evidence, not universal performance or ready-to-run compatibility.

**Documented.** MSWX pressure is Pa, relative humidity is percent, specific humidity is g g^-1, and wind is referenced to 10 m. Temperature, daily minima and daily maxima share the NetCDF field name `air_temperature` in different product directories. The monthly Tmin example is an average of daily minima. [Table 2 (locator)](../../normalized/P52/paper.md#pdf-page-04); [data records, p. 18 (locator)](../../normalized/P52/paper.md#pdf-page-18).

**Inference.** A variable name is insufficient to identify a temporal statistic. Humidity ratios are not VIC vapor pressure, surface pressure is not sea-level pressure, and equal wind units do not resolve height differences. Pressure in Pa needs the documented target-unit check before any conversion; the paper does not verify a project reader. Do not integrate a three-hour precipitation amount a second time.

## Are the MSWX branches equivalent at a common timestamp?

**Documented.** Past constructs three-hour precipitation accumulations and means for other subdaily variables. The NRT/Mid source data for temperature, pressure, humidity and wind include instantaneous snapshots; the authors warn of possible 90-minute diurnal shifts relative to Past. The generic UTC start-hour label does not remove those method-specific differences. Long is daily and intended for weekly/monthly forecast patterns. [P52 pp. 7–10 (locator)](../../normalized/P52/paper.md#pdf-page-07); [p. 17 (locator)](../../normalized/P52/paper.md#pdf-page-17).

**Inference.** Time support must be checked per branch and quantity. Distribution matching or a shared grid does not ensure matching storm size, duration or spatial dependence. The paper distinguishes forecast-area statistics from single-cell statistics and recommends appropriate reforecast context for the former. [P52 pp. 9–10 (locator)](../../normalized/P52/paper.md#pdf-page-09).

## Does bias correction guarantee improved local forcing?

**Documented.** MSWX-Past uses monthly reference-climatology rescaling, with information sources differing by variable and area. Temperature is converted to kelvin before historical multiplicative rescaling. Table 3 reports daily station MAE, with a greater-than-200-daily-record inclusion condition and a 5-degree terrain-slope split. Some quantities improve; specific humidity and some wind/radiation comparisons do not. Humidity reference observations are themselves derived from station temperature, dewpoint and pressure. [P52 pp. 5–8 (locator)](../../normalized/P52/paper.md#pdf-page-05); [Table 3, p. 14 (locator)](../../normalized/P52/paper.md#pdf-page-14); [Appendix C, p. 20 (locator)](../../normalized/P52/paper.md#pdf-page-20).

**Inference.** A fine grid and a corrected climatology do not independently establish better storm timing or daily variability. Product-to-product agreement after harmonization tests consistency; Tables 4–5 use specified example days, not an independent full-period validation. Shared inputs and correction targets require an independence assessment before agreement is interpreted as accuracy. No project-specific data overlap was tested. [P52 validation and caveats](../source_cards/P52.md).

## Could a forcing-version change resemble a hydrological change?

**Documented.** The MSWEP V3.16 manual retains a low-precipitation artifact for 2000–2015 in both historical branches while separately reporting two gauge-correction fixes. Those fixes do not establish that the trend warning is resolved. [O17 warning, p. 7 (locator)](../../normalized/O17/MSWEP_Documentation_V3.16.md#pdf-page-07); [fixes, p. 8 (locator)](../../normalized/O17/MSWEP_Documentation_V3.16.md#pdf-page-08); [X36](../cross_source_evidence_20261104.md#x36).

P48 describes early MSWEP V2 construction. P52 describes compatibility with non-gauge-corrected MSWEP from V2.8 onward in its 2022 context and discusses an accuracy/consistency tradeoff. Neither statement proves every later MSWEP/MSWX pair compatible or supersedes O17's later warning. [P52 pp. 17–18 (locator)](../../normalized/P52/paper.md#pdf-page-17); [X37](../cross_source_evidence_20261104.md#x37) and [X38](../cross_source_evidence_20261104.md#x38).

**Inference.** Product version, provisional versus historical status, time representation and prior correction are competing explanations to inspect before attributing a runoff change to basin parameters. This does not diagnose a particular catchment or prescribe a calibration change. P52's source-unit/resolution issues remain isolated under [X40](../cross_source_evidence_20261104.md#x40); its printed suspect formulas are not conversion rules.

## Selected paper evidence and remaining questions

The [forcing and parameter-compensation synthesis](../paper_synthesis_20261109.md#paper-forcing) connects the following evidence to the product definitions above.

| Question | Existing evidence to follow | What remains conditional |
|---|---|---|
| Why did calibrated parameters change after replacing the forcing? | [P47](../source_cards/P47.md), especially PDF pp. 14 and 18, tests forcing/parameter interactions in VIC 4.0.7 across seven western US basins. | Historical forcing datasets and monthly evaluation do not establish the best current product or mandatory recalibration. Parameter compensation is a hypothesis to examine, not proof that basin properties changed. |
| When can temperature-based humidity/radiation estimation be misleading? | [P25](../source_cards/P25.md) explains maritime cloud-proxy limitations, aridity effects and coupled errors; [P26](../source_cards/P26.md) supplies the earlier estimator development. | Station sampling, topography, precipitation provenance and temporal scale qualify the results. Daily agreement does not establish a correct hourly cycle; no universal coastal threshold or humidity fix follows. |
| Does precipitation phase matter for water partitioning? | [P50](../source_cards/P50.md) and the [partitioning synthesis](../paper_synthesis_20261109.md#paper-water-balance) retain observational evidence and aggregation conditions. | An association does not supply a transferable rain/snow correction coefficient or identify a particular peak-timing error. |

Still requiring application-specific evidence: whether a particular subdaily product improves timing relative to disaggregation; how wind height and assumptions affect the selected snow/ET processes; how uncertainty propagates through a chosen estimator; and whether spatial interpolation preserves basin totals and elevation structure. The existing studies provide partial explanations, not a universal forcing ranking.

P52's acquisition gap is closed, while source uncertainties and current-version limits remain explicit. The 2026-11-05 independent review covers the earlier topic version. The [product-source record (history entry)](../../review-history.md#record-a9638d565b20) and [later materials-review follow-up (history entry)](../../review-history.md#record-fcc750e8bb68) identify their respective checks; none constitutes model validation.
