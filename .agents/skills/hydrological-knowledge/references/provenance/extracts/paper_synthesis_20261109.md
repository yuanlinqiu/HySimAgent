# Integrated paper evidence for VIC expert reasoning

Updated 2026-11-10. This draft integrates the original and newly searched papers in the [single source-card index](source_cards/index.md). It complements the [six knowledge topics](topics/index.md), which now route their questions to selected paper evidence while retaining the provenance of their manual-based explanations. The forcing topic also incorporates MSWEP/MSWX documentation and P48/P52 product context. It is a knowledge synthesis, not an operational Skill or approved rule package.

**Evidence boundary:** 52 trace records comprise 29 core, 20 supporting, one reserve and two withdrawn papers. The reviewers had access to 49 mainline papers and one reserve PDF at the time of this synthesis. See the [source guide](../index.md) for the material available here. P52 has been read and retained as supporting. Reading scopes are nine main-text reviews, 27 targeted-body reviews and 14 earlier targeted reviews. P10 is a scanned article read visually, with anchored notes. These counts do not imply exhaustive formula, appendix or supplement verification. Withdrawn P19/P30 are not active acquisition gaps or scientific evidence.

<a id="paper-processes"></a>

## 1. Processes and structural boundaries

[P02](source_cards/P02.md) provides the historical VIC process foundation; [P27](source_cards/P27.md) provides state-dependent spin-up context. Neither licenses a universal modern configuration or spin-up duration. Distinguish experiments in VIC from experiments in other land models within a multi-model paper.

[P34, PDF pp. 3, 10, 13](source_cards/P34.md) explicitly implements human-water-use and regulation extensions. **Extractor inference:** disagreement between a naturalized simulation and regulated observations may reflect different represented systems, not merely an inadequate soil parameter set. This motivates checking process scope; it does not prescribe adding a new module.

[P03, PDF pp. 2–7](source_cards/P03.md) demonstrates why reasonable total soil storage can coexist with a dry upper layer and biased evaporation. Thin-layer structure, vertical moisture exchange, roots and vegetation seasonality have distinct roles. Baseflow parameters also change in the comparison, limiting attribution to one mechanism. The site-specific root/depth sensitivity is not a universal ranking.

[P06, PDF pp. 11–12](source_cards/P06.md) shows that adding frozen-soil effects can improve one basin's flow score while worsening another's existing peak bias. [P07, PDF pp. 6–7](source_cards/P07.md) addresses a different comparison: subgrid versus uniform frost. Its reduced spring peak does not contradict P06's frozen-versus-unfrozen result. [P08](source_cards/P08.md) adds forest-canopy and ground-snow interactions with maritime/boreal differences; inconsistent temperature bounds, interception values and variable labels are quarantined under [X31](cross_source_evidence_20261104.md#x31).

[P31](source_cards/P31.md) is promoted from reserve to supporting because body reading establishes distinct infiltration-excess experiments. Storage-capacity heterogeneity and infiltration-rate limits must not be conflated. [P32](source_cards/P32.md) develops a groundwater branch. Opposite ET responses in P31/P32 retain their site/formulation conditions ([X33](cross_source_evidence_20261104.md#x33)), not a universal sign. [P33, PDF p. 4](source_cards/P33.md) distinguishes published infiltration-excess extensions from official VIC 4.2; this historical statement does not establish VIC 5.1.0 features.

[P33, PDF pp. 6, 9, 22–23](source_cards/P33.md) connects vegetation geometry and ET partitioning with observation support. Total ET agreement cannot independently verify every component; regional model-derived fractions are not target values for another basin. Basin P minus Q is an inference with water-balance conditions, not direct component measurement. No feature from these branches is silently attributed to the current project.

Manual connection: [processes and states](topics/model-processes-and-states.md).

<a id="paper-parameters"></a>

## 2. Parameters, sensitivity and scale

[P28](source_cards/P28.md) and [P37](source_cards/P37.md) support conditional sensitivity interpretation. P37's climate/metric-specific table is on PDF p. 20; its threshold and reference-simulation setup are on pp. 10–11. **Inference:** a sensitive response is not proof of improvement against independent observations.

For a mechanism-level explanation of contrasting evaporation sensitivities, use [P37's canopy and root-zone discussion](source_cards/P37.md#p37-evaporation-mechanisms). It connects LAI, `Rmin` and second-layer soil-water controls to vegetation and water-stress conditions; it does not prescribe a transferable parameter ranking for VIC 5.1.0.

[P38](source_cards/P38.md) provides a regional screening comparison in VIC-GL. Its candidate parameters and informativeness statistic differ from P37; the apparent disagreement in parameter counts is an applicability issue, recorded as [X28](cross_source_evidence_20261104.md#x28). Neither count is a generic calibration requirement.

[P36, PDF pp. 12, 15, 17](source_cards/P36.md) distinguishes coherent parameter fields from best local fit and documents period overlap in a patchwork benchmark. [P43](source_cards/P43.md) distinguishes spatial-resolution tests from temporal aggregation of evaluation. **Inference:** preserve the scale of inputs, parameters, routing and evaluation separately; smooth fields or aggregated scores do not establish process fidelity.

[P35](source_cards/P35.md) demonstrates both dropping weak candidates and adding parameters outside a conventional subset, conditional on monthly NSE, the candidate space and study basins. Its screening stage uses years that include subsequent validation years (PDF p. 8). **Inference:** the final period is not fully held out from parameter-selection design. Its optimization comparison follows substantial screening cost, so it does not measure an end-to-end speed-up. Inconsistent calibration/validation labels in reported summary performance are excluded under [X34](cross_source_evidence_20261104.md#x34).

[P05](source_cards/P05.md) provides historical mixed outcomes from climate-class parameter transfer and examples of forcing error. [P13](source_cards/P13.md) supplies parameter-data provenance. [P45](source_cards/P45.md) supplies recent hydroclimate/flow-regime context, with unequal model-tuning conditions retained. None establishes a universally transferable parameter set.

Manual connection: [spatial parameters](topics/spatial-parameters.md) and [diagnostic reasoning](topics/calibration-and-diagnostic-reasoning.md).

<a id="paper-routing"></a>

## 3. Routing, topology and spatial support

[P10, PDF pp. 3–7, 12–13](source_cards/P10.md) establishes causal linear response and separate grid/river transport assumptions. Constant effective transport parameters and inverse response estimates have limits in extreme, dry, snow-affected or regulated conditions. Source issues are quarantined under [X32](cross_source_evidence_20261104.md#x32); completed coupled VIC simulations are future work in that article. [P11, PDF p. 10](source_cards/P11.md) provides the explicit VIC-2L coupling: runoff plus baseflow is routed using a normalized fast response, avoiding repetition of slow storage already represented by the land model.

[P12](source_cards/P12_Hamman_2017.md) contributes RVIC interpretation subject to [X09](cross_source_evidence_20261104.md#x09). The new historical routing evidence does not resolve that numerical issue. [P16](source_cards/P16.md) uses VIC–RAPID, not RVIC; it connects grid runoff to fine reaches and acknowledges that some evaluation-gauge information enters the signature maps used for calibration/correction. Fine river geometry does not create equally fine forcing information or guarantee independent evaluation.

[P15, PDF pp. 18, 21](source_cards/P15.md) identifies multiple sources of area/connectivity discrepancies and limitations of single-direction hydrography. **Inference:** compare basin delineation, gauge metadata, diversions and connectivity before assigning an area mismatch to one error source. Published global-area statistics are not automatic project acceptance thresholds.

Terrain (P14), hydrography (P15) and naturalized discharge (P16) are different evidence layers, not independent replications of the same validation.

Manual connection: [routing interpretation](topics/routing-interpretation.md).

<a id="paper-forcing"></a>

## 4. Forcing and parameter compensation

[P47, PDF pp. 14, 18](source_cards/P47.md) documents interactions between historical forcing choices and VIC parameter estimates. **Inference:** a calibrated parameter difference may partly compensate for forcing differences; it should not automatically be interpreted as a change in physical basin properties.

[P48, PDF p. 6](source_cards/P48.md) describes discharge-informed long-term precipitation correction in MSWEP V2. **Inference:** check overlap between product-development information and the planned streamflow evaluation. No such overlap has been assessed for this project, and no data-leakage finding is made.

[P26](source_cards/P26.md) provides TR99 algorithm development and [P25](source_cards/P25.md) provides later coupled/global station evaluation. Their roles differ. P25 explains how coastal conditions weaken the temperature-range cloud proxy, why humidity error depends on aridity, and why daily agreement does not establish a correct hourly cycle. Coupling does not uniformly worsen every quantity. Sampling, precipitation provenance, snow assumptions and topography qualify the evidence; extrapolated global error maps are not direct observations at each grid.

[P09](source_cards/P09.md) identifies MetSim's software role. Historical estimator input windows are not VIC state spin-up requirements. No universal disabling of snow corrections, coastal threshold or humidity adjustment follows from these studies.

[P17](source_cards/P17.md) distinguishes ERA5's native and distributed grids, analysis/forecast contributions and land assimilation. [P18](source_cards/P18.md) describes ERA5-Land as a distinct product. Historical service coverage and known-issue lists are not current operating instructions, and global evaluation does not establish unbiased forcing in a selected basin. No universally best forcing product is identified.

Manual connection: [meteorological forcing](topics/meteorological-forcing.md).

[P52, PDF pp. 4–8 and 18](source_cards/P52.md) adds MSWX's 2022 variable/unit and time-support specification. Daily temperature extrema are not three-hourly fields; historical monthly rescaling and NRT/forecast harmonization are different operations. The Long branch is daily, and snapshot-versus-average differences can shift some NRT/Mid diurnal cycles relative to Past. Nominal grid spacing and start-hour labels do not establish identical physical support.

[P52, PDF pp. 12–17 and 20](source_cards/P52.md) reports variable- and terrain-dependent daily station errors, including exceptions to improvement. Product-to-product differences for example days demonstrate harmonization consistency, not independent observational accuracy or comprehensive forecast skill. Its MSWEP compatibility discussion remains tied to the 2022 product context, while [O17](source_cards/O17.md) supplies later version warnings. [X38](cross_source_evidence_20261104.md#x38) retains the current-release uncertainty and [X40](cross_source_evidence_20261104.md#x40) isolates printed source issues; no numerical formula is silently repaired.

<a id="paper-diagnostics"></a>

## 5. Calibration, diagnostics and evaluation

[P22](source_cards/P22.md) and [P24](source_cards/P24.md) support metric-component and benchmark interpretation. [P23, PDF p. 7](source_cards/P23.md) defines modified KGE with gamma = CV_sim/CV_obs, unlike the original standard-deviation ratio. Declare the variant and handling of degenerate series; a finite constant-flow benchmark involves a convention and does not determine arbitrary software behavior. Historical warm/different-period tests in P23 also do not guarantee correct future-climate responses.

[P29, PDF pp. 7–9, 15–16](source_cards/P29.md) organizes diagnostics around balance, vertical partitioning, timing and spatial redistribution, testing the first three in HL-DHM/SAC-SMA rather than VIC. Parameter/signature links are conditional and interacting; balance/timing improvements do not automatically repair structural partitioning errors. **Inference:** formulate competing forcing, state, structure and parameter explanations instead of turning one signature into a deterministic VIC adjustment.

[P39, PDF pp. 7–11](source_cards/P39.md) shows sensor-dependent benefit: GOES temperature improves ET in its experiment while TOVS does not yield the same benefit, and parameter equifinality remains. Its ET evaluation is a separate-variable comparison, not independent-time validation. More observations do not automatically improve all variables or identify unique parameters.

[P40, PDF pp. 4, 12–13](source_cards/P40.md) shows cross-variable trade-offs and observation-support limitations. Snow-cover fraction is not snow-water equivalent. Its printed temperature equation is excluded from numerical prescriptions under [X29](cross_source_evidence_20261104.md#x29).

[P42, PDF pp. 9, 24](source_cards/P42.md) examines spatial parameters and nested gauges, with different optimization setups between single- and multiobjective cases. **Inference:** extra observations, parameter structure and optimization choices should not be conflated when attributing improvements. Its spatial tests do not establish global ungauged transferability.

[P44, PDF pp. 8–10](source_cards/P44.md) connects modelling choices with flood/drought outcomes within a bounded experiment. P43/P44 share a Thur research lineage; P42/P46 share EVB development. Do not count these as independent broad confirmations.

[P41, PDF pp. 4–10](source_cards/P41.md) adds triple-collocation merged ET, objective-dependent sensitivity and hierarchical grid-parameter calibration in the Ganjiang basin. Its Q-only case has spatially uniform calibrated parameters, while ET and Q+ET cases have heterogeneous fields. **Inference:** the comparison does not isolate the contribution of ET information from added spatial parameter freedom. Native ET supports and triple-collocation error assumptions remain explicit; neither common-grid resampling nor merging makes the result unbiased truth.

P41's multi-year water-balance ET assessment depends on precipitation/discharge and negligible storage/exchange assumptions; its model-to-merged-ET comparison also reuses the calibration target (PDF pp. 7–8, 12–13). **Inference:** neither constitutes independent daily grid ET verification. Soil-moisture correlation and magnitude errors respond differently (pp. 13–14). A validation interval is stated, but not all displayed scores are unambiguously assigned to it; preserve this reporting limit without alleging omitted validation. P41 stays supporting. Its objective notation, Dsmax unit and LAI product identifier remain unresolved under [X35](cross_source_evidence_20261104.md#x35), and its exact VIC version is unspecified.

P20 is supporting optimizer context and P21 reserve. P19/P30 are withdrawn traces because of this Skill's focus, not because age makes their science invalid. Neither is a VIC origin paper, and this synthesis does not rely on their unread full texts.

Manual connection: [calibration and diagnostic reasoning](topics/calibration-and-diagnostic-reasoning.md) and [outputs, observations and balance](topics/outputs-observations-and-balance.md).

<a id="paper-water-balance"></a>

## 6. Water partitioning and runoff ratios

[P49, PDF pp. 2, 7](source_cards/P49.md) exposes storage and additional-water assumptions behind partition relationships. [P50, PDF pp. 2–3](source_cards/P50.md) provides catchment-observation evidence linking precipitation phase with streamflow, under explicit sampling and aggregation conditions.

**Inference:** before interpreting Q/P, establish comparable spatial/temporal support, storage changes and external fluxes. Do not replace the water balance with Q/P = 1 − E/P without justifying omitted terms. A long-term empirical relation does not determine a universal one-year runoff-ratio acceptance interval, nor does an association establish a transferable causal coefficient.

Manual connection: [outputs, observations and balance](topics/outputs-observations-and-balance.md).

<a id="paper-positioning"></a>

## 7. Manuscript positioning, separate from operational knowledge

[P01](source_cards/P01.md), [P51](source_cards/P51.md) and [P46](source_cards/P46.md) establish VIC infrastructure and automation antecedents. P46's discussion explicitly mentions coding tools including Codex (PDF p. 18). Existing automation therefore needs substantive treatment in related work.

**Proposed research question, not an established result:** does traceable, conditional expert knowledge add hydrological reasoning and diagnostic value to an agent that already has module-level execution skills? Workflow completion, scientific interpretation and independent hydrological performance should be distinguished when judging that increment.

The corpus is not a complete survey of hydrological AI agents or modelling platforms. No “first” claim or experimental A/B/C source-visibility decision follows from this review. P46's printed score units are quarantined in [X30](cross_source_evidence_20261104.md#x30); its demonstrations are not a controlled expert-Skill ablation.

## Conflict and implementation authority

Carry [the conflict register](cross_source_evidence_20261104.md) into later distillation. [X28](cross_source_evidence_20261104.md#x28)/[X33](cross_source_evidence_20261104.md#x33) retain conditional comparisons; [X29](cross_source_evidence_20261104.md#x29)/[X31](cross_source_evidence_20261104.md#x31)/[X34](cross_source_evidence_20261104.md#x34) retain internal source conflicts; [X30](cross_source_evidence_20261104.md#x30)/[X32](cross_source_evidence_20261104.md#x32) include notation issues; [X35](cross_source_evidence_20261104.md#x35) preserves P41's objective, unit and product-identity uncertainties. Preserve original statements and locators rather than silently repairing them. Affected future references must retain the IDs at the point of use.

For current configuration, interfaces, algorithms and runtime behavior, the corresponding agent module Skill and actual project-version code take precedence over disputed literature. If the module Skill and code disagree, report the difference and verify the implementation; no such verification occurred here. Code does not settle universal scientific disagreements. This authority boundary must be retained in the final Skill without reintroducing code as an active literature source.

No rule package, implementation change or final Skill has been produced. The reviewers had obtained the active papers when this synthesis was compiled; reading-depth limits and unresolved source issues remain. Further acquisition should address a substantive knowledge need rather than a target paper count.
