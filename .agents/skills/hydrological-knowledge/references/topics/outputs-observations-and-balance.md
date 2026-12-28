# Outputs, observations and water-balance reasoning

Use this topic to identify comparable quantities and interpret water-budget residuals before assigning a physical cause. Definitions use VIC 5.1.0 Image, commit 14a371a8dbee7ea834152f8ac65e2d6d54a9c30a, retained RVIC 1.1.1 documentation and dated GRDC evidence. Documented denotes source definitions, Inference conditional accounting or diagnosis, and Unresolved a missing definition or conflict. Manual lines and physical PDF pages locate evidence. Navigation: [topic index](index.md); quantity definitions: [O05](../provenance/extracts/source_cards/O05.md), [O06](../provenance/extracts/source_cards/O06.md).

## Mechanism and direction of effect

### States, fluxes and overlap

**Documented:** VIC distinguishes surface runoff, bottom-layer baseflow and layer soil water in mm, geometric snow depth in cm, SWE in mm, and water-budget error in mm. RVIC separately describes volumetric discharge in m³/s and spatially normalized mass flux in kg m⁻² s⁻¹. [O05 OutputVarList, lines 30–94](../provenance/normalized/O05/OutputVarList.md); [O10 convolution, lines 128–131](../provenance/normalized/O10/convolution.md).

| Quantity | Documented inclusion/support | Accounting consequence (Inference) | Evidence |
|---|---|---|---|
| OUT_SOIL_MOIST | Total layer water; OUT_SOIL_LIQ and OUT_SOIL_ICE are components | Total plus components would count the same water twice | [O05 OutputVarList, lines 30–45](../provenance/normalized/O05/OutputVarList.md) |
| OUT_ROOTMOIST | Water in layers with roots | It overlaps layer water and has its own depth support | [O05 OutputVarList, lines 30–45](../provenance/normalized/O05/OutputVarList.md); [root zones](../parameters/root_zones.md) |
| OUT_SWE | Includes vegetation-intercepted snow; OUT_SNOW_CANOPY reports that component | An additional canopy-snow term would duplicate included snow | [O05 OutputVarList, lines 30–45](../provenance/normalized/O05/OutputVarList.md) |
| Actual ET / total net evaporation | FAQ actual ET includes canopy evaporation, transpiration, soil evaporation, canopy snow sublimation and ground snow sublimation | A complete total already includes its sublimation components | [O08 FAQ, lines 72–74](../provenance/normalized/O08/FAQ.md); [O05 OutputVarList, lines 49–94](../provenance/normalized/O05/OutputVarList.md) |
| Endpoint storage | State at a defined instant | A mean state over a window differs from either boundary inventory | [O06 StateFile, lines 14–20](../provenance/normalized/O06/StateFile.md); [O05 OutputFormatting, lines 89–97](../provenance/normalized/O05/OutputFormatting.md) |

**Inference:** a storage inventory contains disjoint stores on the same spatial support at the same instant. Larger layer thickness raises capacity at fixed porosity; the depth of an observation therefore affects its comparability with modeled soil moisture. [Core §1.2](../core-equations.md#12-maximum-capacity-porosity-and-soil-thickness); [depth](../parameters/depth.md); [O05 OutputVarList, lines 30–45](../provenance/normalized/O05/OutputVarList.md).

### Why actual ET can exceed PET

**Documented:** the FAQ permits actual ET above current-landscape PET when wet-canopy evaporation or sublimation operates with zero canopy resistance; actual ET is the five-component total described above. **Inference:** the useful evidence is component ET, intercepted water/snow and the precise PET definition over the same interval. [O08 FAQ, lines 72–74](../provenance/normalized/O08/FAQ.md); [core §4.1](../core-equations.md#41-area-weighted-et-and-the-five-component-total), [§4.2](../core-equations.md#42-wet-canopy-evaporation-and-exhaustion-of-intercepted-water); [rarc](../parameters/rarc.md), [LAI](../parameters/lai.md), [rmin](../parameters/rmin.md).

### Aggregation and dimensional balance

Record the Run's outlet, time bounds, units and output aggregation for each term. Sum interval amounts, integrate interval-mean rates over their durations, and take storage differences from values at the two endpoints. Report gaps and partial months. Compare named axes and actual coordinates across files before combining fields. [CF quantity and statistic](../data-context/cf-encoding.md#quantity-unit-and-statistic) and [VIC aggregation conventions](../provenance/normalized/O05/OutputFormatting.md).

**Documented:** VIC distinguishes average, beginning, end, maximum, minimum and sum aggregation, and separates aggregation frequency from records per file. Units, cell methods and time bounds describe output support; layers and bands add dimensions. [O05 OutputFormatting, lines 89–97, 130–159 and 163–203](../provenance/normalized/O05/OutputFormatting.md). RVIC likewise distinguishes mean, instantaneous, maximum and minimum history. [O10 convolution, lines 110–117](../provenance/normalized/O10/convolution.md).

The following are **Inference — dimensional and conservation relationships**, not a transcription of the internal OUT_WATER_ERROR calculation.

For interval runoff depth d_i in mm over its known effective source area A_eff,i in m²:

    V_i [m³] = 10^-3 × d_i [mm] × A_eff,i [m²]

**Inference:** the depth must be an interval amount and its area must be the represented support; a land/outlet weight already included in the response remains part of that support. [O09 parameters, lines 60–72](../provenance/normalized/O09/parameters.md); [spatial topic](spatial-parameters.md#mechanism-and-direction-of-effect).

For a mean volumetric discharge Qbar_k over a complete interval of duration dt_k:

    V_out [m³] = sum_k(Qbar_k [m³/s] × dt_k [s])

**Inference:** volume grows in proportion to duration for the same interval-mean rate. Instantaneous samples, extrema and area-normalized mass flux require their own support interpretation before this identity applies. [O10 convolution, lines 110–131](../provenance/normalized/O10/convolution.md).

For a land-domain window whose external terms are precipitation, atmospheric loss and generated surface/baseflow:

    ε = P - E_all - R_surface - R_base - (S_end - S_start)

**Inference:** all terms are interval amounts on identical spatial support. E_all denotes complete net atmospheric water loss under the stated sign convention; S contains disjoint stores. With the other terms fixed, an increased input raises ε, while increased loss or storage gain lowers it. These signs follow conservation and the defined output roles. [O05 OutputVarList, lines 49–94](../provenance/normalized/O05/OutputVarList.md); [O08 FAQ, lines 72–74](../provenance/normalized/O08/FAQ.md); [core §§1–4](../core-equations.md#1-variable-infiltration-curve-and-direct-runoff).

**Inference:** replacing generated runoff plus baseflow with same-window outlet volume requires accounting for initial and final routing memory. A complete response can move water across either boundary of a short window. [O09 model-overview, lines 26–45](../provenance/normalized/O09/model-overview.md); [core §6](../core-equations.md#6-routing-response-definitions-only-link-routing-topic).

**Documented / Inference:** storage change and additional water alter the feasible E/P and Q/P partition. P49 makes those assumptions explicit, so Q/P equals one minus E/P only after the relevant storage and external-exchange terms have been established for the control volume and period. [P49 pp. 2/7](../provenance/normalized/P49/paper.md#pdf-page-02).

For a station comparison, use the land cells and area fractions contributing to that outlet. A VIC parent domain may extend downstream or include other tributaries. Check membership and weights against the routing record and apply each contribution fraction once. A partial land budget can still describe the available terms. For closure at the outlet, identify any missing canopy, surface, soil, snow or routing storage at either boundary. [Routing support](routing-interpretation.md) and [VIC state and flux definitions](../provenance/normalized/O05/OutputVarList.md).

### Observation support

**Arithmetic convention:** when expressing a simulated runoff bias relative to observations, state the denominator: `100 × (R_sim − R_obs) / R_obs`. Reversing the comparison changes both denominator and interpretation. For example, simulation 80 and observation 100 means 20% underestimation relative to observations; the observation is 25% greater than the simulation. These are different statements. A closed simulated budget establishes internal accounting, not agreement with observations or a unique parameter cause.

**Inference — parameter changes and coupled budget terms:** simulated E and ΔS are outcomes of the current parameters, not independent observations that must remain fixed after a parameter change. For example, changing `Dsmax` can change baseflow, soil storage and subsequently ET. The budget constrains their combined change; closure alone neither establishes nor excludes `Dsmax` as a cause of runoff bias, nor ranks it against other parameters. Treat E or ΔS as independent constraints only when the case actually supplies that evidence. A current small baseflow fraction is not by itself an upper bound on the response to changing drainage parameters. Basis: the balance identity above and the conditional [Dsmax response](../parameters/dsmax.md#direction-of-effect-inference-with-basis).

For equal-duration daily mean discharge, the convention that assigns positive bias to overestimation gives `PBIAS (%) = 100 × Σ(Q_sim − Q_obs) / ΣQ_obs`. Sum over the same valid simulated/observed pairs. Totals of 80 simulated and 100 observed give −20%. A zero observed total leaves the percentage undefined. When observations are absent, report the available simulated quantities. For calibration and validation, give the paired-day count and bias separately for each period. [Observation coverage](../data-context/grdc-export-and-statistics.md).

**Documented:** GRDC metadata describe the station, water body, coordinates, upstream catchment, time series and provenance; export fields and statistical thresholds are in [GRDC export and statistics](../data-context/grdc-export-and-statistics.md). [O14 portal, lines 42–45 and 86–90 (locator)](../provenance/normalized/O14/page_01.md); [FAQ, lines 78–81 and 132–135 (locator)](../provenance/normalized/O14/page_02.md).

**Inference:** compare the model outlet with the station's upstream support before interpreting volume or metrics. An area discrepancy makes outlet identity, delineation and metadata competing explanations; it does not by itself establish a physical proportionality correction. [O14 same locators (locator)](../provenance/normalized/O14/page_01.md); [P15 p. 18 (locator)](../provenance/normalized/P15/paper.md#pdf-page-18).

**Documented / Inference:** a mean computed after omitting missing days represents the available days. Its full-month volume additionally depends on whether those days represent the omitted events; paired evaluation retains the same missing-day support or declares the difference. Missingness concentrated in floods or low flows changes what can be inferred. [O14 FAQ, lines 99–120 (locator)](../provenance/normalized/O14/page_02.md).

**Unresolved — [X14](../provenance/extracts/cross_source_evidence_20261104.md#x14):** a numerical reference epoch does not establish the station's observation-day boundary or time zone. The relevant signal is disagreement between defined physical intervals, not simply between date labels. [O14 portal, lines 57–66 (locator)](../provenance/normalized/O14/page_01.md).

## Diagnostic signals

These are **Inference** patterns based on the quantity/support definitions.

- A residual that changes markedly when component overlap or endpoint support is distinguished identifies an accounting question. [O05 OutputVarList, lines 30–45](../provenance/normalized/O05/OutputVarList.md); [OutputFormatting, lines 89–97](../provenance/normalized/O05/OutputFormatting.md).
- Actual ET above PET coinciding with wet canopy or canopy snow has a documented resistance explanation; unexplained magnitude or dry-canopy occurrences need component evidence. [O08 FAQ, lines 72–74](../provenance/normalized/O08/FAQ.md).
- Similar daily averages but different reported peaks can reflect average-versus-extreme support. [O10 convolution, lines 110–131](../provenance/normalized/O10/convolution.md).
- A monthly metric changes with the common valid-day subset, or a volume bias accompanies a station-area discrepancy: observation support is directly implicated. [O14 FAQ, lines 99–120 (locator)](../provenance/normalized/O14/page_02.md); [portal, lines 42–45 (locator)](../provenance/normalized/O14/page_01.md).
- Good discharge with biased ET, soil water or snow indicates unresolved cross-variable partitioning. [P40 pp. 12–13](../provenance/normalized/P40/paper.md#pdf-page-12); [P41 pp. 11–14 (locator)](../provenance/normalized/P41/paper.md#pdf-page-11).

## Candidate causes and discriminating evidence

**Inference:** the stated accompanying evidence determines the candidate order; a residual alone does not determine a cause.

| Signal | Candidate causes, ordered by supporting evidence | Discriminating evidence | Source |
|---|---|---|---|
| Apparent surplus/deficit changes with the chosen output statistic | 1. Amount/rate or average/sum confusion; 2. mismatched endpoint states; 3. physical boundary imbalance | Units, interval statistics, step support, beginning/end storage | [O05 OutputFormatting, lines 89–97/130–203](../provenance/normalized/O05/OutputFormatting.md); [X06](../provenance/extracts/cross_source_evidence_20261104.md#x06) |
| Storage seems excessive when components are included | 1. Soil-water/ice or SWE/canopy overlap; 2. inconsistent subarea support; 3. real storage growth | Explicit inclusion definitions, disjoint inventories, common area and time | [O05 OutputVarList, lines 30–45](../provenance/normalized/O05/OutputVarList.md); [O06 StateFile, lines 65–82](../provenance/normalized/O06/StateFile.md) |
| Actual ET exceeds PET during wet-canopy intervals | 1. Documented resistance/component distinction; 2. PET/ET support mismatch; 3. energy or forcing anomaly | PET definition, canopy water/snow, component ET, energy inputs | [O08 FAQ, lines 72–74](../provenance/normalized/O08/FAQ.md); [core §4.1](../core-equations.md#41-area-weighted-et-and-the-five-component-total) |
| Short-window outlet volume differs from generated runoff | 1. Routing memory; 2. response-area weights; 3. land storage/accounting | Complete response history and tail, source support, endpoint stores | [O09 overview, lines 26–45](../provenance/normalized/O09/model-overview.md); [parameters, lines 60–72](../provenance/normalized/O09/parameters.md) |
| Discharge bias varies with missing days or station matching | 1. Observation time/area support; 2. precipitation or ET balance; 3. parameter response | Shared valid days and day definition, upstream areas, precipitation and ET evidence | [O14 FAQ, lines 99–120 (locator)](../provenance/normalized/O14/page_02.md); [X14](../provenance/extracts/cross_source_evidence_20261104.md#x14); [P49 p. 2](../provenance/normalized/P49/paper.md#pdf-page-02) |
| Discharge fit is good but snow/ET evidence disagrees | 1. Compensating partition; 2. observation representativeness; 3. parameterization/structural contrast | Metric components, independent variable support, calibration-target provenance | [P40 pp. 4/12–13](../provenance/normalized/P40/paper.md#pdf-page-04); [P41 pp. 7–8/12–13 (locator)](../provenance/normalized/P41/paper.md#pdf-page-12) |

## Regime dependence

- **Inference — [seasonal snow](../regime-index.md#24-seasonal-snow) and [frozen soil](../regime-index.md#25-frozen-soil--permafrost-influenced):** accumulation/release and liquid/ice changes make endpoint timing and component overlap particularly visible. Snow-cover fraction supplies area information rather than SWE mass. [O05 OutputVarList, lines 30–45](../provenance/normalized/O05/OutputVarList.md); [P40 p. 4](../provenance/normalized/P40/paper.md#pdf-page-04).
- **Documented / Inference — [dry regimes](../regime-index.md#21-hyper-aridarid):** water-partition ratios retain storage and external-water assumptions, especially when interpreting a limited accounting period. Neither an aridity label nor an E/P ratio establishes which missing term matters. [P49 pp. 2/7](../provenance/normalized/P49/paper.md#pdf-page-07).
- **Documented / Inference — [humid regimes](../regime-index.md#23-humid-rain-dominated):** P41's humid Ganjiang comparison shows that multi-year catchment water-balance ET and daily grid ET have different support and dependence on discharge. [P41 pp. 3–4/7–8/12–13 (locator)](../provenance/normalized/P41/paper.md#pdf-page-07).
- **Inference — [possible regulation](../regime-index.md#3-regulation-recognition-report-only-no-treatment-advice):** evaluate whether observation and model represent the same system, and report the possible-regulation judgement and evidence before recommending follow-up. P34 is a historical extension, not the current process set. [P34 p. 3](../provenance/normalized/P34/paper.md#pdf-page-03); [regime reporting](../regime-index.md#33-what-to-report).

## Conditions, versions and conflicts

- **Unresolved — [X06](../provenance/extracts/cross_source_evidence_20261104.md#x06)/[X24](../provenance/extracts/cross_source_evidence_20261104.md#x24):** average-versus-sum examples and output-frequency naming disagree; actual aggregation is not established by these examples. [O05 OutputFormatting, lines 31–46, 100–113, 165 and 212–239](../provenance/normalized/O05/OutputFormatting.md).
- **Scope condition:** the ε expression applies only to its stated land control volume. Additional exchanges or stores require a different complete balance; no internal OUT_WATER_ERROR formula or universal tolerance is established. Original lake-only support locators remain as excluded-scope boundaries, not an inventory for this topic: [O05 OutputVarList, lines 20–29 and 61–81](../provenance/normalized/O05/OutputVarList.md); [O06 StateFile, lines 133–141](../provenance/normalized/O06/StateFile.md). The storage-unit correction remains [IR01](../provenance/extracts/cross_source_evidence_20261104.md#ir01).
- **Unresolved — [X14](../provenance/extracts/cross_source_evidence_20261104.md#x14):** station-day and missingness evidence remains application-specific; GRDC thresholds are product definitions, not scientific adequacy criteria. [O14 FAQ, lines 90–120 (locator)](../provenance/normalized/O14/page_02.md); [portal, lines 57–66 (locator)](../provenance/normalized/O14/page_01.md).
- **Unresolved — [X29](../provenance/extracts/cross_source_evidence_20261104.md#x29)/[X35](../provenance/extracts/cross_source_evidence_20261104.md#x35):** P40's temperature-adjustment sign and P41's objective/unit/product-identity issues remain attached to their multi-variable evidence. [P40 p. 9](../provenance/normalized/P40/paper.md#pdf-page-09); [P41 pp. 3/5–7/13 (locator)](../provenance/normalized/P41/paper.md#pdf-page-06).
- **Documented qualification — [X11](../provenance/extracts/cross_source_evidence_20261104.md#x11):** a score depends on its metric variant and constant-series convention. [P22 p. 4 (locator)](../provenance/normalized/P22/paper.md#pdf-page-04); [P23 p. 7 (locator)](../provenance/normalized/P23/paper.md#pdf-page-07); [P24 p. 2](../provenance/normalized/P24/paper.md#pdf-page-02).

## Where to read next

- [GRDC details](../data-context/grdc-export-and-statistics.md) retain all export fields, thresholds and the captured [terms, O14 portal lines 18–30 (locator)](../provenance/normalized/O14/page_01.md); no station data are included.
- [Calibration and diagnostic reasoning](calibration-and-diagnostic-reasoning.md) for P22/P24 metric components and P39–P42 observation constraints; [routing](routing-interpretation.md) for response memory.
- [Water-partition synthesis](../provenance/extracts/paper_synthesis_20261109.md#paper-water-balance), [diagnostic synthesis](../provenance/extracts/paper_synthesis_20261109.md#paper-diagnostics), [P49](../provenance/extracts/source_cards/P49.md) and [P50](../provenance/extracts/source_cards/P50.md) for balance and precipitation-phase conditions.
