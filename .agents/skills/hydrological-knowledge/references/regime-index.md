# Hydroclimatic and process regime index

Use this index to identify a basin's hydroclimatic and process context before interpreting its simulated water balance, hydrograph or parameter sensitivities.
**Indicators are computed by module skills; this file states what to compute, the documented thresholds and what each regime implies.**
Its role is evidence selection and physical interpretation; parameter provenance precedes interpretation, as in [core equations](core-equations.md).
The manual baseline is VIC 5.1.0 Image, commit `14a371a8dbee7ea834152f8ac65e2d6d54a9c30a`; historical experiments retain their own versions. [O02, evidence identity](provenance/extracts/source_cards/O02.md#evidence-identity-and-scope).

**Evidence convention:** `Documented` denotes a source definition or reported finding; `Inference` denotes a conditional interpretation; `Unresolved` denotes an unestablished boundary, mapping or discrepancy.
PDF locators identify physical pages; manual line numbers identify the preserved normalized reading copy.
The six regime tables are reading routes, with climate, snow, frost and relief allowed to overlap; their scientific basis is specified in [section 2.7](regime-index.md#27-combining-regimes).
Current configuration and implementation remain module-owned; the [conflict policy](provenance/extracts/cross_source_evidence_20261104.md#conflict-handling-and-implementation-authority) applies, and no implementation conflict is resolved here.

## 1. Regime indicators and documented thresholds

### 1.1 Aridity

**Documented — P53 definition:** `AI = MA_Prec / MA_ET0`, the ratio of mean annual precipitation to mean annual reference evapotranspiration; it is dimensionless and increases toward wetter conditions.
The published climatological period is 1970–2000. [P53 p. 6, Eq. 20](provenance/normalized/P53/paper.md#pdf-page-06).

**Documented — denominator:** P53 uses FAO-56 Penman–Monteith reference ET for well-watered grass, rather than actual catchment ET.
Global-AI_PET_v3 uses WorldClim 2.1 inputs and describes global 30-arc-second climatological layers. [P53 p. 2, Methods](provenance/normalized/P53/paper.md#pdf-page-02); [p. 6, Data Records](provenance/normalized/P53/paper.md#pdf-page-06).

#### HySimAgent aridity interpretation

Use the long-term ratio to describe a basin's climate. A short simulation can supply evidence for the checks below, but its precipitation and ET alone cannot establish the climate class.

| Mean annual P / mean annual ET₀ | Climate class | What to check in the model results |
|---|---|---|
| `<0.03` | Hyper-arid | If the outlet flows during a dry spell, check for earlier rainfall or inflow from wetter headwaters. Confirm that zero and missing gauge readings are distinguished. |
| `0.03–0.2` | Arid | For an observed runoff pulse, compare storm timing and antecedent soil moisture with simulated runoff, then check the routed arrival time at the gauge. |
| `0.2–0.5` | Semi-arid | Compare storms of similar size on dry and wet soils. Use event runoff and changes in soil storage to investigate differences in the outlet response. |
| `0.5–0.65` | Dry sub-humid | If low flows recede too quickly, compare seasonal rainfall, actual ET and soil-water drawdown over the recession before interpreting the baseflow parameters. |
| `>0.65` | Humid | If the model misses a flood peak, compare basin runoff volume with outlet discharge volume over the full event and inspect peak timing. This helps distinguish runoff generation from routing. |

The intervals and class names follow Zomer, Xu and Trabucco (2022), who attribute the classification to UNEP. The diagnostic questions are HySimAgent interpretations. Report the ratio alongside the class, especially near a boundary. [Original classification, p. 6](https://www.nature.com/articles/s41597-022-01493-1.pdf#page=6).

**Unresolved — X53:** the shared endpoints are not assigned explicit inclusion rules; `0.03` is the printed hyper-arid boundary, not a corrected or independently verified UNEP value.
For a value exactly equal to 0.20 or 0.50, report both adjoining classes and the value unless the study specifies its own endpoint rule. [P53 scope and interpretation](provenance/extracts/source_cards/P53.md#printed-aridity-classes-checked-against-the-original-page) · [X53](provenance/extracts/cross_source_evidence_20261104.md#x53).

#### Comparison with the P37 sensitivity study

**Documented — P37 comparison:** its aridity index is long-term `PET/P`, increasing toward drier conditions, and Table 5 partitions its Chilean model cells into six classes.
This is a separate classification accompanying VIC 4.1.2.g sensitivity experiments. [P37 p. 7, Table 2](provenance/normalized/P37/paper.md#pdf-page-07); [p. 12, Table 5](provenance/normalized/P37/paper.md#pdf-page-12).

| P37 climate class | Printed `PET/P` interval | Reported grid cells | Evidence |
|---|---|---|---|
| Humid | `<1` | 2189 | Documented, [P37 p. 12, Table 5](provenance/normalized/P37/paper.md#pdf-page-12) |
| Humid subhumid | `1 to 1.53` | 772 | Documented, [P37 p. 12, Table 5](provenance/normalized/P37/paper.md#pdf-page-12) |
| Dry subhumid | `1.53 to 2` | 318 | Documented, [P37 p. 12, Table 5](provenance/normalized/P37/paper.md#pdf-page-12) |
| Semiarid | `2 to 5` | 992 | Documented, [P37 p. 12, Table 5](provenance/normalized/P37/paper.md#pdf-page-12) |
| Arid | `5 to 20` | 803 | Documented, [P37 p. 12, Table 5](provenance/normalized/P37/paper.md#pdf-page-12) |
| Hyperarid | `>20` | 499 | Documented, [P37 p. 12, Table 5](provenance/normalized/P37/paper.md#pdf-page-12) |

**Unresolved — X74/X71:** P37 also leaves shared equality endpoints unspecified; its six counts sum to 5573, whereas the experiment and Figure 6 state 5574.
Neither cell membership nor an endpoint convention is reconstructed here. [X74](provenance/extracts/cross_source_evidence_20261104.md#x74); [X71](provenance/extracts/cross_source_evidence_20261104.md#x71).

**Inference — comparison rule:** retain the ratio orientation, ET definition, period and spatial support beside each label; the P53 and P37 tables are parallel evidence, not a merged taxonomy.
Their printed thresholds are not exactly reciprocal, and a class name alone does not select a parameter cause. [P53 p. 6](provenance/normalized/P53/paper.md#pdf-page-06); [P37 pp. 7/12](provenance/normalized/P37/paper.md#pdf-page-07).

**Unresolved — X57:** P53's validation discussion labels CRU as 4.04 on p. 2 and 4.05 on p. 8; this does not establish a single validation-data release.
It does not change the definition of the P53 index or its published classification. [X57](provenance/extracts/cross_source_evidence_20261104.md#x57).

### 1.2 Snow influence

**Documented:** snowfall fraction adds information about mean and interannual streamflow beyond precipitation and aridity in P50's selected US catchments.
The study associates more snowfall with greater streamflow in its comparisons; it does not supply a universal VIC response coefficient. [P50 pp. 2–3 (locator)](provenance/normalized/P50/paper.md#pdf-page-02).

| Indicator or documented threshold | Meaning and study condition | Evidence status and locator |
|---|---|---|
| Snowfall fraction `fs` | Fraction of precipitation falling as snow; distinguish annual values from the long-term fraction | Documented, [P50 p. 3, Methods/Figure 2 (locator)](provenance/normalized/P50/paper.md#pdf-page-03) |
| P50 phase approximation | Precipitation on days with mean temperature below `1°C` is treated as snow; above `1°C` as rain | Documented study approximation, [P50 p. 3, Snowfall estimation (locator)](provenance/normalized/P50/paper.md#pdf-page-03) |
| P50 snow-affected subset | Figure 2 uses 97 catchments with `fs >0.15` for interannual analysis | Documented selection, not a universal regime cutoff, [P50 p. 3 (locator)](provenance/normalized/P50/paper.md#pdf-page-03) |
| Winter air temperature and precipitation timing | Seasonal context for whether precipitation coincides with the phase-transition range; winter means alone do not describe precipitation-day phase | Inference from P50's daily approximation and band-temperature dependence, [P50 p. 3 (locator)](provenance/normalized/P50/paper.md#pdf-page-03); [O07 SnowBandsText lines 19–21](provenance/normalized/O07/SnowBandsText.md) |
| Snow storage and persistence | SWE and the timing of accumulation/depletion identify delayed liquid-water delivery | Inference from the snow storage/energy description, [O07 SnowModelText lines 18–20](provenance/normalized/O07/SnowModelText.md) |

**Documented — VIC option semantics:** `MAX_SNOW_TEMP` is the maximum temperature permitting snow; `MIN_RAIN_TEMP` is the minimum permitting rain, both in degrees Celsius.
O02 lists defaults of `0.5°C` and `−0.5°C`; O07's calibration discussion instead describes usual values of `1.5°C` and `−0.5°C`. [O02 GlobalParam lines 89–90](provenance/normalized/O02/GlobalParam.md); [O07 SnowModelText lines 30–36](provenance/normalized/O07/SnowModelText.md).

**Unresolved:** those two manual descriptions have different contexts and do not establish one common maximum-snow threshold or the values used by a current run; retain their default-versus-calibration distinction under [X82](provenance/extracts/cross_source_evidence_20261104.md#x82).
P50's single daily threshold is a different approximation and leaves exact `1°C` membership unstated; none of these numbers is a universal rain-dominated/seasonal-snow boundary. [Same manual locators](provenance/normalized/O07/SnowModelText.md); [P50 p. 3 (locator)](provenance/normalized/P50/paper.md#pdf-page-03).

**Documented — observational scope:** P50 uses 420 contiguous-US catchments, September–August water years, limited anthropogenic influence and negligible decadal glacier-storage effects in the selected sample.
The snow-fraction interpretation retains those conditions. [P50 p. 3, Data (locator)](provenance/normalized/P50/paper.md#pdf-page-03); [P50 card, reading limits](provenance/extracts/source_cards/P50.md#reading-scope-and-limitations).

### 1.3 Frozen soil / cold region

**Documented:** soil ice restricts infiltration and mobile-water drainage; some liquid water can remain below freezing, and ice changes thermal properties and latent-heat exchange.
These are distinct mechanisms from precipitation phase. [O07 FrozenSoilText lines 15–21](provenance/normalized/O07/FrozenSoilText.md).

| Indicator or context | What it identifies | Evidence status and locator |
|---|---|---|
| Mean annual air temperature, with seasonal temperatures | Broad cold-climate context; not a direct observation of soil ice | Inference from snow insulation and thermal coupling, [P06 pp. 2–4 (locator)](provenance/normalized/P06/paper.md#pdf-page-02) |
| Soil temperature, layer ice and liquid-water outputs through the year | Simulated freeze/thaw persistence and mobile-water availability; output identifiers remain module-defined | Inference from the thermal-node/soil-layer coupling, [O07 FrozenSoilText lines 17–21](provenance/normalized/O07/FrozenSoilText.md) |
| `FROZEN_SOIL` together with cell `fs_active` | Global phase-change treatment and cell activation jointly condition whether soil ice is represented | Documented, [O02 GlobalParam line 63](provenance/normalized/O02/GlobalParam.md); [O03 Params line 64](provenance/normalized/O03/Params.md) |
| `avg_T` | Average soil temperature used as the lower thermal boundary; not automatically mean annual air temperature | Documented definition; Inference on the distinction, [O03 Params line 48](provenance/normalized/O03/Params.md) |
| Within-cell frost heterogeneity | Some portions may transmit water while the mean soil temperature is below freezing | Documented, [O07 ModelOverview lines 152–156](provenance/normalized/O07/ModelOverview.md#temperature-heterogeneity-spatial-frost) |

**Documented:** O02 describes disabled phase-change treatment as retaining liquid moisture below freezing; O03 separately describes inactive cells as not computing frozen soil.
**Inference:** consequently, cold air or soil temperatures do not alone demonstrate simulated soil ice. [O02 line 63](provenance/normalized/O02/GlobalParam.md); [O03 line 64](provenance/normalized/O03/Params.md).

**Documented — study contrasts:** P06's 1999 VIC frozen-soil extension compares frozen versus unfrozen soil in the Illinois and Minnesota basins, reducing winter drainage and raising spring peaks.
P07's 2003 VIC cold-land update instead compares distributed with uniform frost in the Torne–Kalix/PILPS 2e example, reducing excessive spring peaks. [P06 pp. 7–8/11–12 (locator)](provenance/normalized/P06/paper.md#pdf-page-07); [P07 pp. 6–7 (locator)](provenance/normalized/P07/paper.md#pdf-page-06).

**Unresolved:** these sources establish no universal mean-air-temperature or soil-ice-percentage threshold for assigning the frozen-soil/permafrost-influenced label.
The label records the cold-process evidence and its duration; it does not certify a permafrost diagnosis or every optional permafrost process. [P06 conditions](provenance/extracts/source_cards/P06.md#conditions-limits-and-source-issues); [O07 scope](provenance/extracts/source_cards/O07.md#purpose-and-version-boundary).

### 1.4 Relief and elevation bands

**Documented:** elevation bands represent differences in precipitation and temperature that can spread spring snowmelt over time and attenuate the combined hydrograph.
The relevant heterogeneity is within a model cell, not only the basin's mean elevation. [O07 SnowBandsText lines 14–22](provenance/normalized/O07/SnowBandsText.md); [O22 SnowBand lines 14–16](provenance/normalized/O22/SnowBand.md).

| Indicator or quantity | Meaning for process interpretation | Evidence status and locator |
|---|---|---|
| Within-cell elevation range and elevation distribution | Evidence that a cell mean may conceal distinct precipitation phase and melt timing | Inference, [O07 SnowBandsText lines 14–21](provenance/normalized/O07/SnowBandsText.md) |
| Band mean/median elevation | Elevation in metres relative to cell-mean elevation for local meteorological interpretation | Documented, [O22 SnowBand line 28](provenance/normalized/O22/SnowBand.md) |
| `AreaFract` | Each band's share of cell area; the fractions sum to one | Documented, [O22 SnowBand line 27](provenance/normalized/O22/SnowBand.md) |
| `Pfactor` | Each band's share of cell precipitation; the fractions sum to one, and equality with area shares represents uniform precipitation depth | Documented, [O22 SnowBand line 29](provenance/normalized/O22/SnowBand.md); [O03 Params lines 151–168](provenance/normalized/O03/Params.md) |
| Band snow/temperature contrasts | Evidence that elevation heterogeneity matters for the simulated snow process | Inference, [O07 ModelOverview lines 109–116](provenance/normalized/O07/ModelOverview.md#elevation-bands) |

**Documented:** the documented band representation averages fluxes and storages by area and does not represent the bands' geographic arrangement.
Zero-area bands do not represent additional simulated land. [O07 ModelOverview lines 114–116](provenance/normalized/O07/ModelOverview.md#elevation-bands); [SnowBandsText line 27](provenance/normalized/O07/SnowBandsText.md); [O22 SnowBand line 20](provenance/normalized/O22/SnowBand.md).

**Unresolved:** these locators provide no universal elevation-range cutoff or universally sufficient number of bands.
High relief is therefore a process overlay supported by actual elevation and snow/temperature contrasts, not an invented numerical class. [O07 SnowBandsText](provenance/normalized/O07/SnowBandsText.md); [O22 SnowBand lines 14–20](provenance/normalized/O22/SnowBand.md).

### 1.5 Glaciers

**Documented — model version:** P38 studied VIC-GL, a branch of VIC 4.2 with a glacier mass-balance component. Its sensitivity results apply to that model and the catchments in the study. [P38 p. 3, section 2.2](provenance/normalized/P38/paper.md#pdf-page-03); [P38 context](provenance/extracts/source_cards/P38.md#context-and-decision-question).

**Documented / Unresolved:** P38's 25 Pacific Northwest basins and efficient-elementary-effects screening include a different candidate/process space from P37.
Their parameter counts or glacier sensitivities cannot define a VIC 5.1.0 parameter subset. [P38 pp. 8/18](provenance/normalized/P38/paper.md#pdf-page-08); [X28](provenance/extracts/cross_source_evidence_20261104.md#x28).

### 1.6 Regulation

**Inference:** upstream reservoir presence, storage relative to annual flow, dam chronology and hydrograph evidence define a separate possible-regulation overlay.
Its definition and reporting boundary are in [section 3](regime-index.md#3-regulation-recognition-report-only-no-treatment-advice), based on [P54 pp. 3–4/7 (locator)](provenance/normalized/P54/paper.md#pdf-page-03) and [P55 pp. 3–7 (locator)](provenance/normalized/P55/paper.md#pdf-page-03).

## 2. Regime tables

### Study conditions and metric-specific sensitivity evidence

**Documented — S37:** VIC 4.1.2.g, full energy balance, 101 Chilean basins, 0.05° cells and 43 soil/vegetation/snow candidates; Table 6 ranks median integrated first-order DELSA sensitivities within each Table 5 climate class.
Simulations use a 3-hour step and daily analysis, April 1999–March 2011 with the first two years as spin-up; comparisons use model-generated reference states/fluxes. [P37 pp. 10–11](provenance/normalized/P37/paper.md#pdf-page-10); [Table 6 p. 20](provenance/normalized/P37/paper.md#pdf-page-20); [checked card](provenance/extracts/source_cards/P37.md#equations-tables-and-definitions-checked-t3-2026-11-11).

**Documented — metric meanings:** RMSE emphasizes high flows; TRMSE low flows; FMS the flow-duration-curve midsegment; RR overall runoff/precipitation balance; PeakSWE peak snow storage; SnowLength snow duration; SUBL sublimation; TRANSP transpiration.
These are the study's named targets, not eight interchangeable performance measures. [P37 p. 11, Table 4](provenance/normalized/P37/paper.md#pdf-page-11).

**Documented — full S37 matrix:** entries are first; second; third, in the source's order; every column retains the S37 conditions above and P37's own climate definition.
The snow-related candidates are retained even where they fall outside the Skill's Tier 1/2 soil and vegetation cards. [P37 p. 20, Table 6](provenance/normalized/P37/paper.md#pdf-page-20).

| Metric | Humid | Humid subhumid | Dry subhumid | Semiarid | Arid | Hyperarid | Evidence |
|---|---|---|---|---|---|---|---|
| RMSE | DsMAX; Ws; Depth3 | DsMAX; Ws; Depth3 | INFILT; Ws; DsMAX | INFILT; Expt2; Depth2 | INFILT; Expt2; Depth2 | INFILT; Expt2; Depth2 | Documented, [P37 Table 6](provenance/normalized/P37/paper.md#pdf-page-20) |
| TRMSE | DsMAX; Ws; Ds | LAI; DsMAX; Ds | LAI; Depth2; Ds | INFILT; Depth2; Expt2 | INFILT; Expt2; Depth2 | INFILT; Expt2; Depth2 | Documented, [P37 Table 6](provenance/normalized/P37/paper.md#pdf-page-20) |
| FMS | DsMAX; Ds; Ws | Ds; DsMAX; LAI | Ds; DsMAX; LAI | Ds; DsMAX; Depth2 | Depth2; Expt2; Ds | Depth2; Expt2; Ds | Documented, [P37 Table 6](provenance/normalized/P37/paper.md#pdf-page-20) |
| RR | LAI; Rmin; Expt2 | LAI; Rmin; Expt2 | LAI; Expt2; Depth2 | LAI; Expt2; Depth2 | INFILT; Depth1; Expt2 | Depth2; INFILT; Depth1 | Documented, [P37 Table 6](provenance/normalized/P37/paper.md#pdf-page-20) |
| PeakSWE | NEW ALB; ALB THA; LAI | NEW ALB; ALB THA; ALB AA | NEW ALB; z0SNOW; ALB THA | NEW ALB; ALB AA; Tmax | NEW ALB; ALB AA; z0SNOW | NEW ALB; ALB AA; z0SNOW | Documented, [P37 Table 6](provenance/normalized/P37/paper.md#pdf-page-20) |
| SnowLength | NEW ALB; ALB THA; ALB AA | NEW ALB; ALB AA; ALB THA | NEW ALB; ALB AA; ALB THA | NEW ALB; ALB AA; Tmax | NEW ALB; ALB AA; ALB THA | NEW ALB; ALB AA; z0SNOW | Documented, [P37 Table 6](provenance/normalized/P37/paper.md#pdf-page-20) |
| SUBL | z0SNOW; NEW ALB; ALB THA | NEW ALB; z0SNOW; Tmax | z0SNOW; NEW ALB; Tmax | NEW ALB; z0SNOW; ALB AA | NEW ALB; z0SNOW; ALB AA | NEW ALB; ALB AA; z0SNOW | Documented, [P37 Table 6](provenance/normalized/P37/paper.md#pdf-page-20) |
| TRANSP | LAI; Rmin; Expt2 | LAI; Rmin; Depth2 | LAI; Depth2; Expt2 | LAI; Depth2; Expt2 | Expt2; LAI; Depth2 | Expt2; Depth2; LAI | Documented, [P37 Table 6](provenance/normalized/P37/paper.md#pdf-page-20) |

**Inference — modern reading links:** INFILT corresponds by role to `infilt`, DsMAX to `Dsmax`, Depth1–3 to the corresponding `depth`, Expt2 to second-layer `expt`, and Rmin to `rmin`.
These semantic links do not establish identical implementations or transfer the sampled parameter values. [P37 checked Table 3](provenance/extracts/source_cards/P37.md#table-3-complete-43-parameter-inventory); [O03 Params lines 37–47/129–131](provenance/normalized/O03/Params.md).

**Documented — S28:** VIC 4.0.4, daily water balance, four non-snow-dominated MOPEX basins represented as lumped basins without channel routing; the analysis covers 1961–1979 after 1960 spin-up.
Its 10-variable experiment shares conductivity and hydraulic exponent across layers; RMSE, transformed RMSEbox and absolute relative bias emphasize different flow properties. [P28 pp. 5–6 (locator)](provenance/normalized/P28/paper.md#pdf-page-05); [checked design](provenance/extracts/source_cards/P28.md#equations-tables-and-definitions-checked-t3-2026-11-11).

| S28 basin | P28 label | Printed `Ep/P` | Meaning of the label |
|---|---|---|---|
| Guadalupe | Driest | 2.0 | Documented within-study comparison, [P28 p. 4, Table 1 (locator)](provenance/normalized/P28/paper.md#pdf-page-04) |
| Spring | Dry | 1.0 | Documented within-study comparison, [P28 p. 4, Table 1 (locator)](provenance/normalized/P28/paper.md#pdf-page-04) |
| Amite | Wet | 0.68 | Documented within-study comparison, [P28 p. 4, Table 1 (locator)](provenance/normalized/P28/paper.md#pdf-page-04) |
| French Broad | Wettest | 0.59 | Documented within-study comparison, [P28 p. 4, Table 1 (locator)](provenance/normalized/P28/paper.md#pdf-page-04) |

**Documented — S28 grouping:** `b`, `exp` and `thick2` are highly sensitive in the reported comparisons; Figure 5 illustrates `b/RMSE`, `exp/RMSEbox` and `thick2/Absrbias`.
This is a grouping rather than a numbered basin-by-basin ranking. [P28 pp. 7–9, Figure 5 and discussion (locator)](provenance/normalized/P28/paper.md#pdf-page-07); [checked contrasts](provenance/extracts/source_cards/P28.md#basin-conditions-and-supported-sensitivity-contrasts).

**Documented — S45:** P45 uses VIC 4.1.2 in energy-balance mode across 263 western-US basins, at 1/16° and 3-hour steps, with daily-streamflow KGE as its calibration target and no channel routing in the experiment.
Interior dry basins show especially large skill losses between calibrated and regionalized results; the reported difficulty is performance evidence, not a dry-regime parameter ranking. [P45 p. 3, basins](provenance/normalized/P45/paper.md#pdf-page-03); [p. 5, model/design](provenance/normalized/P45/paper.md#pdf-page-05); [pp. 14–15](provenance/normalized/P45/paper.md#pdf-page-14); [P45 card](provenance/extracts/source_cards/P45.md#reading-scope-and-limitations).

**Inference — use of the tables:** sensitivity supports a candidate mechanism when the target and conditions match; it does not identify the cause of a particular observed bias.
The bias columns below are conditional diagnostic patterns, not estimates of how often a bias occurs. [P37 study limits](provenance/extracts/source_cards/P37.md#extractor-inference--not-an-approved-rule); [P28 p. 14 (locator)](provenance/normalized/P28/paper.md#pdf-page-14).

### 2.1 Hyper-arid/arid

**Inference:** the first process question is how scarce liquid-water supply is divided among near-surface runoff, root-zone storage and evaporation; vegetation presence determines whether transpiration is a major pathway.
This follows the P53 supply/demand definition and P37's hyperarid water-stress explanation. [P53 p. 6](provenance/normalized/P53/paper.md#pdf-page-06); [P37 p. 20, section 4.3.2](provenance/normalized/P37/paper.md#pdf-page-20).

| Regime | Indicator and threshold (source) | Dominant processes | More sensitive parameters (study conditions) | Common bias patterns → candidate causes | Read |
|---|---|---|---|---|---|
| Hyper-arid/arid: runoff response | P53 printed dry classes; P37 Arid/Hyperarid kept separately, [section 1.1](regime-index.md#11-aridity) | **Inference:** infiltration distribution and root-zone retention govern the partition of available water. [Core §§1/3](core-equations.md#1-variable-infiltration-curve-and-direct-runoff) | **Documented:** S37, VIC 4.1.2.g, Chile, both classes: RMSE and TRMSE rank INFILT; Expt2; Depth2. [Table 6](provenance/normalized/P37/paper.md#pdf-page-20) | **Inference:** overly rapid runoff with weak storage response → infiltration partition or insufficient effective storage; antecedent wetness distinguishes them. [Core §1.3](core-equations.md#13-direct-runoff-below-and-above-the-capacity-limit) | [Runoff](core-equations.md#13-direct-runoff-below-and-above-the-capacity-limit), [infilt](parameters/infilt.md), [expt](parameters/expt.md), [depth](parameters/depth.md) |
| Hyper-arid/arid: annual partition | Same source-specific classes, [section 1.1](regime-index.md#11-aridity) | **Inference:** shallow evaporation and moisture retained below the surface can produce different annual runoff shares. [Core §4.7](core-equations.md#47-bare-soil-evaporation-over-saturated-and-unsaturated-area) | **Documented:** S37 RR: Arid INFILT; Depth1; Expt2; Hyperarid Depth2; INFILT; Depth1. [Table 6](provenance/normalized/P37/paper.md#pdf-page-20) | **Inference:** low runoff accompanied by excessive evaporation → water-partition hypothesis involving shallow wetness, depth and root access, rather than a unique baseflow diagnosis. [Core §§4.6–4.7](core-equations.md#46-root-access-and-layer-contributions) | [ET components](core-equations.md#41-area-weighted-et-and-the-five-component-total), [depth](parameters/depth.md), [root zones](parameters/root_zones.md) |
| Hyper-arid/arid: recession and vegetation | Same source-specific classes; vegetation context retained, [P37 §4.3.2](provenance/normalized/P37/paper.md#pdf-page-20) | **Documented:** persistent water stress and bare-soil cells reduce LAI's relative role in the tested hyperarid settings. [P37 §4.3.2](provenance/normalized/P37/paper.md#pdf-page-20) | **Documented:** S37 FMS, both classes: Depth2; Expt2; Ds. TRANSP: Arid Expt2; LAI; Depth2; Hyperarid Expt2; Depth2; LAI. [Table 6](provenance/normalized/P37/paper.md#pdf-page-20) | **Inference:** low transpiration with dry root-zone soil → water limitation; low transpiration with available water also leaves vegetation/resistance hypotheses open. [Core §4.5](core-equations.md#45-canopy-resistance-and-soil-water-stress) | [Drainage](core-equations.md#31-moisture-dependent-hydraulic-drainage), [ds](parameters/ds.md), [lai](parameters/lai.md), [rmin](parameters/rmin.md) |

**Documented:** S28's Guadalupe is the driest of its four nonsnow basins, and `b` is better identified there than in wettest French Broad for the illustrated response comparisons.
**Inference:** that relative label is not a P53 Hyper Arid assignment. [P28 p. 4 (locator)](provenance/normalized/P28/paper.md#pdf-page-04); [p. 9 (locator)](provenance/normalized/P28/paper.md#pdf-page-09); [P28 checked contrasts](provenance/extracts/source_cards/P28.md#basin-conditions-and-supported-sensitivity-contrasts).

**Documented:** S45's interior-dry results show that a satisfactory calibrated daily-flow target can coexist with poorer transfer performance.
The condition is VIC 4.1.2, western-US basin regionalization and daily KGE; it supplies no universal ordering of `infilt`, depth or baseflow parameters. [P45 p. 14](provenance/normalized/P45/paper.md#pdf-page-14).

**Inference:** the discriminating evidence is the coincidence of precipitation, storage, evaporation/transpiration and runoff changes, rather than a dry label by itself.
The mechanism basis is the separation of supply, storage and evaporative access in [core §§1.3/4.6](core-equations.md#46-root-access-and-layer-contributions) and [P37 §4.3.2](provenance/normalized/P37/paper.md#pdf-page-20).

### 2.2 Semi-arid

**Inference:** seasonal access to stored soil water connects event runoff, recession and vegetation demand; the relative roles of infiltration and root-zone retention can differ by metric.
This reading follows S37's Semiarid RMSE/TRMSE versus RR/TRANSP rankings and its soil-moisture explanation. [P37 p. 20, Table 6/section 4.3.2](provenance/normalized/P37/paper.md#pdf-page-20).

| Regime | Indicator and threshold (source) | Dominant processes | More sensitive parameters (study conditions) | Common bias patterns → candidate causes | Read |
|---|---|---|---|---|---|
| Semi-arid: event runoff | P53 dry-climate classes; separately P37 `PET/P 2 to 5`, [section 1.1](regime-index.md#11-aridity) | **Inference:** rainfall partition and moisture-dependent drainage connect fast response to retained water. [Core §§1.3/3.1](core-equations.md#31-moisture-dependent-hydraulic-drainage) | **Documented:** S37, VIC 4.1.2.g, Chile, Semiarid RMSE: INFILT; Expt2; Depth2. TRMSE: INFILT; Depth2; Expt2. [Table 6](provenance/normalized/P37/paper.md#pdf-page-20) | **Inference:** excessive event runoff and weak subsequent storage → infiltration/storage candidates; the difference between high- and low-flow targets is informative. [Core §1.3](core-equations.md#13-direct-runoff-below-and-above-the-capacity-limit); [P37 Table 6](provenance/normalized/P37/paper.md#pdf-page-20) | [Runoff](core-equations.md#11-distribution-of-infiltration-capacity), [infilt](parameters/infilt.md), [expt](parameters/expt.md), [depth](parameters/depth.md) |
| Semi-arid: water balance and transpiration | Same separate intervals, [section 1.1](regime-index.md#11-aridity) | **Documented:** second-layer moisture mediates the vegetation water-stress response in S37. [P37 §4.3.2](provenance/normalized/P37/paper.md#pdf-page-20) | **Documented:** S37 Semiarid RR: LAI; Expt2; Depth2. TRANSP: LAI; Depth2; Expt2. [Table 6](provenance/normalized/P37/paper.md#pdf-page-20) | **Inference:** excessive seasonal transpiration with a runoff deficit → leaf area, root access and available water are competing candidates; a moisture deficit instead supports water limitation. [Core §§4.5–4.6](core-equations.md#45-canopy-resistance-and-soil-water-stress) | [Root access](core-equations.md#46-root-access-and-layer-contributions), [lai](parameters/lai.md), [root zones](parameters/root_zones.md), [depth](parameters/depth.md) |
| Semi-arid: flow-duration shape | Same separate intervals, [section 1.1](regime-index.md#11-aridity) | **Inference:** lower-store release and supply from overlying soil contribute different controls on recession. [Core §§2.1/3.1](core-equations.md#21-linear-recession-and-nonlinear-wet-branch) | **Documented:** S37 Semiarid FMS: Ds; DsMAX; Depth2. [Table 6](provenance/normalized/P37/paper.md#pdf-page-20) | **Inference:** satisfactory annual volume but an overly persistent or rapid recession → lower-store release versus replenishment/storage hypotheses. [Core §§2.1/3.1](core-equations.md#31-moisture-dependent-hydraulic-drainage) | [ARNO baseflow](core-equations.md#21-linear-recession-and-nonlinear-wet-branch), [ds](parameters/ds.md), [dsmax](parameters/dsmax.md), [depth](parameters/depth.md) |

**Documented:** in S28, shifting root fractions toward layer 1 increased `thick1` sensitivity and reduced `thick2` sensitivity in the driest basin, with weaker changes in the wettest basin.
This is a VIC 4.0.4 root-distribution experiment, not a new rank for all semi-arid catchments. [P28 p. 12 (locator)](provenance/normalized/P28/paper.md#pdf-page-12).

**Inference:** depth sensitivity can therefore indicate accessible storage and root overlap, not just total soil-column water capacity.
Current root zones and hydrologic layers remain distinct quantities. [P28 p. 12 (locator)](provenance/normalized/P28/paper.md#pdf-page-12); [O03 Params lines 47/91–92](provenance/normalized/O03/Params.md); [core §4.6](core-equations.md#46-root-access-and-layer-contributions).

**Inference:** a dry sub-humid case retains its own source label and can draw on the adjacent soil-water and vegetation pathways without being relabelled Semi-Arid.
P37's Dry subhumid RR/TRANSP triples are supplied in the full matrix; equality boundaries remain unresolved. [P53 p. 6](provenance/normalized/P53/paper.md#pdf-page-06); [P37 Table 6](provenance/normalized/P37/paper.md#pdf-page-20); [X74](provenance/extracts/cross_source_evidence_20261104.md#x74).

### 2.3 Humid (rain-dominated)

**Inference:** when liquid rainfall supplies the response, lower-layer drainage and canopy evaporation/transpiration are complementary explanations of hydrograph shape and annual partition.
This combines S37's wetter-class rankings with the documented soil and canopy pathways. [P37 p. 20](provenance/normalized/P37/paper.md#pdf-page-20); [O07 ModelOverview lines 43–65](provenance/normalized/O07/ModelOverview.md).

| Regime | Indicator and threshold (source) | Dominant processes | More sensitive parameters (study conditions) | Common bias patterns → candidate causes | Read |
|---|---|---|---|---|---|
| Humid, rain-dominated: high flows | P53 humid class; P37 Humid/Humid subhumid distinct; rain context from [section 1.2](regime-index.md#12-snow-influence) | **Inference:** bottom-store capacity and nonlinear release help shape high flows after liquid-water delivery. [Core §2.1](core-equations.md#21-linear-recession-and-nonlinear-wet-branch) | **Documented:** S37, VIC 4.1.2.g, Chile, both wetter classes' RMSE: DsMAX; Ws; Depth3. [Table 6](provenance/normalized/P37/paper.md#pdf-page-20) | **Inference:** excess wet-period flow with a wet bottom layer → baseflow scale/onset and lower storage are candidates, alongside direct-runoff supply. [Core §§1.3/2.1](core-equations.md#21-linear-recession-and-nonlinear-wet-branch) | [ARNO](core-equations.md#21-linear-recession-and-nonlinear-wet-branch), [dsmax](parameters/dsmax.md), [ws](parameters/ws.md), [depth](parameters/depth.md) |
| Humid, rain-dominated: low flows | Same climate/phase separation, [sections 1.1–1.2](regime-index.md#11-aridity) | **Inference:** recession depends on lower-store release as well as vegetation demand and recharge. [Core §§2.1/4.6](core-equations.md#46-root-access-and-layer-contributions) | **Documented:** S37 Humid TRMSE: DsMAX; Ws; Ds; Humid subhumid: LAI; DsMAX; Ds. FMS: Humid DsMAX; Ds; Ws; Humid subhumid Ds; DsMAX; LAI. [Table 6](provenance/normalized/P37/paper.md#pdf-page-20) | **Inference:** dry-season flow deficit → distinguish depleted storage associated with ET from rapid lower-store release; total annual flow alone leaves both open. [Core §§2.1/4.5](core-equations.md#45-canopy-resistance-and-soil-water-stress) | [Baseflow](core-equations.md#21-linear-recession-and-nonlinear-wet-branch), [ds](parameters/ds.md), [lai](parameters/lai.md), [root zones](parameters/root_zones.md) |
| Humid, rain-dominated: annual balance | Same climate/phase separation, [sections 1.1–1.2](regime-index.md#11-aridity) | **Documented:** weak root-zone water stress makes minimum stomatal resistance relatively more influential in S37's wetter settings. [P37 §4.3.2](provenance/normalized/P37/paper.md#pdf-page-20) | **Documented:** S37 RR, both classes: LAI; Rmin; Expt2. TRANSP: Humid LAI; Rmin; Expt2; Humid subhumid LAI; Rmin; Depth2. [Table 6](provenance/normalized/P37/paper.md#pdf-page-20) | **Inference:** excessive transpiration despite ample water → leaf area/resistance and atmospheric-demand hypotheses; canopy evaporation is a separate ET component. [Core §§4.2–4.5](core-equations.md#45-canopy-resistance-and-soil-water-stress) | [ET components](core-equations.md#41-area-weighted-et-and-the-five-component-total), [rmin](parameters/rmin.md), [lai](parameters/lai.md), [rarc](parameters/rarc.md) |

**Documented:** S28 also includes wet Amite and wettest French Broad; its `thick2` sensitivity remains comparatively poorly identifiable across the four basins.
**Inference:** S28's historical `d1–d4` formulation and daily nonsnow experiment are not a test of the same ARNO coefficient space as S37. [P28 p. 9 (locator)](provenance/normalized/P28/paper.md#pdf-page-09); [core §2.2](core-equations.md#22-historical-alternative-coefficients-and-the-nijssen2001-interpretation).

**Inference:** a humid label does not establish rain dominance: the snow overlay remains relevant where module-supplied phase and storage evidence shows seasonal snow.
S37's climate columns are aridity classes, not subsets filtered to rain-only basins. [P37 Tables 5–6](provenance/normalized/P37/paper.md#pdf-page-12); [P50 p. 2 (locator)](provenance/normalized/P50/paper.md#pdf-page-02).

### 2.4 Seasonal-snow

**Documented:** snowfall is temporarily stored; canopy interception/sublimation and ground-snow energy exchange influence how much liquid water reaches soil and when.
Temperature/elevation heterogeneity can separate these timings within a cell. [O07 SnowModelText lines 18–26](provenance/normalized/O07/SnowModelText.md); [SnowBandsText lines 14–22](provenance/normalized/O07/SnowBandsText.md).

| Regime | Indicator and threshold (source) | Dominant processes | More sensitive parameters (study conditions) | Common bias patterns → candidate causes | Read |
|---|---|---|---|---|---|
| Seasonal-snow: accumulation | Snow fraction, winter temperature and SWE persistence; no universal cutoff, [section 1.2](regime-index.md#12-snow-influence) | **Documented:** precipitation phase and canopy snow retention affect accumulated snow. [O07 SnowModelText lines 18–26](provenance/normalized/O07/SnowModelText.md) | **Documented:** S37, VIC 4.1.2.g, Chile, Humid PeakSWE ranks NEW ALB; ALB THA; LAI. LAI is the Tier 2 member of this triple; other climates have different snow candidates in the full matrix. [Table 6](provenance/normalized/P37/paper.md#pdf-page-20) | **Inference:** low SWE with excess cold-season liquid runoff → phase partition; low SWE without matching runoff also leaves interception/sublimation and precipitation supply open. [Core §5.1](core-equations.md#51-snow-accumulation-energy-exchange-and-meltwater-supply) | [Snow processes](core-equations.md#51-snow-accumulation-energy-exchange-and-meltwater-supply), [lai](parameters/lai.md), [snow bands](parameters/snow_bands.md) |
| Seasonal-snow: melt timing | SWE depletion and temperature/elevation contrasts, [sections 1.2/1.4](regime-index.md#14-relief-and-elevation-bands) | **Documented:** melt depends on snow energy exchange; elevation bands spread melt timing. [O07 SnowModelText line 18](provenance/normalized/O07/SnowModelText.md); [SnowBandsText line 14](provenance/normalized/O07/SnowBandsText.md) | **Documented:** S37 SnowLength is dominated by snow-albedo candidates, with Tmax in Semiarid and z0SNOW in Hyperarid among the top three; these are not Tier 1/2 soil ranks. [Table 6](provenance/normalized/P37/paper.md#pdf-page-20) | **Inference:** early or narrow melt runoff → snow depletion timing, canopy energy exchange or missing elevation contrast are candidates. [O07 SnowModelText lines 18–26](provenance/normalized/O07/SnowModelText.md); [SnowBandsText line 14](provenance/normalized/O07/SnowBandsText.md) | [Snow mechanism](core-equations.md#51-snow-accumulation-energy-exchange-and-meltwater-supply), [snow bands](parameters/snow_bands.md), [lai](parameters/lai.md) |
| Seasonal-snow: annual partition | Phase fraction alongside annual P and runoff, [P50 pp. 2–3 (locator)](provenance/normalized/P50/paper.md#pdf-page-02) | **Inference:** snow changes storage seasonality and exposure to evaporative losses, so annual partition is not described by aridity alone. [P50 pp. 2–3 (locator)](provenance/normalized/P50/paper.md#pdf-page-03) | **Inference:** Tier 1/2 runoff/ET attention follows the relevant S37 climate-and-metric row, not the snow label alone. S37 SUBL rankings retain albedo/roughness/phase candidates separately. [P37 Table 6](provenance/normalized/P37/paper.md#pdf-page-20) | **Inference:** altered annual runoff at similar P and demand → phase/storage/ET hypotheses in addition to soil partition; no universal snow-to-runoff coefficient is inferred. [P50 pp. 2–3 (locator)](provenance/normalized/P50/paper.md#pdf-page-02) | [ET components](core-equations.md#41-area-weighted-et-and-the-five-component-total), [depth](parameters/depth.md), [root zones](parameters/root_zones.md), [infilt](parameters/infilt.md) |

**Inference:** the useful discriminator is whether the timing error is already present in snow depletion, first appears in soil-water release, or appears only in downstream discharge.
Snow supply, soil release and routing are separate mechanisms in [core §§5.1/2.1/6](core-equations.md#6-routing-response-definitions-only-link-routing-topic).

**Documented:** P50's 97-catchment `fs >0.15` subset concerns interannual observational association; S37's SnowLength uses days with SWE above `1 mm` as its diagnostic definition.
**Unresolved:** neither number establishes a universal seasonal-snow classification threshold. [P50 p. 3 (locator)](provenance/normalized/P50/paper.md#pdf-page-03); [P37 p. 11, Table 4](provenance/normalized/P37/paper.md#pdf-page-11).

### 2.5 Frozen-soil / permafrost-influenced

**Documented:** ice changes mobile-water availability, infiltration and thermal memory; snow insulation connects snowpack state to soil freezing.
**Inference:** this makes a cold-season hydrograph a coupled snow/soil problem rather than solely an infiltration-curve response. [O07 FrozenSoilText lines 15–21](provenance/normalized/O07/FrozenSoilText.md); [P06 pp. 2–4 (locator)](provenance/normalized/P06/paper.md#pdf-page-02).

| Regime | Indicator and threshold (source) | Dominant processes | More sensitive parameters (study conditions) | Common bias patterns → candidate causes | Read |
|---|---|---|---|---|---|
| Frozen soil: liquid-water access | Seasonal soil ice/liquid water and thermal context, [section 1.3](regime-index.md#13-frozen-soil--cold-region) | **Documented:** ice restricts infiltration and cannot drain as mobile liquid water. [O07 FrozenSoilText lines 15–19](provenance/normalized/O07/FrozenSoilText.md) | **Inference:** `Ksat`, `expt` and `depth` describe the hydraulic/storage pathway, but P06/P07 establish no frozen-region Tier 1/2 ranking. [Core §3.1](core-equations.md#31-moisture-dependent-hydraulic-drainage); [P06 conditions](provenance/extracts/source_cards/P06.md#conditions-limits-and-source-issues) | **Inference:** excessive winter drainage with little soil ice → represented liquid-water availability/phase treatment is a candidate; cold air alone cannot distinguish it. [O02 line 63](provenance/normalized/O02/GlobalParam.md); [P06 pp. 7–8 (locator)](provenance/normalized/P06/paper.md#pdf-page-07) | [Frozen-soil mechanism](core-equations.md#52-soil-freezing-liquid-availability-and-infiltration-limitation), [ksat](parameters/ksat.md), [expt](parameters/expt.md), [fs_active](parameters/fs_active.md) |
| Frozen soil: spring response | Snowmelt coinciding with soil ice and restricted drainage, [P06 pp. 7–8 (locator)](provenance/normalized/P06/paper.md#pdf-page-07) | **Documented:** P06's historical Illinois/Minnesota comparison raised spring peaks when frozen-soil effects were included. [P06 pp. 7–8/11–12 (locator)](provenance/normalized/P06/paper.md#pdf-page-07) | **Unresolved:** P06 evaluates a process contrast with fixed comparison parameters, not parameter-by-parameter sensitivity for spring peaks. [P06 conditions](provenance/extracts/source_cards/P06.md#conditions-limits-and-source-issues) | **Inference:** excessive spring peaks with delayed soil thaw → restricted infiltration and snow-insulation error are candidates; pre-existing peak bias matters. [P06 pp. 2–4/11–12 (locator)](provenance/normalized/P06/paper.md#pdf-page-11) | [Snow](core-equations.md#51-snow-accumulation-energy-exchange-and-meltwater-supply), [frozen soil](core-equations.md#52-soil-freezing-liquid-availability-and-infiltration-limitation), [depth](parameters/depth.md), [avg_t](parameters/avg_t.md) |
| Frozen soil: heterogeneous thaw | Mean temperature together with ice/liquid distribution, [O07 lines 152–156](provenance/normalized/O07/ModelOverview.md#temperature-heterogeneity-spatial-frost) | **Documented:** distributed frost permits drainage in less-frozen portions; P07's Torne–Kalix/PILPS 2e example reduces excessive peaks relative to uniform frost. [P07 pp. 6–7 (locator)](provenance/normalized/P07/paper.md#pdf-page-06) | **Inference:** climate-specific S37 soil ranks remain contextual hypotheses; its Table 6 has no permafrost class or frost-process parameter ranking. [P37 Tables 5–6](provenance/normalized/P37/paper.md#pdf-page-12) | **Inference:** abrupt all-or-none drainage despite subgrid thaw evidence → spatial aggregation is a candidate; opposite P06/P07 peak directions reflect different contrasts. [P07 pp. 6–7 (locator)](provenance/normalized/P07/paper.md#pdf-page-06); [P06 conditions](provenance/extracts/source_cards/P06.md#conditions-limits-and-source-issues) | [Freeze/thaw](core-equations.md#52-soil-freezing-liquid-availability-and-infiltration-limitation), [root access](core-equations.md#46-root-access-and-layer-contributions), [fs_active](parameters/fs_active.md) |

**Documented:** P06 improves streamflow performance in Minnesota but degrades it in Illinois, where peaks were already overestimated.
**Inference:** its result is a historical process-response counterexample to equating added frost physics with improved fit. [P06 pp. 11–12 (locator)](provenance/normalized/P06/paper.md#pdf-page-11).

**Inference:** snow depth/density, soil-temperature evolution, ice persistence and liquid drainage distinguish insulation, phase-change and hydraulic candidates.
Annual mean air temperature or a frost activation flag alone cannot make that distinction. [P06 pp. 2–4 (locator)](provenance/normalized/P06/paper.md#pdf-page-02); [O07 FrozenSoilText lines 17–21](provenance/normalized/O07/FrozenSoilText.md).

### 2.6 High-relief

**Documented:** elevation differences alter precipitation phase and melt timing; band-area weighting determines their contribution to the cell response.
**Inference:** high relief can therefore modify either a wet or a dry climate's snow-related runoff. [O07 SnowBandsText lines 14–22](provenance/normalized/O07/SnowBandsText.md); [ModelOverview lines 109–116](provenance/normalized/O07/ModelOverview.md#elevation-bands).

| Regime | Indicator and threshold (source) | Dominant processes | More sensitive parameters (study conditions) | Common bias patterns → candidate causes | Read |
|---|---|---|---|---|---|
| High relief: elevation/phase | Within-cell relief and band temperature/snow contrasts; no universal cutoff, [section 1.4](regime-index.md#14-relief-and-elevation-bands) | **Documented:** lapsed band temperatures condition rain/snow phase and offset melt timing. [O07 SnowBandsText lines 14–21](provenance/normalized/O07/SnowBandsText.md) | **Unresolved:** the manuals establish band roles, not a high-relief Tier 1/2 rank; S37 Table 6 ranks aridity classes, not relief classes. [O22 SnowBand lines 14–16](provenance/normalized/O22/SnowBand.md); [P37 Table 6](provenance/normalized/P37/paper.md#pdf-page-20) | **Inference:** overly synchronized melt runoff across elevations → insufficient represented phase/melt contrasts is a candidate. [O07 SnowBandsText line 14](provenance/normalized/O07/SnowBandsText.md) | [Snow supply](core-equations.md#51-snow-accumulation-energy-exchange-and-meltwater-supply), [snow bands](parameters/snow_bands.md) |
| High relief: precipitation/area support | Band elevations, area shares and precipitation shares, [section 1.4](regime-index.md#14-relief-and-elevation-bands) | **Documented:** precipitation share and land-area share have different meanings, and cell output is area-weighted. [O22 SnowBand lines 27–29](provenance/normalized/O22/SnowBand.md); [O07 lines 114–115](provenance/normalized/O07/ModelOverview.md#elevation-bands) | **Inference:** soil `infilt`, `expt` and `depth` hypotheses follow the matching climate/metric evidence after the snow-supply interpretation is specified. [P37 Table 6](provenance/normalized/P37/paper.md#pdf-page-20); [core §1.3](core-equations.md#13-direct-runoff-below-and-above-the-capacity-limit) | **Inference:** plausible band snow but an implausible cell total → area/precipitation support is a competing explanation to soil-parameter response. [O03 Params lines 151–168](provenance/normalized/O03/Params.md) | [Area-weighted fluxes](core-equations.md#41-area-weighted-et-and-the-five-component-total), [snow bands](parameters/snow_bands.md), [infilt](parameters/infilt.md), [depth](parameters/depth.md) |
| High relief: vegetation and snow | Canopy context within elevation bands, [O07 SnowBandsText line 22](provenance/normalized/O07/SnowBandsText.md) | **Documented:** vegetation fractions are repeated within each band; interception depends on LAI. [O07 SnowBandsText line 22](provenance/normalized/O07/SnowBandsText.md); [SnowModelText lines 24–26](provenance/normalized/O07/SnowModelText.md) | **Documented:** S37, VIC 4.1.2.g, Chile, Humid PeakSWE has LAI third; this is climate-and-metric evidence, not a high-relief-only result. [P37 Table 6](provenance/normalized/P37/paper.md#pdf-page-20) | **Inference:** snow bias concentrated under canopy → interception/energy partition is a candidate alongside elevation-dependent forcing. [O07 SnowModelText lines 24–26/38–40](provenance/normalized/O07/SnowModelText.md) | [Canopy/snow](core-equations.md#51-snow-accumulation-energy-exchange-and-meltwater-supply), [lai](parameters/lai.md), [snow bands](parameters/snow_bands.md) |

**Inference:** a basin's large total elevation range is insufficient to infer equal subgrid relief in every cell; cell and band support determine which evidence applies.
The basis is the explicitly within-cell band representation in [O22 SnowBand lines 14–20](provenance/normalized/O22/SnowBand.md).

**Inference:** a late outlet peak despite plausible snow-depletion timing leaves soil-storage release and routing response as separate candidates.
Band effects alone do not identify a routing error. [Core §§2.1/5.1/6](core-equations.md#6-routing-response-definitions-only-link-routing-topic).

### 2.7 Combining regimes

**Inference:** retain one source-labelled aridity description alongside any supported snow, frost and high-relief overlays; these indicators describe different aspects of the same basin.
The basis is P53's annual supply/demand ratio versus P50's phase information and O07's independent snow/frost/band mechanisms. [P53 p. 6](provenance/normalized/P53/paper.md#pdf-page-06); [P50 p. 2 (locator)](provenance/normalized/P50/paper.md#pdf-page-02); [O07 mechanisms](provenance/extracts/source_cards/O07.md#documented-knowledge).

**Inference:** for a semi-arid, snowy, high-relief basin, the reading route combines semi-arid water partition, seasonal snow supply and elevation-dependent timing; the parameter hypothesis remains tied to the metric being explained.
The combined label does not create a new sensitivity ranking. [P37 Table 6](provenance/normalized/P37/paper.md#pdf-page-20); [O07 SnowBandsText lines 14–22](provenance/normalized/O07/SnowBandsText.md).

**Inference:** where snow and soil frost coexist, separate liquid-water arrival from the soil's ability to accept and release it; P06 and P07 show why the comparison baseline matters.
Glacier influence and possible regulation remain separate boundary/recognition flags. [P06 pp. 7–8 (locator)](provenance/normalized/P06/paper.md#pdf-page-07); [P07 pp. 6–7 (locator)](provenance/normalized/P07/paper.md#pdf-page-06); [sections 1.5/3](regime-index.md#15-glaciers).

<a id="3-regulation-recognition-report-only-no-treatment-advice"></a>
## 3. Regulation recognition and conditional advice

### 3.1 Data-set reference

**Documented:** GRanD, the Global Reservoir and Dam Database, supplies historical dam/reservoir attributes and network-linked context for potential downstream regulation.
The reference here is Lehner et al. (2011), DOI `10.1890/100125`, version 1.1 as described in that paper. [P54 identity](provenance/extracts/source_cards/P54.md#source-identity-and-collection-role); [P54 p. 3 (locator)](provenance/normalized/P54/paper.md#pdf-page-03).

| Reference quantity | Definition or coverage | Evidence |
|---|---|---|
| Historical inventory | 6862 reservoir/dam records, cumulative storage 6197 km³ | Documented, [P54 p. 3 (locator)](provenance/normalized/P54/paper.md#pdf-page-03) |
| Attributes and network | Names, positions, construction year, storage and purpose are generally available; HydroSHEDS linkage supplies upstream/downstream context and long-term discharge estimates | Documented, with incomplete attributes, [P54 p. 3 (locator)](provenance/normalized/P54/paper.md#pdf-page-03) |
| Coverage | Estimated capture of more than 75% of global reservoir storage; storage coverage differs from reservoir-count coverage | Documented, [P54 pp. 3–4 (locator)](provenance/normalized/P54/paper.md#pdf-page-04) |
| Degree of regulation, DOR | Cumulative upstream reservoir storage divided by annual river-flow volume, expressed as a percentage | Documented definition, [P54 p. 4 (locator)](provenance/normalized/P54/paper.md#pdf-page-04); [p. 5, Table 2 note (locator)](provenance/normalized/P54/paper.md#pdf-page-05) |
| Meaning of DOR | First-level potential for storage and delayed release; `DOR >100%` is described as multi-year storage | Documented, [P54 p. 4 (locator)](provenance/normalized/P54/paper.md#pdf-page-04) |

**Inference — definitional notation:** `DOR (%) = 100 × cumulative upstream storage volume / mean annual river-flow volume` restates the paper's definition.
Both terms are volumes; the denominator is not an instantaneous discharge rate. [P54 p. 4 (locator)](provenance/normalized/P54/paper.md#pdf-page-04); [p. 5, Table 2 note (locator)](provenance/normalized/P54/paper.md#pdf-page-05).

**Documented / Unresolved — X54:** the body describes affected rivers with `DOR ≥2%`; the abstract says storage exceeds `2%`, corresponding to `>2%`.
The equality boundary remains different, and the criterion is the article's screening convention rather than a universal threshold of realized regulation. [P54 p. 1, abstract (locator)](provenance/normalized/P54/paper.md#pdf-page-01); [p. 4, body (locator)](provenance/normalized/P54/paper.md#pdf-page-04); [X54](provenance/extracts/cross_source_evidence_20261104.md#x54).

**Documented:** v1.1 is a historical inventory; many small reservoirs are absent, and the network does not properly represent deltas.
Actual effects also depend on operations and other influences, so storage capacity alone does not establish the realized hydrograph response. [P54 pp. 6–7 (locator)](provenance/normalized/P54/paper.md#pdf-page-06); [p. 7 (locator)](provenance/normalized/P54/paper.md#pdf-page-07).

### 3.2 Hydrograph signatures

**Documented — common study condition:** P55 compares 21 US downstream gauges selected for approximately 30 years of records before and after dam construction; actual mean lengths were 37 and 39 years.
The sites had no significant pre-dam diversion/regulation, span different dam purposes, and underrepresent the Upper Plains. [P55 pp. 3–5 (locator)](provenance/normalized/P55/paper.md#pdf-page-03); [Table 2 p. 7 (locator)](provenance/normalized/P55/paper.md#pdf-page-07).

| Indicator | Reported directional evidence | Conditions attached to this finding | Locator |
|---|---|---|---|
| One-day annual high flows | Documented: significant declines at 20 of 21 sites; the remaining increase was not significant | 21 US gauges, approximately 30 years before/after construction; annual daily maxima | [P55 pp. 5–6 (locator)](provenance/normalized/P55/paper.md#pdf-page-05); [Table 3 p. 8 (locator)](provenance/normalized/P55/paper.md#pdf-page-08) |
| Longer-duration high flows | Documented: decreases were less consistently significant for 30–90-day maxima than for 1–7-day maxima | 21 US gauges, approximately 30 years before/after construction; duration-specific extrema | [P55 pp. 5–6 (locator)](provenance/normalized/P55/paper.md#pdf-page-05); [Table 3 p. 8 (locator)](provenance/normalized/P55/paper.md#pdf-page-08) |
| Low flows | Documented: longer-duration minima tended to rise; one-day minima had both signs, with 10 increases among 15 significant changes | 21 US gauges, approximately 30 years before/after construction; annual minima at stated durations | [P55 p. 6 (locator)](provenance/normalized/P55/paper.md#pdf-page-06); [Table 4 p. 9 (locator)](provenance/normalized/P55/paper.md#pdf-page-09) |
| Monthly seasonality | Documented: the text highlights April–May decreases and August–October increases, with exceptions among sites | 21 US gauges, approximately 30 years before/after construction; monthly-flow comparisons | [P55 pp. 7–8, section 3.3 (locator)](provenance/normalized/P55/paper.md#pdf-page-07) |
| Daily rise rates | Documented: 20 sites changed significantly, including 18 decreases | 21 US gauges, approximately 30 years before/after construction; daily rise rates | [P55 p. 7 (locator)](provenance/normalized/P55/paper.md#pdf-page-07); [Table 5 p. 10 (locator)](provenance/normalized/P55/paper.md#pdf-page-10) |
| Daily fall rates and reversals | Documented: fall-rate directions were mixed; significant reversals increased at 13 sites and decreased at four | 21 US gauges, approximately 30 years before/after construction; daily changes/reversals | [P55 p. 7 (locator)](provenance/normalized/P55/paper.md#pdf-page-07); [Table 5 p. 10 (locator)](provenance/normalized/P55/paper.md#pdf-page-10) |
| Pulse frequency | Documented: changes had both signs; among 16 significant high-pulse-count changes, nine were increases and seven decreases | 21 US gauges, approximately 30 years before/after construction; high/low pulses relative to pre-dam daily-flow percentiles | [P55 p. 4, definitions (locator)](provenance/normalized/P55/paper.md#pdf-page-04); [p. 7 (locator)](provenance/normalized/P55/paper.md#pdf-page-07); [Table 6 p. 11 (locator)](provenance/normalized/P55/paper.md#pdf-page-11) |
| Pulse duration and timing | Documented: pulse durations tended to shorten but included increases; annual-extreme dates included both advances and delays | 21 US gauges, approximately 30 years before/after construction; daily pulses and annual-extreme dates | [P55 p. 7, duration (locator)](provenance/normalized/P55/paper.md#pdf-page-07); [Table 6 p. 11 (locator)](provenance/normalized/P55/paper.md#pdf-page-11); [Table 8 p. 14 (locator)](provenance/normalized/P55/paper.md#pdf-page-14) |

**Unresolved — X55:** Table 1 repeats the 30-day annual-maximum entry; the duplicated row is retained as a source issue rather than an established metric definition.
The directional findings above have their own results-table locators. [P55 p. 4, Table 1 (locator)](provenance/normalized/P55/paper.md#pdf-page-04); [X55](provenance/extracts/cross_source_evidence_20261104.md#x55).

**Documented / Unresolved — X58:** Table 3 prints `−51%` as the all-site mean one-day-maximum change and `−55%` for the mean among decreases; the text discusses about 55% decline.
The subsets differ; neither value is a universal peak-reduction factor. [P55 pp. 5/8 (locator)](provenance/normalized/P55/paper.md#pdf-page-08); [X58](provenance/extracts/cross_source_evidence_20261104.md#x58).

**Inference:** these are conditional directional signatures, not unique identifiers of regulation or globally transferable changes for a dam category.
The study's daily data do not resolve within-day hydropeaking, and its small regional/type samples limit generalization. [P55 p. 6, section 3.2 (locator)](provenance/normalized/P55/paper.md#pdf-page-06); [pp. 10/16 (locator)](provenance/normalized/P55/paper.md#pdf-page-16).

### 3.3 What to report

**Scope:** establish the judgement and evidence first. Conditional advice on evaluation, additional evidence or modeling approaches is allowed; do not claim the current model simulates regulation or execute changes.
The output is a possible-regulation judgement with the following evidence fields, derived from the dataset, chronology and conditional signatures above. [P54 evidence](provenance/extracts/source_cards/P54.md#extractor-inference--not-an-approved-rule); [P55 evidence](provenance/extracts/source_cards/P55.md#extractor-inference--not-an-approved-rule).

| Report field | Information accompanying a “possibly regulated” judgement | Evidence basis |
|---|---|---|
| Upstream dams and DOR | Identified upstream dams, inventory version/date, storage coverage, DOR value and annual-volume support; the X54 equality ambiguity where relevant | Inference from [P54 pp. 3–4/7 (locator)](provenance/normalized/P54/paper.md#pdf-page-03); [X54](provenance/extracts/cross_source_evidence_20261104.md#x54) |
| Observation and construction periods | Observation interval and its relationship to known dam-construction dates; unknown dates or mixed pre-/post-construction periods remain explicit | Inference from [P54 p. 3, attributes (locator)](provenance/normalized/P54/paper.md#pdf-page-03); [P55 pp. 3–5, design (locator)](provenance/normalized/P55/paper.md#pdf-page-03) |
| Hydrograph consistency | Which observed high-flow, low-flow, seasonal or daily-change features agree with section 3.2, which disagree, and which are unavailable | Inference from the mixed responses in [P55 pp. 6–8 (locator)](provenance/normalized/P55/paper.md#pdf-page-06) |
| System represented | Whether the model output represents naturalized land-surface runoff while observed discharge includes regulation/human influence; these are different systems | Inference from P34's explicit human-water-use/reservoir extensions, [P34 p. 3](provenance/normalized/P34/paper.md#pdf-page-03); [P34 context](provenance/extracts/source_cards/P34.md#context-and-decision-question) |
| Judgement and unresolved evidence | Strength and limits of the possible-regulation interpretation, including missing reservoir records, unknown operations and the conditional US-study comparison | Inference from [P54 pp. 6–7 (locator)](provenance/normalized/P54/paper.md#pdf-page-06); [P55 p. 16 (locator)](provenance/normalized/P55/paper.md#pdf-page-16) |

**Inference:** absence of a GRanD record or a low reported DOR does not establish an unregulated system; a high DOR does not establish a particular peak or low-flow direction.
An unestablished chronology or upstream relation remains unresolved evidence in the judgement. [P54 p. 7 (locator)](provenance/normalized/P54/paper.md#pdf-page-07); [P55 pp. 6–7 (locator)](provenance/normalized/P55/paper.md#pdf-page-06).

## 4. How to use this index at the checkpoints

**After parameter preparation — Inference:** first establish the current values' origins, then use sections 1–2 to order attention by documented climate, process overlays and the target metric.
Dataset-derived, calibrated and manually edited values carry different provenance; the index supplies reading priorities, while module skills supply computed indicators and current settings. [Core introduction](core-equations.md); [O02 parameter-source semantics](provenance/extracts/source_cards/O02.md#initial-conditions-and-parameter-source-semantics); [P37 Table 6](provenance/normalized/P37/paper.md#pdf-page-20).

**At first-run interpretation, post-calibration interpretation and validation — Inference:** use section 2 to connect the observed bias to competing process hypotheses and their discriminating evidence; use section 3 to report possible regulation and system mismatch.
Keep the research version, basin context, metric and unresolved source boundary beside each interpretation. [P28 p. 14 (locator)](provenance/normalized/P28/paper.md#pdf-page-14); [P37 p. 20](provenance/normalized/P37/paper.md#pdf-page-20); [P34 p. 3](provenance/normalized/P34/paper.md#pdf-page-03); [P54 p. 7 (locator)](provenance/normalized/P54/paper.md#pdf-page-07).
