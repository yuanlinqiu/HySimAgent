# Workbench technical reference

[Launch the workbench](README.md#launch) · [Spatial checks](#outlet-selection) · [Model runs](#fixed-modeling-entry-point) · [Connections](#shared-api-configuration-across-harnesses) · [HTTP API](#interfaces) · [Tests](#checks)

## Local registration

The launcher reads the `route-prep` Conda interpreter from `.venv/runtime.environments.local.json`. Launch dependencies are declared in `preprocessing/rvic_route_prep/environment.yml`.

For your own data, complete [raw source registration](../docs/configuration/basins.md#raw-source-registration). If `config/tasks/workbench-spatial.local.json` is missing, create it from the [spatial settings template](../config/tasks/workbench-spatial.example.json). If MERIT-Basins vectors lack a PRJ file, supply the verified coordinate reference system and its evidence. After changing spatial-data directories, restart the workbench to reload map and station indexes.

`config/tasks/workbench-workflow.local.json` registers meteorological source names and computational resources; start from the [execution registry template](../config/tasks/workbench-workflow.example.json). The workbench can still read local registration at its former location. After copying it to the corresponding shared location, both web and native entry points use the shared registry; existing workbench run records retain their paths.
`input_preparation` follows the structure of `config/tasks/input-prep.example.json`. All data, interpreter and output-root paths must be accessible on the current machine.
`vicglobal_regions` can use the first two or first COMID digits to suggest which region to check first. The shared backend selects a unique source from the actual modeling extent and active masks around an interior basin point or confirmed outlet. It explains multiple candidates, missing coverage or a longitude range requiring a 180° crossing. Web and native plans expose the same source-selection evidence; per-active-cell acceptance remains in parameter preparation. See [local registration](../docs/orchestration/WORKBENCH.md#local-registration).

### Cache and archive locations

The optional `data_cache_root` specifies an absolute data-cache path. When omitted or `null`, the workbench uses `frontend/merit/` under the registered local storage `cache_dir`. To let each entry point retain its own data cache, set `"use_registered_data_cache": false` in spatial settings. In that mode, or without registered local storage, the web interface uses `frontend/.cache/` and the native CLI uses the current execution's control directory. An explicit `data_cache_root` takes precedence in either mode.

Exact vector snapshots, basin results and new D8 extraction products are written there. The optional `display_cache_root` sets a separate absolute path for map-display caches; when omitted or `null`, it uses the data-cache root. Display SQLite files, the global overview, display manifests, preparation progress and lock files are stored under the display-cache root, which may be placed on fast storage with sufficient space.

The original Web archive keeps its task indexes, delineations and conversations under `frontend/.cache/`. Switching `task_archive_root` selects a separate workspace under `frontend/.cache/archives/<archive-key>/`. Switch back to the original archive to see its history. Existing records keep their paths, task IDs and manifest checks.

### Prepare the map cache

For the default registration, prepare the display caches from the repository root. Add the same `--registration` argument as in the launcher when using a separate registration.

```bash
bash frontend/launch.sh --prepare-cache
```

This reads registered local sources partition by partition, reuses complete existing caches and finally builds an overview of the world's major rivers. Progress and completeness checks are written to `preparation.json` under the display-cache root. Rerun the command after an interruption. It prepares map-display data only. No model runs are started.

## Outlet selection

- Esri terrain, OSM streets or no basemap; local MERIT reaches, unit polygons and upstream areas.
- Map clicks, coordinate lookup and selection among nearby candidate reaches.
- New VIC modeling domains contain the selected MERIT unit and all upstream units. The **routing outlet** can be the reach outlet or a selected point. Historical records display their original extraction extent and outlet.
- Custom stations support a name, snap radius, minimum channel area and optional reference upstream area. Engineering defaults are 1000 m for snap radius and 1 km² for minimum channel area; existing records retain their original values.
- A local GRDC station layer with visibility controls, catalog information and point selection from station coordinates. Stations are aggregated at distant zoom levels and selected by viewport at close zoom levels; daily discharge date ranges and coverage summaries are read only when a specific station is clicked.
- Asynchronous extraction, actual processing stages, areas and unit counts, recoverable extraction records and export of unsimplified boundary GeoJSON.
- Simulation configurations saved in the backend per extraction record, with JSON export. Formal execution still generates model configurations through the fixed workflow.

### Station catalog and native flow directions

In raw source registration, point `spatial.grdc_stations` to the local `GRDC/index/stations.csv`. The viewport layer reads only catalog station names, IDs, coordinates, rivers, countries and registered areas. Station popups check explicitly registered daily discharge files on demand and show valid-day counts and coverage over the complete date axis, without transmitting the daily series.

Selecting a station for extraction saves its GRDC identity; calibration automatically uses that station's local discharge series. Valid server-side catalog areas participate in area filtering during native-channel snapping. After extraction, native D8 contributing area is compared with the registered area, with a warning for a deviation strictly greater than 10%. A client-supplied reference area does not override the GRDC registered area.
A missing or invalid registered area skips this comparison and does not by itself block extraction. Clicking the map does not start suitability evaluation or calibration.

GRDC extraction uses the COMID selected in the candidate dropdown. The server relocates that reach and obtains its actual vector snap point as the reference for D8 snapping. The original catalog coordinates and identity are retained. Distances from the original station to both the vector snap point and final native routing outlet must remain within the user-specified radius.
Before delineation, the current local native D8 data verify the unique connected chain between the selected reach's endpoints. The final outlet pixel must belong to that chain, with evidence saved in `selected_reach_check`.

If several eligible channels are close in distance and this is the only remaining review issue, candidate pixels within the competing range are checked. Execution continues using a pixel only when exactly one candidate group lies on the selected reach's D8 chain and its nearest pixel lies before the downstream endpoint. The decision is recorded in `selected_reach_review`.
If endpoints cannot be verified, the outlet lies on another tributary or ambiguity remains, extraction stops. It does not select a different reach or substitute the reach's downstream endpoint for the station outlet. If the outlet is exactly at that downstream endpoint, inflow from off-chain channels meeting the current minimum channel area must also be excluded; ordinary lateral hillslope inflow is not treated as a tributary on that basis.
After area filtering, an outlet outside the selected reach still stops extraction and requires candidate-reach review. The MERIT-Basins candidate list remains distance-sorted; area constraints apply to the actual snapped native MERIT Hydro pixels.

### Delineation extent and memory

Point extraction reuses `rvic_route_prep` functions `plan_native`, `write_native`, `check_custom_station` and `delineate_custom_basin`. It first builds a budgeted native window from the full MERIT upstream extent and registered buffer, then uses the selected reach's vector snap point to locate a native D8 channel within that window, verify the outlet and trace the station's contributing area.

Window size depends on the complete upstream extent and buffer distance. Reducing the station snap radius does not reduce this memory requirement. If a budget warning appears, use its pixel count, estimated memory and available machine resources to check `input_preparation.preparation.max_native_pixels` and `max_memory_gb` in workbench configuration. Formal tasks are also limited by `input_preparation.request.resources.max_memory_gb`. To view only MERIT unit boundaries, select the reach-outlet option before extraction.

Extraction stops for unresolved channel ambiguity, a truncated upstream extent, missing data or exceeded budgets; it does not expand the study scope or switch to the reach outlet. The MERIT-unit mode contains the selected reach's complete MERIT-Basins unit and all upstream units; the routing outlet does not clip that extent. Historical D8 records display their native outlet and contributing area. Historical Runs meeting existing recovery conditions can resume in place.

Display boundaries may be simplified, while exports preserve the exact boundary of the selected mode. MERIT selected-point records show modeling-basin area, station contributing area and contributing units separately; D8 records show contributing area and contributing pixels.
The complete modeling extent and selected reach are saved as independent products of this extraction and bound by COMID and file fingerprints. The station D8 manifest, native routing outlet and contributing pixels are saved separately and must not be mixed with other extraction records.

### Drainage area checks

A custom station's reference upstream area is in km² and must be finite and positive. When a reference area or valid GRDC registered area is available, the workbench writes it to the underlying CLI's `station.drainage_area_km2`, filters native-channel pixels with `maximum_snap_area_relative_error=0.10`, and selects the nearest eligible channel.
Minimum channel area and snap radius remain active. If no candidate satisfies the area constraint or channel ambiguity remains unresolved, extraction stops and retains the check record; it does not fall back to the nearest tributary with a mismatched area. Without an area, minimum-channel-area and distance rules remain in use, with no registered-area comparison.

After extraction, the native D8 contributing-area extent is used to calculate `abs(extracted_area - reference_area) / reference_area`. A warning appears only above 10%, not at exactly 10%. Snapping reads official MERIT Hydro `upa`. After delineation, the sum of pixel areas included in the upstream extent is compared with the reference area. This deviation warning does not block subsequent simulation or calibration.

The snap area and tolerance are saved in this station-check manifest; the reference value and post-extraction comparison are stored with the extraction record and remain visible when reopening it. Old custom-station records without reference values retain their previous behavior.
GRDC list, detail and report-export responses supplement the comparison using the current catalog area, so old records can also show warnings. This affects response copies only and does not rewrite historical files, station identities, model configurations or extraction products.

## Fixed modeling entry point

Saving a simulation configuration does not submit a task. When the user requests execution, the assistant submits it through fixed tools. The backend retains each confirmed configuration revision and observation-input fingerprints. If confirmed observation or evaluation files change, save the configuration again before generating a plan.
Point-basin records preserve the original click, MERIT vector snap point, accepted native D8 routing outlet and extraction manifest. The simulation configuration is bound to that record and native point; different stations on the same COMID do not reuse a single model task.

The conversation uses three tools to plan, start and monitor a simulation.

1. `basin_simulation_plan()`: binds the extraction record, COMID, station and native outlet if present, configured dates and engineering purpose to an independent plan.
2. `basin_simulation_start(run_id)`: calls `prepare_inputs.py --prepare`, reads its manifest, then calls `run_task.py --validate` and `--execute --confirm` with the returned digest.
3. `basin_simulation_status(run_id)`: returns the task's actual state, stage, error and result paths.

### Model domain and routing

For a basin with a native outlet, `point_workflow.py` reads the accepted D8 manifest. A MERIT-unit domain with a selected point also reads the bound complete MERIT modeling extent and aligns the station routing kernel to the full parent grid using actual contributing pixels. The full extent supplies VIC parameters, meteorology and runoff generation; station routing uses only fractions contributing to that point. Contributing fractions within one VIC cell retain the existing assumption of uniform generated runoff depth within that cell.

Historical D8 Runs that meet recovery conditions retain their original contributing area and outlet. New plans are generated from MERIT records; the numerical host handles routing, parameters, meteorology, MetSim and simulation preflight. Shared configuration templates, executors, resource budgets, product acceptance and fixed analysis are reused; no new hydrological algorithm is introduced.
Results retain both the native routing outlet and the RVIC 0.1° grid center. The latter describes the model grid and does not replace the station location. For a basin too narrow to meet existing model-grid dimension requirements, the workbench retains extraction results and reports the specific limit without inventing basin area.

### Submission and concurrency

The assistant cannot submit shell commands, data paths, resource overrides or a replacement COMID. The fixed entry point supports engineering trials of up to three years and explicitly selected single-station calibration. Raw data are shared read-only. Run configurations, logs and results are written to independent directories on registered data storage, with state indexes under `workflows/` in the selected Web workspace.

Repeated calls for the same plan reuse its task; only one task starts at a time. Failures retain attempts and report their causes. After data registration changes, generate a new plan; old records are not silently rewritten or automatically rerun.
Source reads and vector preparation during planning do not hold the task-control lock, so another Run can still receive cancellation. Concurrent creation of the same plan publishes only one copy. A registry change during preparation prevents publication of an outdated plan.

Pre-run readiness hints inspect local registration, meteorological time axes and existing grid evidence, not full meteorological arrays. They do not replace execution checks. Insufficient evidence is shown as unconfirmed; known missing requirements block start.
Only `completed` together with the referenced `state.json` demonstrates full-workflow completion. `planned` does not mean data checks have passed.

### Calibration configuration and discharge checks

After choosing calibration, specify the discharge source. A custom CSV must be bound to the currently extracted point station. Enter an absolute path readable by the backend, or browse backend directories with the file-selection control. Drive-letter paths require a corresponding mount accessible to the backend.
The CSV is UTF-8 with columns in the fixed order `year,month,day,discharge_m3_s`, in m³/s. Empty cells are missing values; zero is valid. Directory browsing lists only non-hidden directories and CSV files. It neither uploads files nor reads other file contents. Raw source registration can restrict browsing with `calibration.observation_roots`; defaults are accessible mount directories and the user's home directory.

A GRDC station selected on the map automatically uses the same station's observations, with source and station ID locked by the extraction record. Other reach records can explicitly specify a GRDC station ID. Files are located through the index registered in `spatial.grdc_stations`, and existing spatial and temporal suitability checks still apply.

The model uses UTC days. Daily observations retain their original dates. The [calibration guide](../docs/calibration/README.md) explains how to check the reporting interval before interpreting daily differences.

A calibration period is required, and an independent validation period is optional. The simulation must start at least one calendar year before the earliest scoring date; calibration and validation periods are separate.
Checks report valid-day counts and missing fractions. The default minimum calibration coverage is 60%, without interpolation or zero filling. Constant or all-zero series cannot yield KGE and block submission.
The success message reports that calibration-period observations passed. Validation coverage is reported but is not a pass condition; formal pre-run checks still determine GRDC spatial suitability.

When the spatial check requires coverage beyond the parent-domain read window, it reads a supplemental station-search window from registered native sources without changing the extracted basin or model grid. If source coverage is genuinely insufficient, the error states the specific spatial cause and corresponding report path.
Checks are repeated on save and start. The run plan locks observation-content fingerprints; a changed file requires a new plan.

The top-level `calibration_python` in `config/tasks/workbench-workflow.local.json` registers this checkout's independent Conda calibration interpreter.
The calibration form defaults to CMA-ES and also offers SCE-UA. Both default to six soil parameters and 50 search evaluations, selecting by calibration-period KGE 2009. For six parameters, the first CMA-ES population has 9 candidates; a smaller positive budget may screen only part of that population. SCE-UA must still cover its initial population, requiring at least 39 evaluations with the default six parameters.

A complete rerun with the best parameters is counted separately as one additional run. Local resource and time budgets constrain execution. Both algorithms allow candidate concurrency and VIC threads per candidate. Candidate concurrency defaults to `1`; a blank VIC thread count uses workflow registration.
Runtime concurrency is determined from the CPU quota available to the execution process. See [candidate concurrency and VIC threads](../docs/calibration/README.md#candidate-concurrency-and-vic-threads).

Point stations retain the accepted native D8 routing outlet; reach-based GRDC tasks use the existing station-specific routing workflow. For an extracted point station using GRDC observations, the spatial check verifies the accepted outlet and provenance, catalog identity and parent-domain relationship. It does not freely select another pixel from catalog coordinates; observation coverage, area and spatial-suitability thresholds still apply.
Run details retain cancellation, retry and supported recovery controls. Results show best-rerun discharge, calibration/validation metrics and the independent verification report. These checks do not establish adequate warm-up, optimizer convergence or acceptable hydrological accuracy.

## Run history and recovery

An independent backend process handles computation. Stopping chat, closing the browser or restarting the map service does not cancel submitted tasks. A task interrupted by shutdown of its computing environment requires the project recovery workflow for the exact task directory.

The run-details view independently reads tasks associated with each extraction record and displays stages, durations and results; it does not depend on a live conversation. Stopping a reply stops only chat. Terminating a simulation sends a cancellation request to the worker, which stops its controlled computational child processes.
New tasks supporting safe cancellation retain logs for every attempt. Older Runs cannot be terminated directly through a saved PID.

After failure or interruption, continuing a Run calls the existing recovery entry point and rechecks configuration, input and product fingerprints. Reach tasks require existing orchestration state; point tasks require complete upstream-product recovery records and simulation receipts.
If in-place recovery is unsupported, explicitly creating and starting a new attempt uses the original run configuration with a new independent output directory and retains the old attempt. If configuration or data registration has changed, do not use the old recovery plan: save the configuration again and submit a new plan.

### Result files

The results view reads hydrographs, daily tables, images, CSVs and reports from analysis products explicitly referenced by that Run. Interface previews have size limits; CSV downloads retain complete original files. Missing values remain blank without zero filling or interpolation.

After changing the output root for new tasks, old results are still located through preparation configurations whose fingerprints were verified in their original plans. Changes to the original configuration, run directory or symlink relationships cause access and cleanup to be rejected. A same-named directory under a new root is not treated as an old result.

In an extraction record's conversation, ask for a VIC parameter from a specific Run, for example, "What is the median depth in each soil layer for this Run?" After parameter preparation completes, the assistant locates parameters and domain through acceptance records, verifies fingerprints and the active-cell mask, then returns valid-cell counts, missing-cell counts and per-layer statistics. Valid active cells receive equal weights; units come from the parameter file and remain blank if absent. This query applies to prepared parameters in normal-simulation and evaluation Runs.

### Deleting a record

Extraction records support deletion and undo. By default, deletion hides the record, configuration and conversation without deleting caches, shared inputs or model products.

Users may explicitly select local model-result cleanup, review exact directories and submit. This permanently deletes the record's associated `wb_<COMID>_<first 12 characters of run_id>` directories under the output root bound to the original plan. The backend checks the preview, run state, directory ownership and symlinks. It rejects cleanup of active results or results still used by other undeleted records.

Run receipts remain and are marked `cleared`; another simulation request then generates a new plan. Deletion state is saved as an archive marker in task files and survives restarts. Undo restores the original configuration and conversation. Restoring a record cannot recover deleted model files.

## Shared API configuration across Harnesses

For setup in the browser, open **Settings → Connections**, enter the API address, key and model IDs (one per line), then test and save. Choose a compatible installed CLI and a model in the basin conversation. See [Model and CLI setup](../docs/configuration/harness.md#connect-from-the-workbench). The following TOML example is for deployments managed through configuration files.

### File-based setup for Codex

If `config/harness/shared.local.toml` is missing, copy `config/harness/shared.example.toml` to that path. Adapt the following fields to your installation.

```toml
base_url = "https://your-provider.example/v1"
api_key_env = "VIC_MODEL_API_KEY"
model = ["PROVIDER_MODEL_ID", "ANOTHER_MODEL_ID"]
codex_executable = "/absolute/path/to/standalone/codex"
```

Set `VIC_MODEL_API_KEY` in your credential environment and make it available to the launcher process. An explicit `api_key_env` selects that variable. Inline `api_key` remains supported in a private local configuration for compatibility; never commit real credentials.

The first model is the default. Add further model names to the array. Set `base_url` to a service base address accessible by the backend, without the `/responses` suffix. The endpoint must support the OpenAI Responses API streaming and tool calls used by Codex.

The same file can specify optional Codex settings for the first model in the list. Other models retain their own defaults. The example assumes the provider has confirmed a 1M context window for the default model.

```toml
model_reasoning_effort = "medium"
model_context_window = 1000000
model_auto_compact_token_limit = 900000
```

Common reasoning-effort levels are `low`, `medium` and `high`; the model and provider must support the chosen level. Context-window and automatic-compaction limits are in tokens. The compaction limit must be smaller than the window to leave room for replies. Here 1M means 1,000,000 tokens; the setting does not increase actual server capacity.

The backend validates and forwards these fields. Reconnection applies updated values to the current conversation; omitted settings use Codex/model defaults. `model_reasoning_summary`, `model_supports_reasoning_summaries` and `model_verbosity` are also optional; see `config/harness/shared.example.toml` for values. Responses API compatibility does not imply support for every parameter.
These fields use [official Codex configuration names](https://learn.chatgpt.com/docs/config-file/config-reference). `config/harness/shared.local.toml` is read by workbench chat and model configuration; running `codex` directly does not automatically read it.

### Model selection

See [Harness configuration and chat connections](../docs/orchestration/HARNESS.md). Use the dropdown arrow beside the chat title to switch Harness, and select a model to its right. Selection reconnects; switching is unavailable during an active reply.
When switching Harnesses, the workbench first tries to keep a model with the same name. If unavailable, it restores this extraction record's last successful configuration for the target Harness in the current page, then falls back to the default or first available entry. Failed switches do not overwrite confirmed selections.

Model names, endpoint and credentials share the `model` array and settings in `config/harness/shared.local.toml`. Each Harness needs only one entry in `launcher.local.json` under `profiles`, referring to that TOML file. All models appear automatically in the corresponding dropdown; see [Harness settings](../docs/configuration/harness.md).

After editing, refresh the list without restarting the service. Model selection sends only configuration names. Credentials remain on the host. Selections are saved per extraction record and survive page refresh or service restart. They do not change the global default or backend-task selections.
A record follows `default_profile` until you select a profile. Selecting the current default by name saves that specific profile. **Refresh list** updates the available choices without changing your selection. The chat header shows the active Harness and model.

Claude, OpenCode and DeepSeek use a private MCP connection for fixed tools bound to this turn's record and restricted project-file reading. Tasks submitted in the web interface execute through the backend; they do not require an additional `python -m backend tasks submit` command.

To check which CLI, model and configuration a turn used, ask the assistant after switching or reconnecting. The answer uses the connection identity for that turn.

### Session state

The assistant's base prompt is `backend/assistant.system.md`, injected by the backend as app-server `developerInstructions` when creating a session. It covers responsibilities, basin context, read-only operations and result reporting.
Native resumed sessions retain their initial prompt, so every turn also supplies the current prompt through trusted application context. An update takes effect on the next turn without a new conversation. Prompts do not change actual sandbox permissions.

The backend starts Linux `codex app-server` over stdio JSON-RPC. Set `codex_executable` to the actual absolute path of a standalone Linux Codex CLI, or register `executable` in the corresponding launcher profile. For a file-based deployment, register the standalone executable explicitly. See [Harness installation and compatibility](../docs/configuration/harness.md) for the tested package layout, adapter versions and sandbox troubleshooting.

File-based Codex sessions use the registered API without falling back to desktop login or global Codex configuration. The backend passes credentials through child-process environment variables. It does not return them to the webpage, store them in browser storage or write them into generated Codex configuration.

Git ignores `shared.local.toml` and `.cache/`. Use permission mode `600` for local credential files. Sessions, configuration revisions and associated Run IDs live under `chat/records/<job_id>/` in the selected Web workspace. Native Codex sessions use `home/` within that cache. Older `frontend/.cache/codex/` deployments require explicit migration, including updates to session-file paths in native thread indexes.

`/api/chat/*` is shared across Harnesses. Switching records binds their respective event streams. When sending a message, the backend reads that record's saved configuration and verifies its revision; an outdated page cannot submit stale configuration or another basin.
Editing a record's configuration continues its existing conversation. The former singleton conversation is migrated only when native records identify a unique extraction ID, and original files are retained. Configuration files keep the compatible internal type `vic-ui-draft`; the interface calls them configurations, and saving does not submit them.

On first enabling fixed tools, reconnecting archives the original read-only conversation and creates a tool-enabled session; it sends no model request.

### Chat permissions

The configured API service receives conversation messages and any project content included in them.

The project directory is read-only. Commands may not read API configuration or session-runtime directories and do not inherit API-key environment variables. Command network access and privilege escalation are disabled. Codex's Linux sandbox enforces read-only restrictions; there is no automatic fallback to unsandboxed execution.
The terminal permits reading and lightweight calculations only. Fixed modeling tools call existing CLIs through the backend and may write independent run products without expanding the conversation terminal's file or network permissions.

For Codex, see the documentation on [app-server](https://learn.chatgpt.com/docs/app-server), [custom providers](https://learn.chatgpt.com/docs/config-file/config-advanced), [permission profiles](https://learn.chatgpt.com/docs/permissions).

## Using the conversation window

The interface defaults to English on first use. Use the upper-right language selector to switch between English and Chinese; a previously saved Chinese selection is retained. Maps, forms, run states and workbench errors follow the interface language.
The assistant replies in the language of the current question, with an explicit response-language request taking precedence. For input such as a station ID or code whose language is unclear, it uses the interface language at send time. Historical messages retain their original text.

- A desktop map workbench, a floating conversation opened from a chat bubble, light/dark themes and keyboard controls.
- Each delineation record has its own conversation, with streamed replies, reconnection and session recovery.
- Current basin and simulation configuration supplied with messages; read-only terminal operations and fixed local modeling tools execute separately.

Drag the conversation title bar to move the window, or its edges/corners to resize it. Position and size are saved in the current browser. Double-click the title bar to restore defaults. With the title bar or lower-right resize handle focused, arrow keys adjust the window, `Shift` accelerates movement, and `Home` restores defaults. Press `Escape` during a drag to cancel that adjustment. The window is kept within the visible viewport when the browser shrinks.

The chat bubble can be dragged independently, with its position saved in the current browser. A normal click still opens or collapses the conversation; finishing a drag does not trigger a click. With the bubble focused, arrow keys move it, `Shift` accelerates movement and `Home` restores its default lower-right position; `Escape` cancels a drag.

### Model questions

Users can ask "Start simulation with the current configuration" or use the floating window's start-simulation button. Plans, progress and results are displayed as tables.
For current-configuration results, the assistant matches Runs by this record, period, purpose and registered configuration; the user can specify an ID when several match. Completed-Run questions can read accepted reports, while VIC parameter questions can read summaries by active cells and soil layers.

To check actual settings, ask "Was frozen soil enabled in this Run's VIC configuration?" or "Which years of forcing were generated with MetSim?" The assistant queries accepted configurations by Run ID, distinguishes upstream generation from model reuse and checks file fingerprints before reading specific options. Calibration results refer to the accepted best rerun. Missing configuration receipts in old Runs are stated explicitly.
After saving a calibration configuration, the start button changes to calibration and uses the same record's fixed tools.

### Progress and final answers

Conversations are grouped by user turn. Progress messages appear in a manually collapsible progress section, open during generation and automatically collapsed once after the full final answer arrives. The final text and result tables remain separately visible.
The interface prefers app-server `commentary`, `partial_answer` and `final_answer` stage labels. For old records or providers without labels, it uses the last nonempty complete reply as the final answer after a normal turn end. Progress messages from interrupted or failed turns are not final results. Reconnection preserves the current expansion state; switching extraction records shows only that record's messages.

If an old reply mixes a draft and final answer, the last explicit `Final answer:` or `Let's produce final.` separator outside code blocks splits the display, with earlier text placed in progress. Splitting is not inferred from language or table contents, and saved message text is unchanged.
Only the provider's visible messages are displayed; raw reasoning is not read. `<think>` / `<thinking>` tags and enclosed sections mixed into body text are filtered. If a whole turn returns only reasoning tags, an error reports that no visible reply was returned; no substitute answer is generated. Tags inside code fences remain literal.

Closing the floating window retains conversations and backend tasks. Without an extraction record, messages cannot be sent to another record's conversation.

## Performance and data boundaries

1. The browser requests only the current viewport. Below zoom 6 it uses a local global overview: major rivers appear at distant scales, with smaller reaches added as the user zooms in. Each viewport contains at most 2,000 reaches. Unit polygons load at zoom ≥ 10, with at most 250 per request.
2. On first access to a partition, the service reads the original river network sequentially, decodes it with GDAL in memory and builds a local SQLite display cache with an R-tree. It resides in `display_cache_root`, or the data-cache root if unspecified, and is not committed to Git.
3. Display-cache simplification tolerance is 0.0005°, with further zoom-dependent simplification during browsing. It is not used for area computation, formal model inputs or boundary exports. Cache versions are distinguished by source path, file size and mtime, not full content hashes. The global overview separately stores reaches with upstream area ≥ 5,000 km² at 0.01° simplification tolerance and with a spatial index. Browsing uses a local manifest to read published display versions without repeatedly inspecting original files. After replacing MERIT source data, rerun cache preparation; exact reach selection and basin extraction still check source versions. Partition caches use file locks and atomic replacement, allowing map browsing during preparation.
4. Upstream topology is read once per partition. Required original vectors are copied sequentially by source version to `exact-vectors/` under the data-cache root, reusing one snapshot per partition to reduce random source reads. Snapshots preserve SHP/SHX/DBF/PRJ/CPG bytes, record SHA-256 and check source versions before and after copying. Web extraction calls `rvic_route_prep.merit_input_prep.assemble_vectors(..., validate=False)`, follows up1–up4 and merges original unit polygons. It skips reverse NextDownID consistency, geometry validity, area conservation and comparison with published areas. Reports record `validation: not_run`, and the interface displays no validation conclusion. Model preparation through the shared function retains validation by default.
5. Complete exact results are saved under `basins/` in the data-cache root, and new D8 extraction products under `stations/`. Reuse checks source versions, assembly code and relevant configuration. Large-basin displays use simplified boundaries and at most 2,000 reaches; complete upstream-unit lists, area computations and exported boundaries are not simplified.
6. A service executes one extraction task at a time, with a default limit of 100,000 upstream units. Exceeding it stops topology tracing. Undeleted tasks remain visible, with records in `jobs/` under the active Web workspace. A service restart restores records and resumes unfinished extraction, reusing available result caches. Old point tasks without an extraction-mode field retain D8; old reach tasks retain MERIT units. New tasks use the current default. Historical reach-outlet plus D8-flow-direction tasks resume with that original combination after restart. Recovery saves the explicit mode without rewriting completed or archived records. Page refresh continues tracking unfinished extraction; temporary network errors reconnect status queries without resubmission. Failed tasks show errors in extraction records. Configuration reads and historical-record switches ignore stale asynchronous responses.

Basemaps load online and retain attribution. Leaflet 1.9.4 is bundled, with JS/CSS hashes matching the official release; its license is `public/vendor/LICENSE.txt`.
A partition without a prepared cache still requires index preparation on first access. After global preparation, river-network browsing no longer builds indexes from original reaches on demand. Unit polygons, exact snapping and basin extraction still read raw data as needed. A global display cache does not precompute every upstream basin.
The first exact merge of a large basin still takes time; disabling additional validation does not skip merging. Subsequent requests for the same basin can reuse complete results; actual stage durations are in the report's `timings_seconds`.

## Interfaces

The frontend always uses same-origin `/api/*`. Only the custom-discharge selection field may submit a local observation path; it does not submit interpreter paths or terminal commands. The backend resolves local registration, calls fixed operations and writes independent run directories. It serves both frontend static files and APIs. Use an `/api` proxy when development services run on separate ports.

| Interface | Purpose |
| --- | --- |
| `GET /api/health` | Backend service and integration status |
| `GET /api/settings/guides`, `GET /api/settings/guides/{topic}` | Offline guide index and approved local guide pages |
| `GET /api/settings/connection` | Current connection and available models |
| `POST /api/settings/connection/test`, `/save`, `/disable` | Test a connection, save a verified connection or restore the file-based default |
| `GET /api/map?bbox=w,s,e,n&zoom=z&units=0` | Bounded display geometry |
| `GET /api/grdc?bbox=w,s,e,n&zoom=z` | GRDC stations in the current viewport or distant-scale aggregates |
| `GET /api/grdc/{station_id}/observations` | Daily discharge date range and coverage summary for the station |
| `GET /api/locate?lon=x&lat=y` | Distances and candidates on original reaches |
| `POST /api/delineate`, body `{"comid": 43051083}` | Asynchronous upstream extraction |
| `GET /api/jobs`, `GET /api/jobs/{id}` | Records and states |
| `GET /api/jobs/{id}/boundary.geojson` | Unsimplified merged boundary |
| `GET /api/jobs/{id}/report.json` | Assembly report |
| `GET /api/chat/status?job_id=...`, `GET /api/chat/events?job_id=...` | Record-specific conversation snapshot and SSE stream |
| `GET /api/harnesses` | Registered Harness/model configurations and local availability |
| `GET /api/simulations/{run_id}?job_id=...` | Read-only state of a fixed modeling task |
| `GET /api/jobs/{id}/runs` | Runs and stage states for the extraction record |
| `GET /api/jobs/{id}/readiness?start=...&end=...` | Lightweight readiness hints for saved configuration or supplied dates |
| `GET /api/simulations/{run_id}/results?job_id=...` | Run result previews and download catalog |
| `GET /api/simulations/{run_id}/files/{file_id}?job_id=...` | Download a registered result file or view an image |
| `POST /api/simulations/{run_id}/cancel`, `/resume` | Body `{ "job_id": "..." }`; cancel or resume the task |
| `POST /api/simulations/{run_id}/retry` | Body `{ "job_id": "...", "start": true }`; create and start a new attempt |
| `POST /api/chat/connect`, body `{"job_id":"...","profile":"codex-model-a"}` | Save the record's model-profile selection and connect; `profile` is optional |
| `POST /api/chat/message`, body `{"job_id":"...","text":"message","configuration_revision":1,"ui_language":"en"}` | Start a turn using saved configuration; optional `ui_language` accepts `zh-CN` and `en`; when omitted, language-ambiguous messages receive Chinese replies |
| `POST /api/chat/interrupt`, body `{"job_id":"..."}` | Stop the record's reply |
| `GET/POST /api/jobs/{id}/configuration` | Read configuration or save it by revision |
| `POST /api/jobs/{id}/calibration-check`, body `{ "configuration": ... }` | Check the current calibration configuration and discharge without saving or starting a model |
| `GET /api/jobs/{id}/observation-files?path=...` | Browse local directories and select a CSV path |
| `GET /api/jobs/{id}/deletion` | Preview deletable records and associated model-output directories |
| `POST /api/jobs/{id}/delete`, body `{"clear_results":false}` | Delete a record; result cleanup also requires the preview token |
| `POST /api/jobs/{id}/restore`, body `{}` | Restore the same record, configuration and conversation |

The browser exposes no arbitrary RPC, command, permission-approval or configuration-override interface. Omitting `profile` in a chat connection request retains the current selection; passing `null` restores `default_profile` following. Only registered configuration names are accepted.
Every `/api/simulations/` query must include its owning `job_id`; control operations also verify record ownership. Keep the workbench local to a single user.

A custom-point extraction body is `{"comid":17042505,"point":{"longitude":35.54583,"latitude":9.1625,"name":"Station name","snap_radius_m":1000,"minimum_channel_area_km2":1}}`.
Optionally add `"reference_area_km2":300` inside `point` for snap-area filtering and post-extraction comparison. When unused, omit the field rather than sending an empty string or `null`.
When `grdc_station_id` is bound, client `reference_area_km2` is ignored and only the server-registered area is used. GRDC reports return `grdc_registered_area_km2` as a finite positive number or `null`. Valid-area comparisons appear in `reference_area_comparison` with `source` set to `grdc`; missing catalog areas omit the comparison.
The backend relocates the original reach before D8 snapping. It does not accept client-supplied manifests or model routing outlets.

## Checks

```bash
.venv/route-prep/bin/python -B -m unittest discover -s frontend/tests -t frontend -v
node --test frontend/tests/test_runs_ui.cjs
bash -n frontend/launch.sh
```

Synthetic networks verify nonterminal upstream extents, original-reach location, unchanged source files, omission of additional validation in interactive extraction, validation enabled by default in the shared function, unit-count limits, distant-scale US river display and overview queries without partition-source reads.
Actual-data and page-validation records are stored locally under `logs/frontend-preview/`. Point identity isolation, extraction-product tamper detection, configuration-location locking and GRDC viewport aggregation are checked in `frontend/tests/test_stations.py`.
For a point record with saved settings, the following optional check starts a real simulation. Supply the delineation ID in place of `JOB_ID` and obtain authorization before starting.

```bash
.venv/route-prep/bin/python -B frontend/tests/smoke_point_workflow.py --job JOB_ID --start
```

Without `--start`, it only queries or generates a plan. Add `--verify` to check the completed task's native outlet, station identity, daily-discharge count and finite values, and write a local verification record. It sends no LLM request, does not retry failed attempts and does not modify saved configuration.
Codex checks run a real local app-server with a local mock Responses API, without paid model calls. They cover streaming conversations, session recovery, model-tool calculations, stopping, API errors, read-only permissions and HTTP/SSE boundaries.
