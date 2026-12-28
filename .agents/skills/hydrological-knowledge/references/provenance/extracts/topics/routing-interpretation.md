---
topic_id: T04
topic: routing-interpretation
language: en
status: manual_based_draft_with_paper_routes
reviewed_on: 2026-11-05
updated_on: 2026-11-10
source_ids: [O05, O09, O10]
paper_route_ids: [P10, P11, P12, P15, P16]
---

# Routing interpretation: response assumptions, spatial support and hydrographs

This draft explains how to interpret routed water, not how to execute a routing workflow. The main definitions use the preserved VIC 5.1.0 and RVIC 1.1.1 manuals, with one explicitly identified later RVIC documentation comparison; selected paper routes are provided in the final section. `Documented` means stated in the cited source; `Inference` means a conditional reasoning deduction; `Unresolved` marks a gap. This is not a numerical validation or an approved Skill rule.

## What changed between runoff production and outlet discharge?

**Documented.** VIC lists surface runoff and drainage from the bottom soil layer as `OUT_RUNOFF` and `OUT_BASEFLOW`, both in mm. The RVIC formulation instead combines source-cell contributions into the response at a downstream point using impulse response functions (IRFs). Thus land-surface runoff production and a downstream hydrograph are different stages of the chain. Evidence: [VIC output variables](../../normalized/O05/OutputVarList.md), “Water Balance Terms (fluxes),” lines 49-94; [RVIC overview](../../normalized/O09/model-overview.md), “Model Overview” and “Flow Convolution,” lines 14-21 and 44-45.

**Documented.** RVIC uses linear, time-invariant source-to-sink responses. Its representation includes travel inside the source cell, downstream travel and diffusion. IRFs are prepared before convolution; velocity and diffusion are potential calibration parameters. The FAQ explicitly says the method does not track the location of streamflow along its path. Evidence: [overview](../../normalized/O09/model-overview.md), lines 14-27; [FAQ](../../normalized/O09/faq.md), “Can route flows to every grid cell in my domain using RVIC?”, lines 17-18.

**Inference.** A change in outlet timing or magnitude should be interpreted only after distinguishing runoff generation, contributing area and the routing response. A single outlet mismatch does not uniquely identify a velocity, soil or precipitation error. Linearity and time invariance describe the model assumption; they do not establish adequate representation of flow-dependent hydraulics, reservoir operations or backwater in a particular basin. Quantifying those limitations requires later literature evidence.

## Which area and which network does the hydrograph represent?

| Quantity | Documented meaning | Interpretation boundary |
|---|---|---|
| Flow direction | Direction from a cell to a downstream neighbor | The manual warns that ArcGIS and legacy VIC encodings differ; no verified numeric code table is extracted here. |
| Flow distance | Zonal, meridional or diagonal path through one cell | It is explicitly not the total distance from a source to the basin outlet. |
| Upstream source area | May be provided in m2 or as a cell count | A count is not a physical area until the relevant cell areas are known. |
| Domain area | Geographic area of the land-model cell; examples include m2 and rad2 | Area units and geometry must be identified before a physical conversion. |
| Domain land fraction | Land fraction between 0 and 1 | It is distinct from geometric area and from the fraction contributing to a selected outlet. |
| Pour point | A selected outlet location, optionally with a name or contributing area | The represented station/catchment must be established from spatial evidence. |

Evidence: [RVIC parameters](../../normalized/O09/parameters.md), “Flow Direction File,” lines 24-55; “Domain File,” lines 60-72; “Pour Points File,” lines 74-83. The correct fraction/area labels also appear in [convolution](../../normalized/O10/convolution.md), “DOMAIN,” lines 146-151.

**Documented.** High-resolution routing responses are remapped to the land grid using first-order conservative area remapping, described as retaining the land-cell unit response. Without remapping, the domain must have the routing-grid resolution and be a subset of that grid. The guide warns about opposite y-axis ordering in example raster exports. Evidence: [overview](../../normalized/O09/model-overview.md), “Upscaling Impulse Response Functions,” lines 41-42; [parameters](../../normalized/O09/parameters.md), lines 50-72.

**Documented.** `CONSTRAIN_FRACTIONS` places an upper bound on final unit-hydrograph sums: the guide says less than or equal to domain fractions. This does not specify forcing every sum to equal a domain fraction. The 1.1.1 and later guides differ in the recommended settings, as retained below; no implementation behavior is established here. Evidence: [RVIC 1.1.1 parameters](../../normalized/O09/parameters.md) and [later official guide](../../normalized/O09_RVIC/parameters_after_PR115.md), lines 154–160 in each. [X41](../cross_source_evidence_20261104.md#x41).

**Inference.** For a volume discrepancy, interpret geographic area, mask, land fraction and outlet participation separately. Do not apply an additional fraction merely because a field exists: the relevant response may already contain that weighting. Remapping being conservative as a method does not prove a particular setup has correct coordinates, masks, units or response weights. Those are separate evidence requirements.

**Inference.** Nested gauges have overlapping contributing catchments. Adding their total hydrographs as independent exports would count shared upstream water more than once unless incremental catchments are explicitly separated. This spatial accounting deduction does not prescribe an RVIC fraction setting.

## How much memory is in the response?

**Documented.** The UH_BOX represents travel to the edge of the source cell. Its illustrated ordinates should sum to one; time is in seconds, with a step of one hour or less. The output IRF interval must be a multiple of the UH_BOX interval. `SUBSET_DAYS`, `BASIN_FLOWDAYS` and `CELL_FLOWDAYS` describe retained response length and maximum basin/cell travel durations in days. Evidence: [parameters](../../normalized/O09/parameters.md), “UH BOX File,” lines 85-100; “SUBSET_DAYS,” lines 150-152; “UH_BOX,” lines 167-173; “ROUTING,” lines 200-208.

**Inference.** A finite analysis window may receive water generated before its start and leave water still in transit after its end. Consequently, equal runoff input and outlet volume should not be demanded over an arbitrary short window without accounting for the initial and final routing memory. A limited response duration also raises a tail-completeness question; the manual does not establish a universal acceptable truncation error or a universal warm-up duration.

**Documented / unresolved.** The convolution guide lists startup, drystart and restart, a state-file input, and supported calendars. It does not specify the complete numerical state associated with every initialization mode. Do not translate a mode name into an assumed zero-water history without separate evidence. Evidence: [convolution](../../normalized/O10/convolution.md), “OPTIONS,” lines 48-58, and “INITIAL_STATE,” lines 153-156.

## What statistic and units are being compared?

**Documented.** Standalone RVIC history can be an interval average, instantaneous sample, maximum or minimum; it can be arranged on a grid or as an outlet array; and its units can be `kg m-2 s-1` or `m3/s`. Positive history frequency counts timesteps, zero denotes monthly output and negative values denote hours. Evidence: [convolution](../../normalized/O10/convolution.md), “HISTORY,” lines 95-131.

**Inference.** For a volumetric discharge that is a mean over a known interval, multiplying by the interval duration gives volume. An instantaneous value or interval maximum does not provide that mean. For `kg m-2 s-1`, the area denominator must be identified before conversion; the presence of a basin area in station metadata does not establish that it is the appropriate denominator. The inspected guide does not resolve that normalization or all accepted runoff-input conversions.

**Documented.** VIC's integrated routing is optional, convolves local runoff using a UH parameter file, requires a domain matching VIC, and names the routed output `OUT_DISCHARGE`. The page reports testing with RVIC 1.1.0. This is documentation context, not a statement about an actual deployment. Evidence: [VIC Routing](../../normalized/O10/Routing.md), lines 14-28.

**Inference.** Keep standalone RVIC and integrated VIC output semantics distinct until product metadata establishes equivalence. Standalone history options are not automatically the settings or attributes of an integrated VIC output stream.

## Conflicts that must remain visible

| Issue | Local evidence | Current treatment |
|---|---|---|
| Fraction-constraining recommendation changed ([X41](../cross_source_evidence_20261104.md#x41)) | [RVIC 1.1.1 guide](../../normalized/O09/parameters.md), lines 154-160: coastal True, otherwise False; [later official guide](../../normalized/O09_RVIC/parameters_after_PR115.md), lines 154-160: mostly True, nested basins False | Keep both recommendations version-qualified. No universal setting or numerical behavior is inferred. |
| Domain variable descriptions are mislabeled ([X23](../cross_source_evidence_20261104.md#x23)) | [Parameter guide](../../normalized/O09/parameters.md), lines 223-228, labels fraction/area as latitude/longitude; compare its Domain File lines 65-70 and [convolution](../../normalized/O10/convolution.md), lines 146-151 | Use the explicitly supported conceptual definitions; retain the original discrepancy. |
| Routing equation notation is degraded ([X09](../cross_source_evidence_20261104.md#x09)) | [Overview](../../normalized/O09/model-overview.md), lines 27-39; equation (1) has a second-order numerator but a first-order spatial denominator | Preserve qualitative assumptions. Do not reproduce a repaired formula as if verified from this source. |
| Coastal outlet aggregation is narrowly scoped | [Parameter guide](../../normalized/O09/parameters.md), lines 135-140 | Its AGGREGATE recommendation concerns coastal CESM cells; it is not a general gauge-merging rule. |

## Selected paper evidence and remaining questions

Use the [routing synthesis](../paper_synthesis_20261109.md#paper-routing) for the historical mathematical and coupling context, keeping it separate from a verified specification of current RVIC behavior.

| Question | Existing evidence to follow | What remains conditional |
|---|---|---|
| How are land-model runoff and delayed channel response coupled? | [P11](../source_cards/P11.md), PDF p. 10, couples VIC-2L runoff plus baseflow to a normalized fast response without repeating slow storage already represented in the land model. | This is a historical coupling argument, not proof of a particular current response file or input conversion. |
| What supports linear-response interpretation and its limits? | [P10](../source_cards/P10.md) develops causal linear response; [P12](../source_cards/P12_Hamman_2017.md) supplies RVIC context. | Preserve constant-parameter and basin conditions. Suspect formulations remain excluded under [X32](../cross_source_evidence_20261104.md#x32) and [X09](../cross_source_evidence_20261104.md#x09); reading P10/P11 did not resolve them. |
| Can fine river geometry explain or remove an outlet mismatch? | [P15](../source_cards/P15.md) addresses area/connectivity limitations; [P16](../source_cards/P16.md) connects VIC to RAPID and records evaluation-data overlap. | RAPID is not RVIC; fine reaches do not create equally fine forcing or guarantee independent evaluation. |

Still unresolved for a selected application: the appropriate area denominator and outlet participation, adequate response-tail/history length, and the effect of regulation, backwater or floodplains. The retained papers do not supply a universal truncation threshold, fraction setting or verified replacement for ambiguous equations.

Manual source cards: [O05](../source_cards/O05.md), [O09](../source_cards/O09.md), [O10](../source_cards/O10.md). Paper routes supplement their concepts without introducing an operational workflow.
