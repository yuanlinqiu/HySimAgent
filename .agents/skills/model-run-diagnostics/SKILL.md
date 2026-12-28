---
name: model-run-diagnostics
description: Inspect the status and outputs of a recorded VIC–RVIC task, simulation, calibration or preprocessing attempt, diagnose execution failures, and resume within the user’s authorization.
---

# Run inspection and recovery

Read [MODELING.md](../../../MODELING.md) and [AGENTS.md](../../../AGENTS.md).
Require an exact task/run directory or unambiguous recorded task identity. If it
is missing, ask for it; do not select the newest file from a shared output root.

In a managed native conversation, the terminal handoff uses the registered
`run_result` tool. It takes no arguments and reads the Run and attempt already
bound to the conversation. It records the model's read for the formal handoff.

When working independently in the CLI, use `backend.run_cli status` and `result`
for the exact Run with its registered backend, as described in the
[workbench guide](../../../docs/orchestration/WORKBENCH.md). Its independent host
handles authorized `cancel` and `resume` through the recorded Run. For terminal
user-facing handoff, follow the [result delivery guidance](../basin-modeling/references/result-delivery.md).

Use [the configuration catalog](../../../config/tasks/catalog.json) when a JSON
document's role is unclear. A saved normalized request points to its original
editable input in `provenance.request`. Inspect that original with `run_task.py
--request /absolute/request.local.json --inspect --section references` only when
configuration diagnosis is needed and its inputs remain available. Current input
inspection is separate from historical execution evidence; use `--status` below
for effective run state even when the original machine inputs are unavailable.

## Read the actual owner and state

- Unified task: read `state.json`, saved request/plan and their exact stage attempt
  references. Use `run_task.py --status /exact/task` for stored versus effective
  state and live executors. Follow receipts to the simulation's `status.json`.
- Archived simulations: follow their original `status.json`, configuration snapshot and referenced manifests/logs.
- Observation evaluation: follow `report.json.evaluation` to its exact metric and
  paired-data files. Distinguish completed analysis from each period's
  `scored/unavailable` metrics, observation coverage and day-boundary status.
- Calibration: read the exact `manifest.json`, `preflight.json`, recorded INIs,
  `trials.json`, relevant `trial.json`/logs and `optimizer_journal/`. For finalization,
  follow `best/manifest.json` and `independent_acceptance.json` when present. If a
  unified task owns it, recover through that task rather than its child optimizer.
- Preprocessing only: read that attempt's manifest and referenced build/validation
  reports using the relevant module README. Do not treat a product's existence
  or an exit-code-only log fragment as a complete acceptance record.
- Local input preparation: follow `prepare_inputs.py`'s exact `manifest.json`,
  source config and assembly/native reports. `prepared` is an input handoff,
  not a simulation. A failed/interrupted preparation is retained and rebuilt into
  a new output directory after repair; it has no in-place resume operation.
- Historical station and handoff records: follow the immutable original manifests and acceptance evidence for the exact attempt.

For a status-only request, report findings without retrying or changing state.
`--report /exact/task` regenerates derived reports for an idle unified task; it
writes `REPORT.md`/`evidence.json` but launches no model and does not change old
attempts. Do not use it to audit active tasks. Under `inputs_once`, summarize
recorded module status/timing/output paths without inventing independent validation.

## Classify before repairing

| Evidence | Next action |
| --- | --- |
| Missing interpreter, wrong import source, C extension, CDO, VIC or font | Check the exact runtime using the new-machine diagnostic; repair the specific environment |
| Missing/misaligned data, bad units, invalid source coverage or spatial support | Identify the exact input and contract; retain failure evidence and prepare a new candidate if changes are needed |
| Resource limit or timeout | Read recorded budgets and process-tree failure; change only the justified budget within authorized resources |
| Live executor, child process or lock | Observe existing work; do not delete locks or start a duplicate |
| Dead executor or interrupted machine | Use formal status/resume handling and recorded fingerprints |
| Output anomaly | Reproduce only the named basin/stage with its exact inputs before proposing a code/scientific change |

Do not loosen validity thresholds, change source profiles/forcing modes or infer
missing observations merely to clear a failed check. Ordinary run recovery does
not authorize unrelated refactoring or calibration changes.

## Resume using recorded contracts

For an authorized retry of unchanged unified inputs:

```bash
.venv/rvic/bin/python -B scripts/orchestration/run_task.py --resume /absolute/exact/task
```

Keep the original request and registry resolvable: resume uses their recorded
locations. Compare inputs, configuration, code, environments and accepted products
through the existing fingerprint mechanism. Never edit old hashes or manifests.

If a request revision is needed, validate and review it first. The unified runner
supports `--resume /exact/task --request /absolute/revised.local.json --confirm
NEW_REQUEST_DIGEST` with the same COMID, task ID and task directory; invalidated
stages create new attempts. Use this only when revising that task is intended.
Different basin/task identity or a separate experiment requires a new task.

For a managed simulation, use the original Run ID and its owning execution host. Review status and evidence before requesting an authorized resume.
Forcing annual reuse is decided by its original checkpoint and fingerprints.

For an authorized standalone calibration retry, read
[the calibration guide](../../../docs/calibration/README.md) and use:

```bash
.venv/calibration/bin/python -B scripts/calibration/run_calibration.py --resume /absolute/exact/calibration-attempt
```

This reads the original configuration recorded by the manifest; do not also pass
`--config`. Check live ownership and retain the optimizer journal, candidate
history and archive links. Changed dates, parameters, call limits, inputs, code
or environments require a new standalone calibration attempt. Do not detach or
resume an archived candidate with the normal simulation CLI. For a unified task,
use its formal request-revision/resume path and let it create invalidated attempts.
`verify_calibration.py` writes a report and is not a status probe; the runner
already verifies its best full rerun. Use the [calibration reference](../basin-modeling/references/calibration.md)
for the completion criteria and repeat verification only when requested.

Metadata-based fingerprints are not full content hashes. Do not claim detection
of a file rewrite that preserves size/mtime. Full independent audits are for a
requested diagnosis, not routine recovery.

## Close the loop

After retry, re-read the same task's effective state and exact new attempt logs.
Report the root cause supported by evidence, changed inputs/configuration, reused
versus rerun stages, exact output paths and remaining blockers. If nothing ran,
say so. Completion of the execution chain is not hydrological validation.

For a session/machine handoff use [.agents/prompts/handoff.md](../../prompts/handoff.md)
as the evidence checklist. Retain configuration, environments, source versions,
task/run paths, state/manifests/logs and the next command locally. Do not require
private memory or silently copy old absolute paths to the receiving machine.
