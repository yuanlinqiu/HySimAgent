# Expert knowledge topics

These six topics explain mechanisms first, then observable signals, competing causes and the evidence that distinguishes them. The manual baseline is VIC 5.1.0 Image, commit 14a371a8dbee7ea834152f8ac65e2d6d54a9c30a; RVIC 1.1.1 and MetSim 2.4.4 evidence retains its own scope. Documented identifies source statements, Inference conditional reasoning, and Unresolved a missing definition or conflict. Manual line locators and physical PDF-page anchors refer to preserved reading copies. Baseline identities: [O02](../provenance/extracts/source_cards/O02.md), [O09](../provenance/extracts/source_cards/O09.md), [O11](../provenance/extracts/source_cards/O11.md).

## Select a topic by the question

| Topic | Question it supports | Main evidence routes |
|---|---|---|
| [Model processes and states](model-processes-and-states.md) | How do supply, infiltration, drainage, ET, snow and state convergence shape the response? | Core §§1–5; O02/O03/O06/O07/O21–O23; P02/P03/P06/P07/P27/P33 |
| [Spatial parameters](spatial-parameters.md) | Which area, fraction, depth or parameter origin is being interpreted? | Parameter cards; O03/O07/O09/O16/O21/O22; P13/P15/P36/P37/P43 |
| [Meteorological forcing](meteorological-forcing.md) | How do daily products and estimated six-hour meteorology affect water supply, energy and parameter compensation? | O04/O11/O12; P25/P26/P47/P50; parallel ERA5 daily and MSWEP/MSWX references |
| [Routing interpretation](routing-interpretation.md) | Is a volume or timing difference generated upstream, introduced by support, or associated with response memory? | Core §6; O05/O08/O09/O10; P10–P12/P15/P16 |
| [Outputs, observations and balance](outputs-observations-and-balance.md) | Which terms overlap, what does ε mean, and do observation support and aggregation match? | O05/O06/O08–O10/O14; P22–P24/P34/P40/P41/P49/P50 |
| [Calibration and diagnostic reasoning](calibration-and-diagnostic-reasoning.md) | What does a fit constrain, and which evidence ranks the candidate explanations? | P22/P24 metric decomposition; P28/P37 sensitivity; P47 compensation; P35/P39–P42 independence/constraints |

## Mechanisms, parameter origin and context

Read the relevant [regime](../regime-index.md) and topic, then the [core equations](../core-equations.md) or an individual [parameter card](../parameters/README.md).
Before interpreting a current value, establish whether it is an original dataset estimate, a calibrated value or a manual edit.
The [Provenance check](../parameters/README.md#provenance-check) retains that distinction and its evidence.

Topics link to source-specific [cards](../provenance/extracts/source_cards/index.md) and [paper synthesis](../provenance/extracts/paper_synthesis_20261109.md) when the question needs study conditions or exact original definitions.
O23 is a non-peer-reviewed technical document used for equations and variable definitions, as recorded in its [identity and inventory](../provenance/extracts/source_cards/O23.md#identity-version-and-evidence-package).

## Product detail is read on demand

[Data-context](../data-context/index.md) holds ECMWF accumulation/daily-statistic distinctions, CF encoding, GRDC export statistics, MERIT/VICGlobal product details and MSWEP/MSWX specifications.
[ERA5/ERA5-Land](../data-context/era5-products.md) is explicitly reference tier.
Physical forcing-error propagation and observation-support reasoning remain in the topics that use them.

## Diagnostic use and conflicts

The [checkpoints](../checkpoints.md) identify intervention points and the [diagnostic output structure](../diagnostic-output.md) defines the report.
Candidate tables are conditional evidence rankings: the accompanying state, flux or support evidence determines the order.
This is diagnostic reasoning based on [P29 pp. 5–9/15–16 (locator)](../provenance/normalized/P29/paper.md#pdf-page-05) and [P22 pp. 2–4 (locator)](../provenance/normalized/P22/paper.md#pdf-page-02), not a deterministic parameter-adjustment rule.

Current configuration, interfaces and runtime behavior belong to the relevant module Skill and actual version's code.
If those disagree, report the mismatch and retain an unverified status until the responsible workflow checks the implementation.
Code behavior does not adjudicate general scientific disagreements; their sources and conditions remain visible.
The [conflict policy and register](../provenance/extracts/cross_source_evidence_20261104.md#conflict-handling-and-implementation-authority) governs these distinctions.

## Retained review corrections

These are the existing extraction corrections, retained where the affected knowledge is used.
Their original review scope does not imply numerical model validation.
[Independent official-document review](../provenance/extracts/cross_source_evidence_20261104.md#independent-official-document-review-2026-11-05).

| Existing correction | Knowledge location |
|---|---|
| [IR01](../provenance/extracts/cross_source_evidence_20261104.md#ir01): lake ice water-equivalent volume differs from lake-snow water-equivalent depth | [Output topic scope boundary](outputs-observations-and-balance.md#conditions-versions-and-conflicts); lake modeling remains outside this package's topic scope |
| [IR02](../provenance/extracts/cross_source_evidence_20261104.md#ir02): response sums have an upper bound, not required equality | [Routing area/response weights](routing-interpretation.md#area-and-response-weights), together with X41's version conditions |
| [IR03](../provenance/extracts/cross_source_evidence_20261104.md#ir03): monthly precipitation conversion is limited to monthly means of daily means | [ECMWF precipitation meanings](../data-context/ecmwf-accumulation-and-daily-statistics.md#precipitation-accumulation-meanings) |
| [IR04](../provenance/extracts/cross_source_evidence_20261104.md#ir04): historical cell/vegetation-class wording remains ambiguous | [Calibration conditions](calibration-and-diagnostic-reasoning.md#conditions-versions-and-conflicts) |

The retained [source-topic drafts](../provenance/extracts/topics/index.md) are the unchanged synthesis provenance.
The new topics preserve conflict identifiers and source locators while consolidating directly relevant conditions.
