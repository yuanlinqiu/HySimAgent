# Local modeling CLI

This is the managed basin route in the [first-run guide](../setup/FIRST_RUN.md). Run commands in a local terminal or through an authorized assistant terminal. If the assistant lacks terminal access, run them yourself and return the JSON. Numerical modeling needs local scientific environments and data registration, not a project model API.

## Local registration

- Register local sources/snapshots using [raw source registration](../configuration/basins.md#raw-source-registration), selecting the intended `meteorology_source`.
- Copy the [workflow](../../config/tasks/workbench-workflow.example.json) and [spatial](../../config/tasks/workbench-spatial.example.json) templates to `config/tasks/workbench-workflow.local.json` and `config/tasks/workbench-spatial.local.json`. Fill interpreters, VIC executable, resources and outputs. Upstream partitions are assembled for the selected outlet.
- The default control directory, `backend/.cache/workbench`, stores revisions, confirmations, Runs and stage references. Override it through [execution registration](../../config/tasks/workbench-execution.example.json). Relative paths resolve from that registration. Workflow `output_root` should be writable and outside the checkout.
- New task output precedence is execution `task_archive_root`, workflow `output_root`, then registered `results_dir/workbench`.
- Spatial `data_cache_root` takes priority for MERIT caching. If omitted, `use_registered_data_cache` defaults to true and uses `cache_dir/frontend/merit` when registered. False retains each Web/CLI work cache. `display_cache_root` affects display caching only. See [storage](../configuration/basins.md#local-storage-registration).
- With `task_archive_root`, requirements, configurations and numerical outputs are stored by logical task ID; the control directory retains indexes/scheduling records. Existing tasks retain their original lookup/recovery paths.
- CLI precedence is explicit paths, execution-registration paths, then conventional files under `config/tasks/`. Inspect resolved `capabilities.registration`, `workflow_enabled`, interpreter checks and `registration.path_errors`. Successful command exit does not prove data registration or basin/time coverage.

From the repository root:

```bash
.venv/route-prep/bin/python -B -m backend.run_cli capabilities
.venv/route-prep/bin/python -B -m backend.run_cli --help
```

Place `--registration`, `--runtime`, `--spatial-config` and `--workflow-config` before the subcommand. Both local terminals must use the same registration/control directory.

One control directory accepts up to ten active numerical Runs in total, including `queued`, `preparing`, `validating` and `running` states. Each Run has its own lock and attempts. When capacity is full, wait before submitting another Run while preserving plan/submission credentials. Web and native entrypoints account for their registered control directories; a batch should use one consistent entrypoint/control directory. Web extraction has a separate queue and single map worker. Scripts may register multiple stations while Web review remains per station. Daily meteorology and forcing follow each Run's dependencies with separate timings; candidate parallelism uses per-Run resource settings.

`vicglobal_regions` is a lookup hint, not the final selection. Selection checks actual domain extent/active mask and matching parameter/domain axes. Readiness and plan return the same `vicglobal_selection`: region, files/fingerprints, extent and probe coordinates. Multiple matches, no coverage or antimeridian crossing require review; a new plan uses a unique accepted source. Full active-cell/profile acceptance remains in parameter construction.

## Conversations and existing-result analysis

Use [Harness chat](HARNESS.md), `python -m backend chat`, for terminal conversations. Requirements, spatial review, confirmation, submission and retrieval use `backend.run_cli`. Web uses the same modeling/diagnostic tools within saved basin records.

Register existing numerical artifacts in `config/diagnostics.json`. Shared diagnostics read them or perform analysis calculations. Optional `diagnostic_script` uses configured `script_python` and requires Linux Bubblewrap plus `prlimit`. Scripts read selected evidence at `/inputs/<short-name>` and generate declared files in the current directory. Archive scripts, fingerprints, environment, input Runs/attempts and outcomes under the analysis ID. Multi-Run comparisons live under diagnostic-root `analyses/comparisons/`; Web displays tool-issued download links.

### Per-turn telemetry

In ordinary Web or new native sessions, ask about the previous turn's tokens or Skills read. `session_telemetry` defaults to recent-turn summaries; supply a returned `turn_id` or `request_id` for detail. Missing reported usage remains unknown. Response, turn and thread totals have distinct boundaries; only usage explicitly attributable to the turn enters `tokens`.

Unbound sessions store records under control-directory `session-telemetry/<session-id>/`; standalone sessions use their runtime. Task-bound records are under task `diagnostics/telemetry/`, including usage, operations, Run and attempt links. Full experimental dialogue and paper billing are managed externally.

## Requirements, spatial review and final configuration

Both entrypoints search all MERIT reaches within 5 km of the original location, first filtering reach `uparea` against reference area with a 10% threshold. Follow `NextDownID` to determine path relationships. On one path, rank by distance first, then area deviation for equal distance; retain other eligible same-path alternatives. Ties in both values or multiple independent eligible paths require review. Native D8 verification occurs only along the selected reach. Native station snapping defaults to 5000 m, explicitly configurable within 1-5000 m.

Conflict-free GRDC catalog areas and separately registered custom areas are trusted references. Optional spatial `station_reference_areas` is an absolute local JSON path. Its `stations` list contains `name`, `longitude`, `latitude`, `area_km2` and `source`. Unregistered reference areas may assist filtering. With no area, the nearest reach is recommended but native CLI still requires user selection.

This example shows structure only; substitute actual authorized dates, COMID, coordinates or station ID:

```json
{
  "task_name": "Basin engineering trial",
  "purpose": "engineering",
  "period": {"start": "2000-01-01", "end": "2000-01-02"},
  "space": {"comid": 17048521, "extraction_mode": "merit", "outlet_mode": "reach"}
}
```

Choose `engineering` for an initial trial and `calibration` only for explicitly requested calibration. New Web/native tasks use complete MERIT upstream domains. Historical evaluation/D8 products remain readable by Run ID; executed historical Runs may resume under original fingerprint conditions. A new calculation from an old D8 record must delineate using MERIT again.

| Scenario | Configuration |
| --- | --- |
| Reach outlet | `outlet_mode=reach`, `extraction_mode=merit`; explicit COMID or nearby WGS84 coordinates |
| Independent station | `outlet_mode=point`, `extraction_mode=merit`; `longitude/latitude`, `name`, `snap_radius_m`, `minimum_channel_area_km2`; `reference_area_km2: null` explicitly leaves area blank; blank name uses the program-generated name |
| GRDC station | `outlet_mode=point`, `extraction_mode=merit`, `grdc_station_id` and name; omitted snapping settings use defaults; coordinates/area come from the catalog; known parent `comid` may also be supplied |
| Trial | `purpose=engineering`, selected basin/outlet and dates |
| Calibration | `purpose=calibration`; specify `observation_source`, `observation_path` or `grdc_station_id`, calibration/validation dates, `minimum_valid_fraction`, `max_evaluations`; both validation dates are empty strings when explicitly disabled |

After read-only inspection and authorization to write records, save `config/tasks/requirements.local.json`, initially partial if needed. Set shell variables from each returned JSON. Draft returns `draft_id`, `revision`, `draft_digest`, `missing` and `changes`. To update it, provide the same `--draft-id`, current `--revision` and complete revised JSON. `prepare` checks the recommended reach; an explicitly reviewed selection uses `--candidate-id`. Candidates/maps are local products.

```bash
.venv/route-prep/bin/python -B -m backend.run_cli draft --input config/tasks/requirements.local.json
.venv/route-prep/bin/python -B -m backend.run_cli candidates --draft-id "$draft_id" --revision "$revision"
.venv/route-prep/bin/python -B -m backend.run_cli prepare --draft-id "$draft_id" --revision "$revision" \
  --candidate-set-id "$candidate_set_id"
```

Candidate summaries show three entries by default. `show-candidates` accepts the same draft/revision/set to read all candidates/path evidence. Native spatial review may return `auto_pass` only for one eligible path, clear topology, verified reference area, and both official outlet `upa` and final station delineation area within 10% of that reference. Use `show-space --evidence-id ...` for final evidence.

For `needs_merit_review`, show candidates/maps and repeat `prepare --candidate-id` after user selection. For `outlet_review_required` or `needs_recheck`, inspect references or select another reach and recheck. Products include `merit-candidates.png` for reach selection, available `native-candidates.png` diagnostics after outlet failure, and final `spatial-review.png`. The final view has overview/detail panels with visible MERIT reaches; red marks the original location and orange the checked snap. `display_cache_root` can reuse a published river index.

For a batch spatial review, use a separate operator directory with mode `0700`. Each review covers up to five stations and reuses their draft, candidate and final maps. A station JSON array contains `station_id` and available `draft_id`, final `evidence_id` or pending `review_id`. A station without a draft needs only its ID.

```bash
.venv/route-prep/bin/python -B -m backend.batch_spatial_review --registration "$registration" --operator-dir "$operator_dir" create --input "$stations_json"
.venv/route-prep/bin/python -B -m backend.batch_spatial_review --registration "$registration" --operator-dir "$operator_dir" confirm --input "$approval_json"
```

Show `review.md` and station maps. After explicit approval, the trusted operator records original message `source`, `message_id`, `message`, approved `station_ids` and displayed `review_id`/`review_digest`. Pending reach selections need final preparation/maps and a new review version. The operator verifies message origin/selections; tools verify per-station revision/configuration/evidence digests and issue receipts. Numerical budget authorization remains separate.

Review configuration, extent and outlet. `--authorization "$user_confirmation"` records approval. For `needs_confirmation`, add `--spatial-authorization "$spatial_confirmation"`. Changes to configuration/evidence require a new revision. `plan` uses the confirmed `configuration_digest`, checks readiness, binds model/preprocessing fingerprints and saves plan/Run records. Verify dates, sources, outputs and resources before submission.

```bash
.venv/route-prep/bin/python -B -m backend.run_cli confirm --draft-id "$draft_id" --revision "$revision" \
  --draft-digest "$draft_digest" --evidence-id "$evidence_id" --evidence-digest "$evidence_digest" \
  --authorization "$user_confirmation"
.venv/route-prep/bin/python -B -m backend.run_cli plan --draft-id "$draft_id" --revision "$revision" \
  --configuration-digest "$configuration_digest"
```

### Single-station calibration options

`capabilities` lists the default six parameters, algorithms and initial population sizes. CMA-ES is default; `calibration.algorithm=sceua` selects SCE-UA. Both minimize `1-KGE_2009`. Search defaults to 50 evaluations, at most 100000; minimum budgets depend on algorithm/enabled dimensions. The full best-parameter rerun is additional.

Set `calibration.candidate_workers` (default 1) and `calibration.model_threads` (workflow setting when omitted). Runtime concurrency respects available CPU quota; `calibration.max_total_cores` can lower it. See [concurrency](../calibration/README.md#candidate-concurrency-and-vic-threads). Add `calibration.parameter_overrides` only on explicit request, for example `{"Dsmax":{"lower":0.02,"upper":20}}`. Supported parameters accept bounds/enabled state; recheck population/budget after changes.

## Independent execution, retrieval and recovery

After execution/budget authorization, run `serve` in a separate **local terminal**, keeping it alive. It consumes the control directory's submitted requests and needs the same host's data/interpreters.

```bash
.venv/route-prep/bin/python -B -m backend.run_cli serve
```

In the second terminal, use returned `receipt_id`, `plan_digest` and `run_id`. Keep a unique `submit_key`; resending the same key/plan/budget recovers the same Run. For a separately authorized total limit, add `--budget config/tasks/budget.local.json` containing actual UTC `started_utc`, `max_wall_seconds` and user `authorization`. Otherwise use confirmed `max_task_seconds`. Initial submission fixes one deadline across preparation, queueing, search, best rerun, acceptance and recovery. Other registered resource limits still apply.

```bash
.venv/route-prep/bin/python -B -m backend.run_cli submit --receipt-id "$receipt_id" \
  --plan-digest "$plan_digest" --idempotency-key "$submit_key"
.venv/route-prep/bin/python -B -m backend.run_cli status --run-id "$run_id"
.venv/route-prep/bin/python -B -m backend.run_cli result --run-id "$run_id"
```

`cancel --run-id` requests cancellation for that Run. Use `resume --run-id` only when recorded recovery, fingerprints and original budget remain valid. Where input preparation has no resume point, explicitly authorized `retry --receipt-id ... --plan-digest ... --authorization ...` creates a new plan/submission receipt while retaining attempts and the original wall-clock deadline.

`diagnose --input` accepts JSON such as `{"tool":"diagnostic_catalog","arguments":{"run_id":"RUN_ID"}}` for archived reads/calculations. After actually delivering a summary, `delivery --run-id ... --summary ...` records delivery. Read the same Run's `result`, checking `acceptance_status` and exact analysis references. Status, numerical result and delivery receipts are separate. Calibration also requires matching best rerun, independent acceptance and analysis fingerprints.

In `calibration_progress`, `search_evaluations_counted` is budgeted candidates and `current_trials` lists preparing/running trials. Counts are `completed_evaluations`, `failed_evaluations`, `interrupted_evaluations` and `running_evaluations`; `cache_hits`, `best_reruns` and `current_best_rerun` are separate. Remaining active trials become interrupted after executor exit. Missing records return `unavailable`; concurrent changes return `updating`. `updated_at` is trial/ledger time; `checked_at` is query time.

## Existing web deployments

Web and CLI share spatial extraction, readiness, model entrypoints and acceptance. Web keeps its own session/Run ownership. Launch with `--registration` or explicit `--config`/`--workflow-config`. For legacy deployment only, if no explicit/registered/shared path exists, the program may use existing `frontend/config.local.json` and `frontend/workflow.local.json`. New machines should use shared registration. Web provides maps, hydrographs and notifications; terminal users retrieve by Run ID.

Formal tests use original scientific evidence by default. For explicit review of historical answers, grading or costs, start the request with `/review-batch <batch-id> <question>`; both conversation entrypoints can then paginate that batch's published materials through `experiment_review`. The existing Chinese command remains supported as a compatibility alias.
