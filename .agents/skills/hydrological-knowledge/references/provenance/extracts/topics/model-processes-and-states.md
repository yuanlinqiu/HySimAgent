---
topic_id: T01
topic: model-processes-and-states
language: en
status: manual_based_draft_with_paper_routes
reviewed_on: 2026-11-05
updated_on: 2026-11-10
source_ids: [O02, O03, O06, O07]
paper_route_ids: [P02, P03, P06, P07, P27, P33]
---

# Model processes, compartments and state memory

Use this topic to distinguish hydrological explanations before choosing a parameter or interpreting a hydrograph. The manual-based explanations use the retained VIC 5.1.0 snapshot, commit `14a371a8dbee7ea834152f8ac65e2d6d54a9c30a`; the final section routes selected questions to separately reviewed papers. The synthesis is not a complete equation reference, a tested model configuration, or an operational run/restart procedure.

## What system is being represented?

The general land-surface formulation has independent grid cells, no non-channel lateral exchange between cells, and separate channel routing. Land-cover and elevation heterogeneity are represented by tiles and bands whose geographic arrangement is not resolved. Cell means are area-weighted summaries, so a cell-average discrepancy does not identify the responsible tile or band. [ModelOverview](../../normalized/O07/ModelOverview.md), Main Features lines 19–33, Land Cover lines 43–46, Elevation Bands lines 109–116.

This independence assumption describes the ordinary land-surface formulation. The optional lake/wetland discussion includes upstream channel inflow and variable lake area; it cannot be reduced to the same blanket statement about every configuration. Carbon cycling, if enabled, does not make vegetation phenology dynamic. [ModelOverview](../../normalized/O07/ModelOverview.md), Lake/Wetland lines 164–192, Carbon lines 200–201.

**Extractor implication:** Before interpreting error, identify the active processes and compartments. A mechanism merely appearing in a manual is not evidence that it generated the simulation. Do not infer configuration from printed example defaults.

## Separate supply, partitioning, storage and timing

| Question | Documented mechanism to consider | What the manual cannot establish |
|---|---|---|
| Is water partitioned differently between rapid runoff, ET and delayed drainage? | Variable infiltration governs upper-layer entry; root-zone layers support ET; gravity transfers water downward; bottom-layer drainage uses the baseflow formulation. [ModelOverview](../../normalized/O07/ModelOverview.md), Soil lines 60–71. | Which parameter dominates a basin's error, quantitative sensitivities, or uniqueness of a discharge-based explanation. |
| Is spring water release shifted? | Snow has surface/pack energy balance, liquid storage and outflow; canopy interception and energy exchange are separate. [SnowModelText](../../normalized/O07/SnowModelText.md), Ground Snowpack/Intercepted snow lines 18–26. | Whether the cause is precipitation, rain–snow partitioning, radiation, canopy conditions, or routing without additional observations. |
| Does relief matter? | Elevation bands distribute precipitation and temperature and may offset melt timing across elevations; vegetation fractions repeat in every band. [SnowBandsText](../../normalized/O07/SnowBandsText.md), lines 14–22. | A universal benefit from adding bands, an optimal band count, or a universally valid lapse relation. |
| Can freezing change available water? | Ice restricts infiltration/drainage, leaves some unfrozen water, changes thermal properties and exchanges latent heat. [FrozenSoilText](../../normalized/O07/FrozenSoilText.md), lines 15–21. | Attribution to freezing if the option is disabled or if only discharge is observed. |

These questions are a synthesis for diagnosis, not a causal ranking. A plausible mechanism becomes a supported explanation only when configuration, forcing and appropriate state/flux evidence agree.

## Energy and snow conditions cannot be collapsed into one switch

`FULL_ENERGY` controls whether surface temperature is obtained by balancing the energy budget or set to air temperature in the option description. `FROZEN_SOIL` controls soil water–ice phase change, and cell-level `FS_ACTIVE` must also permit it. The separate snow chapter explicitly describes snow energy-balance calculations. Therefore “water-balance mode” should not be expanded into an unsupported claim that all snow energy processes disappear. [GlobalParam](../../normalized/O02/GlobalParam.md), lines 54 and 63; [SnowModelText](../../normalized/O07/SnowModelText.md), lines 18–20. The distinction is an extractor interpretation of the separate documented controls.

Partial snow coverage is conditional. The old snow prose says snow fully covers ground, but the parameter description supports partial coverage during melt under the spatial-snow option and restores full coverage after new snowfall. Preserve both the option and seasonal condition when explaining a response. [SnowModelText](../../normalized/O07/SnowModelText.md), line 18; [Params](../../normalized/O03/Params.md), line 66.

The manual describes alternative thermal-profile methods and spatial frost. It contains differing numerical-method terminology and time-step statements in different sections. This topic extracts physical distinctions, not a solver stability rule or a minimum step count. [ModelOverview](../../normalized/O07/ModelOverview.md), lines 128–156; [GlobalParam](../../normalized/O02/GlobalParam.md), lines 63–68. Keep the thermal-method terminology issue [X27](../cross_source_evidence_20261104.md#x27) and the separate timestep-order conflict [X18](../cross_source_evidence_20261104.md#x18) attached to these limits.

## Interpret states before using a water balance

| Stored quantity | Meaning | Diagnostic implication (extractor reasoning) |
|---|---|---|
| Total soil moisture, mm | Includes ice. | Do not add ice again to total storage. Liquid/ice comparisons require consistent frost-area and tile aggregation. |
| Soil ice, mm | Frozen part of soil moisture. | Total water can persist while mobile water and infiltration differ. |
| Snow SWE and liquid stores, m | Water-equivalent snow and retained liquid quantities. | Convert units consistently before comparing with soil water in mm; do not assume that all separately listed snow variables are additive independent reservoirs. |
| Canopy water, mm; canopy snow, m | Distinct intercepted-water forms. | Check units and whether bare-soil entries are defined. |
| Snow cold content, J/m², temperatures, °C | Thermal memory. | An equal SWE does not by itself imply an equal melt response. |
| Saved energy fluxes, W/m² | Auxiliary quantities retained for exact continuation. | These are not inventory terms to add to storage. |

Direct evidence: [StateFile](../../normalized/O06/StateFile.md), state table lines 65–82. Lake total volume, where applicable, is in m³ and already includes the liquid-water equivalent of ice; lake area is in m². Specifically, `STATE_LAKE_ICE_WATER_EQUIVALENT` is an ice water-equivalent volume in m³, whereas `STATE_LAKE_ICE_SWE` is the water-equivalent depth of lake snow in m. These two state quantities are not interchangeable depths. [StateFile](../../normalized/O06/StateFile.md), Lake Information lines 130–141. The table contains suspect dimension entries, so it is not an approved array schema. [X07](../cross_source_evidence_20261104.md#x07).

## Initialization is a scientific boundary, not a filename property

Without an initial state, the manual takes initial soil moisture from parameters and other default conditions. A saved state is valid at an instant between time intervals. The hourly example crosses midnight from the last integration interval to the next start. [StateFile](../../normalized/O06/StateFile.md), lines 14–20.

**Extractor implication:** Initial and final storage comparisons must use compatible instants, compartments and units. A warm-start file preserves memory but does not prove that this memory is appropriate for the target climate, changed parameters or evaluation period. The manual does not prescribe a universal spin-up duration or convergence threshold; this remains a scientific question, separate from operational restart mechanics.

## Selected paper evidence and remaining questions

Use the relevant entry below, then follow its source card for the original pages and reading limits. The [process synthesis](../paper_synthesis_20261109.md#paper-processes) connects these studies without equating historical branches with VIC 5.1.0.

| Question | Existing evidence to follow | What remains conditional |
|---|---|---|
| Why can a frozen-soil change worsen an existing peak bias? | [P06](../source_cards/P06.md) compares frozen versus unfrozen soil; [P07](../source_cards/P07.md) compares subgrid versus uniform frost. | Different comparison objects and basins do not imply a contradiction or a universal direction of peak change. A project diagnosis still needs its enabled processes, forcing and snow/soil observations. |
| Can reasonable total storage coexist with biased evaporation? | [P03](../source_cards/P03.md) distinguishes upper-layer moisture, vertical exchange, roots and vegetation seasonality; [P02](../source_cards/P02.md) provides the historical process foundation. | Several features and baseflow parameters change in P03's comparison, so it does not isolate a universal single-parameter cause. |
| What supports initialization and branch interpretation? | [P27](../source_cards/P27.md) covers state-dependent spin-up; [P33](../source_cards/P33.md) distinguishes published extensions and historical official-model features. | Meteorological-estimator history is not land-state convergence ([X15](../cross_source_evidence_20261104.md#x15)); neither paper establishes the current project's feature set or a universal spin-up duration. |

Still unresolved by these routes: which independent observations discriminate competing causes in the selected basin; which convergence criterion is adequate for its states and evaluation period; and whether a particular elevation-band or process choice improves its results. These are application-specific evidence needs, not a claim that the paper collection is unread.

Source-specific manual coverage: [O07](../source_cards/O07.md), [O06](../source_cards/O06.md), [O03](../source_cards/O03.md). The suspect state-table dimensions remain [X07](../cross_source_evidence_20261104.md#x07); the physically supported storage meanings above do not certify an array schema. Archived source code is not an evidence source.
