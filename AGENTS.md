# Repository Working Rules

Write commit subjects and bodies in English on the release branch and in the GitHub test and public repositories.

## Active Workstream

The current primary workstream is reproducible basin execution: preprocessing,
normal VIC/RVIC simulation, and fixed descriptive analysis, using local execution.
Read `MODELING.md` first. Do not rely on previous conversations or private memory.

Use [the first-run guide](docs/setup/FIRST_RUN.md) for setup and environment checks.
Project skills and example prompts are indexed in `.agents/prompts/README.md`.
Use `basin-modeling` for new basin simulations, station checks and single-station calibration.
Use `model-run-diagnostics` for status, recovery or evidence handoff for a recorded Run.
Use [hydrological-knowledge](.agents/skills/hydrological-knowledge/SKILL.md) for
sourced parameter/process interpretation, physical failure diagnosis, and
post-run/calibration/evaluation reasoning. Its
[deployment context](.agents/skills/hydrological-knowledge/deployment-context.md)
maps evidence handoffs to the existing workflows. Experts may suggest evidence-based parameters, methods and validation designs; interpretation does not execute changes.
Use saved products through config/diagnostics.json and the shared tools. Diagnostic calculations are allowed; preceding modules must not be rerun to fill gaps.
Complex independent reports use backend/expert_diagnostics.py on demand. Ordinary explanations need no independent job; normal completion and generic not-evaluated statements do not trigger one.
The six-section example is optional. Compare other basins only when explicitly requested and identify all sources.
Read only the relevant skill; these instructions supplement the existing CLIs
and do not authorize calibration,
data acquisition, production promotion, or unrelated edits.

Choose the entrypoint by the user's task:

- Shared web/native configuration, outlet review, submission and Run lookup:
  `docs/orchestration/WORKBENCH.md` and `python -m backend.run_cli`. A custom reference
  drainage area may be explicitly left blank. Use the registered data and ask the
  user to confirm the relevant spatial evidence and editable settings.
- Input assembly from local MERIT source partitions and rasters: `docs/orchestration/INPUT_PREPARATION.md`
  and `scripts/orchestration/prepare_inputs.py` (explicit COMID and registered local sources;
  generates profiles/request, then hands off to the unified task).
- Unified execution from registered local basin inputs: `docs/orchestration/README.md`
  and `scripts/orchestration/run_task.py` (single COMID, local execution;
  independent normal-simulation preprocessing runs concurrently, and calibration
  candidate concurrency is configurable).
- New-basin routing preparation: `preprocessing/rvic_route_prep/README.md`
  (MERIT-Basins boundaries/reaches and MERIT Hydro D8/upstream area).
- GRDC station suitability and station routing: `preprocessing/rvic_route_prep/GRDC.md`.
- Calibration: `docs/calibration/README.md` and
  `scripts/calibration/run_calibration.py`.
- Individual preprocessing: the relevant `preprocessing/*/README.md` and CLI.

The present execution acceptance criterion is that a basin runs reproducibly.
Single-station calibration defaults to CMA-ES and one candidate worker.
Use `candidate_workers` to configure parallel evaluations for either CMA-ES or
SCE-UA. Use accepted GRDC spatial and temporal checks or a reviewed MERIT point with the station's own daily CSV.
Custom station identity and observations remain separate from GRDC. Validation
observations do not participate in parameter selection. Additional scientific
diagnostics (P2) and spin-up experiments remain deferred until requested.
Never report hydrological accuracy or optimizer convergence from execution or
structural validation alone.

The core spatial dependencies are MERIT-Basins boundaries/reaches, MERIT Hydro
native D8 and official upstream drainage area (`upa`), and MERIT DEM. VICGlobal supplies soil/vegetation
parameters; meteorology can use ERA5-Land or MSWEP precipitation with MSWX
minimum/maximum temperature and wind. The unified task entrypoint assembles
configurations and invokes the numerical runtime for registered local inputs. The separate
input-preparation CLI assembles upstream vectors from registered local source partitions.
No entrypoint downloads data or obtains a basin from a COMID without local sources.

Keep explanatory documentation focused on the current MERIT workflow; omit
retired elevation datasets and their historical test issues.

The shared MetSim input-preparation and execution entrypoint is
`scripts/metsim/run_metsim.py`; MetSim writes final VIC forcing directly.
RVIC reads the exact VIC output file list without a converted runoff copy.
Preserve VIC input/output formats and check units at preprocessing and model I/O
boundaries. The shared VIC launcher is `scripts/workflow/vic_launcher.py`.

## Scope Control

Keep edits scoped to the task-specific entrypoint and its actual dependencies.
Normal simulation and preprocessing do not authorize calibration refactoring,
and calibration work does not authorize changes to unrelated simulation examples.

Do not make opportunistic cleanup, formatting, modernization, compatibility, or
style edits in unrelated scripts just because they are nearby or look stale.

If the user has not clearly defined a broader subject, assume unrelated scripts
are out of scope. If a requested fix appears to require editing an out-of-scope
file, explain why and ask before making that edit.

It is allowed to read other files for context. Preserve unrelated staged and
unstaged work. Do not publish, promote, or overwrite production inputs implicitly.

## Stateless Handoff

- Manage all project Python environments with Conda, including preprocessing,
  MetSim and RVIC, using separate prefixes inside this checkout under `.venv/`.
  Use `environment.yml` for dependencies and pip only to install the local
  project with `--no-deps --no-build-isolation`; do not create uv/venv environments.
  Use explicit project interpreter paths; do not reuse
  other project environments or dependency directories from old
  validation attempts. Environment specifications and local runtime profiles
  must identify these independent environments.
- Resolve required data paths and execution profiles explicitly; never guess
  credentials, interpreter locations, station identity, or missing observations.
- Read VICGlobal originals from one shared directory, identified by
  `VICGLOBAL_ROOT` and `.venv/runtime.vic-parameter-prep.local.json`. Select the
  matching regional parameter/domain pair. Basin and test directories must not
  contain another full source copy or repeat extraction of existing sources.
- For MERIT basins, inspect available routing evidence. The unified `inputs_once`
  path checks inputs within builds and at simulation startup; do not add a duplicate
  preflight process.
  Read structured status and the
  exact referenced manifest/logs after failures; do not select the newest file
  from a shared output directory.
- Preserve attempt directories. Resume only when inputs, configuration, code,
  and accepted products match their recorded fingerprints.
- Keep portable guides and templates in version control. Document the templates
  under `config/` in `docs/configuration/`. Keep script usage guides in `docs/`
  and module READMEs and Skill references alongside their code. Index guides in
  `docs/README.md` and add new files under `docs/` to the Git allowlist.
  Keep local paths/profiles out of version control. Use ignored `docs/local/`
  for research notes and reference material. Read `config/tasks/storage.local.json`
  for defaults used when a caller omits an output or cache path. The managed
  workbench uses the task archive when configured. Keep existing source data
  and run products at their recorded locations. Keep machine-specific paths
  in the ignored local registrations.
- Treat registered MSWEP/MSWX sources as read-only. Read original files in place
  and write derived products, logs, caches and temporary files outside the source
  directories.
- Report separately what was configured, validated, executed, and not evaluated.

## Standalone Examples

Do not modify unused example workflows under `scripts/` unless the user requests
maintenance of those workflows or they directly depend on the changed module.

## Validation Expectations

Validate the affected normal-simulation and preprocessing entrypoints. Static
checks do not prove runtime success. Daily precipitation units and the explicit
MetSim input factor must agree in both preflight and input preparation. Check
temperature, wind and State units before MetSim, and preserve VIC timestep totals
and the explicit kPa pressure convention at model I/O boundaries.
