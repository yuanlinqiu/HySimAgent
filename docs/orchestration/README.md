# Running a basin model

[Configure a task](#request-and-data-registry) · [Execute or resume](#plan-execute-and-recover) · [Use a GRDC station](#normal-simulation-at-a-grdc-station) · [Check resources](#resources-and-storage)

Use [run_task.py](../../scripts/orchestration/run_task.py) for a single MERIT reach (COMID) with registered local inputs and a 0.1° grid. The task prepares inputs, runs MetSim, VIC and RVIC, and analyzes the results. [Single-station calibration](#calibration) is optional.

- **Starting from a station or coordinates?** [Review the reach and native outlet](WORKBENCH.md) and bind observations if needed.
- **Starting from local MERIT partitions?** [Assemble the basin inputs](INPUT_PREPARATION.md) before running the task. Both tools use local data and perform no downloads.

After routing preparation, a standard simulation can prepare VIC parameters and meteorology in parallel. Calibration has separate concurrency settings for candidates. See the [modeling guide](../../MODELING.md) for workflow limits.

## Request and data registry

The [request schema](../../config/tasks/request.schema.json), [engineering example](../../config/tasks/request.example.json) and [calibration draft](../../config/tasks/calibration.draft.json) define structure. `--validate` checks dates, data, grid, environments and cross-field conditions. `--draft simulate|calibrate` only creates a JSON draft whose nulls must be filled; it does not interpret natural language.

Copy [registry.example.json](../../config/tasks/registry.example.json) and register:

| Item | Registration |
| --- | --- |
| Preprocessing | Routing, parameter and meteorology INI profiles |
| Parameters and model | Shared `vicglobal_root`, VIC executable and model templates |
| Python | Five independent interpreters belonging to this checkout |
| Normal GRDC simulation | Request `station` and the GRDC INI under the selected parent basin; no daily observations required |
| Calibration | Calibration INI and `calibration_python`; GRDC calibration also requires its GRDC INI |

Retain all three preprocessing profiles and five environments even with forcing reuse; the plan skips unnecessary meteorology stages. Set fixed `data_versions.routing/vicglobal/merit_dem` plus `era5land`, or separate `mswep/mswx`. Reused forcing needs a forcing version; GRDC tasks also need `grdc`. Routing/VICGlobal versions must match their INI `source.version`; other versions identify fixed source snapshots, never `latest` or `unknown`. Register same-version, same-grid native MERIT Hydro direction and official `upa`.

Meteorology can use [hourly ERA5-Land](../../preprocessing/met_forcing_prep/configs/era5land_target.ini), [daily ERA5-Land](../../preprocessing/met_forcing_prep/configs/era5land_daily_target.ini), or [MSWEP/MSWX](../../preprocessing/met_forcing_prep/configs/mswep_mswx_target.ini). Daily ERA5-Land requires `temporal_mode=daily`, `precipitation_mode=daily_total`, full forcing years and 90-day history, without an additional accumulated endpoint. Outputs retain `mm day-1` precipitation and `prec_multiplier_to_mm_day=1`. Changing sources requires a new task/version. MSWEP/MSWX uses `dataset=mswep_mswx` and the [combined daily contract](../../preprocessing/met_forcing_prep/README.md#25-mswep-precipitation-and-mswx-temperaturewind).

Request/registry paths resolve from their respective JSON files, preprocessing/calibration paths from their INIs, and normal simulation paths from the repository root. Set referenced environment variables before launch. With [local storage registration](../configuration/basins.md#local-storage-registration), omitted `output_root` defaults to `results_dir/<task_id>`. The runner preserves source INIs and writes per-attempt case/output/domain/period/upstream values with absolute paths for numerical CLIs.

VICGlobal references matching regional originals in a shared root, without full copies. Complete upstream geometry, selected reach, native direction/area, DEM and weather must be explicit. Checks cover coordinates/order, masks, effective areas, source cells, units, UTC/leap rules, hourly final endpoints or daily statistical attributes/coverage. Necessary native-topology/array assertions remain active during builds.

### Configuration inspection

The [configuration catalog](../../config/tasks/catalog.json) identifies request, registry, preparation and station JSONs, preprocessing INIs and run snapshots, including parsers/path bases/check commands. `.venv/runtime.*.local.json` files are handoff records; the task runner consumes its explicit registry.

```bash
.venv/rvic/bin/python -B scripts/orchestration/run_task.py --request /path/to/request.local.json --inspect
.venv/rvic/bin/python -B scripts/orchestration/run_task.py --request /path/to/request.local.json --inspect --section paths
```

Default inspection returns `overview` and `references`. Optional sections are `paths` (resolved inputs/programs/templates/outputs and source INI/field), `defaults` (user/default resources and managed profile fields), and `workflow` (dependencies and concurrent batches). Overview includes identity, VIC parent and discharge target, simulation/weather periods, forcing mode, checks, versions and fingerprint mode; references give the original request, registry, selected profiles and schema.

Inspection reuses normalization but does not enumerate all planned sources, create a task directory, launch models or return execution confirmation. It still checks existing configuration/environment conditions and custom-station selection/observation requirements. `inspected` is not full validation or model preflight. Problems return `blocked`, issues and exit 2. Sections identify their checking scope, and `next_action.argv` gives the full validation command. Only `--result-out` writes a new, non-overwriting summary.

Saved normalized requests refer to original input through `provenance.request` and must not be resubmitted as editable requests. Read old tasks with `--status`. Inspection does not rewrite state, acceptance or evidence. Request/registry/preparation/station JSON reject duplicate keys, NaN, Infinity and numeric overflow.

## Check policy

Ordinary simulations default to `execution_policy.checks=inputs_once`. Modules check inputs/current arrays during construction, and the actual simulation performs one preflight. Successful module exit plus required products enables handoff and fixed analysis. Continuous execution does not independently repeat preprocessing inventory/validation, reread all outputs or recalculate every upstream full hash.

New forcing is checked by MetSim while computing/writing, without a second handoff scan. Simulation stages are `forcing -> vic -> parameters -> convolution -> analysis`; a separate result-validation stage is not inserted. Full checking remains available when explicitly required. Reports summarize status, timings, logs and paths. Investigate a reported anomaly at its exact basin/stage rather than rerunning unrelated checks.

## Period contract

Engineering simulations explicitly set warmup and evaluation to null and cover at least two days. Evaluation tasks declare periods and at least one complete calendar year of warmup. Calibration/validation periods must not overlap, are covered by the evaluation interval, and follow warmup. These rules never silently shorten a requested period or add years.

Generating forcing requires complete forcing calendar years plus the 90 days before the first year's 1 January. This meteorological history is not hydrological warmup or evidence of equilibrium. Hourly accumulated precipitation also needs the endpoint after the last forcing year.

An explicit observation configuration enables [evaluation metrics and plots](../results-analysis.md):

```json
"analysis": {
  "evaluation_config": "../analysis/my_station.local.json"
}
```

The path is relative to the request. Periods stay within the declared evaluation interval and exclude warmup. One evaluation report is reused at handoff rather than scoring twice. Existing completed results can be postprocessed without another model run.

## Plan, execute and recover

Run these commands separately, reviewing each response before the next action:

```bash
PY=.venv/rvic/bin/python
ENTRY=scripts/orchestration/run_task.py
$PY -B $ENTRY --draft simulate --plan-out /path/to/new-draft.json
$PY -B $ENTRY --request /path/to/request.json --validate
$PY -B $ENTRY --request /path/to/request.json --plan-out /path/to/new-plan.json
# Use the returned digest after reviewing the plan; the new task directory must not exist.
$PY -B $ENTRY --request /path/to/request.json --execute --confirm REQUEST_DIGEST
# Alternatively, detach a new task while keeping the execution host available.
$PY -B $ENTRY --request /path/to/request.json --execute --background --confirm REQUEST_DIGEST
$PY -B $ENTRY --status /path/to/exact/task
# Generate/refresh the overview only when this existing task is not running.
$PY -B $ENTRY --report /path/to/exact/task
$PY -B $ENTRY --resume /path/to/exact/task
# A revision needs fresh confirmation and keeps the same COMID, task_id and task directory.
$PY -B $ENTRY --resume /path/to/exact/task --request /path/to/revised.json --confirm NEW_REQUEST_DIGEST
```

Read-only actions do not create task directories; `--plan-out` never overwrites its destination. A revised request preserves previous attempts and changes the digest. `--report` does not execute models and is rejected for an active run.

`REPORT.md` and `evidence.json` aggregate execution evidence. Full checks and `inputs_once` retain their distinct scope, with module timings recorded once. State/hash/provenance snapshots do not imply an extra full rehash. Warnings do not rewrite the numerical outcome, and a recorded check is not automatically an independent validation.

Background `launched` is not completion. PID, process-start ticks and boot identity identify the actual worker. Inherited locks/process groups prevent duplicate writers; preserve the lock file. Timeout/interruption handling terminates the full process tree and retains logs. States include pending, ready, running, validating, complete, blocked, failed, interrupted and stale. Inapplicable station stages are skipped. A stage is accepted only after successful exit and required handoff evidence. Atomic state publication does not promote incomplete results.

## Dependencies and resumable stages

Normal simulation runs routing, then parameter/meteorology preparation concurrently, then forcing, simulation and analysis. A reuse-forcing request skips generation while retaining its registered inputs. Parallel branches use the same frozen configuration; the main writer publishes stage readiness. A failed branch stops its peer. Resume reuses completed matching stages and creates new attempts for failed work. Annual forcing checkpoints preserve completed years. Meteorology's own inventory/manifest/build reports provide handoff without duplicate scanning.

## Normal simulation at a GRDC station

Schema version 2 explicitly declares:

```json
"station": {"source": "grdc", "station_id": "1234567"}
```

The registry selects the parent COMID and GRDC INI. The station catalog requires a unique identity, valid WGS84 coordinates and positive reference area. Normal simulation needs no discharge observations; the generated spatial-only configuration removes temporal checks without editing the original profile.

The sequence is parent routing, GRDC spatial check/station routing, parameter/meteorology/forcing preparation, simulation and analysis. Output discharge is `GRDC_<station_id>_OUTLET`. Incorrect identity, ambiguous spatial evidence or incomplete parent coverage blocks the task. Parent source checks can be reused, while station routing retains its required checks, including RVIC unit-pulse evidence. Configuration inspection exposes the exact routing target and identities. It does not implicitly score observations, and an old parent-outlet result cannot be renamed as a station result.

## Calibration

The sequence adds GRDC spatial/temporal checks and station routing before parameters, forcing, calibration and analysis. Missing observations block calibration unless an explicitly authorized normal-simulation fallback is selected; that case records `effective_task=simulation_fallback`.

Algorithm selection follows request, then INI, then the CMA-ES default. Candidate/model-thread quotas follow the [calibration guide](../calibration/README.md#candidate-concurrency-and-vic-threads). Historical records without an algorithm remain tied to their original code/environment; current selection belongs in a new explicit task. Validation data do not select parameters. Candidates share forcing while each executes its own warmup.

Completion requires calibration's best result, complete best-parameter full simulation and successful independent acceptance. Custom stations enter through the shared backend with accepted outlet/observation bindings.

## Fingerprints and configuration evidence

Request revisions, accepted state and resource budgets are recorded. Resume fingerprints include versions/configuration/code, the RVIC native extension, Conda metadata and upstream identities. Full SHA checking and `inputs_once` metadata checking retain their distinct scopes.

`configuration_evidence` and its SHA link the actual MetSim configuration/years, VIC global file and timing, generated/reused RVIC parameters and convolution input file list. Small configuration files are hashed. Completed-stage receipts appear in state for both generated and reused forcing; calibration's `best_simulation` carries the same evidence. Missing evidence remains unknown rather than inferred.

Each attempt writes `configuration_attempt.json` before launching. Failed attempts refer to `attempted_configuration`. Previous annual forcing records remain in `forcing.json`.

### Source checksums

Small sources receive SHA-256; sources larger than 4 MiB normally use size/mtime evidence. Optional `cached-sha256` uses schema-version-1 `source_checksums.json` with lowercase 64-character hashes and paths relative to that manifest; a draft is available as `source_checksums.draft.json`.

Only sources needed by the current stage are checked against the cache's path, size and mtime. Unchanged metadata with changed content is outside metadata-only detection. For a required fresh hash, build a new cache or preserve/move the old cache before regenerating it. Do not turn a targeted task into an unrelated global rescan.

## Resources and storage

Default task resources are one thread, 5 GiB minimum free space, a 604800-second task wall-clock budget, 20 GiB task output, 5 GiB per file, 64 MiB per log, 4 GiB memory and 100 GiB archive allowance. The 86400-second command timeout is only a fallback for debugging without an overall task budget. Checks normally run every second, with a maximum interval of ten seconds. Size settings use binary units.

Parallel preprocessing shares the overall memory/time budget rather than doubling it. OpenMP/model threads remain bounded; candidate concurrency has its own explicit grouping. RSS accounting includes children and may conservatively sum shared pages; sampled limits can briefly overshoot and are not an absolute allocation guarantee. The operating system enforces the per-file limit.

The task's absolute wall-clock deadline starts at first submission and persists on resume. Active execution excludes downtime for reporting, but downtime does not extend that deadline. Exceeding a limit marks failure, kills the process tree and preserves outputs. Calibration does not treat a resource-limit failure as a penalized candidate and keep searching. Outer limits can tighten inner limits to the strict remaining allowance.

Completed immutable outputs can reuse cached sizes but still count against every relevant budget. Active files are rescanned and resume rebuilds the size ledger. `archive_root` applies to calibration task archival; an archive failure is not acceptance. Preserve the actual state when archiving precedes incomplete independent checks.

### GIS environment isolation

Routing children clear inherited `PROJ_DATA`, `PROJ_LIB` and `GDAL_DATA`, resolve their actual interpreter prefix (including relocated symlinks), and use that prefix's PROJ database. SQLite integrity/metadata checks validate the project database. Failure blocks the stage; the runner does not fall back to global GIS data or install a replacement silently.

## Compatibility and verification

Older requests must supply the current time policy, forcing and version fields. After changed configuration/code/inputs, validate a new task or use an explicit supported request revision with preserved attempts. Local orchestration tests may exist outside the distributed portable test set:

```bash
.venv/rvic/bin/python -B -m pytest scripts/orchestration/tests -q -p no:cacheprovider
```

That command requires the local test tree; a public clone should use its [published test guide](../../tests/README.md). Actual-model verification requires logs, frozen configurations and numerical comparison; successful tests do not establish hydrological accuracy.

`compare_simulation.py --left /path/to/completed/run --right /path/to/another/completed/run --output /path/to/new/report` compares completed ordinary simulation manifests and corresponding product types, allowing different case-name prefixes. It checks dimensions, variables, masks, units, numerical arrays and exact CSV content, excluding volatile provenance. It refuses overwrite. Numerical equivalence does not establish observation agreement.
