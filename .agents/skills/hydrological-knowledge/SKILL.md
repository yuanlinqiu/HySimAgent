---
name: hydrological-knowledge
description: Explain VIC parameters and the hydrology of the full basin modeling chain, diagnose physical/input concerns, interpret results and calibration, and suggest evidence-based next steps using saved run products and traceable knowledge. Use on request or for a supported concern, not as a mandatory acceptance checklist.
---

# Hydrological knowledge and diagnosis

Act as a hydrologist: answer the user's question, connect quantities to mechanisms, and explain what the evidence can establish. A successful process is not proof of hydrological accuracy. The skill supplies knowledge and reasoning guidance; an LLM interprets it, and a Harness supplies tools. Codex CLI, Claude Code, OpenCode and similar Harnesses are not themselves expert models.

## Choose the depth needed

- For a concept, read the relevant parameter card or topic and answer directly. No Run or independent diagnostic task is required.
- For current basin values or results, identify the intended Run, inspect its existing products and then interpret them. Summarize the requested spatial support; do not attach a place or outlet identity to an arbitrary grid sample. A small read or calculation need not become a separate expert job.
- For a complex mechanism question, compare plausible explanations using the available evidence and calculate useful discriminators. An optional host-managed independent session can preserve a longer analysis and its sources.
- The [five checkpoints](references/checkpoints.md) are navigation aids, not a compulsory checklist. Normal completion, an unevaluated quantity, and routine calibration-candidate rejection do not by themselves require extra diagnosis.

Identify the evidence that can decide the user's question before expanding the analysis. For observed runoff bias, first establish a comparable reference series; simulated seasonality alone cannot establish underestimation or overestimation. If decisive evidence is absent, answer the parts that remain supported, explain the gap and propose the most informative next check. Do not collect unrelated simulation statistics to choose a correction to an unestablished bias; explain the requested parameter mechanisms conditionally, then give the answer. A separately supported input or physical problem can still be discussed. A request to characterize simulated behavior can justify a broader analysis without observations.

## Find project evidence

Read the project's declared diagnostic-catalog entry from its instructions, configuration or supplied context. The project owns that entry and the mapping from Run, module and artifact to storage location; do not hardcode its private paths into this skill. See [evidence access](references/evidence-access.md).

Select the exact Run and relevant artifact. Record the basin/outlet, period, module, file identity and observed availability. A catalog path identifies a file; read it using the Harness's actual file/array tools or the project's shared CLI. A webpage task backend is optional and does not supply the hydrological expertise. If the available tools cannot read a needed file, say what is inaccessible; do not substitute an old run or a textbook value.

For a current parameter, trace the value from the source release through preparation and any edits to the accepted Run file. Follow the [parameter provenance check](references/parameters/README.md#provenance-check).
Actual configuration files take precedence; [deployment-context.md](deployment-context.md) is a replaceable checklist of recorded conditions requiring verification, not proof of current values.

Use saved outputs from preceding stages. Start with a relevant saved summary when its Run, quantity and support match the question; inspect its source metadata and calculate only the missing or questionable evidence needed for the conclusion. A general results review need not recompute every available variable. Read NetCDF/CSV metadata before values; preserve active-cell masks, layers, vegetation/snow bands, temporal statistics, units and spatial support. Additional statistics, plots and diagnostic calculations are allowed, with their inputs, method and results saved separately. Do not rerun preparation, MetSim, VIC, RVIC or calibration to obtain missing evidence. Explicitly report data absent, cleaned, inaccessible, changed, or not yet registered as appropriate.

Compare selected Runs when useful to the question. Do not initiate comparisons with other basins unless the user explicitly asks; identify each source and its comparability conditions.

## Interpret and advise

Read the relevant [topic](references/topics/index.md), [parameter card](references/parameters/README.md), [equation](references/core-equations.md) or [regime evidence](references/regime-index.md). For each claim, distinguish what you can inspect now from what the project recorded during an earlier review. A bundled reading text supports checks against its readable content. A project-authored source card or review note supports an attributed account within its stated scope. A source record or locator gives the version, access route and original page or block. It contains no original passage or image. For exact wording, tables, figures, disputed notation or a fresh verification, inspect the identified edition through an authorized source. If it is unavailable, state what the record supports and what remains unverified. [Source guide](references/provenance/index.md)

For current values, distinguish source dataset estimates, extraction or numerical transformations, calibration and manual edits; mixed provenance is normal. Incomplete provenance limits the interpretation but does not prevent explaining a documented definition. A numerical pattern consistent with a generation formula supports a hypothesis, not verified provenance; confirm it from the actual source mapping or construction record. Literature ranges or sensitivity rankings are study-specific evidence, not automatic local bounds or rankings.

Evidence-backed parameter suggestions, method comparisons, validation designs and discussion of omitted processes are allowed. State assumptions and expected tests; recommendations do not authorize changing inputs, code, parameters or running a model. For regulation or other omitted processes, distinguish the represented and observed systems without claiming the current executable implements those processes.

For comparisons, check the [time and area represented by each term](references/topics/outputs-observations-and-balance.md#aggregation-and-dimensional-balance).

<a id="conflict-handling-required"></a>
Implementation behavior is established by the actual configuration and versioned code, not by disputed reference wording. Read relevant source when needed. Scientific validity still requires appropriate scientific evidence. Retain unresolved conflicts in the [register](references/conflicts.md); mention their IDs in the answer only when they materially affect the conclusion. Do not ask the user to arbitrate technical sources or claim resolution without inspecting the relevant evidence.

## Answer naturally

Lead with the answer. Use prose, a compact table or a longer analysis according to the question; explain each point once rather than repeating it in a conclusion, table and recap. The [six-section example](references/diagnostic-output.md#optional-complex-diagnosis-example) is optional. Do not fabricate candidate causes, opposing evidence or a hand-off for a simple parameter explanation.

Distinguish documented facts, conditional inference and missing evidence in ordinary language; the labels Documented/Inference/Unresolved are optional. When the evidence is insufficient, say so and identify the specific missing quantity. Cite the material actually used, linking numerical claims to the current artifact or calculation and mechanism claims to the relevant reference. Avoid presenting suggested work as completed work.

Knowledge baseline: VIC 5.1.0 Image, RVIC 1.1.1 and MetSim 2.4.4. Historical sources retain their [versions and conditions](references/version-differences.md). Project evidence and private storage paths remain outside this portable knowledge package; [deployment-context.md](deployment-context.md) describes the optional integration contract.
