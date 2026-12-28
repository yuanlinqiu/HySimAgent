---
topic_id: T05
topic: outputs-observations-and-balance
language: en
status: manual_based_draft_with_paper_routes
reviewed_on: 2026-11-05
updated_on: 2026-11-10
source_ids: [O05, O06, O08, O09, O10, O14]
paper_route_ids: [P22, P23, P24, P34, P40, P41, P49, P50]
---

# Outputs, observations and water-balance reasoning

This draft connects physical quantities, spatial support, temporal support and observational completeness. The main definitions come from preserved VIC 5.1.0, RVIC 1.1.1 and dated GRDC documentation; selected paper routes appear in the final section. `Documented` identifies source statements; `Inference` identifies conditional accounting or diagnostic reasoning; `Unresolved` preserves a missing definition. No station series, model result or numerical water-budget test was evaluated.

## First identify the quantity being compared

**Documented.** VIC's output catalog distinguishes surface runoff and bottom-layer baseflow (mm), soil-water content per layer (mm), geometric snow depth (cm), SWE (mm), and water-budget error (mm). RVIC separately offers routed output in `m3/s` or `kg m-2 s-1`. Evidence: [VIC output variables](../../normalized/O05/OutputVarList.md), “Water Balance Terms,” lines 30-94; [RVIC convolution](../../normalized/O10/convolution.md), “HISTORY,” lines 128-131.

| Question | Evidence needed | Consequence of the distinction |
|---|---|---|
| Amount or rate? | Units and quantity definition | Millimetres of runoff are an amount per area; m3/s is a volumetric rate. |
| Total or component? | Variable description and included processes | Total soil moisture overlaps liquid/ice components; a root-zone diagnostic is not necessarily whole-column storage. |
| Whole cell or subarea? | Area support, masks and dimensions | A lake-area depth and a grid-cell depth cannot be added without a common support. |
| Interval mean, sum, endpoint or extreme? | Aggregation definition and time bounds | A mean state does not supply the end-of-window inventory; a maximum is not a mean discharge. |
| Which outlet and catchment? | Station identity, coordinates and contributing area | A good time match cannot repair a spatial mismatch. |

The reasoning in the final column is **inference** from the documented definitions, not an executable conversion recipe.

## Respect storage overlap and area support

**Documented.** `OUT_SOIL_MOIST` is total water per layer; `OUT_SOIL_LIQ` and `OUT_SOIL_ICE` are components. `OUT_ROOTMOIST` covers layers with roots. `OUT_SWE` includes vegetation-intercepted snow, whereas `OUT_SNOW_CANOPY` separately reports intercepted snow. Evidence: [output variables](../../normalized/O05/OutputVarList.md), “Water Balance Terms (state variables),” lines 30-45.

**Inference.** Do not add total soil water and its components as independent stores. Do not add canopy snow again to an SWE quantity that already includes it. A storage inventory should comprise disjoint stores on the same support at the same time. The exact wet-canopy/snow storage separation and complete lake/wetland accounting still require additional source evidence before constructing an exhaustive VIC balance.

**Documented.** The official FAQ defines grid-average actual ET as canopy evaporation, transpiration, soil evaporation, canopy snow sublimation and ground snow sublimation. Evidence: [VIC FAQ](../../normalized/O08/FAQ.md), “Why does actual evapotranspiration sometimes exceed potential evapotranspiration?”, lines 72-74. **Inference:** adding separate sublimation components to an already complete actual-ET total would count them twice. This provides a substantive inclusion rule; the mapping of every component output in a selected lake/wetland configuration still requires the relevant product definitions.

**Documented.** Lake moisture is listed as mm over the grid cell; lake ice as mm over lake-ice area; snow on lake ice as metres over lake-ice area; lake volume as m3. Lake inflow, outflow, evaporation and storage-change variables are separately listed. Evidence: [output variables](../../normalized/O05/OutputVarList.md), lines 20-29 and 61-81.

**Documented.** Restart-state names need their own definitions: `STATE_LAKE_ICE_WATER_EQUIVALENT` is a volume in m3, while `STATE_LAKE_ICE_SWE` is the water-equivalent depth of lake snow in m. Total `STATE_LAKE_VOLUME` already includes the ice water-equivalent volume. Evidence: [state variables](../../normalized/O06/StateFile.md), lines 133–141. **Inference:** similarly named state and output quantities cannot be assigned the same unit solely from their names, and an included ice component must not be added to total lake volume again.

**Inference.** A lake-enabled balance needs the relevant stores and boundary exchanges with consistent area conversion. Internal transfers between modeled compartments should not be counted again as external basin losses. The catalog alone does not provide a complete non-overlapping lake/wetland accounting equation.

## Separate aggregation from file organization

**Documented.** VIC offers AVG, BEG, END, MAX, MIN and SUM aggregation. Its documentation distinguishes aggregation frequency from records per file and includes `units`, `cell_methods`, `time` and `time_bnds` in output descriptions/examples. Layer and snow-band outputs may have additional dimensions. Evidence: [OutputFormatting](../../normalized/O05/OutputFormatting.md), lines 89-97, 130-159 and 163-203.

**Unresolved.** The same page's configuration example requests AVG for precipitation, evaporation, runoff and baseflow, whereas its later NetCDF example labels them `time: sum`. It also alternates between OUTFREQ and AGGFREQ. Those examples do not establish the aggregation or parser behavior of any actual output. Evidence: [OutputFormatting](../../normalized/O05/OutputFormatting.md), lines 31-46, 100-113, 165 and 212-239. [X06](../cross_source_evidence_20261104.md#x06) and [X24](../cross_source_evidence_20261104.md#x24).

**Inference.** An interval total in mm can be summed across nonoverlapping intervals; an average of per-step amounts cannot be treated as that total without its step count and semantics. A flux rate requires integration over duration. A storage change requires compatible endpoint states or a documented storage-change output. These distinctions precede judgments about hydrological closure.

**Documented.** RVIC history A/I/X/M represents mean/instantaneous/maximum/minimum. Evidence: [convolution](../../normalized/O10/convolution.md), lines 110-117. **Inference:** a difference between a daily mean and an instantaneous flood peak is not, by itself, evidence of model underestimation.

## What can a water-balance check actually establish?

The following equations are **extractor-derived dimensional and conservation relationships**, not formulas quoted from the VIC manual and not an implementation of `OUT_WATER_ERROR`.

For an interval runoff depth `d_i` in mm, defined over a known effective source area `A_eff,i` in m2, the corresponding volume is:

```text
V_i [m3] = 10^-3 * d_i [mm] * A_eff,i [m2]
```

This assumes the depth is an interval amount and `A_eff,i` is precisely its spatial support. Do not add a land or outlet fraction twice if it is already included in the amount/response weighting. Evidence for why support matters: [RVIC domain description](../../normalized/O09/parameters.md), lines 60-72; [VIC mixed lake-area definitions](../../normalized/O05/OutputVarList.md), lines 20-29.

For a routed discharge `Qbar_k` that is the mean in m3/s over interval duration `dt_k` in seconds:

```text
V_out [m3] = sum_k(Qbar_k * dt_k)
```

This does not apply directly to instantaneous samples, extrema or spatially normalized mass flux without further interpretation. It also requires no missing intervals, or an explicit treatment of them. Evidence: [RVIC history statistics and units](../../normalized/O10/convolution.md), lines 110-131.

For a land-domain accounting window, a simplified residual can be written as:

```text
epsilon = P - E_all - R_surface - R_base - (S_end - S_start)
```

Its terms must all be amounts on the same spatial support and interval. `E_all` denotes the complete net atmospheric water loss under a defined sign convention; `S` denotes all disjoint stores. This is applicable only when these are the relevant external inputs/outputs: lateral exchanges, water transfers, abstraction, lake/channel boundary exchanges or other stores must be added if present. `OUT_EVAP` is described as total net evaporation, and the FAQ's actual ET already includes snow sublimation; do not add every separately named sublimation component again to that total. The precise component mapping for a selected lake/wetland product remains to be checked. The catalog also does not provide the exact `OUT_WATER_ERROR` formula or tolerance. Evidence boundary: [water flux definitions](../../normalized/O05/OutputVarList.md), lines 49-94; [actual-ET definition](../../normalized/O08/FAQ.md), lines 72-74.

**Inference.** At a routed basin outlet, surface runoff plus baseflow is generated water, not necessarily the same-window exported water. Initial/final routing memory can explain a finite-window input/output difference. A coupled basin balance must include the corresponding stored/transit water and any real boundary exchanges; an unexplained residual is a diagnostic question, not proof of a parameter error. The lagged-response basis is documented in [RVIC overview](../../normalized/O09/model-overview.md), lines 26-45.

## What does a GRDC observation mean?

**Documented.** GRDC export metadata include station identity, water body, coordinates, upstream catchment size, time-series metadata and provenance. Some station IDs have historical corrections, and catchment polygons are unavailable for some stations. Evidence: [portal (locator)](../../normalized/O14/page_01.md), “Export Formats,” lines 42-45 and 86-90; [FAQ (locator)](../../normalized/O14/page_02.md), lines 78-81 and 132-135.

**Inference.** Compare model and observation location, upstream support and period before interpreting a metric. An area discrepancy warrants investigation of outlet choice, delineation, area units or metadata; it is not automatic justification for proportional rescaling of observed flow.

**Documented.** For this GRDC calculation, average the valid daily discharges within each calendar month. At least 20 days must carry usable values. The monthly format preserves Original, Calculated and completeness Flag. A flag may exist even when fewer than 20 days causes the described monthly field to contain `-999.000`. Other formats merge monthly series, giving priority to the daily-derived series when available. Evidence: [portal (locator)](../../normalized/O14/page_01.md), lines 47-48; [FAQ (locator)](../../normalized/O14/page_02.md), “How are the monthly time series values calculated and how should they be interpreted?”, lines 99-120. These details were checked against the original HTML.

**Inference.** A missing-day monthly mean is an available-day statistic. Multiplying it by the full month's duration imposes an additional representativeness assumption, especially if missing days include unusual events. Pairwise model evaluation should retain missing-day support or state its differing support explicitly. Neither zero filling nor treating `-999.000` as discharge is justified. That documented sentinel is not generalized to every GRDC product.

**Documented.** Annual Q_YVD and Q_YVM characteristics require at least 10 monthly means in the year. Daily-based and monthly-based extrema are different statistics. Evidence: [FAQ (locator)](../../normalized/O14/page_02.md), “GRDC Statistics Format,” lines 90-96. **Inference:** these product thresholds do not establish universal scientific adequacy for every calibration or trend analysis.

**Unresolved.** The portal's NetCDF convention “days since 1700-01-01” specifies a reference epoch, not a universal observation-day boundary or time zone. A station's interval definition requires station/product metadata; these pages do not establish it. Evidence: [portal (locator)](../../normalized/O14/page_01.md), “NetCDF,” lines 57-66. No actual station metadata were checked. [X14](../cross_source_evidence_20261104.md#x14).

## Selected paper evidence and remaining questions

Follow the [water-partitioning synthesis](../paper_synthesis_20261109.md#paper-water-balance) for balance assumptions and the [diagnostic/evaluation synthesis](../paper_synthesis_20261109.md#paper-diagnostics) for observation and metric interpretation.

| Question | Existing evidence to follow | What remains conditional |
|---|---|---|
| Can Q/P be interpreted as one minus E/P? | [P49](../source_cards/P49.md) exposes storage/additional-water assumptions; [P50](../source_cards/P50.md) retains precipitation-phase associations and aggregation conditions. | Common support, storage changes and external fluxes must be established; neither supplies a universal annual runoff-ratio acceptance interval. |
| Does agreement in another variable independently verify the model? | [P40](../source_cards/P40.md) distinguishes observation supports and cross-variable trade-offs; [P41](../source_cards/P41.md) qualifies merged-ET and water-balance comparisons. | Snow-cover fraction is not SWE; resampling is not independence, and reuse of a calibration target is not independent evaluation. Preserve [X29](../cross_source_evidence_20261104.md#x29) and [X35](../cross_source_evidence_20261104.md#x35). |
| How should a discharge score or regulated observation be interpreted? | [P22](../source_cards/P22.md), [P23](../source_cards/P23.md) and [P24](../source_cards/P24.md) distinguish metric components, variants and benchmarks; [P34](../source_cards/P34.md) provides a historical human-water-use extension. | Retain the constant-series convention [X11](../cross_source_evidence_20261104.md#x11). A published extension does not establish the processes enabled in the current simulation. |

Remaining evidence needs concern the actual station-day definition and missingness, independent observation uncertainty, the selected model's complete storage/flux accounting and justified numerical versus scientific tolerances. The papers do not supply project-specific time shifts, automatic discharge rescaling or universal acceptance thresholds.

Source cards: [O05](../source_cards/O05.md), [O06](../source_cards/O06.md), [O08](../source_cards/O08.md), [O09](../source_cards/O09.md), [O10](../source_cards/O10.md), [O14](../source_cards/O14.md). Access and redistribution conditions remain attached to the [GRDC source record](../../normalized/O14/page_01.md), “Terms of Use,” lines 18-30; this synthesis contains no downloaded station data.
