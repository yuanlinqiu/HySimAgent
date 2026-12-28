# Interpret VIC parameters or results

```text
Use $hydrological-knowledge, or read
.agents/skills/hydrological-knowledge/SKILL.md directly.
Read MODELING.md and the skill's deployment-context.md for project scope and owners.

Question or observed symptom: {specific mechanism, parameter or result}
Checkpoint: {after parameter preparation | physical run failure/TFALLBACK | after first run/before calibration | after calibration | validation/evaluation | retrospective question}
Exact task/run/attempt or supplied evidence: {paths | conceptual question without a run}
Basin/station and period: {identity and dates | not applicable | unknown}
Known source/configuration changes: {details | none | unknown}

Interpret the existing evidence. Verify the applicable version, driver, units,
spatial/time support and original/calibrated/manual provenance before drawing
value-specific conclusions. Report unresolved facts explicitly. Follow only
references relevant to the question, retain conflict IDs, and distinguish
Documented statements, Inference and Unresolved evidence.

Answer a conceptual question directly with its source. For a run-specific
question, name the run and its accepted evidence. For competing causes, identify the evidence that would distinguish
them. Use the optional diagnostic template when it helps explain the answer. The owning workflow handles execution, recovery,
configuration changes and calibration-value selection.
```
