# Local inputs and first task

Paths below are relative to the checkout root unless stated otherwise. The
[first-run guide](FIRST_RUN.md) maps each supported source
to its official provider, local layout and checks. Use the managed basin registration.

## What a clone does and does not supply

| Supplied by Git | Must be created or registered on the target machine |
| --- | --- |
| Environment YAMLs and maintained `src/rvic`, `src/metsim` | Five independent Conda environments and RVIC native extension |
| VIC configuration templates | Compatible VIC Image executable and its runtime libraries |
| Preprocessing INI templates and task JSON examples | Actual source data and the managed basin registration |
| Skills and prompts | Local package inventories, optional custom font, output disk and execution evidence |

Ignored `docs/local/`, `.venv/runtime.*.local.json`, `*.local.ini` and
`config/tasks/*.local.json` are not clone dependencies. Reconstruct their values
from the new machine and user-supplied inputs. Do not copy old absolute paths.

## Input inventory

For a COMID task record these exact inputs and versions:

- Complete assembled upstream MERIT-Basins polygon and matching selected outlet
  reach, including internal main-stem or tributary outlets. Completeness is
  relative to this COMID; a terminal outlet is not required.
  When only source partitions are available, the local preparation entrypoint
  assembles these using COMID/NextDownID and explicit upstream backlinks. See
  [input preparation](../../docs/orchestration/INPUT_PREPARATION.md).
  A COMID alone, without the local source partitions, cannot supply this geometry.
- Paired MERIT Hydro native D8/upstream area covering the required basin/window.
- MERIT DEM tile root and actual glob pattern, used by snow bands and meteorology.
- One shared VICGlobal root and matching regional `*_params.nc`/`*_domain.nc` pair.
  The example's Eurasia pair is not a global default. Inspect coverage and do not
  duplicate complete originals into basin directories.
- Hourly ERA5-Land `tp/t2m/u10/v10`, or precomputed UTC daily `tp/tmin/tmax/wind`
  with `temporal_mode=daily` and `precipitation_mode=daily_total`; record filename
  layout and a fixed local snapshot. See the
  [daily source contract](../../preprocessing/met_forcing_prep/README.md#23-use-preprocessed-daily-data)
  for UTC timestamps, units and required statistical metadata.
  For `forcing=run`, cover full forcing years and the first year's preceding 90 days;
  hourly inputs also need the next-day 00 UTC precipitation endpoint after the
  final forcing day. Daily totals are already assigned to their day and need no
  extra endpoint or date shift. A two-day simulation still needs the full-year
  forcing preparation inputs.
- Alternatively, use MSWEP daily precipitation and MSWX daily Tmin/Tmax/Wind
  under the [combined daily contract](../../preprocessing/met_forcing_prep/README.md#25-mswep-precipitation-and-mswx-temperaturewind).
  Register original daily file patterns and separate MSWEP/MSWX snapshot versions;
  full forcing years and the same 90-day history are required. Preserve the raw
  source files and put all derived products outside the source disk.
- Resolved task archive or output root, space/memory/time budgets, VIC binary and font where needed.

Record missing inputs or evidence. Use the [managed point workflow](../orchestration/WORKBENCH.md) for a station ID or coordinates.

For a requested GRDC check/calibration, bring original daily observations and
station metadata. The checker consumes a station catalog CSV; migrate a verified
catalog and rebase its paths, or reconstruct it from the original metadata. Raw archive
ingestion/catalog generation is not a built-in CLI. See the required fields in
[GRDC migration](../../preprocessing/rvic_route_prep/GRDC.md#station-catalog-and-observations).
Station suitability is determined from native D8/area and the requested observation period.

## Build local configuration

Fill in the [raw input catalog](../../config/tasks/data-sources.example.json) with installed source paths and versions. Select the registered weather family in the workflow. The template uses `mswep-mswx-yearly` for MSWEP/MSWX daily data in annual files. The workbench derives the MERIT partitions from the reviewed outlet and selects a registered VICGlobal pair covering the modeled basin. Use the [workbench guide](../orchestration/WORKBENCH.md) for spatial and execution settings and the [input-preparation template](../../config/tasks/input-prep.example.json) for a standalone preparation request.

For a registered COMID request, copy the templates needed for the selected sources to new ignored local filenames.

| Template | Typical local destination |
| --- | --- |
| `preprocessing/rvic_route_prep/configs/merit_vector_basin.ini` | Same directory, `my_basin.local.ini` |
| `preprocessing/vic_parameter_prep/configs/vicglobal_target.ini` | Same directory, `my_basin.local.ini` |
| `preprocessing/met_forcing_prep/configs/era5land_target.ini` (hourly source) | Same directory, `my_basin.local.ini` |
| `preprocessing/met_forcing_prep/configs/era5land_daily_target.ini` (precomputed daily source) | Same directory, `my_basin_daily.local.ini` |
| `preprocessing/met_forcing_prep/configs/mswep_mswx_target.ini` (daily values in annual files) | Same directory, `my_basin_mswep_mswx.local.ini` |
| `config/tasks/registry.example.json` | `config/tasks/registry.local.json` |
| `config/tasks/request.example.json` | `config/tasks/request.local.json` |

Replace sample COMIDs in the registry key, request, basin/outlet IDs and vector
selectors consistently. Set `data_versions.routing` equal to routing
`[source] version`, and `data_versions.vicglobal` equal to the parameter profile's
version. Replace snapshot placeholders with documented versions. `latest`,
`unknown` or an arbitrary timestamp invented for the request is not provenance.

Define `VICGLOBAL_ROOT`, `MERIT_DEM_ROOT`, `ERA5LAND_DAILY_ROOT` (daily template),
`VIC_BINARY` and `VIC_TASK_OUTPUT_ROOT`
in the launch session when chosen templates reference them, or use explicit
absolute paths in local files. Record the actual parameter environment, shared
root and installed source pairs in `.venv/runtime.vic-parameter-prep.local.json`.
The workbench uses this file by default. For manual INIs that reference
`VICGLOBAL_ROOT`, export the recorded `vicglobal_root`. The unified task runner
consumes its explicit registry. Record other interpreters and specifications in
`.venv/runtime.environments.local.json` when preparing a machine handoff.
For the MSWEP + MSWX annual INI, fill in the MSWEP `root`, the separate
`mswx_root`, and the archive's UTC day-boundary evidence. The template
references `VIC_MET_OUTPUT_ROOT` and `MERIT_DEM_ROOT`. Keep output outside
the read-only source tree. For one file per variable per day, use the
[daily source fields](../../config/tasks/mswep-mswx-daily.source.example.json).

Request-relative paths resolve from the request JSON; registry-relative paths
from the registry; preprocessing-relative paths resolve from each INI. Moving an example elsewhere
requires rebasing its paths. Check resolved paths before execution.

For unified execution, the runner assembles target domain, case/output paths and
period from the request/upstream products. Do not fabricate a pre-existing target
domain or run standalone downstream inventories before routing has produced it.

Set MetSim daily precipitation units and `prec_multiplier_to_mm_day=1` consistently
for all prepared daily products (mm/day). ERA5-Land raw daily `tp` is in metres;
MSWEP raw daily precipitation is already mm/day. Preprocessing generates the target-domain
daily/State/domain products. Choosing daily sources does not mean `forcing=reuse`.

## First validation

Choose engineering/evaluation purpose explicitly. Engineering uses explicit null
warmup/evaluation; evaluation needs declared dates and at least one full calendar
year of warmup. Neither that minimum nor the 90-day MetSim history proves a
sufficient hydrological spin-up. No implicit period shortening or extra years.

For an existing unified request, `run_task.py --request <local-request> --inspect`
shows resolved configuration and declared coverage requirements. Use
`run_task.py --request <local-request> --validate` for task validation and read
its structured issues. An incomplete request can be drafted with `--draft simulate`; it is not
executable. For a first trial, follow the [first-run guide](FIRST_RUN.md) for outlet confirmation, submission and delivery.
