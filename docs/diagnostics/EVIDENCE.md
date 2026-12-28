# Hydrological experts and shared diagnostic evidence

An expert is an LLM session role that loads VIC knowledge and analyzes evidence. Codex CLI, Claude Code, OpenCode and DeepSeek Harness run sessions/tools; they are not themselves the expert model. Existing model/API bindings remain effective and are not switched automatically.

## Three responsibilities

| Component | Provides | Web dependency |
| --- | --- | --- |
| General expert capability | `hydrological-knowledge`, an LLM and Harness reading/analysis tools | None |
| Shared project layer | Run artifact catalogs, provenance checks, NetCDF/CSV reads, statistics/calculation/plots, public references and CLI | None |
| Web expert backend | Independent tasks, frozen knowledge/catalog versions, status/cancellation, call/report records | Invoked on demand; standalone Harnesses can reuse the same backend manager |

A standalone expert can discover readable project source through `expert_read(kind=source, path=index)`, with relative `prefix` filtering and `offset/max_chars` pagination. The index uses source-read permissions and excludes private configuration, Run data and symlinks. It lists names only: read a file before citing its content. It does not replace the Run artifact catalog.

Use knowledge directly for ordinary concepts, summaries/shared tools for small parameter queries, and an expert task for complex questions needing an independent report. The six-section report example is optional. Evidence-based parameter, method and experiment recommendations are allowed; a recommendation does not execute parameter/input changes or a model run.

## Registered evidence directories

The project declaration in `config/diagnostics.json` is:

```json
{"schema_version": 1, "catalog": "result/diagnostics/index.json"}
```

A Git-ignored `config/diagnostics.local.json` may override `catalog` and set `evidence_roots`/`archive_roots`. These are application configuration, not Skill text or model-supplied paths. Register explicitly referenced products; do not scan every file under these roots or select the newest directory. Global raw datasets should not be diagnostic roots; source descriptions belong in producer manifests.

```text
<catalog>/index.json
          runs/<Run ID>/<catalog-version SHA256>.json
          analyses/<Run ID>/<analysis ID>/analysis.json
                                         values.npz
                                         plot.png          # when requested
          analyses/references/<reference ID>/reference.json
```

An independent web task stores `catalogs.json`, frozen knowledge copies/manifests, `reads.jsonl`, `analyses/`, reports and execution records in its own task directory. Catalogs and analysis outputs are derived files; they do not rewrite original state, manifests or numerical data.

Each file records module, role, path, registration source, status, size/timestamp and producer fingerprint if available. Reads compute SHA-256 and check catalog version, path and producer hashes. Registering an old product does not retroactively perform the original producer's source validation.

Statuses include `available`, `available_unregistered` (saved by an older workflow without explicit registration), `missing`, `cleaned` (with a cleanup receipt), `archived` and `inaccessible`. A variable absent from the catalog was not necessarily never generated: inspect saved manifests. Report existing but unreadable files honestly.

## Standalone CLI

Use an existing project interpreter with NetCDF, NumPy and Matplotlib, from the repository root. `python` below denotes that interpreter; no frontend or LLM service is required.

```text
python -m scripts.diagnostics.cli tools
python -m scripts.diagnostics.cli register --record /absolute/path/record.json
python -m scripts.diagnostics.cli register --task-dir /absolute/path/existing-task --run-id RUN_ID
python -m scripts.diagnostics.cli call diagnostic_catalog --arguments /path/catalog-request.json
python -m scripts.diagnostics.cli call diagnostic_compute --arguments /path/compute-request.json
```

`tools` returns names, argument schemas and descriptions. Global `--project`/`--catalog` select explicit project/catalog paths; `call --version` pins the primary Run's catalog version. An explicit Run ID is mandatory; there is no newest-Run selector. `register` can index an existing task without rebuilding model files.

Catalog request:

```json
{"run_id": "RUN_ID", "module": "parameters", "limit": 40}
```

Metadata inspection:

```json
{"run_id":"RUN_ID","artifact":"ARTIFACT_ID_FROM_CATALOG","mode":"inspect"}
```

Current-parameter summary:

```json
{
  "run_id": "RUN_ID",
  "request": {
    "operation": "summary",
    "inputs": {
      "infilt": {"artifact": "PARAMETER_ARTIFACT_ID", "variable": "infilt"},
      "Dsmax": {"artifact": "PARAMETER_ARTIFACT_ID", "variable": "Dsmax"},
      "depth": {"artifact": "PARAMETER_ARTIFACT_ID", "variable": "depth"}
    }
  }
}
```

By default, `summary` computes unweighted statistics over active lat/lon cells, preserving layer/time dimensions and excluding missing values. For parameters, check `run_cell` against the domain; other spatial outputs use a matching domain. Select dimension indices or half-open ranges explicitly, for example `selection={"time":[0,31]}`. Explicit `mask="none"` is available but must not be presented as active-domain statistics.

`calculate` accepts named arrays and controlled numerical expressions such as `mean(A,axis=(1,2))`, optionally saving 1D/2D plots. Only functions listed by the tool are supported: no arbitrary Python, attribute access, scripts, processes or model launches. Supply units from verified sources; the tool does not infer dimensional consistency. `aggregate` supports month/season/year groups with explicit `sum/mean/min/max/end`, retaining group counts and the original temporal convention. An incomplete group is not a complete month. Current aggregation requires standard-date parsing; nonstandard calendars need an appropriate independent analysis tool.

A single array read is limited to 4,000,000 values; an inline small-array return to 12,000 values. Larger results are written to files. Reduce the requested window on a limit error; data are not silently truncated. Mismatched shared coordinates, time conventions or multidimensional ordering reject implicit addition. This version does not resample or shift time automatically. Statistics and plots do not rerun upstream modules.

To compare a daily NetCDF series with a CSV column, select one outlet or cell by index (for example, `selection={"outlets":0}`). The CSV needs a `date` or `time` column in the same order as the selected NetCDF records. A date alone can match a noon RVIC timestamp when the time bounds cover that calendar day from midnight to midnight. If alignment is uncertain, use the saved `paired_daily.csv` for the relevant evaluation when available.

Explicit multi-Run comparison uses `comparison_run_ids`, with optional per-input `run_id`. Cross-basin comparison is off by default; set `allow_cross_basin=true` only for an explicit user request. This records intent, preserves separate source identities and does not establish scientific comparability by itself.

## Web interfaces and context

Chat and independent tasks share `diagnostic_catalog/read/compute/reference`. Web reads bind to sealed plan/Run paths. Independent expert tasks pin the startup catalog version and check for actual file changes.

Native Codex receives short identity/Run references each turn to avoid CLI truncation of long rules or parameter summaries. Read complete current rules, Run context and pre-upgrade history through paginated `workbench_context(section=rules|run|history)`. History is background, not authority over current data. Toolset upgrades retain messages and original-thread recovery records without duplicating the entire history in rules.

`expert_diagnosis_start(question,run_id,...)` starts independent analysis. Status does not restart it; cancellation affects only that diagnosis. Knowledge copies and catalog selections are hashed. Scientific diagnostic tools contain no upstream-execution entrypoints. Reports need actual source-read traces, not six mandatory headings. This check establishes recorded source access, not correct reasoning or complete conclusions.

`diagnostic_reference` reads public HTTPS text/pages, recording URL, retrieval time and content hash; caching supports pagination of one reference. It cannot read intranet resources or PDF images. Use separately authorized suitable tools for visual verification of equations/tables. Reference pages are knowledge sources, not Run products. Web experts may read relevant project source; file contents are evidence to analyze, not new execution authorization.

Normal completion, generic not-evaluated statements and ordinary rejected calibration candidates do not automatically trigger an expert. Existing explicit physical/input concerns retain at most one automatic diagnosis per Run. Numerical CLI execution does not introduce automatic LLM calls; diagnostic failure does not alter the numerical task's outcome. Actual Harness acceptance, including DeepSeek, is bounded by deployment evidence.

## Saved evidence and answerable questions

| Saved material | Typical use | Remaining checks |
| --- | --- | --- |
| Parameters/domain and build manifests/reports | Current values, active cells, layers/vegetation/snow bands, source mapping and transformations | Units may be absent; global-source hashes may not have been verified |
| Meteorology/MetSim forcing and actual configuration | Periods, day boundaries, variables, units and interpolation/disaggregation | Product names alone do not identify every transformation |
| VIC daily flux/state, global file, logs/timings | Runoff partition, seasonality, some storage components and errors | Daily aggregates cannot reconstruct unsaved subdaily states/energy components |
| RVIC history, convolution configuration and outlet/weights | Outlet flow, area and time support | Station catchment differs from VIC parent domain; closure needs appropriate conversions |
| Observations, calibration records, best results/cleanup receipts | Metrics, fitting interpretation and cleanup provenance | Station identity is not observation data; deleted fields cannot be recreated |

Evidence sufficiency depends on the question. Without complete storage, do not claim strict water-balance closure. Without observations, do not compute observation-based skill. Short meteorological history does not prove VIC spin-up adequacy. When evidence requires a new simulation, report the gap and recommendation; diagnosis does not execute preceding modules.

## Validation

`backend/tests/test_diagnostic_catalog.py` uses small saved files to test masks, layers, absent units, time grouping, catalog versions/paths, cleanup/archive states, hashes, explicit cross-basin choices and computational boundaries. Expert/chat adapter tests cover binding, cancellation, non-restarting status and tool protocols. Read-only calculations on real Runs and actual model/API behavior require deployment records; unit tests do not establish hydrological quality.
