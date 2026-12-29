# First run

- [BLUMENAU case study](../../examples/blumenau/README.md) — Run a 60-day simulation with regional inputs and a reference hydrograph. Check [data access](../../examples/blumenau/DATA.md) first. The case has its own configuration.
- **Your own basin** — Follow this guide for a 0.1° VIC–RVIC trial at a known MERIT reach (COMID). For a station ID or coordinates, see [outlet selection](../orchestration/WORKBENCH.md#requirements-spatial-review-and-final-configuration).

## 1. Start in the repository root

Run these commands from the repository root on Linux x86-64. Numerical simulations run locally and require no API key.

If you use a coding agent, start with this request.

> Read `docs/setup/FIRST_RUN.md`. Inspect my environment, local data and output disk. For each missing item, give its expected path, configuration field and command to check again. Ask before installing software, downloading data, writing configuration or submitting a run.

## 2. Check your installation

If your setup and data coverage are already verified, [start a trial](#5-run-the-trial-and-retrieve-daily-flow). Otherwise, check space for installation, extraction and model outputs.

```bash
uname -sm
command -v conda
git status --short --branch
# Substitute an existing directory on the intended output disk.
df -h . /absolute/path/to/output-disk
```

Use `.venv/rvic/bin/python` if available. Before installation, system Python 3 can run this diagnostic.

```bash
python3 -B scripts/diagnostics/check_runtime.py
```

Append `--vic-binary /absolute/path/to/vic_image.exe` to check VIC Image. Omitting the path blocks that check. Exit code 2 means at least one check failed. Inspect the JSON `checks` array.

If components are missing, follow the [installation guide](bootstrap.md) for the five Conda environments and [VIC Image 5.1.0](bootstrap.md#3-vic-image-and-fonts). Record the verified source commit, build options, checksum and full `-v` output. Repeat the diagnostic with the VIC executable and check for `runtime_ready`.

With the routing environment installed, inspect the local registration.

```bash
.venv/route-prep/bin/python -B -m backend.run_cli capabilities
```

Check `registration.path_errors` even if the command succeeds. Verify `spatial_registered`, `workflow_enabled`, `merit_root_readable`, `sources`, `vicglobal_sources` and the required `executables`. A trial does not require a calibration environment.

## 3. Register the local inputs and programs

Keep source files in place. Copy the linked templates to the private filenames below in `config/tasks/`. Preserve existing settings. The [registration guide](../orchestration/WORKBENCH.md#local-registration) explains how paths resolve.

| Local filename (links to template) | What to set |
| --- | --- |
| [data-sources.local.json](../../config/tasks/data-sources.example.json) | Register the [raw inputs and versions](../configuration/basins.md#raw-source-registration), including the [VICGlobal regional pairs](../../config/tasks/vic-parameter-runtime.example.json) and any GRDC station index. |
| [workbench-spatial.local.json](../../config/tasks/workbench-spatial.example.json) | Check the MERIT cache location and upstream limits. |
| [workbench-workflow.local.json](../../config/tasks/workbench-workflow.example.json) | Set the five interpreters and VIC binary in `input_preparation.runtime`. Match `meteorology_source` to the registered profile (default `mswep-mswx-yearly`). Review `input_preparation.request.resources` before setting `enabled` to `true`. |
| [workbench-execution.local.json](../../config/tasks/workbench-execution.example.json) | Check the control directory, spatial and workflow files, and optional `task_archive_root`. |

Store outputs, caches and large temporary files outside the checkout. New runs use `task_archive_root` first, then workflow `output_root`, then the [storage default](../configuration/basins.md#local-storage-registration) `results_dir/workbench`. Repeat `capabilities` after changes.

To protect additional input directories or an entire shared drive, set `HYSIMAGENT_READONLY_ROOTS` before starting the CLI or worker. Use absolute paths separated by `:` on Linux or `;` on Windows. For example, use `export HYSIMAGENT_READONLY_ROOTS=/data/weather:/data/terrain` on Linux. No drive is protected by default. The MSWEP and MSWX source directories remain protected independently of this setting.

## 4. Obtain and check the data for the basin

Check the [input inventory](local-inputs.md) against the entire upstream basin. Record each installed version or snapshot in `data_versions`. Follow each provider's access terms and check redistribution rights before sharing any subset.

### Four spatial datasets

| Source | Coverage and files |
| --- | --- |
| [MERIT-Basins](https://www.reachhydro.org/home/params/merit-basins) | The template uses `v07_Basins_v01_bugfix1`. Keep matching `riv_pfaf_XX_*.shp` and `cat_pfaf_XX_*.shp` files with their sidecars from every upstream `pfaf_level_02` partition. Verify both coordinate systems, `COMID` on both layers and `NextDownID` on reaches. |
| [MERIT Hydro v1.0.1](https://global-hydrodynamics.github.io/MERIT_Hydro/) | Register native D8 direction (`*_dir.tif`) and upstream drainage area (`*_upa.tif`, km²). Check alignment, resolution and coverage including the buffer. |
| [MERIT DEM v1.0.3](https://global-hydrodynamics.github.io/MERIT_DEM/) | Check that `dem_tif_*/*_dem.tif` covers the target grid. Use single-band EPSG:4326 elevation in metres for mean elevation and snow bands. |
| [VICGlobal v1.6d](https://zenodo.org/records/5038653) | Verify checksums. One matching `<region>_params.nc` and `<region>_domain.nc` pair must cover the basin with valid parameters on active cells. Register only installed regions. |

### One weather source

**Coverage matters even for a two-day trial.** Generating forcing requires precipitation, minimum and maximum temperature, and wind at every target cell for each complete forcing year. MetSim also needs the 90 days before 1 January of the first year. This weather history is separate from VIC spin-up.

- [MSWEP V2.8](https://www.gloh2o.org/) and [MSWX V1.0](https://www.gloh2o.org/mswx/) — Confirm version access with GloH2O. Check precipitation (mm/day), temperature extremes (°C) and wind speed (m/s). The [daily files](../../config/tasks/mswep-mswx-daily.source.example.json) and [annual files](../../config/tasks/mswep-mswx-yearly.source.example.json) both contain daily values. Check continuity and document the basis for using midnight UTC. Identify any assumption explicitly.
- [ERA5-Land](https://cds.climate.copernicus.eu/datasets/reanalysis-era5-land?tab=download) — Hourly NetCDF uses `tp` (m), `t2m` (K) and `u10`/`v10` (m/s). For accumulated precipitation include 00:00 UTC on 1 January after the final forcing year. For daily inputs verify UTC metadata, precipitation totals, temperature extremes and mean wind speed.

Check the [file patterns, variables and units](../../preprocessing/met_forcing_prep/README.md#2-inputs) against actual files. Replace `time` with `valid_time` if needed.

```bash
.venv/route-prep/bin/ogrinfo -ro -so -al /path/to/reaches.shp
.venv/route-prep/bin/gdalinfo /path/to/tile.tif
.venv/route-prep/bin/ncdump -h /path/to/weather.nc
.venv/route-prep/bin/ncdump -v time /path/to/weather.nc
```

Record missing tiles, partitions, variables or dates. After routing, the preprocessing reports give the coverage checks for the actual model domain.

## 5. Run the trial and retrieve daily flow

Already have a BLUMENAU draft? [Continue with outlet review](#review-the-outlet-and-submit-the-run).

### Create a draft for your own basin

Save the following as `config/tasks/requirements.local.json` after authorization to write records. Replace the example name, COMID and dates. Select at least two consecutive days with available forcing.

```json
{
  "task_name": "Local basin trial",
  "purpose": "engineering",
  "period": {"start": "2000-01-01", "end": "2000-01-02"},
  "space": {"comid": 17048521, "extraction_mode": "merit", "outlet_mode": "reach"}
}
```

This shell function uses the default local registration. If you use a separate one, put `--registration /absolute/path/to/execution.local.json` before `"$@"`.

```bash
vicrun() { .venv/route-prep/bin/python -B -m backend.run_cli "$@"; }
vicrun draft --input config/tasks/requirements.local.json
```

### Review the outlet and submit the Run

For **BLUMENAU**, keep the original terminal, `vicrun` function and draft from the [case study](../../examples/blumenau/README.md). Run one command at a time. Replace `DRAFT_ID` and `REVISION` with the draft values and `SET_ID` with the returned `candidate_set_id`.

```bash
vicrun candidates --draft-id DRAFT_ID --revision REVISION
vicrun prepare --draft-id DRAFT_ID --revision REVISION --candidate-set-id SET_ID
```

Read the top-level `status` first. Only proceed to `confirm` after `prepare` returns `prepared` with an evidence ID and digest.

| Spatial review | Next step |
| --- | --- |
| `status` = `needs_merit_review` | Open the map at `figure` returned by `prepare`. List the reaches with `vicrun show-candidates --draft-id DRAFT_ID --revision REVISION --candidate-set-id SET_ID`. After selection, repeat `prepare` with `--candidate-id CANDIDATE_ID`. |
| `status` = `outlet_review_required` or `spatial_release.status` = `needs_recheck` | Check the inputs or select another reach and repeat verification. |
| `prepared` with `spatial_release.status` = `needs_confirmation` | Obtain explicit outlet approval. Add `--spatial-authorization "USER OUTLET CONFIRMATION"` to `confirm` with the actual approval. |

Review the final map, outlet, upstream area, dates and settings. Use the returned IDs, revision and digests in the following commands. Replace `USER CONFIRMATION` with the user's approval of this exact configuration.

```bash
vicrun confirm --draft-id DRAFT_ID --revision REVISION --draft-digest DRAFT_DIGEST \
  --evidence-id EVIDENCE_ID --evidence-digest EVIDENCE_DIGEST --authorization "USER CONFIRMATION"
vicrun plan --draft-id DRAFT_ID --revision REVISION --configuration-digest CONFIGURATION_DIGEST
```

### Start the execution host

Check the plan's `readiness`, `contract`, `output_dir` and resource limits. After execution approval, use an existing host with the same registration or start one in a **second terminal** at the repository root on the same machine. Leave it running.

**BLUMENAU or a custom registration** — Set `REG` to the same file used for the draft. Adjust `CASE_OUT` if you chose a different output directory.

```bash
CASE_OUT="$PWD/../blumenau-run"
REG="$CASE_OUT/config/execution.local.json"
.venv/route-prep/bin/python -B -m backend.run_cli --registration "$REG" serve
```

**Default registration** — Use this command instead.

```bash
.venv/route-prep/bin/python -B -m backend.run_cli serve
```

### Submit and check progress

Return to the first terminal. Use the plan's `receipt_id`, `plan_digest` and `run_id`. Keep one unique submission key for this plan. For a separately approved wall-clock limit, include `--budget config/tasks/budget.local.json` in `submit` and record the approval in the [budget file](../orchestration/WORKBENCH.md#independent-execution-retrieval-and-recovery).

```bash
vicrun submit --receipt-id RECEIPT_ID --plan-digest PLAN_DIGEST --idempotency-key UNIQUE_SUBMISSION_KEY
vicrun status --run-id RUN_ID
vicrun result --run-id RUN_ID
```

### Read the results for the exact trial

1. Wait for `status` to report `completed`. Check that `result` reports `acceptance_status` of `accepted` for the same Run ID.
2. Follow `evidence.analysis_report` to `report.json`. Check `stations`, `start`, `end` and `units`, then open the adjacent `streamflow.csv` for daily discharge in m³/s.
3. Report the simulated flow and any limitations. Assess [hydrological performance](../results-analysis.md) separately using observations. An assistant should [record delivery](../orchestration/WORKBENCH.md#independent-execution-retrieval-and-recovery) only after sending the summary.
