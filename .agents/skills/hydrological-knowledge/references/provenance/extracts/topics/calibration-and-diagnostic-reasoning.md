---
topic_id: T06
topic: calibration-and-diagnostic-reasoning
language: en
status: manual_based_draft_with_paper_routes
reviewed_on: 2026-11-05
updated_on: 2026-11-10
source_ids: [O01, O02, O08]
paper_route_ids: [P22, P23, P24, P27, P29, P36, P37, P40, P41, P43, P47]
---

# Calibration and diagnostic reasoning

Use this topic to interpret what calibration can constrain and what evidence an apparent model failure requires. Its manual-based explanations use the pinned VIC 5.1.0 FAQ/configuration documentation and an explicitly historical VIC 4.2.d calibration guide; the final section connects selected questions to reviewed paper evidence. It does not select an optimizer, change calibration settings or supply universal parameter prescriptions.

## Match the question, observed quantity and model representation

The historical guide explains that some model parameters represent effective spatial quantities or conceptual boundaries, rather than directly measurable local properties. A fitted value therefore needs interpretation at the model scale. This is the guide's rationale for calibration, not evidence that any particular parameter is identifiable. [O08 calibration rationale, lines 9–12](../../normalized/O08/calibration_4.2.d.md).

| Evaluation target | What the manual supports | Interpretation boundary |
|---|---|---|
| Streamflow at an outlet | Convert VIC runoff and baseflow to discharge through routing before comparison. | The combined land-surface and routing result is being evaluated; a mismatch does not uniquely identify a land parameter. |
| Soil moisture, ET, snow depth or coverage | Compare the corresponding model quantity with relevant field or satellite observations; streamflow routing is not inherently required. | Match spatial support, depth, time interval and variable definition; a similar name does not establish equivalence. |
| Independent evaluation period | Keep observations independent of those used to fit the parameters. | The guide's approximately half-record example is historical advice, not a prescribed split for every basin or the current experiment. |

The first-column targets and routing/evaluation principles are documented in [O08, lines 18–30](../../normalized/O08/calibration_4.2.d.md). The interpretation boundaries concerning identifiability and matching observation support are extractor synthesis; they require dataset-specific evidence before application. See [output and observation interpretation](outputs-observations-and-balance.md) for quantity and temporal support.

## Parameter meaning precedes parameter adjustment

The historical guide names `b_infilt`, `Ds`, `Ws`, `Dsmax` and soil depth as frequently adjusted quantities and requires physically realistic ranges tailored to the application area. It does not establish a universal order of sensitivity or a unique correction for a biased hydrograph. Its linked soil, snow and other-parameter calibration chapters were not acquired in this group. [O08, lines 35–57](../../normalized/O08/calibration_4.2.d.md).

Use the [spatial/parameter topic](spatial-parameters.md) to identify the documented physical quantity and baseflow parameterization. Interpret an apparent parameter effect together with the model choices: moisture layers differ from thermal nodes; frost phase change is conditional on `FROZEN_SOIL` and the cell flag; canopy resistance and root-water-access choices can alter the ET context. These are documented distinctions in [O02, lines 29–33, 63–72 and 108–110](../../normalized/O02/GlobalParam.md). They do not establish that those options were enabled in a particular experiment.

**Extractor inference:** A plausible change in runoff after altering a parameter is not, by itself, evidence that the changed parameter was the original cause of the error. The interpretation remains conditional on forcing, spatial representation, initialization, enabled processes and the observations used to evaluate it. Parameter identifiability and compensating errors require additional literature and experiment evidence.

## Use anomalies to discriminate explanations

| Observation or question | Documented starting point | Evidence needed before a stronger conclusion |
|---|---|---|
| Temperature or energy iteration fails | The FAQ lists input problems, timestep choices and equation instability as possible causes. | Input plausibility and units, the actual options, time/location of failure and the relevant temperature diagnostics. The message alone does not select a cause. |
| Simulation continues with temperature fallback | Fallback reuses the preceding temperature and can preserve already unphysical temperatures. | Examine the fallback flags and temperature trajectories. Continuing is not equivalent to physical validity. |
| Actual ET exceeds reported PET for some intervals | The FAQ defines actual ET as several evaporation/transpiration/sublimation components and explains a resistance difference that can produce this result with wet-canopy storage. | Confirm the exact PET diagnostic, time support and component definitions before declaring a violation. The explanation is not a blanket acceptance of any ET anomaly. |
| Discharge timing is poor | The historical calibration discussion says its weak routing-calibration emphasis arose from monthly large-basin applications. | Daily/peak timing needs scale-appropriate routing and upstream-process evidence; monthly guidance cannot identify the cause of daily errors. |

The documented premises are in [O08 FAQ question 7, lines 62–69; question 8, lines 72–74](../../normalized/O08/FAQ.md) and [historical routing calibration, lines 89–105](../../normalized/O08/calibration_4.2.d.md). The right-hand column is extractor reasoning, not an empirically validated diagnostic classifier. Consult [process/state interpretation](model-processes-and-states.md), [forcing](meteorological-forcing.md) and [routing](routing-interpretation.md) for the relevant evidence categories.

## Preserve conditions attached to historical suggestions

The 4.2.d guide reports routing velocity and diffusivity examples for named basins and distinguishes monthly from daily discharge needs. Its Weser example reports 1–3 m/s and 200–4000 m²/s; these are statements attributed by the manual to earlier literature. The original papers were not independently reviewed in this manual phase. Treat neither the examples nor the monthly 1.5 m/s and 800 m²/s suggestion as universal RVIC bounds or defaults. [O08, lines 89–105](../../normalized/O08/calibration_4.2.d.md).

The same page discusses vegetation/snow-band simplification, filtering dry areas and transferring coarse-grid calibration to finer cells. Its vegetation tip names Gridcells while referring to vegetation classes covering less than 1–2% of a gridcell, so the object proposed for removal is ambiguous. It also excludes questions about vegetation change. Preserve that wording uncertainty instead of silently interpreting it as a recommendation to remove vegetation tiles or grid cells. These historical passages do not authorize changes to domain area or demonstrate conserved volumes and transferable parameters. [O08 historical tips, lines 74–84](../../normalized/O08/calibration_4.2.d.md). Wording handling: [IR04](../cross_source_evidence_20261104.md#ir04).

MOCOM-UA is described as a method commonly used by the laboratory that wrote the guide. This is historical practice, not a comparison showing that algorithm to be preferable for the current application. No optimizer choice or computational budget follows from it. [O08 methods, lines 60–69](../../normalized/O08/calibration_4.2.d.md).

## Documentation conflicts limit dependent advice

- The global parameter tables say runoff steps per day should be at least model steps per day, whereas FAQ question 10 states the opposite ordering through the snow/model counts. Keep the conflict visible; do not propose a repaired inequality or a numerical stability threshold. [O02 timing table, lines 31–33](../../normalized/O02/GlobalParam.md); [O08 FAQ, lines 80–86](../../normalized/O08/FAQ.md). [X18](../cross_source_evidence_20261104.md#x18).
- A version label or software check does not establish scientific adequacy. The testing page distinguishes unit/system tests from science tests, but its introductory count disagrees with its list and one release-test description is dated August 2016. It is not evidence that all relevant tests ran or passed. [O01 testing, lines 15–32](../../normalized/O01/Testing.md).
- Source versions and driver-specific changes matter. For example, the 5.1.0 release history reports a change in interlayer drainage treatment and separately describes CESM coupling-unit changes. Neither is a diagnosis of a particular basin error. [O01 release notes, lines 73–95](../../normalized/O01/ReleaseNotes.md).

## Selected paper evidence and remaining questions

Use the [diagnostic synthesis](../paper_synthesis_20261109.md#paper-diagnostics) for conditional explanations, then the source cards for study design and original pages. These routes provide partial answers without turning one signature into a deterministic adjustment.

| Question | Existing evidence to follow | What remains conditional |
|---|---|---|
| Did a forcing replacement alter the apparent parameter requirement? | [P47](../source_cards/P47.md), PDF pp. 14 and 18; [forcing/compensation synthesis](../paper_synthesis_20261109.md#paper-forcing). | VIC 4.0.7 experiments with historical datasets and monthly evaluation support investigating compensation, not an automatic recalibration or physical-change conclusion. |
| Why does a parameter matter in one climate or metric but not another? | [P37's mechanism explanation](../source_cards/P37.md#p37-evaporation-mechanisms) and the [sensitivity/scale synthesis](../paper_synthesis_20261109.md#paper-parameters). | Reference-simulation sensitivity is not independent observational identifiability; retain model, candidate-space and metric differences under [X28](../cross_source_evidence_20261104.md#x28). |
| Which signatures or additional observations help discriminate causes? | [P29](../source_cards/P29.md) organizes balance, partitioning and timing diagnostics; [P40](../source_cards/P40.md) and [P41](../source_cards/P41.md) provide cross-variable examples. | P29 tests a different model family; observational support, changed parameter freedom and target reuse limit attribution. Preserve [X29](../cross_source_evidence_20261104.md#x29) and [X35](../cross_source_evidence_20261104.md#x35). |
| How should a fit score, transfer or spin-up claim be qualified? | [P22](../source_cards/P22.md), [P23](../source_cards/P23.md), [P24](../source_cards/P24.md) for metric meaning; [P36](../source_cards/P36.md)/[P43](../source_cards/P43.md) for scale; [P27](../source_cards/P27.md) for state convergence. | Metric variant, degenerate-series convention ([X11](../cross_source_evidence_20261104.md#x11)), climate/period coverage and state dependence matter. Historical input requirements are not universal spin-up durations ([X15](../cross_source_evidence_20261104.md#x15)). |

Still to establish for a selected application: which observations discriminate its competing causes, whether its evaluation is independent in time and data provenance, and which parameter/scale/convergence claims hold for its configuration. No universal parameter list, optimizer choice, tolerance or final decision-rule package follows from these routes.
