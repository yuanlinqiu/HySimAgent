---
topic_id: T02
topic: spatial-parameters
language: en
status: manual_based_draft_with_paper_routes
reviewed_on: 2026-11-05
updated_on: 2026-11-10
source_ids: [O02, O03, O07, O09, O16]
paper_route_ids: [P13, P15, P36, P37, P43]
---

# Spatial support, fractions and parameter interpretation

Use this topic when reconciling basin area, interpreting parameter fields, or deciding whether a mismatch is physical or representational. VIC statements refer to the pinned 5.1.0 manual; RVIC statements use the retained 1.1.1 reference manual, not proof of the project's runtime. Provider pages describe their captured releases. No raster, parameter array or actual basin was evaluated for this synthesis.

## Ask what each fraction is a fraction of

| Quantity | Numerator / support described by the manual | What it is not |
|---|---|---|
| Domain `MASK`, parameter `run_cell` | Binary inclusion/activation of cells. | A continuous basin or land-area fraction. |
| Domain `FRAC` | Table: land fraction of cell; example: active fraction. | A resolved universal area convention; the original wording is ambiguous. |
| `Cv` | Cell area allocated to a vegetation tile. | Canopy cover within that tile or a downstream catchment fraction. |
| `FCANOPY` | Partial vegetation cover used in canopy/gap treatment. | The cell's share belonging to that vegetation tile. |
| Snow-band `AreaFract` | Cell area assigned to an elevation band. | Precipitation amount or instantaneous snow-covered fraction. |
| Snow-band `Pfactor` | In this manual, fraction of the cell's precipitation assigned to a band. | An automatically interchangeable, unconstrained multiplicative factor. |
| `root_fract` | Share of roots in a root zone. | A cell or band area share. |
| Routing contribution | Fraction of flow from upstream cells reaching a downstream point at a given lag; RVIC separately describes land fractions and areas for the domain. | A replacement for the land-cover or snow-band weighting scheme. |

Direct evidence: [Domain](../../normalized/O03/Domain.md), lines 22–24 and 44–50; [Params](../../normalized/O03/Params.md), lines 73–92, 108–112 and 151–168; [ModelOverview](../../normalized/O07/ModelOverview.md), Land Cover lines 43–54; [RVIC parameters](../../normalized/O09/parameters.md), Domain File lines 60–72; [RVIC overview](../../normalized/O09/model-overview.md), Convolution line 45.

Vegetation fractions repeat within each elevation band, while outputs average tile and band contributions by their respective areas. The manual requires normalized fraction partitions and area-weighted band elevation consistent with cell elevation. These relations describe internal subgrid representation; they do not prove that a fractional basin boundary should be multiplied into every field again. [SnowBandsText](../../normalized/O07/SnowBandsText.md), lines 18–22; [Params](../../normalized/O03/Params.md), line 17; [ModelOverview](../../normalized/O07/ModelOverview.md), lines 43–46 and 109–116. The final warning is extractor reasoning.

**Extractor question for area disagreements:** Are the two areas full cell area, land area, the local catchment, the cumulative upstream basin, or a contribution to a specific outlet? Compare equal definitions before assigning an error to the hydrograph or a parameter.

## A soil-water number needs its denominator and depth

`init_moist` is a layer water depth in mm and `depth` is layer thickness in m. `Wcr_fract` and `Wpwp_FRACT` use maximum moisture as the denominator, whereas `resid_moist` is water volume per total soil-layer volume. [Params](../../normalized/O03/Params.md), Soil Parameters lines 45–47 and 58–63.

**Dimensional inference:** If `theta` is volumetric water content and `z` is layer thickness in m, water depth is `1000 * theta * z` mm. This is not valid as a direct conversion from a fraction of maximum moisture without that maximum's definition. Nor does the phrase “approximately 70% of field capacity” make `Wcr_fract` equal to 0.7: the named fraction is of maximum moisture. This topic does not invent a porosity or maximum-storage formula absent from the reviewed table.

The same care applies to dimensional hydraulic parameters: the manual reports `Ksat` and ordinary `Dsmax` in mm/day, `bubble` in cm, soil depth in m and resistance in s/m. A common numerical range does not make them interchangeable. [Params](../../normalized/O03/Params.md), lines 38–50 and 128–140.

## Parameter labels do not uniquely identify a baseflow model

The ordinary table assigns `Ds` and `Ws` fractional thresholds, `Dsmax` maximum baseflow velocity, and `c` an exponent. The `NIJSSEN2001` option reinterprets those same input slots as `D1–D4`; the selected parameterization therefore belongs to the meaning of the parameter vector. [Params](../../normalized/O03/Params.md), lines 38–41 and 69; [GlobalParam](../../normalized/O02/GlobalParam.md), line 172.

**Extractor implication:** Do not compare a calibrated `Ds` across studies until the parameterization is identified. The manual excerpt does not establish the complete transformation or the physical/calibration bounds for `D1–D4`. Similarly, `infilt` is named a curve-shape parameter, but its example unit conflicts with its main table. Neither the example unit nor an inferred sensitivity is an approved quantitative rule. [Params](../../normalized/O03/Params.md), lines 37 and 212–216. [X19](../cross_source_evidence_20261104.md#x19).

## Terrain, hydrography and parameter products serve different roles

VICGlobal v1.6d supplies model inputs at 1/16 degree over 60°S–85°N. Its vegetation seasonality includes 2017 MODIS information and distinct hemispheric libraries. Those provenance choices matter when interpreting a different simulation period; their suitability must be tested rather than assumed. [VICGlobal](../../normalized/O16/page_01.md), lines 30–51.

MERIT DEM describes terrain elevations, whereas MERIT Hydro supplies a hydrologically adjusted elevation and flow-network attributes. Both use angular 3 arc-second grids and an EGM96 height reference; the approximately 90 m label refers to the equator. A DEM height, a hydrographically adjusted height, and HAND have different meanings. HAND's drainage definition uses an upstream-area threshold in the captured page, not a universal river-initiation law. [MERIT DEM (locator)](../../normalized/O16/page_02.md), lines 15–30 and 96–108; [MERIT Hydro (locator)](../../normalized/O16/page_03.md), lines 166–205.

MERIT-Basins has cumulative upstream area and local unit-catchment area as distinct attributes. Its main vector network uses a 25 km² channel threshold and omits smaller coastal/endorheic non-channelized areas, with a separate coastal-hillslope product. A boundary mismatch can therefore concern product scope, not only coordinate snapping. [MERIT-Basins (locator)](../../normalized/O16/page_04.md), lines 21–51 and 66–75. The diagnosis is an inference, not proof of a local mismatch.

## Unresolved metadata and physical limits

- Domain `FRAC` has land-versus-active wording; `infilt` has inconsistent units; `zone_fract` and `root_fract` names differ. Preserve uncertainty instead of creating a complete schema from examples. [Domain](../../normalized/O03/Domain.md), lines 24 and 45; [Params](../../normalized/O03/Params.md), lines 17, 37, 92 and 214. The infiltration-unit conflict is [X19](../cross_source_evidence_20261104.md#x19).
- Hydro's direction page lists signed `int8` together with positive 128, and labels `upg` differently from its later upstream-pixel-count discussion. A complete decoder or `upg` interpretation needs independent authoritative evidence; this draft does not repair it by assumption. [MERIT Hydro (locator)](../../normalized/O16/page_03.md), lines 113–163 and 184–187. [X20](../cross_source_evidence_20261104.md#x20) and [X21](../cross_source_evidence_20261104.md#x21).
- Single-downstream flow paths do not capture bifurcations; below-sea-level terrain, glaciers, intermittent basin connectivity and underground flow are among provider-stated limitations. These are plausible causes to investigate, not universal corrections. [MERIT Hydro (locator)](../../normalized/O16/page_03.md), line 39 and lines 280–322.

## Selected paper evidence and remaining questions

The [parameter and scale synthesis](../paper_synthesis_20261109.md#paper-parameters) provides the paper layer for the definitions above. Read the study conditions before carrying a parameter interpretation between products, resolutions or model versions.

| Question | Existing evidence to follow | What remains conditional |
|---|---|---|
| Why do parameter sensitivities change with climate and metric? | [P37's canopy and root-zone mechanisms](../source_cards/P37.md#p37-evaporation-mechanisms) connect LAI, minimum stomatal resistance and second-layer water availability to evaporation/runoff-ratio sensitivities. | These are VIC 4.1.2.g reference-simulation results, not observed identifiability or a fixed VIC 5.1.0 parameter subset; retain [X28](../cross_source_evidence_20261104.md#x28). |
| Does a coherent or fine parameter field prove better hydrology? | [P36](../source_cards/P36.md) distinguishes regional field coherence from local fit; [P43](../source_cards/P43.md) separates spatial-resolution effects from evaluation aggregation. | Smooth fields and aggregated scores do not establish process fidelity or transferability; study design and period overlap matter. |
| What can explain parameter-data or basin-area differences? | [P13](../source_cards/P13.md) provides parameter-data provenance; [P15](../source_cards/P15.md) discusses area/connectivity discrepancies and hydrography limitations. | Preserve P13's resolution discrepancy [X04](../cross_source_evidence_20261104.md#x04) and unit conditions [X05](../cross_source_evidence_20261104.md#x05). Global comparisons do not identify the cause of an individual gauge-area mismatch. |

Remaining questions include the selected dataset's actual spatial support, observation-supported bounds for its chosen baseflow formulation, and the effect of particular elevation-band/root-profile choices in the target basin. Existing comparative evidence does not resolve those project-specific questions.

Source detail: [O03](../source_cards/O03.md), [O16](../source_cards/O16.md), [O07](../source_cards/O07.md). Provider summary accuracy claims have not been independently validated, and no archived code or developer discussion supplies evidence for this draft.
