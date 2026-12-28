# Basin input preparation

`prepare_inputs.py` assembles a basin from an explicit COMID and registered local sources. Run preparation with the route-prep interpreter and the resulting task with the RVIC interpreter. Source files remain read-only; every preparation uses a new output directory. Neither this entrypoint nor the task runner downloads data.

## 0. Select the modeling domain

Select a MERIT COMID and its complete upstream domain before preparation. A station can be internal to that domain; the COMID need not be a terminal river outlet. Parent-domain selection, native D8 outlet acceptance and station identity are separate checks. For station ID/coordinates and interactive spatial review use the [shared backend](WORKBENCH.md).

Native-window defaults are 150 million pixels and 16 GiB, estimated at 120 bytes per pixel. Parent windows and expanded station-search windows both obey the configured limits. These limits may be tightened for the host; exceeding them is not permission to reduce the upstream domain or silently resample native D8.

## 1. Configuration

Copy [input-prep.example.json](../../config/tasks/input-prep.example.json) to `config/tasks/my_basin.input-prep.local.json`. Provide inline sources or select registered sources from the data catalog; when using registration, remove conflicting inline paths/versions and select the named meteorology profile. Example partition codes and the example VICGlobal region are placeholders, not globally suitable defaults. Relative paths resolve from the JSON containing them.

| Block | Required information |
| --- | --- |
| `request` | COMID, task ID, dates, purpose and resources; optional `output_root`, otherwise registered `results_dir` |
| Preparation output | New directory, by default `storage_root/input_preparation/<task_id>` |
| MERIT partitions | Matching reach/catchment sources, including multiple required partitions |
| Hydro | Paired native direction and official upstream area, including declared area units |
| DEM | MERIT DEM root and glob pattern |
| VICGlobal | Shared source root and one region covering the complete model domain |
| Meteorology | Exactly one of `era5land` or `mswep_mswx`, covering complete forcing years and preceding 90 days; hourly accumulation also needs the final endpoint |
| Runtime | Five checkout-specific Python prefixes and the VIC Image executable |
| Data versions | Fixed, traceable source versions or snapshots, not placeholders |

The preparation entrypoint supports normal simulation, `forcing=run`, a 0.1-degree grid and local execution. Engineering requests explicitly use null warmup/evaluation; evaluation requests declare their periods and full-calendar-year warmup. For an existing VIC-compatible forcing set, use an explicit registry/task request rather than treating raw daily data as `reuse`.

### GRDC normal-simulation preparation

Set `request.station` with `source=grdc` and the exact `station_id`. Register `grdc_stations` under spatial data with a `grdc` version, or provide the corresponding explicit top-level station catalog. Preparation writes the actual index/configuration into the generated request. An existing `grdc_profile` resolves relative to this JSON. Daily discharge observations are unnecessary for a normal station simulation.

The parent COMID remains explicit; it is not inferred from the GRDC identifier. Planning and preparation do not execute VIC or launch calibration.

### Daily ERA5-Land

Use a fixed product version and the following source layout, adjusting the actual root:

```json
{
  "root": "/path/to/ERA5-Land/daily",
  "temporal_mode": "daily",
  "precipitation_mode": "daily_total",
  "file_pattern": "{variable}/{variable}_{year:04d}.nc",
  "tp_file_pattern": "total_precipitation/total_precipitation_{year:04d}.nc",
  "tmin_file_pattern": "2m_temperature_min/2m_temperature_min_{year:04d}.nc",
  "tmax_file_pattern": "2m_temperature_max/2m_temperature_max_{year:04d}.nc",
  "wind_file_pattern": "10m_wind_speed/10m_wind_speed_{year:04d}.nc"
}
```

Omitting temporal mode selects hourly input; daily mode defaults to daily totals when the precipitation mode is omitted. Variable-specific patterns are optional and fall back to `file_pattern`. Read the [daily contract](../../preprocessing/met_forcing_prep/README.md#23-use-preprocessed-daily-data) for units, UTC/statistical metadata and coverage. Fingerprints list the daily files actually used, without hourly U/V files or a next-day precipitation endpoint.

### MSWEP and MSWX

Use the [daily fragment](../../config/tasks/mswep-mswx-daily.source.example.json) or [annual fragment](../../config/tasks/mswep-mswx-yearly.source.example.json). The unqualified [source example](../../config/tasks/mswep-mswx.source.example.json) also uses annual layout. Copy the complete `sources.mswep_mswx` object and replace the alternative ERA5-Land source/version, preserving unrelated sources. A source fragment is not a complete executable request.

Daily files live below the root's `MSWEP/V280/Past/Daily` and `MSWX/V100/Past/{Tmin,Tmax,Wind}/Daily` directories, named by year and day-of-year. Those product levels identify dataset/version/variable and must remain in resolved paths. Use daily totals and UTC midnight with unchanged source values; see the [combined daily contract](../../preprocessing/met_forcing_prep/README.md#25-mswep-precipitation-and-mswx-temperaturewind).

Annual layout registers the MSWEP `Daily_ByYear` root and a separate MSWX `Past` root, versions and `time_reference_source` evidence for UTC days. Each forcing year uses four annual files; forcing in 2000 also reads 1999 for its final 90 days, requiring eight files in total. Missing annual files are reported; the workflow does not fall back to daily layout without an explicit configuration change.

Sources stay read-only. Prepared daily/State/domain products and final VIC forcing go to registered output storage. A changed source requires a new task, not edits to an existing run.

### River topology, geometry and native area

MERIT reach topology uses integer `COMID`, `NextDownID` and upstream links `up1`-`up4`, with outlet upstream area in km2. Tracing checks downstream and upstream connections; missing required partitions stop preparation. Catchments correspond one-to-one with reaches and are merged from their original geometries. No automatic `make_valid`, zero-buffer repair, precision reduction or clipping changes the domain. Empty/nonpolygonal/invalid geometries, overlaps, failed merges or relative area discrepancy above `1e-10` stop processing, alongside published-area and routing checks. DBF batching retains exact FID correspondence; deleted records are rejected.

Sources must have a verified WGS84 CRS. If metadata is absent, `crs_if_missing=EPSG:4326` also requires documented `missing_crs_reason`; do not guess or rewrite the original file. Automatic antimeridian/polar repair is unsupported.

Use official MERIT Hydro `upa` with `area_units=km2` and explicit `hydro.area_provenance`. A nested source layout can use `upa_3arcsec/tiles` with `upa_*/*_upa.tif`, for example `upa_s30e120/s20e145_upa.tif`. Do not match archives or partial downloads. Direction/area pairs must cover the basin, buffer and station search. Native upstream accumulation is checked against MERIT vector and official `upa` areas; coarse connections follow the native channel crossings and upstream area.

## 2. Plan

```bash
.venv/route-prep/bin/python -B scripts/orchestration/prepare_inputs.py \
  --config config/tasks/my_basin.input-prep.local.json --plan
```

Planning reads vectors and raster headers, reports upstream geometry/area, sources, windows and resource estimates, and does not create preparation outputs or load full native arrays. Full-period weather values and VIC parameters receive their later stage checks.

## 3. Prepare

```bash
.venv/route-prep/bin/python -B scripts/orchestration/prepare_inputs.py \
  --config config/tasks/my_basin.input-prep.local.json --prepare
```

Preparation creates the complete upstream geometry and selected reach, paired native windows, three preprocessing INIs, model templates, registry and request. Shared VICGlobal/weather/DEM sources are referenced in place rather than copied in full.

`dem_index` is a VRT over required source tiles with a one-degree buffer. Standard five-degree tile names are filtered before reading headers; nonstandard layouts require header inspection. This does not resample/copy the DEM or require symlink support. Generated downstream profiles receive their final domain during task execution; a manual standalone build must register that real domain after routing.

The manifest records source/product fingerprints, assembly code/configuration, checks and handoff, with `assembly.json`, `native_inputs.json` and `routing_inventory.json`. Successful preparation requires input inventory and task planning; it does not mean model execution. Failures preserve their directory; corrections use a new output path.

Pixel/memory estimates are checked before allocation and disk estimates before writes; total output is checked after completion. This is not a hard RSS guarantee. The later task runner enforces process-tree budgets. Small files receive SHA-256, large sources normally size/mtime records, and native computed arrays their required hashes; this does not claim every original source byte was hashed.

## 4. Exact task handoff

Use the exact `request_path` and `task_dir` returned by preparation:

```bash
.venv/rvic/bin/python -B scripts/orchestration/run_task.py \
  --request "$request_path" --validate
.venv/rvic/bin/python -B scripts/orchestration/run_task.py \
  --request "$request_path" --execute --confirm REQUEST_DIGEST
.venv/rvic/bin/python -B scripts/orchestration/run_task.py --status "$task_dir"
```

An authorized end-to-end request proceeds through preparation, confirmation and execution. A preparation-only request stops after handoff. Reuse existing parallelism/caches and `inputs_once`; do not add repeated standalone `--check-only` passes. Report actual status and analysis paths, distinguishing configured, prepared and executed states.

## Resource and profile settings

The example's six threads, 9 GiB memory and 1024 MiB task cache are settings to review for the host, not universal requirements. Meteorological `hourly_cache_max_mb` also applies to daily input. Existing profile overrides cover routing validation/RVIC settings, parameter snow bands/repair, and meteorological filling/cache. Unknown fields or source-path overrides are rejected. Routing exceptions must be explicitly registered, never inherited silently from another basin.

ERA5-Land's example filling allows 15 km and 1% of active cells; MSWEP/MSWX stops on missing values. Parameter preparation defaults to five snow bands and a 40 m flat threshold, preserving integer and root-profile compatibility. Source mask gaps use the documented [VICGlobal 5x5-neighbour repair policy](../../preprocessing/vic_parameter_prep/README.md#71-vicglobal-source-mask-gaps).

Supply the three model templates explicitly or use the repository templates. Multiple basins need separate configurations, preparation outputs and task IDs. This entrypoint does not choose stations or authorize cross-basin batch concurrency.

## Synthetic regression tests

The published focused regression constructs temporary vector/raster fixtures and exercises actual routing preparation, not VIC or hydrological accuracy. Its environment contract includes the five project environments. Run from the checkout root:

```bash
env -u PYTHONHOME -u PYTHONPATH -u PROJ_LIB -u LD_LIBRARY_PATH \
  -u CONDA_PREFIX -u CONDA_DEFAULT_ENV PYTHONNOUSERSITE=1 \
  PROJ_DATA="$PWD/.venv/route-prep/share/proj" \
  GDAL_DATA="$PWD/.venv/route-prep/share/gdal" \
  .venv/route-prep/bin/python -B -m unittest discover \
  -s preprocessing/rvic_route_prep/tests -p test_input_preparation.py
```
