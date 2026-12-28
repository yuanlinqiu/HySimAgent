# Diagnose or resume a run

```text
Use $model-run-diagnostics, or read .agents/skills/model-run-diagnostics/SKILL.md directly.
Read MODELING.md and investigate this exact recorded execution.

Task/run directory: {absolute exact path}
Owner: {managed Run | unified task | calibration | preprocessing attempt | historical evidence (read only) | determine from state}
Action: {status/diagnosis only | diagnose and resume within unchanged scope}
Observed issue: {error, interrupted stage or unexpected output}
Known changes since launch: {configuration/data/code/environment changes | none | unknown}
Local evidence destination: {new local report path}

Read structured state, receipts, manifests and their exact referenced logs. Do
not select the newest file in a shared directory. Check live execution ownership
before retrying. Classify the root cause and preserve all failed attempts.

For an authorized resume, use the owning CLI and existing fingerprint rules.
Recover a unified calibration through its parent task; standalone calibration
uses run_calibration.py --resume with the exact attempt. Custom station preparation
has no in-place resume; retain failed attempts and create new affected outputs.
If repair changes configuration, code, inputs or environment, explain the required
new attempt/run or explicit request revision. Do not rewrite old hashes/manifests,
delete locks, relax data-validity checks or start duplicate child simulations.
Ask only for a genuinely unresolved change to the authorized task scope.

Report evidence for the cause, any repair, reused/rerun stages, current effective
status, exact outputs and the next action. Separate checks and actual execution
from scientific validation. For status-only, launch nothing.
```
