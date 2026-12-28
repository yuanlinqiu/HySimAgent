# Answering hydrological questions

Adapt the answer to the task. A definition needs a clear mechanism and source; current parameter values also need a verified Run artifact; a causal diagnosis needs evidence that discriminates mechanisms. None requires a fixed set of headings.

## Rules for every report

Give the conclusion first, then its useful evidence and limits. Describe what was actually read or computed. Distinguish facts and conditional reasoning in ordinary language, and say “insufficient evidence” in the user's language where appropriate. No exact English status phrase is required.

For a simple parameter explanation, a compact row can contain the parameter, meaning, unit, current verified value and physical role. If the current file is inaccessible, explain the meaning but leave its current value unknown. Do not fill the row with an old run's statistics. Add citations to the actual data and relevant [parameter card](parameters/README.md).

Do not manufacture opposing evidence, an anomaly or a sensitivity ranking to fill a template. Missing observations are an uncertainty, not evidence against a mechanism. A historical starting value is neither a local optimum nor a rejection threshold. Parameter suggestions are hypotheses to test, not executed changes or calibrated estimates.

## Optional complex-diagnosis example

The sections below are an **optional reasoning aid** for a complex diagnosis, not required titles, order or acceptance criteria.

- **Observation:** What phenomenon is established, on which area and time support?
- **Verified configuration and inputs:** Which actual settings, data and provenance affect the question?
- **Candidate causes:** Which mechanisms are supported, contradicted or still indistinguishable? Rank only when the evidence supports an order.
- **Evidence needed to discriminate:** What existing quantities or additional calculations can separate them? Which missing products cannot be recovered without a new run?
- **Applicability conditions and conflict IDs:** Which version, time, spatial and source conditions materially limit the conclusion? Do not dump irrelevant conflict IDs.
- **Hand-off:** Optional recommended follow-up. Name an owner only if the project supplies one; never imply a rerun or change occurred.

## Complete worked example

For “explain three main parameters”, select three representative controls, such as infilt, Dsmax and layer depth, without claiming a local sensitivity ranking. Read their cards and the current parameter artifact if available. Explain infiltration partitioning, lower-layer baseflow and storage in a short table; report only the actual current statistics and their mask/layer basis. End with one relevant limitation, such as “These are uncalibrated source-derived inputs; their local performance has not been established.” Omit that limitation if it is not supported by the actual provenance.

For “why is this hydrograph late”, distinguish the forcing intervals, snow/soil release and routed response before assigning a cause. Existing outputs may support a timing comparison but fail to identify the cause; state that distinction and propose a discriminating calculation or experiment. An experiment requiring a new model run remains a recommendation, not part of this diagnostic task.

For “is this Run underestimating flow, and which parameter should change”, first check for a comparable observed or explicitly chosen reference series. If none is available, say that the bias and a preferred correction are not established. Explain the relevant mechanisms conditionally and identify the missing comparison; do not turn the question into a full audit of every simulated variable. When observations are available, distinguish the established bias from the still-uncertain cause. If the user instead requests simulated seasonal behavior, analyze the saved series and label that conclusion accordingly.

See [evidence access](evidence-access.md), [provenance](parameters/README.md#provenance-check), and [outputs and balance](topics/outputs-observations-and-balance.md).
