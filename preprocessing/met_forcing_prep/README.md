# Meteorological forcing preparation

[Inputs](#2-inputs) · [Outputs](#3-outputs) · [Run the module](#5-usage) · [Validation](#6-validation-and-evidence-limits) · [BLUMENAU weather files](#blumenau-prepared-annual-files)

This module takes the final domain from [MERIT routing preparation](../rvic_route_prep/README.md) and converts local ERA5-Land or MSWEP + MSWX data into MetSim daily inputs on that grid. Each basin has its own configuration and output directory.

## 1. Purpose

Supported sources are preprocessed daily or hourly ERA5-Land, and MSWEP daily precipitation combined with MSWX daily minimum/maximum temperature and mean wind speed. MERIT DEM supplies elevation. Outputs are daily meteorology, preceding meteorological State and a MetSim domain. Other datasets require explicit variable, unit, time and grid adaptation and verification before use.

Accumulated precipitation is interpreted using an explicit mode and UTC days. Source centers are matched exactly or by nearest neighbour without extrapolation. Forcing and its preceding `state_days` history must be continuous. Files, variables, units, frequency and coverage are checked, with source fingerprints recorded in separate build outputs.

The main project's `scripts/metsim/run_metsim.py` calls the maintained `src/metsim` to write final VIC5 forcing directly. `scripts/workflow/run_simulation.py` manages annual delivery and recovery.

## 2. Inputs

### 2.1 Inventory

| Input | Source/format | Contract |
| --- | --- | --- |
| Precipitation | ERA5-Land daily/hourly NetCDF | Daily `tp` totals in m; hourly forecast accumulation uses the following day's 00 UTC endpoint |
| Wind | ERA5-Land daily/hourly NetCDF | Daily mean `wind` in m/s; hourly `u10/v10` produce mean scalar wind speed |
| Temperature | ERA5-Land daily/hourly NetCDF | Daily `tmin/tmax` in K, or daily extrema calculated from hourly `t2m` in K |
| Combined daily source | MSWEP V2.8 + MSWX V1.0 | Daily or annual files; see [section 2.5](#25-mswep-precipitation-and-mswx-temperaturewind) |
| Target domain | Final RVIC `outputs/domain.nc` | Regular latitude/longitude grid with finite, nonempty binary `mask` |
| Elevation | MERIT DEM | Registered `elevation_dataset/elevation_pattern` |
| Configuration | INI | Case/grid identity, paths, periods, precipitation mode and validation limits |

Meteorological variables accept only three dimensions: `valid_time/latitude/longitude` or `time/lat/lon`. Ascending/descending latitude and conversion of 0-360 longitude are supported.

Example hourly layout:

```text
<source.root>/
├── tp/era5land_tp_200001.nc
├── t2m/era5land_t2m_200001.nc
├── u10/era5land_u10_200001.nc
└── v10/era5land_v10_200001.nc
```

`file_pattern` supports `{variable}`, `{year:04d}` and `{month:02d}`. Downloads separate variables; an existing combined file can use a pattern without `{variable}`.

### 2.2 Daily statistics from hourly sources

Set `temporal_mode=hourly`, `time_basis=utc` and `day_boundary_hour=0`. Preserve sources and write daily products to a separate build directory.

For `precipitation_mode=forecast_accumulated`, precipitation on day D is `tp` at D+1 00 UTC, multiplied by 1000 to convert m to mm/day. It is already the complete daily total: do not difference or sum the accumulated values. See [ECMWF's accumulation explanation](https://confluence.ecmwf.int/plugins/viewsource/viewpagesrc.action?pageId=462888259).

The checker reads all 24 accumulations from D 01 UTC through D+1 00 UTC, checking complete timestamps, nonnegative values and nondecreasing within-day accumulation, with `accumulation_tolerance_m=1e-7` for encoding noise. Source timestamps stay unchanged in their timestamp month; 31 December precipitation therefore needs 1 January 00 UTC from the following year's January file.

Temperature extrema use the 24 `t2m` values from 00-23 UTC and subtract 273.15 to produce `t_min/t_max` in degrees Celsius. A separate CDS daily-statistics product is unnecessary. Wind uses hourly `sqrt(u10^2+v10^2)` followed by the mean of those 24 scalar speeds, not the speed of averaged components.

Coverage includes `state_days` before the start plus the final precipitation endpoint. Wind is required in the State source window, although State outputs only temperature and precipitation.

### 2.3 Use preprocessed daily data

Copy [the daily template](configs/era5land_daily_target.ini), register `ERA5LAND_DAILY_ROOT`, the final domain and MERIT DEM, and set `temporal_mode=daily`, `precipitation_mode=daily_total`.

| Pattern relative to `source.root` | Variable | Units | Required `cell_methods` |
| --- | --- | --- | --- |
| `total_precipitation/total_precipitation_{year:04d}.nc` | `tp` | m | `time: sum` |
| `2m_temperature_min/2m_temperature_min_{year:04d}.nc` | `tmin` | K | `time: minimum` |
| `2m_temperature_max/2m_temperature_max_{year:04d}.nc` | `tmax` | K | `time: maximum` |
| `10m_wind_speed/10m_wind_speed_{year:04d}.nc` | `wind` | m/s | `time: mean` |

File or variable attributes must include `source_time_zone=UTC`. Every record is midnight at the start of its assigned UTC day. Precipitation must already belong to that day: multiply by 1000 only, with no date shift, summation or extra endpoint. Subtract 273.15 from temperature. Preserve daily mean 10 m wind speed; upstream wind should be the mean of hourly `hypot(u10,v10)`. Inventory retains `daily_method`; `time: mean` alone does not establish the upstream algorithm.

Variable-specific `tp_file_pattern/tmin_file_pattern/tmax_file_pattern/wind_file_pattern` override `file_pattern`. Each supports `{variable}`, `{year:04d}` and `{month:02d}`, allowing annual or monthly sources without copying or renaming them. Variable names remain fixed as above. Dates must be unique, continuous midnights. Missing dates, invalid units/statistics or remaining active-cell gaps after configured filling stop execution.

Grid matching, fixed spatial filling, annual workers, State and output formats are shared with the hourly path. `hourly_cache_max_mb` controls the cache for both modes. Daily input reads annual spatial windows and caches file metadata within a check, avoiding repeated monthly opens. One annual window has at most 366 timestamps.

Daily sources also need the preceding 90 days. The main MetSim workflow runs complete forcing years; verify actual time coverage, not filenames alone. The CDS downloader accepts hourly configurations only.

### 2.4 Hourly precipitation increments

`hourly` is the default temporal mode when omitted. An upstream deaccumulated source labelled by interval end can explicitly use `precipitation_mode=hourly_increment`, summing D 01 UTC through D+1 00 UTC. The current hourly source template uses `forecast_accumulated`.

### 2.5 MSWEP precipitation and MSWX temperature/wind

Copy [the annual-layout template](configs/mswep_mswx_target.ini). Both layouts require `dataset=mswep_mswx`, `temporal_mode=daily`, `precipitation_mode=daily_total`, `time_basis=utc`, `day_boundary_hour=0`. Register the source directories and `MERIT_DEM_ROOT`/`VIC_MET_OUTPUT_ROOT`, or corresponding absolute local INI paths.

For one file per variable per day, set `file_layout=daily` and `root` to the read-only directory containing `MSWEP/` and `MSWX/`. Remove annual-only `mswx_root`, `file_pattern`, `mswep_version`, `mswx_version`, `time_reference` and `time_reference_source`. Set all four patterns below, or use the [daily source fragment](../../config/tasks/mswep-mswx-daily.source.example.json).

| Field | Relative path | Variable | Original units and treatment |
| --- | --- | --- | --- |
| `tp_file_pattern` | `MSWEP/V280/Past/Daily/{year:04d}{doy:03d}.nc` | `precipitation` | `mm d-1`; preserve daily total |
| `tmin_file_pattern` | `MSWX/V100/Past/Tmin/Daily/{year:04d}{doy:03d}.nc` | `air_temperature` | `degree_Celsius`; preserve values |
| `tmax_file_pattern` | `MSWX/V100/Past/Tmax/Daily/{year:04d}{doy:03d}.nc` | `air_temperature` | `degree_Celsius`; preserve values |
| `wind_file_pattern` | `MSWX/V100/Past/Wind/Daily/{year:04d}{doy:03d}.nc` | `wind_speed` | `m s-1`; preserve daily mean at 10 m |

Mount locations may differ, but resolved paths must retain the displayed product/version/Past/variable hierarchy. Attributes alone cannot distinguish Tmin from Tmax because their internal variable names match. `doy` starts at one and includes day 366 in leap years. Each daily file has one timestamp at midnight of its UTC date; filename and timestamp must agree. Read only the target window, preserving source names, values and metadata. Outputs use `prec/t_min/t_max/wind` in `mm day-1/degC/degC/m s-1`. Do not reaccumulate or shift MSWEP precipitation, or subtract 273.15 from MSWX temperature.

For one annual file per variable, retain `file_layout=yearly`, `mswep_version=V280` and `mswx_version=V100`. Register two roots and evidence for this archive's UTC day convention. Annual layout rejects the four daily patterns.

```ini
file_layout = yearly
root = /path/to/MSWEP/V280/Past/Daily_ByYear
mswx_root = /path/to/MSWX/V100/Past
file_pattern = MSWEP_Prec_{year:04d}.nc
time_reference = UTC
time_reference_source = Replace with the registered archive's evidence for UTC daily boundaries
```

Each year uses one MSWEP file and three MSWX files at `<variable>/Daily_ByYear/MSWX_<variable>_<year>.nc`, relative to `mswx_root`, for Tmin, Tmax and Wind. Each complete year has daily midnights from 1 January through 31 December, including leap day. The whole annual time axis is checked even when only its final 90 days supply State. See the [annual source fragment](../../config/tasks/mswep-mswx-yearly.source.example.json).

Original MSWEP/MSWX files need not contain `cell_methods` or `source_time_zone`. This explicit dataset contract identifies UTC daily total precipitation, 2 m temperature extrema and 10 m mean wind, while checking actual variables, units, dates, grids and values. Conflicting existing attributes are rejected; no attributes are added to originals. The contract follows [MSWEP documentation](https://www.gloh2o.org/data/GloH2O_MSWEP_Documentation.pdf) and [the MSWX paper](https://doi.org/10.1175/BAMS-D-21-0145.1). ERA5-Land daily metadata requirements remain unchanged.

This branch uses `gap_fill=error`. All four variables must cover complete forcing years and the preceding 90 days. Inventory checks file existence, samples the first daily file's four-variable metadata, or checks every required annual file's metadata and full time axis. Build checks active-cell values each day. Register separate `mswep`/`mswx` versions; manifests retain actual source paths. All products, reports, caches, logs and temporary files go to registered output storage, never into read-only sources.

### BLUMENAU prepared annual files

The [BLUMENAU Case package](../../examples/blumenau/DATA.md#daily-meteorology-stored-by-year) is ready to
use. Its eight meteorological files contain all daily records in 2009 and 2010 for MSWEP V280/Past
precipitation and MSWX V100/Past Tmin, Tmax and Wind. These files were produced from the existing
`Past/Daily/YYYYDDD.nc` source layers, concatenated along `time` into `Daily_ByYear` files and then
spatially cropped. This is daily data stored by year, not annual averages or annual totals. Source
precipitation stays in `mm d-1`, temperature in `degree_Celsius` and wind in `m s-1`; timestamps and
raw values are preserved. The 2009 file supplies the 90 days before 2010-01-01, while the annual
reader retains and checks the whole year. The package does not include 2000-2015 full-modeling inputs.

Provider references are [MSWEP](https://www.gloh2o.org/mswep/),
[MSWEP V2 methodology](https://doi.org/10.1175/BAMS-D-17-0138.1),
[MSWX](https://www.gloh2o.org/mswx/) and
[MSWX methodology](https://doi.org/10.1175/BAMS-D-21-0145.1).
The publications describe the broader 3-hourly products; the project's immediate inputs were the
specified daily layers. A newer product on the current provider website is not a replacement for
the frozen Case versions. The original headers/local preparation record do not independently verify
the provider's day boundary or time zone. The Case retains the existing configured UTC-day contract
without shifting timestamps or claiming that local concatenation proves the upstream convention.

The earlier annual-concatenation tool was `merge_annual.py`, accompanied by `preflight.py` and
`write_readmes.py` in a separate data-preparation project. Those producer scripts are not included in
this repository and are not required to run the prepared Case. Each NetCDF records
`annual_processing_code_sha256`, `annual_source_provenance` and `annual_validation`; the Case
`source_subset_manifest.json` records the later source-window/value checks and file hashes. The
recorded producer hashes are `f2fb5690f359fe053d482584983d4e1b52d6f04f4aa86ab15d441c9bde4ee910`
for MSWEP/Tmax and `d165f48966e0807f9b39bc71437a8c6161c8bf77de64b8eedea38b2ca276915f` for
Tmin/Wind. These identify the historical processing versions; they do not claim that the producer
code is distributed here.

The code actually included here is the [annual path/metadata contract](src/met_forcing_prep/annual_layout.py),
the [daily/annual reader and validator](src/met_forcing_prep/mswep_mswx.py), and its
[regression tests](tests/test_mswep_mswx.py). The reader checks each annual time axis and loads the
needed daily values; it does not recreate the upstream annual archive. To inspect the delivered
files, the following read-only check can be run from the repository root after unpacking the Case:

```sh
.venv/met-forcing-prep/bin/python - <<'PY'
from pathlib import Path
from netCDF4 import Dataset, num2date
for path in sorted(Path("case-data/blumenau_sources_v6").glob("MSW*/**/*.nc")):
    with Dataset(path) as ds:
        time = ds.variables["time"]
        dates = num2date(time[:], time.units, calendar=getattr(time, "calendar", "standard"))
        variables = [(name, var.units) for name, var in ds.variables.items()
                     if name not in ("time", "lat", "lon")]
        print(path, len(time), dates[0], dates[-1], variables)
PY
```

Expect eight files, each with 365 records spanning its complete named year. For using your own
already-authorized daily source files, use `file_layout=daily` above; rebuilding an annual archive
is not required by that reader either.

## 3. Outputs

```text
<paths.output_root>/<case.id>/<run_id>/
├── products/
│   ├── daily/<dataset>_metsim_daily_<year>.nc
│   ├── state/state_<start-date>.nc
│   └── static/domain_metsim.nc
├── reports/
│   ├── inventory.json
│   ├── gap_filling.json
│   ├── build_manifest.json
│   └── validation_report.json
├── intermediate/
└── logs/
```

`<dataset>` is `era5land` or `mswep_mswx`; `gap_filling.json` applies to ERA5-Land. The unified task selects the matching filename template.

Daily forcing contains `prec`, `t_min`, `t_max`, `wind` on `(time,lat,lon)`. State has precipitation and temperature immediately before forcing (normally 90 days). The domain contains `elev`, `mask`, `elevation_valid_fraction`. Reports retain source paths/sizes/mtimes, grid/filling mappings, configuration and target/product hashes.

## 4. Processing and spatial rules

Inventory checks the domain, variables, units, time, coverage and DEM tiles read-only. `exact` matches centers; `nearest` chooses the closest center independently on each axis, retaining target coordinates/order. Ties select the smaller source coordinate. There is no bilinear interpolation, area averaging of meteorology or extrapolation outside source-center coverage. Elevation is average-resampled from MERIT DEM.

Daily values are read directly with unit conversion, or derived from monthly hourly windows. State uses the same method. Build checks structure, values, time, units and hashes; promotion rechecks before copying to a new directory. Default `gap_fill=error` stops on missing values. The ERA5-Land template explicitly uses `nearest_valid`; MSWEP/MSWX uses `error`.

### Source windows and annual workers

Hourly ERA5-Land reads continuous monthly spatial windows; daily ERA5-Land reads annual windows. Target and donor cells share a window read to avoid repeated decompression. The cache includes arrays, coordinates and attributes, preserves matching order, and invalidates on source size/mtime changes. `hourly_cache_max_mb` defaults to 256 MiB across the build; zero disables caching. Old windows are evicted at the limit, no source copy is saved, and file handles are not retained long term. Cache hits still check current units, coordinates and time coverage.

Inventory reads only the first required spatial slice per variable to establish masks; it does not scan all values over time. MSWEP/MSWX reads required dates/windows from the configured daily or annual files.

`[build] year_workers` defaults to two and is capped by output-year count; one runs serially. Workers share the fixed spatial mapping but read/write years independently. The main process writes reports and releases its cache before workers start; workers divide the cache budget. State is generated after annual tasks. With `recheck_products=false`, workers validate newly created arrays and return small summaries without transferring annual arrays or reopening outputs.

### Fixed non-land masks and spatial replacement

The ERA5-Land template sets `gap_fill_max_distance_km=15` and `gap_fill_max_fraction=0.01`. Donors must lie within 15 km spherical distance and affected active cells must not exceed 1%; otherwise stop.

This assumes a time-invariant non-land mask. First required slices establish cells valid for all variables and a single donor mapping reused across all years and State. Distance ties resolve by ascending latitude then longitude. Replacement precedes unit conversion and wind-component combination, and applies only to non-finite values at variables/cells identified by the fixed mask.

It does not fill missing dates/timestamps. Daily processing still checks values; an unmapped non-finite value or invalid donor stops the build rather than searching the full time series for another donor. Filling stays within downloaded coverage and never expands downloads or changes the domain/physical checks.

`gap_filling.json` and the manifest record sampled files/times, target/donor positions, distances, affected variables and cell fraction. `expected_filled_values` is an estimate from the fixed mask and timestamps, not a full-period scan count.

## 5. Usage

### 5.1 Environment

From the checkout root:

```bash
cd preprocessing/met_forcing_prep
conda env create --prefix "$PWD/../../.venv/met-forcing-prep" -f environment.yml
"$PWD/../../.venv/met-forcing-prep/bin/python" -m pip install --no-deps --no-build-isolation -e '.[download]'
export PATH="$PWD/../../.venv/met-forcing-prep/bin:$PATH"
```

The environment specification includes `cdsapi`; pip installs local source only. Subsequent subproject commands use this Conda environment.

### 5.2 Configuration and optional download

Select the [hourly ERA5-Land](configs/era5land_target.ini), [daily ERA5-Land](configs/era5land_daily_target.ini), or [MSWEP/MSWX](configs/mswep_mswx_target.ini) template. Adapt MSWEP/MSWX daily-file layout using section 2.5. Register the accepted final routing domain, source roots, DEM and dates. Parameters and meteorology must share that domain.

```bash
# For hourly data, use era5land_target.ini instead.
cp configs/era5land_daily_target.ini configs/my_basin.local.ini
```

| Section | Important settings |
| --- | --- |
| `[case]` | `id`, `grid_id` |
| `[paths]` | `domain`, `elevation_root`, `output_root`, `promote_root` |
| `[source]` | `dataset`, `root`, filename patterns; MSWEP/MSWX requires explicit layout and annual layout also requires `mswx_root` and UTC evidence |
| `[source]` | `temporal_mode`, `precipitation_mode`, `spatial_method`, `gap_fill`, `time_basis` |
| `[period]` | Inclusive `start`, `end` |
| `[domain]` | `mask_mode=domain`, `elevation_dataset=MERIT`, `elevation_pattern=dem_tif_*/*_dem.tif`, `elevation_method=average` |
| `[build]` | `state_days`, `compression_level`, `year_workers`, `hourly_cache_max_mb` |
| `[validation]` | `strict`, coordinate tolerances and physical ranges |

Only MERIT DEM is supported; it is also the default when the dataset is omitted. Paths resolve relative to the INI and support environment variables and `~`. Existing data can proceed to [build](#53-build-validate-and-promote).

Optional CDS download requires a separate hourly configuration, an account and dataset access. Credentials belong in the user's `~/.cdsapirc` or the actual file named by `CDSAPI_RC`, never in the repository. For a different credential location, set it only in the launch shell:

```bash
export CDSAPI_RC=/absolute/path/to/private/.cdsapirc
```

The downloader does not search other users' directories. It rounds domain coverage outward to the 0.1-degree source grid, requests all 24 hourly times for `tp/t2m/u10/v10` by month, and saves original responses/request JSON in `source.root/cds_responses/`. Extracting variables preserves values and timestamps. It requests all four variables for the extra final day, although preprocessing requires only that day's `tp` endpoint.

Download requires `forecast_accumulated` and a pattern containing `{variable}`. Parallel downloads and resume are not supported. `--dry-run` lists requests and files without network access or reading credentials. Actual download checks all targets and refuses existing files or failed remnants; choose a new source root after reviewing the failure.

```bash
python scripts/download_era5land.py configs/my_hourly_basin.local.ini --dry-run
# After authorizing the account, paths and requested period:
python scripts/download_era5land.py configs/my_hourly_basin.local.ini
```

### 5.3 Build, validate and promote

This example assumes the daily template's `case.id=my_basin_era5land_daily`; update `--run-dir` if that ID changes.

```bash
met-forcing-prep inventory configs/my_basin.local.ini --json
met-forcing-prep build configs/my_basin.local.ini --run-id candidate_001
met-forcing-prep validate configs/my_basin.local.ini \
  --run-dir outputs/my_basin_era5land_daily/candidate_001
met-forcing-prep promote configs/my_basin.local.ini \
  --run-dir outputs/my_basin_era5land_daily/candidate_001 \
  --destination /path/to/new/met-product
```

Build validates automatically and rejects an existing run ID. Promotion revalidates and copies to a new directory without overwriting. Changed configuration/domain/product hashes stop promotion. Old products missing target hashes require rebuilding.

### 5.4 Main-workflow handoff

| MetSim field | Value |
| --- | --- |
| `daily_forcing_dir` | Generated `daily` directory |
| `domain_path` | Generated MetSim domain |
| `initial_state_path` | State immediately preceding the start |
| `daily_file_template` | `era5land_metsim_daily_{year}.nc` or `mswep_mswx_metsim_daily_{year}.nc` |
| `source_vars` | Map to `prec/t_min/t_max/wind` |
| `domain_mask` | `domain` |
| `prec_multiplier_to_mm_day` | `1` |

Daily and State precipitation is `mm day-1`, temperature `degC`, and wind `m s-1`; source units are checked during reading. The main MetSim workflow needs complete years plus 90-day State and separate working/final forcing directories. It writes six-hour VIC forcing directly: precipitation per step in mm, temperature C, vapour pressure/pressure kPa, radiation `W m-2` and wind `m s-1`, without storing a second raw annual product for conversion.

This module does not edit simulation/calibration configurations. Unified input preparation selects exactly one of `sources.era5land` or `sources.mswep_mswx` in its [configuration](../../docs/orchestration/INPUT_PREPARATION.md). Both use `forcing=run`. `reuse` is for existing VIC-compatible forcing and cannot replace daily-source grid, State or domain preparation.

## 6. Validation and evidence limits

Checks cover source variables/units, UTC statistics and continuous unique timestamps; hourly completeness and accumulation; daily finite values, nonnegative precipitation/wind and Tmin <= Tmax; grid/mask/elevation coverage; product dimensions/units, continuous daily axes and adjacent State; physical ranges; and configuration/domain/product fingerprints.

Portable daily-source regressions run from the checkout root:

```bash
.venv/met-forcing-prep/bin/python -m unittest discover -s preprocessing/met_forcing_prep/tests -p test_precomputed_daily.py -v
.venv/met-forcing-prep/bin/python -m unittest discover -s preprocessing/met_forcing_prep/tests -p test_mswep_mswx.py -v
```

Additional local tests may exist but are not distributed. Historical daily-source testing covered year/leap boundaries, 90-day State, conversion, missing/duplicate days, invalid metadata/values, filling, workers and unified entrypoints. A historical four-cell ERA5-Land experiment generated 2000 daily inputs, ran MetSim and checked six-hour VIC forcing, daily precipitation conservation and mean wind. Its temporary configurations, logs and products were removed; it did not include a complete basin VIC/RVIC simulation. These historical scope notes are not fresh release acceptance evidence.

Report source validation, model execution and observation-based validation separately.

## 7. Supported scope

ERA5-Land hourly and preprocessed daily NetCDF are supported. MSWEP V2.8/MSWX V1.0 daily NetCDF supports daily and annual file layouts with the same MetSim handoff contract. GRIB, ARCO/Zarr and local-time daily boundaries are unsupported.

## 8. Code entrypoints

| Files | Responsibility |
| --- | --- |
| [config.py](src/met_forcing_prep/config.py), [cli.py](src/met_forcing_prep/cli.py) | Configuration and CLI |
| [era5land.py](src/met_forcing_prep/era5land.py) | Source checks, matching and daily processing |
| [mswep_mswx.py](src/met_forcing_prep/mswep_mswx.py) | MSWEP/MSWX source checks and window reads |
| [sources.py](src/met_forcing_prep/sources.py) | Dataset selection and common daily interface |
| [domain.py](src/met_forcing_prep/domain.py) | Target grid and MERIT DEM elevation |
| [pipeline.py](src/met_forcing_prep/pipeline.py), [validation.py](src/met_forcing_prep/validation.py) | Build, provenance and validation |
| [download_era5land.py](scripts/download_era5land.py), [cds.py](src/met_forcing_prep/cds.py) | CDS requests, download and organization |
