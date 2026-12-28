---
source_id: P12
source_type: peer_reviewed_paper
doi: 10.1002/2016JC012323
language: en
review_status: pilot_core_reviewed_format_approved
candidate_rule_ids: []
---

# Hamman et al. (2017): routing expertise source card

## Bibliographic record and context

Hamman, J., Nijssen, B., Roberts, A., Craig, A., Maslowski, W., and Osinski, R. (2017). *The coastal streamflow flux in the Regional Arctic System Model*. Journal of Geophysical Research: Oceans, 122, 1683–1701. [DOI](https://doi.org/10.1002/2016JC012323). [Source index](../../index.md#p12).

Context: RVIC within RASM 1.0 over the pan-Arctic domain. This is not a VIC 5.1.0 input specification. The research question concerns routing and coastal freshwater coupling.

## Core findings, methods and limitations

| Source-supported point | Exact evidence |
|---|---|
| RVIC separates response-function preprocessing from convolution; response functions can be conservatively remapped between grids | §2.2–2.2.3; PDF pp. 5–7; Figure 3 |
| The experiment selects velocity and diffusivity using normalized monthly hydrograph shape; its objective intentionally separates timing from annual-volume bias | §2.3; PDF pp. 7–8; Figure 4 |
| Selected values are 0.6 m s^-1 and 3000 m^2 s^-1, specific to this experiment | §2.2.4–2.3; PDF pp. 7–8 |
| Remaining timing errors can reflect snowmelt or upstream process errors; routing does not explicitly represent reservoirs, withdrawals, ice jams or overbank flow | §4.1 and §5.2; PDF pp. 11, 15–16 |
| The daily product was not extensively validated at the daily scale | §5.3, item 2; PDF p. 16 |

## Extractor inference

Separate volume-accounting checks from timing diagnosis. Check forcing, snow processes and regulation before attributing all timing errors to routing parameters. Transfer to a particular basin remains conditional on its hydrological processes, regulation and evaluation scale; the paper's calibrated parameters are not universal defaults.

## Reading and conversion status

- Read the [verified companion](../../normalized/P12_Hamman_2017/verified_core.md) before the [Source record (full text omitted)](../../normalized/P12_Hamman_2017/paper.md).
- All 19 pages have text and image counterparts with physical and printed page mapping. All layouts were screened; the routing core, key equations and tables received focused visual review.
- The historical review checked Eqs. 3–4, parameter units and Tables 1–2. The public notes explain the scope and flag the bias signs and RMSE multiplier in Table 2; consult the publication for station-specific values.
- Equations (2) and (5) have unresolved source-notation issues. They are excluded from executable equation distillation pending reconciliation with foundational routing literature and consistent mathematical definitions.
- No claim of complete line-by-line scientific review, independent reproduction, or confirmation of all ocean/ice results is made.

## Batch status update (2026-11-04)

The user approved the pilot normalization/extraction format. This approval does not resolve scientific uncertainties or approve operational rules. Equations 2 and 5 remain quarantined; no numerical routing validation is inferred.

## Integrated collection review — 2026-11-09

**Core · Routing, river networks and spatial support · expert_knowledge**. RVIC-related routing interpretation with unresolved equation issues retained.

The recorded findings and historical review limits are summarized above. This collection-level reassessment is not a new full-text review. [Unified source index](index.md) · [Paper synthesis](../paper_synthesis_20261109.md).
