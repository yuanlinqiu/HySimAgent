# Interpretation checkpoints

These are on-demand interpretation scenarios, not five mandatory workflow stages. Enter a scenario only for an explicit interpretation/evaluation request or a supported physical/input concern. Ordinary result summaries and existing deterministic checks do not require this skill. The owning workflow decides when to request interpretation, groups related concerns, and preserves unevaluated conditions; this document does not start an agent or a numerical task.

These five checkpoints organize physical interpretation against VIC 5.1.0 Image semantics; historical studies retain their own versions and conditions. [O03 identity](provenance/extracts/source_cards/O03.md#source-identity-and-evidence-package).
Begin every parameter interpretation with the [Provenance check](parameters/README.md#provenance-check), and choose a suitable answer form using the optional [Diagnostic output](diagnostic-output.md) guide.
Documented identifies source statements; Inference identifies conditional reasoning; Unresolved identifies missing evidence or retained discrepancies. [Evidence convention](core-equations.md).
The question lists and ordered candidate tables are Inference unless explicitly labelled Documented; their references supply the physical basis, not proof of a cause in the current basin.
Table order is an initial diagnostic priority for the stated observation; the final cause order follows the actual supporting and opposing evidence. [Diagnostic output](diagnostic-output.md).
Identify inspection objects by meaning and their actual source; existing-file reads and diagnostic calculations are allowed, while the owning workflow handles changes and model execution. [Implementation authority](provenance/extracts/cross_source_evidence_20261104.md#conflict-handling-and-implementation-authority).
Where evidence cannot discriminate, state that evidence is insufficient in the user's language. [Diagnostic output](diagnostic-output.md).

## Checkpoint 1 — After parameter preparation

**Trigger:** The parameter collection is ready, before the first simulation.
**Hand-off target:** the preparation/first-run owner.

**Questions to select according to the user request**

1. What is the current value and confirmed origin of every interpreted quantity: VICGlobal original, calibrated, or manual edit? — evidence: [Provenance check](parameters/README.md#provenance-check).
   Record release, units, spatial support, applicable layer/tile/band, and the evidence for each origin; mixed provenance remains quantity-specific.

2. Which original VICGlobal assumptions were retained, and which values were changed? — evidence: [P13 soil generation, pp. 2–3](provenance/normalized/P13/paper.md#pdf-page-02), [uncalibrated released product, p. 12](provenance/normalized/P13/paper.md#pdf-page-12).
   Distinguish a generated estimate or manual-derived constant from a fitted basin value; the paper's calibration demonstrations do not make its released product calibrated.

3. Do meanings and units agree with the applicable Image definitions? — evidence: [O03 parameter quantities, lines 37–50](provenance/normalized/O03/Params.md), [Tier 1 inventory](parameters/README.md#three-tier-inventory).
   Compare infiltration shape, baseflow fractions, maximum baseflow rate, exponent and individual layer thickness; retain the conflicting infiltration example unit as [X19](provenance/extracts/cross_source_evidence_20261104.md#x19).

4. How do current values compare with each source's Documented ranges and starting values? — evidence: [infilt](parameters/infilt.md#documented-ranges-and-starting-values), [Ds](parameters/ds.md#documented-ranges-and-starting-values), [Dsmax](parameters/dsmax.md#documented-ranges-and-starting-values), [Ws](parameters/ws.md#documented-ranges-and-starting-values), [c](parameters/c.md#documented-ranges-and-starting-values), [depth](parameters/depth.md#documented-ranges-and-starting-values).
   Keep O21 definitions, historical 4.2.d guidance and sampled research intervals separate; a discrepancy is a question about applicability, not a new calibration bound.

5. Does the sum of the current individual soil-layer thicknesses exceed the current thermal damping depth, dp? — evidence: [dp failure case](parameters/dp.md#documented-failure-case-total-soil-depth--dp), [O21 retained note, lines 12–13](provenance/normalized/O21/Datasets_note.md).
   Documented: the note reports crashes for affected cells of a historical 0.5-degree product in VIC 4.1.2 and later; it does not reproduce a current failure.

6. When frozen-soil or full-energy physics is active, is bubbling pressure, bubble, positive and expressed in its documented unit? — evidence: [O21 Definitions, lines 24–26](provenance/normalized/O21/Definitions.md#bubble), [bubble card](parameters/bubble.md).
   Documented: the positive-value requirement applies to those physics modes; an inherited missing-data value is not a physical estimate.

7. Is the hydraulic-conductivity exponent, expt, greater than 3 in each represented layer? — evidence: [O21 Definitions, line 61](provenance/normalized/O21/Definitions.md#expt), [expt card](parameters/expt.md).
   Documented: this is a general hydraulic-definition condition and remains relevant when frozen-soil physics is active; it is not restricted to freezing events.

8. Do root-distribution fractions sum to one for each vegetation tile, and are root-zone thicknesses distinguished from hydrologic layers? — evidence: [O03 normalization and root semantics, lines 17/91–92](provenance/normalized/O03/Params.md), [O22 root semantics, lines 34–35](provenance/normalized/O22/VegParam.md).
   Root access depends on the overlap of those distinct zones and layers; a thickness change can alter that overlap. [Root-zone card](parameters/root_zones.md).

9. Does the complete represented tile coverage, Cv, total one, with bare-surface coverage accounted for on the same cell support? — evidence: [O03 normalization and tile fraction, lines 17/85](provenance/normalized/O03/Params.md), [area-weighted surface partition](core-equations.md#41-area-weighted-et-and-the-five-component-total).
   A vegetation-class label does not uniquely identify a tile; multiple tiles can share a class. [O22 line 27](provenance/normalized/O22/VegParam.md), [X59](provenance/extracts/cross_source_evidence_20261104.md#x59).

10. Do band-area fractions, AreaFract, and precipitation shares, Pfactor, each total one, with area-weighted band elevation matching cell elevation? — evidence: [O03 lines 17/166–168](provenance/normalized/O03/Params.md), [O22 lines 27–29](provenance/normalized/O22/SnowBand.md).
    Area share and precipitation share are different quantities; equal shares describe uniform precipitation depth, not a universal requirement. [Snow-band card](parameters/snow_bands.md).

11. Is the wind reference height, wind_h, physically consistent with vegetation height and overstory? — evidence: [O21 Definitions, lines 163–165](provenance/normalized/O21/Definitions.md#wind_h), [wind-height card](parameters/wind_h.md).
    Documented: the manual distinguishes short vegetation from forest overstory and associates a reference height just above trees with excessive negative winter evaporation/sublimation.

12. Are critical, wilting and residual moisture jointly consistent within each layer after matching their definitions and units? — evidence: [P37 VIC 4.1.2.g, p. 9, Eq. 1](provenance/normalized/P37/paper.md#pdf-page-09), [moisture fractions](parameters/wcr_fract.md#documented-ranges-and-starting-values), [density/porosity](parameters/bulk_density.md).
    Documented: P37 requires `theta_cr >= theta_wp >= theta_r/(1-bd/sd)`; critical/wilting quantities are fractions of maximum storage, while residual moisture is volumetric. Inference: interpret the current counterpart as `Wcr_FRACT >= Wpwp_FRACT >= resid_moist/porosity` only after confirming those meanings, with `porosity = 1-bulk_density/soil_density`, positive bulk/particle densities in matching units and a physically positive porosity. Compare the complete per-layer combination, including unchanged quantities; do not mix layers or divide by a nonpositive/unknown porosity. This is a source-qualified physical check, not a verified VIC 5.1.0 runtime rejection rule or a prescription for replacement values.

**Outputs / inputs to inspect (by concept, not file path)**

- Current parameter values and their release/edit/calibration history, including quantity-specific provenance. [Provenance check](parameters/README.md#provenance-check).
- Units, layer thicknesses, thermal depth and the selected physical formulations. [Tier inventory](parameters/README.md#three-tier-inventory), [dp](parameters/dp.md).
- Per-layer critical/wilting fractions, volumetric residual moisture, bulk/particle densities and their shared porosity basis. [P37 Eq. 1](provenance/normalized/P37/paper.md#pdf-page-09), [density card](parameters/bulk_density.md).
- Root-zone thickness/fraction pairs and their overlap with the current soil layers. [Root-zone card](parameters/root_zones.md).
- Tile coverage, bare-surface contribution, band-area shares, precipitation shares and elevation averages. [O03 lines 17/85/166–168](provenance/normalized/O03/Params.md).
- Wind-observation support, canopy height and overstory classification. [O21 wind-height definition](provenance/normalized/O21/Definitions.md#wind_h).
- Spatial-parameter interpretation and basin regime, as reading context rather than a parameter prescription. [Spatial parameters](topics/spatial-parameters.md), [regime indicators](regime-index.md#1-regime-indicators-and-documented-thresholds).

**Typical findings and what they mean**

| Observation | Candidate causes (ordered) | Discriminating evidence | Source |
|---|---|---|---|
| A nominal VICGlobal value differs from the original assumption | Inference: 1. documented calibration; 2. manual transformation; 3. unidentified release or origin | Current value, release identity and change history for that quantity | [Provenance check](parameters/README.md#provenance-check), [P13 p. 12](provenance/normalized/P13/paper.md#pdf-page-12) |
| A parameter appears outside a cited interval | Inference: 1. unit or semantic mismatch; 2. different source/version interval; 3. physically questionable current estimate | Units, formulation, source-specific interval and local physical context | [Tier 1 cards](parameters/README.md#three-tier-inventory), [X19](provenance/extracts/cross_source_evidence_20261104.md#x19) |
| Individually plausible moisture values violate their joint ordering | Inference: 1. mixed volumetric/maximum-storage fractions; 2. mismatched layer or density basis; 3. an inconsistent current parameter combination | Matched per-layer provenance, units, porosity and the critical/wilting/residual ordering | [P37 Eq. 1](provenance/normalized/P37/paper.md#pdf-page-09), [critical moisture](parameters/wcr_fract.md), [wilting moisture](parameters/wpwp_fract.md) |
| Total soil thickness exceeds thermal damping depth | Inference: 1. inconsistent current thermal/hydrologic depths; 2. mistaken thickness/interface interpretation | Same-origin layer thicknesses and dp; applicability of the historical failure note | [dp failure case](parameters/dp.md#documented-failure-case-total-soil-depth--dp) |
| Root, tile or band shares fail normalization | Inference: 1. incomplete represented coverage; 2. mixed area/root/precipitation denominators | Per-tile root totals, complete tile coverage and separate band-area/precipitation totals | [O03 line 17](provenance/normalized/O03/Params.md), [O22 band meanings](provenance/normalized/O22/SnowBand.md) |
| Frozen-soil inputs contain nonpositive bubbling pressure or an exponent at or below 3 | Inference: 1. inherited nonphysical/missing values; 2. hydraulic-definition mismatch | Current values by layer, origins, units and active physics | [O21 bubble](provenance/normalized/O21/Definitions.md#bubble), [O21 expt](provenance/normalized/O21/Definitions.md#expt) |

**Stop conditions:** Missing provenance, units or support prevents a physical interpretation of the affected value: "insufficient evidence, reported not concluded". [Provenance check](parameters/README.md#provenance-check).
Report failed consistency conditions and the evidence to the preparation/first-run owner; this checkpoint does not choose replacement values. [Diagnostic output](diagnostic-output.md).
Retain X19 and X59 where relevant; a historical dp failure case or an interval discrepancy alone is not proof that a current run will fail. [dp conditions](parameters/dp.md#conditions-conflicts-and-unresolved-items), [conflict policy](provenance/extracts/cross_source_evidence_20261104.md#conflict-handling-and-implementation-authority).

## Checkpoint 2 — Run failure or many TFALLBACK events

**Trigger:** A run fails, or temperature-iteration fallback warnings/counts require interpretation.
**Hand-off target:** the recovery owner.

**Questions to select according to the user request**

1. Is the reported failure physical, nonphysical, or not yet classifiable? — evidence: [O08 FAQ Q7, lines 62–69](provenance/normalized/O08/FAQ.md), [diagnostic scope and hand-off](diagnostic-output.md).
   Scope rule: path/access, format, compilation or MPI failures go directly to the recovery owner; this Skill does not diagnose those mechanisms.

2. Are the values implicated in the failure confirmed as original, calibrated or manually edited? — evidence: [Provenance check](parameters/README.md#provenance-check).
   The record must distinguish an actual current quantity from a value merely quoted in a manual or previous run.

3. Are forcing and parameter magnitudes physically plausible for the failing cells and season? — evidence: [O08 FAQ Q7, items 1–2](provenance/normalized/O08/FAQ.md), [O04 variable definitions, lines 14–26](provenance/normalized/O04/ForcingData.md).
   Documented candidate families are unreasonable inputs, time-step choice and equation instability; the warning alone does not rank them.

4. With frozen-soil or full-energy physics active, does the reported base-step count satisfy the manual's strictly greater than 4 steps per day statement? — evidence: [O02 timing table, line 31](provenance/normalized/O02/GlobalParam.md).
   Documented condition, not an approved replacement interval; meeting it alone does not establish stability or current implementation behavior.

5. Are model, snow and runoff step counts recorded with the conflicting ordering descriptions still visible? — evidence: [O02 lines 31–33](provenance/normalized/O02/GlobalParam.md), [O08 FAQ Q10, lines 80–86](provenance/normalized/O08/FAQ.md), [X18](provenance/extracts/cross_source_evidence_20261104.md#x18).
   X18 concerns opposite documented orderings; it is distinct from the strict greater-than-4 condition above. No repaired inequality is supplied.

6. Does the meteorological forcing interval match the snow-process interval, and do labels describe the beginning of the represented period? — evidence: [O04 line 14](provenance/normalized/O04/ForcingData.md), [O08 FAQ Q10, lines 86–88](provenance/normalized/O08/FAQ.md).
   Period-beginning semantics remain usable separately from the unresolved step-ordering conflict X18.

7. What do the fallback count and event series mean? — evidence: [O08 FAQ Q7, item 3, line 68](provenance/normalized/O08/FAQ.md).
   Documented: TFALLBACK permits continued calculation using the preceding step's temperature when iteration fails; continuation is not evidence of physical recovery.

8. Are foliage, canopy-air, ground-surface and soil-node temperatures reasonable before, during and after fallback events? — evidence: [O08 FAQ Q7, items 3–4, lines 68–69](provenance/normalized/O08/FAQ.md), [O02 fallback description, line 70](provenance/normalized/O02/GlobalParam.md).
   Include snow-surface temperature/fallback context where available; repeated prior temperatures can preserve behavior that became unphysical before the warning.

9. Does the affected soil column extend deeper than its thermal damping depth? — evidence: [O21 retained failure note, lines 12–13](provenance/normalized/O21/Datasets_note.md), [dp failure case](parameters/dp.md#documented-failure-case-total-soil-depth--dp).
   Associate the discrepancy with the failing cells and parameter history; applicability remains conditional on the documented dataset/version context.

10. Does excessive negative winter evaporation/sublimation coincide with forest overstory and a wind reference height just above the canopy? — evidence: [O21 Definitions, lines 163–165](provenance/normalized/O21/Definitions.md#wind_h).
    That conjunction supports a candidate aerodynamic inconsistency; negative net flux alone is not a unique wind-height diagnosis.

**Outputs / inputs to inspect (by concept, not file path)**

- Error category, affected cells/periods and the module's classification evidence. [O08 FAQ Q7](provenance/normalized/O08/FAQ.md), [diagnostic scope](diagnostic-output.md).
- Current physical inputs with provenance, units and forcing temporal support. [Provenance check](parameters/README.md#provenance-check), [meteorological forcing](topics/meteorological-forcing.md).
- Actual process activation and model/snow/runoff intervals, retaining X18. [O02 lines 31–33](provenance/normalized/O02/GlobalParam.md), [X18](provenance/extracts/cross_source_evidence_20261104.md#x18).
- Event timing/counts alongside foliage, canopy-air, snow/ground-surface and soil temperature histories. [O08 FAQ Q7](provenance/normalized/O08/FAQ.md), [O02 line 70](provenance/normalized/O02/GlobalParam.md).
- Thermal depth, soil-layer thicknesses, overstory height, wind reference height and winter net evaporation/sublimation. [dp](parameters/dp.md), [wind height](parameters/wind_h.md).
- Liquid water, soil ice and snow state around affected times, as physical context for the temperatures. [Processes and states](topics/model-processes-and-states.md), [core §5](core-equations.md#5-snow-and-frozen-soil-qualitative-only).

**Typical findings and what they mean**

| Observation | Candidate causes (ordered) | Discriminating evidence | Source |
|---|---|---|---|
| Path, format or MPI failure is identified | Scope rule: no physical cause ranking; direct hand-off | Module classification of the nonphysical failure | [Diagnostic scope](diagnostic-output.md) |
| Fallback repeats while temperatures remain implausible | Inference: 1. persistent unreasonable input/state; 2. time-step sensitivity; 3. equation instability | Temperatures before first warning, forcing, event timing and any module-supplied comparison evidence | [O08 FAQ Q7, items 1–4](provenance/normalized/O08/FAQ.md) |
| Frozen-soil run uses exactly 4 base steps per day | Documented mismatch with O02's strict condition; Inference: time-step suitability is a candidate, not a proven cause | Actual physics, base-step count, full time-step relationship and recovery evidence | [O02 line 31](provenance/normalized/O02/GlobalParam.md), [X18](provenance/extracts/cross_source_evidence_20261104.md#x18) |
| Failure cells have soil columns deeper than thermal damping depth | Inference: 1. thermal/hydrologic-depth inconsistency; 2. incorrect quantity interpretation | Matched current layer thicknesses and damping depth with provenance | [O21 retained note](provenance/normalized/O21/Datasets_note.md), [dp failure case](parameters/dp.md#documented-failure-case-total-soil-depth--dp) |
| Strong negative winter evaporation occurs under overstory | Inference: 1. wind-height/canopy inconsistency; 2. unreasonable meteorological inputs; 3. broader temperature instability | Reference/canopy heights, snow interception, wind support and temperature history | [O21 wind-height definition](provenance/normalized/O21/Definitions.md#wind_h), [O08 FAQ Q7](provenance/normalized/O08/FAQ.md) |
| Failures coincide with abrupt forcing transitions | Inference: 1. unreasonable input values; 2. mismatched interval support; 3. numerical sensitivity with plausible inputs | Temperature/radiation/precipitation sequence, interval labels and snow-process interval | [O04 lines 14–26](provenance/normalized/O04/ForcingData.md), [O08 FAQ Q7/Q10](provenance/normalized/O08/FAQ.md) |

**Stop conditions:** Nonphysical failures are handed off immediately without a physical conclusion; an ambiguous error category remains unclassified. [Diagnostic output](diagnostic-output.md).
If the current inputs, temperatures or provenance are unavailable, report "insufficient evidence, reported not concluded"; FAQ Q7 supplies no universal acceptable fallback-count threshold. [O08 FAQ Q7, lines 62–69](provenance/normalized/O08/FAQ.md).
Resolve X18 or implementation uncertainty by reading the actual versioned code when available; any recommended time-step or fallback change remains a proposal for the owning workflow. [X18](provenance/extracts/cross_source_evidence_20261104.md#x18), [implementation authority](provenance/extracts/cross_source_evidence_20261104.md#conflict-handling-and-implementation-authority).

## Checkpoint 3 — After the first run, before calibration

**Trigger:** The first complete simulation has produced interpretable states and fluxes.
**Hand-off target:** the preparation/first-run owner, fixed analysis outputs in its analysis stage.

**Questions to select according to the user request**

1. Which current parameter values and initial conditions actually generated these results? — evidence: [Provenance check](parameters/README.md#provenance-check), [O06 initialization semantics, lines 14–18](provenance/normalized/O06/StateFile.md).
   Original, calibrated and manual values remain distinct; an initial condition is not evidence of equilibrated storage.

2. Are each diagnostic's state/flux meaning, units and temporal aggregation established? — evidence: [O05 state and flux definitions, lines 16–94](provenance/normalized/O05/OutputVarList.md), [aggregation meanings, lines 89–97](provenance/normalized/O05/OutputFormatting.md).
   Means, interval totals and endpoint states answer different questions; the conflicting example aggregation remains [X24](provenance/extracts/cross_source_evidence_20261104.md#x24).

3. Does the storage inventory contain disjoint stores at compatible endpoints? — evidence: [O05 soil/snow definitions, lines 30–45](provenance/normalized/O05/OutputVarList.md), [O06 instantaneous-state timing, line 18](provenance/normalized/O06/StateFile.md).
   Total soil water already includes liquid and ice; snow water equivalent includes intercepted snow, so adding those components again duplicates storage.

4. Under the stated land-domain boundary, what is the water-balance residual? — evidence: [outputs and balance](topics/outputs-observations-and-balance.md), [O05 flux meanings, lines 49–94](provenance/normalized/O05/OutputVarList.md).
   Inference, conservation accounting: ε = P − ET_all − R_surface − R_base − (S_end − S_start).
   All terms are amounts over the same area and window: precipitation, complete net atmospheric loss, generated surface runoff/baseflow and disjoint endpoint storage; the expression assumes no omitted external exchanges.

5. Are those closure conditions supported, including complete net ET and any storage ambiguity? — evidence: [O08 FAQ Q8, lines 72–74](provenance/normalized/O08/FAQ.md), [O05 lines 30–45/49–94](provenance/normalized/O05/OutputVarList.md).
   Snow sublimation is already included in total actual ET; the accounting expression is not a verified internal water-error formula or a source of a universal tolerance.

6. Are Q/P and ET/P magnitudes interpretable on common spatial/temporal support and consistent with the basin's regime? — evidence: [regime §1](regime-index.md#1-regime-indicators-and-documented-thresholds), [regime §2](regime-index.md#2-regime-tables), [outputs and balance](topics/outputs-observations-and-balance.md).
   Define Q as generated runoff or routed export explicitly; storage change and routing memory prevent a universal annual-ratio acceptance interval.

7. Does ET exceeding PET coincide with the documented wet-canopy mechanism? — evidence: [O08 FAQ Q8, lines 72–74](provenance/normalized/O08/FAQ.md), [core §4.1](core-equations.md#41-area-weighted-et-and-the-five-component-total).
   Documented: canopy evaporation/sublimation uses zero canopy resistance and can exceed the current-landscape PET when canopy water is present; this is not blanket acceptance of sustained excesses.

8. Do snow accumulation/depletion, soil temperature, ice and liquid-water histories agree with the supported snow/frost regime? — evidence: [seasonal snow](regime-index.md#24-seasonal-snow), [frozen soil](regime-index.md#25-frozen-soil--permafrost-influenced), [O07 qualitative physics](core-equations.md#5-snow-and-frozen-soil-qualitative-only).
   Cold air alone neither establishes soil ice nor complete drainage blockage; identify where the seasonal mismatch first appears.

9. Are generated and routed water volumes comparable after accounting for source area, contributing fractions and response memory? — evidence: [core §6](core-equations.md#6-routing-response-definitions-only-link-routing-topic), [O09 overview, lines 26–45](provenance/normalized/O09/model-overview.md), [O10 history meanings, lines 110–131](provenance/normalized/O10/convolution.md).
   A finite-window difference can reflect water still in transit; routing-fraction guidance remains version-qualified under [X41](provenance/extracts/cross_source_evidence_20261104.md#x41) and its upper-bound distinction [IR02](provenance/extracts/cross_source_evidence_20261104.md#ir02).

10. Does the module's fixed analysis record distinguish volume, seasonal phase, event timing and recession? — evidence: [routing interpretation](topics/routing-interpretation.md), [regime §2](regime-index.md#2-regime-tables), [O08 historical 4.2.d scale conditions, blocks 28–33](provenance/normalized/O08/calibration_4.2.d.md#block-0028).
    Annual-volume agreement alone cannot locate a timing error among snow supply, soil release and channel response. [Core §§1–2/5–6](core-equations.md).

**Outputs / inputs to inspect (by concept, not file path)**

- Precipitation, complete net ET, surface runoff and baseflow as compatible interval amounts. [O05 lines 49–94](provenance/normalized/O05/OutputVarList.md).
- Endpoint soil water, ice/liquid components, canopy water, snow and any relevant surface storage with overlap identified. [O05 lines 30–45](provenance/normalized/O05/OutputVarList.md), [O06 line 18](provenance/normalized/O06/StateFile.md).
- Water-balance residual, Q/P and ET/P together with their period, area, storage assumptions and uncertainty. [Outputs and balance](topics/outputs-observations-and-balance.md), [regime index](regime-index.md).
- ET components, canopy wetness and the exact landscape-PET definition during excess-ET intervals. [O08 FAQ Q8](provenance/normalized/O08/FAQ.md).
- Snow water equivalent, depletion timing, soil temperatures and ice/liquid-water seasonality. [Core §5](core-equations.md#5-snow-and-frozen-soil-qualitative-only).
- Source runoff/baseflow, outlet discharge statistic, effective contributing area and initial/final response memory. [O09 domain support, lines 60–72](provenance/normalized/O09/parameters.md), [O10 lines 110–131](provenance/normalized/O10/convolution.md), [core §6](core-equations.md#6-routing-response-definitions-only-link-routing-topic).

**Typical findings and what they mean**

| Observation | Candidate causes (ordered) | Discriminating evidence | Source |
|---|---|---|---|
| A large residual appears before physical interpretation | Inference: 1. amount/rate or aggregation mismatch; 2. overlapping/missing stores; 3. unexplained physical imbalance | Common units/support, endpoint inventories and complete boundary terms | [Outputs and balance](topics/outputs-observations-and-balance.md), [X24](provenance/extracts/cross_source_evidence_20261104.md#x24) |
| Q/P or ET/P is unexpected for the stated regime | Inference: 1. support or storage-window mismatch; 2. forcing difference; 3. regime-dependent water partition | Common-period P, ET, runoff, storage changes and snow/frost evidence | [Regime §§1–2](regime-index.md), [outputs and balance](topics/outputs-observations-and-balance.md) |
| ET briefly exceeds landscape PET after wetting | Inference: 1. documented wet-canopy pathway; 2. mismatched PET definition/support; 3. remaining flux inconsistency | Canopy water, component evaporation/sublimation and matching temporal support | [O08 FAQ Q8](provenance/normalized/O08/FAQ.md), [core §4.1](core-equations.md#41-area-weighted-et-and-the-five-component-total) |
| Seasonal peaks are early or late relative to snow depletion | Inference: 1. phase/melt timing; 2. soil-water release; 3. routing delay | Band snow depletion, water reaching soil, generated runoff/baseflow and routed discharge | [Regime §2.4](regime-index.md#24-seasonal-snow), [core §§2/5/6](core-equations.md) |
| Cold-season drainage is large despite a cold-air regime | Inference: 1. represented liquid-water/ice distribution; 2. snow insulation or thermal history; 3. hydraulic release | Soil ice and temperature rather than air temperature alone, with liquid drainage | [Regime §2.5](regime-index.md#25-frozen-soil--permafrost-influenced) |
| Routed volume differs from generated volume in the same window | Inference: 1. unaccounted response memory; 2. area/fraction support; 3. discharge statistic or units | Initial/final transit water, effective contribution weights and interval mean discharge | [Core §6](core-equations.md#6-routing-response-definitions-only-link-routing-topic), [O10 lines 110–131](provenance/normalized/O10/convolution.md), [X41/IR02](provenance/extracts/cross_source_evidence_20261104.md#x41) |

**Stop conditions:** If support, aggregation, disjoint storage or complete boundary terms remain unknown, report the residual and "insufficient evidence, reported not concluded"; do not label it a parameter-caused conservation failure. [Outputs and balance](topics/outputs-observations-and-balance.md).
If snow/frost evidence is absent, a regime label cannot supply it; if routing memory is unknown, equal-window volume differences cannot establish water loss. [Regime §§1–2](regime-index.md), [core §6](core-equations.md#6-routing-response-definitions-only-link-routing-topic).
Retain X24 and X41/IR02 at the affected interpretation, and return the fixed analysis evidence to the preparation/first-run owner. [Conflict register](provenance/extracts/cross_source_evidence_20261104.md#x24), [diagnostic hand-off](diagnostic-output.md).

## Checkpoint 4 — After calibration

**Trigger:** Calibration has converged and its results are available for physical interpretation.
**Hand-off target:** the calibration owner.

**Questions to select according to the user request**

1. Which quantities now have provenance "calibrated", and which remain original or manually edited? — evidence: [Provenance check](parameters/README.md#provenance-check), [P13 uncalibrated product, p. 12](provenance/normalized/P13/paper.md#pdf-page-12).
   The diagnostic provenance record identifies current values, forcing, objective, fitting period and inherited assumptions; convergence does not relabel untouched quantities.

2. Are fitted values physically plausible under the applicable Documented ranges and their source conditions? — evidence: [infilt](parameters/infilt.md#documented-ranges-and-starting-values), [Ds](parameters/ds.md#documented-ranges-and-starting-values), [Dsmax](parameters/dsmax.md#documented-ranges-and-starting-values), [Ws](parameters/ws.md#documented-ranges-and-starting-values), [c](parameters/c.md#documented-ranges-and-starting-values), [depth](parameters/depth.md#documented-ranges-and-starting-values).
   This is an interpretation against documented physical meanings and ranges, not a check against project search bounds. [O08 historical 4.2.d, block 17](provenance/normalized/O08/calibration_4.2.d.md#block-0017).

3. What is the geometric meaning of the fitted Ds and Ws pair in the documented ARNO formulation? — evidence: [core §2.1](core-equations.md#21-linear-recession-and-nonlinear-wet-branch).
   Documented/Inference: Ds ≤ Ws gives a nonnegative nonlinear coefficient in the historical squared curve; equality removes that contribution. The transition is at Ws times capacity and Ds times maximum baseflow, not an executable validity rule for every formulation.

4. Are fitted layer depths consistent with thermal depth, root access and the absolute lower-storage transition? — evidence: [depth card](parameters/depth.md), [dp failure case](parameters/dp.md#documented-failure-case-total-soil-depth--dp), [root zones](parameters/root_zones.md).
   A plausible scalar value can participate in an inconsistent joint geometry; the current shared parameter collection is the comparison object.

5. Could the inferred parameter change compensate for forcing characteristics? — evidence: [P47 cross-forcing results, p. 14 (locator)](provenance/normalized/P47/paper.md#pdf-page-14), [compensatory interpretation, p. 18 (locator)](provenance/normalized/P47/paper.md#pdf-page-18).
   Documented study scope: VIC 4.0.7, seven western-US basins and monthly evaluation; this supports a compensation hypothesis, not a claim of the basin's true parameter value.

6. Do comparably successful fits retain materially different parameter combinations or internal states? — evidence: [P39 conditional ET improvement and equifinality, pp. 7–11](provenance/extracts/source_cards/P39.md#evidence-from-the-inspected-article).
   Improved fit or an additional observation need not establish unique parameters; observation support and uncertainty remain part of the interpretation.

7. Which objectives, flow ranges or locations improved, and which worsened? — evidence: [P39 pp. 7/10–11 (locator)](provenance/normalized/P39/paper.md#pdf-page-07), [P42 p. 24](provenance/normalized/P42/paper.md#pdf-page-24).
   P42's high/medium-flow gains need not extend to low flows; its design also changes more than gauge information. [P42 p. 9](provenance/normalized/P42/paper.md#pdf-page-09).

8. Does the proposed sensitive-parameter explanation match the regime and response metric in P37 Table 6? — evidence: [P37 Table 6, p. 20](provenance/normalized/P37/paper.md#pdf-page-20), [regime study conditions](regime-index.md#study-conditions-and-metric-specific-sensitivity-evidence).
   Retain VIC 4.1.2.g, Chilean cells, reference-simulation design and metric-specific ranks; neither ranks nor response signs transfer automatically.

9. Was the validation period held out from screening and design choices as well as fitting? — evidence: [O08 historical independence principle, block 8](provenance/normalized/O08/calibration_4.2.d.md#block-0008), [P35 design, pp. 8/12](provenance/extracts/source_cards/P35.md#evidence-from-the-inspected-article).
   Inference: P35 illustrates how screening can reuse later validation years; its separately conflicting summary labels remain excluded under [X34](provenance/extracts/cross_source_evidence_20261104.md#x34).

10. Do water balance and internal states remain physically interpretable after the fit improves? — evidence: [first-run checks](checkpoints.md#checkpoint-3--after-the-first-run-before-calibration), [P22 scalar-score limitations, p. 10 (locator)](provenance/normalized/P22/paper.md#pdf-page-10).
    A scalar objective and convergence report cannot establish correct storage, ET partition or temperature histories. [O08 FAQ Q7/Q8](provenance/normalized/O08/FAQ.md).

11. Does the complete post-fit moisture/density combination retain `Wcr_FRACT >= Wpwp_FRACT >= resid_moist/porosity` in every interpreted layer, using the definitions established at parameter preparation? — evidence: [P37 VIC 4.1.2.g, p. 9, Eq. 1](provenance/normalized/P37/paper.md#pdf-page-09), [critical/wilting fractions](parameters/wcr_fract.md#documented-ranges-and-starting-values), [density/porosity](parameters/bulk_density.md).
    Repeat the same definition, density-unit and positive-porosity checks on fitted and unchanged quantities together. A successful fit does not establish joint physical consistency; report a failed or unevaluable relation to the calibration owner without changing values or claiming a current-code validity check.

**Outputs / inputs to inspect (by concept, not file path)**

- Current and predecessor values, provenance, units, fitting period, forcing and objective. [Provenance check](parameters/README.md#provenance-check).
- Source-specific ranges and joint infiltration/baseflow/storage geometry. [Tier 1 cards](parameters/README.md#three-tier-inventory), [core §§1–2](core-equations.md#2-arno-baseflow).
- The complete post-fit per-layer moisture thresholds, residual water and density-derived porosity, including inherited quantities. [P37 Eq. 1](provenance/normalized/P37/paper.md#pdf-page-09), [density card](parameters/bulk_density.md).
- Forcing differences and any available paired forcing/parameter evidence, without claiming a new comparison was performed. [P47 pp. 7/14/18 (locator)](provenance/normalized/P47/paper.md#pdf-page-14).
- Comparable fits, parameter spread and independent internal-variable evidence. [P39 evidence](provenance/extracts/source_cards/P39.md#evidence-from-the-inspected-article).
- Performance by objective, season, flow range and gauge, including design differences. [P42 pp. 9/24](provenance/normalized/P42/paper.md#pdf-page-24), [calibration and reasoning](topics/calibration-and-diagnostic-reasoning.md).
- Regime/metric context and the chronology of screening, fitting and evaluation. [P37 Table 6](provenance/normalized/P37/paper.md#pdf-page-20), [P35 design](provenance/extracts/source_cards/P35.md#implication-for-expert-reasoning).

**Typical findings and what they mean**

| Observation | Candidate causes (ordered) | Discriminating evidence | Source |
|---|---|---|---|
| Good fit accompanies an unusual fitted magnitude | Inference: 1. semantic/unit mismatch; 2. forcing compensation; 3. a condition-specific effective parameter | Provenance, documented ranges, local physical context and forcing differences | [Tier 1 cards](parameters/README.md), [P47 p. 18 (locator)](provenance/normalized/P47/paper.md#pdf-page-18) |
| The Ds/Ws pair contradicts the historical nonnegative-coefficient geometry | Inference: 1. different formulation/meaning; 2. joint physical inconsistency | Actual formulation, paired coefficients, lower capacity and the documented curve | [Core §2.1](core-equations.md#21-linear-recession-and-nonlinear-wet-branch), [alternative-formulation limits](core-equations.md#22-historical-alternative-coefficients-and-the-nijssen2001-interpretation) |
| Similar discharge fits use different parameter combinations | Inference: 1. equifinality under the chosen observations; 2. compensating process/forcing errors | Parameter/state differences and independent observations with comparable support | [P39 pp. 10–11 (locator)](provenance/normalized/P39/paper.md#pdf-page-10), [P47 p. 18 (locator)](provenance/normalized/P47/paper.md#pdf-page-18) |
| High flows improve while low flows deteriorate | Inference: 1. target-dependent trade-off; 2. changed information or parameterization; 3. process bias | Separate flow-range scores, gauge supports and design differences | [P42 pp. 9/24](provenance/normalized/P42/paper.md#pdf-page-24), [P37 Table 6](provenance/normalized/P37/paper.md#pdf-page-20) |
| A nominal validation period entered sensitivity screening | Inference: 1. design-stage reuse of evaluation information; 2. incomplete provenance description | Screening and fitting dates, selection decisions and evaluation lineage | [P35 design](provenance/extracts/source_cards/P35.md#implication-for-expert-reasoning), [O08 block 8](provenance/normalized/O08/calibration_4.2.d.md#block-0008), [X34](provenance/extracts/cross_source_evidence_20261104.md#x34) |

**Stop conditions:** With only convergence or a scalar score, report "insufficient evidence, reported not concluded" for physical uniqueness or correctness. [P22 p. 10 (locator)](provenance/normalized/P22/paper.md#pdf-page-10), [P39 evidence](provenance/extracts/source_cards/P39.md#evidence-from-the-inspected-article).
Without forcing provenance, distinguish compensation from a measured physical change only as an unresolved hypothesis; without screening/evaluation chronology, do not certify independence. [P47 p. 18 (locator)](provenance/normalized/P47/paper.md#pdf-page-18), [P35 design](provenance/extracts/source_cards/P35.md#implication-for-expert-reasoning).
Historical ARNO geometry and source intervals do not authorize replacement values or resolve current implementation questions; carry the documented conditions to the calibration owner. [Core §2.1](core-equations.md#21-linear-recession-and-nonlinear-wet-branch), [diagnostic hand-off](diagnostic-output.md).

## Checkpoint 5 — Validation and evaluation

**Trigger:** An independent-period evaluation is available or its independence is being assessed.
**Hand-off target:** the evaluation owner, or the calibration owner if the deployment assigns evaluation there.

**Questions to select according to the user request**

1. Which confirmed current parameter origins and fitted conditions apply to the evaluated simulation? — evidence: [Provenance check](parameters/README.md#provenance-check).
   Identify any substitution since calibration; an evaluated quantity is not automatically the value associated with the reported fit.

2. Do NSE and the chosen KGE variant expose their component errors? — evidence: [P22 NSE decomposition, p. 2 (locator)](provenance/normalized/P22/paper.md#pdf-page-02), [original KGE, p. 4 (locator)](provenance/normalized/P22/paper.md#pdf-page-04).
   For NSE, separate correlation, variability and squared normalized mean-bias effects; for original KGE, identify correlation r, standard-deviation ratio alpha and mean ratio beta. NSE's signed mean difference normalized by observed standard deviation is distinct from KGE's mean ratio. Retain [X75](provenance/extracts/cross_source_evidence_20261104.md#x75).

3. Is the mean-flow benchmark interpreted with its full conditions? — evidence: [P24 pp. 2–3](provenance/normalized/P24/paper.md#pdf-page-02), [X11](provenance/extracts/cross_source_evidence_20261104.md#x11).
   Documented: 1 − sqrt(2), approximately −0.41, applies to original unweighted KGE, a constant observed-mean predictor, nonzero observed mean/variance, and the paper's assigned zero correlation for the otherwise undefined constant-series correlation.
   It is neither a universal acceptability threshold nor automatically transferable to weighted or modified KGE; NSE's mean-predictor zero has a different definition. [P22 p. 1 (locator)](provenance/normalized/P22/paper.md#pdf-page-01), [P24 p. 3](provenance/normalized/P24/paper.md#pdf-page-03).

4. Which observed days are missing, and what valid-day support underlies each statistic or volume? — evidence: [O14 monthly completeness concept, FAQ blocks 34–37 (locator)](provenance/normalized/O14/page_02.md#block-0034).
   Available-day means are not automatically full-window means; the product's monthly completeness rule does not establish adequacy of every daily evaluation.

5. Do modeled and gauged discharge refer to the same outlet and contributing area? — evidence: [O14 station metadata, block 13 (locator)](provenance/normalized/O14/page_01.md#block-0013), [O09 domain area/fraction semantics, lines 60–72](provenance/normalized/O09/parameters.md).
   An area difference is evidence to investigate, not justification for an automatic proportional rescaling of the observations.

6. Are the observation day boundary, time zone and model aggregation interval established independently of the best-fitting lag? — evidence: [O14 time-reference statement, block 20 (locator)](provenance/normalized/O14/page_01.md#block-0020), [O08 FAQ Q10, line 88](provenance/normalized/O08/FAQ.md), [X14](provenance/extracts/cross_source_evidence_20261104.md#x14).
   A reference epoch alone does not define a station's observation-day interval; unexplained alignment remains Unresolved.

7. Was the evaluation period excluded from screening, tuning and model-selection decisions? — evidence: [O08 historical independence principle, block 8](provenance/normalized/O08/calibration_4.2.d.md#block-0008), [P35 screening overlap](provenance/extracts/source_cards/P35.md#evidence-from-the-inspected-article).
   Report the actual chronology rather than inferring independence from period labels; retain [X34](provenance/extracts/cross_source_evidence_20261104.md#x34) if using P35's conflicting summary claims.

8. Is the evaluation data source independent of upstream calibration, correction or product construction? — evidence: [P16 acknowledged gauge reuse, p. 15](provenance/normalized/P16/paper.md#pdf-page-15), [P16 interpretation boundary](provenance/extracts/source_cards/P16.md#implication-for-expert-reasoning).
   The GRADES/RAPID example demonstrates provenance dependence, not RVIC behavior or evidence of leakage in the current project.

9. What supports a possible-regulation judgement? — evidence: [regime §3](regime-index.md#3-regulation-recognition-report-only-no-treatment-advice).
   Report upstream relation, inventory/version, storage relative to annual flow, chronology and conditional hydrograph signatures; preserve the DOR equality ambiguity [X54](provenance/extracts/cross_source_evidence_20261104.md#x54) where used.

10. Does the simulation represent naturalized runoff while observations include regulation or other human influence? — evidence: [P34 process extensions, p. 3](provenance/normalized/P34/paper.md#pdf-page-03), [regime reporting fields](regime-index.md#33-what-to-report).
    A system mismatch limits physical attribution of peak or low-flow errors; this Skill reports the judgement and evidence without treatment advice.

11. Are remaining biases consistent with the supported climate, snow, frost and relief overlays? — evidence: [regime §2](regime-index.md#2-regime-tables), [P37 metric-specific Table 6](provenance/normalized/P37/paper.md#pdf-page-20).
    Explain the candidate pathway and contrary evidence; a regime label or sensitivity rank cannot uniquely diagnose a bias.

**Outputs / inputs to inspect (by concept, not file path)**

- Current parameter provenance and fitting/evaluation chronology. [Provenance check](parameters/README.md#provenance-check), [P35 design](provenance/extracts/source_cards/P35.md#implication-for-expert-reasoning).
- Paired discharge statistics, units, valid-day masks and contributing areas. [O14 metadata (locator)](provenance/normalized/O14/page_01.md#block-0013), [missing-day support (locator)](provenance/normalized/O14/page_02.md#block-0034).
- NSE decomposition, KGE variant/components, declared benchmark and degenerate-series convention. [P22 pp. 2/4 (locator)](provenance/normalized/P22/paper.md#pdf-page-04), [P24 pp. 2–3](provenance/normalized/P24/paper.md#pdf-page-02), [X11](provenance/extracts/cross_source_evidence_20261104.md#x11).
- Observation-day/time-zone metadata and processing history, separate from any observed lag. [X14](provenance/extracts/cross_source_evidence_20261104.md#x14).
- Data-product construction and any shared gauges, correction targets or fitting information. [P16 p. 15](provenance/normalized/P16/paper.md#pdf-page-15).
- Upstream regulation evidence and whether modeled and observed systems match. [Regime §3](regime-index.md#3-regulation-recognition-report-only-no-treatment-advice), [P34 p. 3](provenance/normalized/P34/paper.md#pdf-page-03).
- Seasonal/event/recession biases with snow, soil-water and ET context. [Regime §2](regime-index.md#2-regime-tables), [calibration and reasoning](topics/calibration-and-diagnostic-reasoning.md).

**Typical findings and what they mean**

| Observation | Candidate causes (ordered) | Discriminating evidence | Source |
|---|---|---|---|
| Mean flow is close but a scalar efficiency is poor | Inference: 1. timing/correlation error; 2. variability error; 3. remaining bias hidden by aggregation | Component scores, paired hydrographs and observation support | [P22 pp. 2/4 (locator)](provenance/normalized/P22/paper.md#pdf-page-02), [P24 p. 7](provenance/normalized/P24/paper.md#pdf-page-07) |
| A negative KGE is labelled worse than mean flow without qualification | Inference: 1. incorrect benchmark interpretation; 2. unreported KGE variant; 3. degenerate-series convention | Original/modified/weighted definition, observed moments and selected benchmark | [P24 pp. 2–3](provenance/normalized/P24/paper.md#pdf-page-02), [X11](provenance/extracts/cross_source_evidence_20261104.md#x11) |
| Volume or peak differences coincide with gaps or uncertain station support | Inference: 1. unequal valid-day/area support; 2. unknown observation-day alignment; 3. hydrological bias | Missing-day pattern, outlet/area metadata, interval and time-zone provenance | [O14 metadata (locator)](provenance/normalized/O14/page_01.md#block-0013), [completeness (locator)](provenance/normalized/O14/page_02.md#block-0034), [X14](provenance/extracts/cross_source_evidence_20261104.md#x14) |
| An external benchmark shares construction gauges with evaluation | Inference: 1. data-lineage dependence; 2. incomplete provenance documentation | Product correction/calibration sources and actual gauge overlap | [P16 p. 15](provenance/normalized/P16/paper.md#pdf-page-15) |
| Observed peaks are attenuated with altered low flows or seasonal phase | Inference: 1. possible regulation if supported upstream; 2. snow/soil/routing alternatives | Upstream dams and chronology, storage/annual volume, conditional signatures and counterevidence | [Regime §3](regime-index.md#3-regulation-recognition-report-only-no-treatment-advice), [P34 p. 3](provenance/normalized/P34/paper.md#pdf-page-03) |
| Bias persists mainly in one climate or process regime | Inference: 1. regime-dependent process/forcing mismatch; 2. support or benchmark differences | Matched metric/support plus snow, frost, ET and storage diagnostics | [Regime §2](regime-index.md#2-regime-tables), [P37 Table 6](provenance/normalized/P37/paper.md#pdf-page-20) |

**Stop conditions:** Unknown metric variant, invalid denominators, observation support or evaluation provenance prevents an unqualified performance or independence claim: "insufficient evidence, reported not concluded". [P22 checked definitions](provenance/extracts/source_cards/P22.md#equations-tables-and-definitions-checked-t3-2026-11-11), [P24/X11](provenance/extracts/cross_source_evidence_20261104.md#x11), [P16 p. 15](provenance/normalized/P16/paper.md#pdf-page-15).
Unknown station-day metadata remains X14; a best-fitting lag is not a time-zone diagnosis. [X14](provenance/extracts/cross_source_evidence_20261104.md#x14).
Possible regulation or naturalized/observed system mismatch must be supported by evidence. Discuss suitable evaluation or modeling approaches conditionally; do not change or operate the model. [Regime §3.3](regime-index.md#33-what-to-report), [P34 p. 3](provenance/normalized/P34/paper.md#pdf-page-03).
Return the evidence and applicability limits to the configured evaluation owner; if unavailable, return the report to the user. [Diagnostic output](diagnostic-output.md).
