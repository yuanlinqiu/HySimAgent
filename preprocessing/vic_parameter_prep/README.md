# VICGlobal grid parameter preparation

[Inputs](#2-inputs) · [Outputs](#3-outputs) · [Run the module](#5-usage) · [Validation](#6-validation-and-evidence-limits)

This module uses the final domain from [MERIT routing preparation](../rvic_route_prep/README.md), VICGlobal and MERIT DEM to prepare VIC parameters on the same grid. Each basin uses its own configuration and output directory.

## 1. Purpose

`build` extracts complete VICGlobal soil/vegetation profiles by nearest neighbour and computes snow bands from the MERIT DEM distribution inside target cells. Both enter one VIC5 Image parameter file. A single source-cell mapping preserves soil, vegetation, monthly and root-zone consistency. Target coordinates, `mask`, `frac` and `area` preserve shared VIC/RVIC area weights. Only candidate arrays receive integer/root-fraction compatibility repairs; source files remain read-only and are read by needed variable/window rather than copied repeatedly.

Validated base parameters can then be referenced by simulation or calibration configurations.

## 2. Inputs

### 2.1 Required data

| Input | Format and contract |
| --- | --- |
| VICGlobal parameters | `<region>_params.nc`, with v1.6d VIC5 Image structure; explicitly choose a region covering the basin |
| VICGlobal domain | Matching `<region>_domain.nc` with exactly identical source coordinates and valid-cell information |
| Target domain | Final routing `outputs/domain.nc` with `lat`, `lon`, `mask`, `frac`, `area` |
| MERIT DEM | Official native, north-up, single-band EPSG:4326 GeoTIFFs in metres, registered under `[snow_bands]` |
| Case INI | Paths, domain, case/grid identity, repair and validation settings |

Keep one copy of original NetCDFs in shared storage, accessed read-only through `VICGLOBAL_ROOT`. Local paths belong in `.venv/runtime.vic-parameter-prep.local.json`. Basin/test/candidate directories contain derived products only.

| Region | Filename prefix |
| --- | --- |
| Eurasia | `eurasia` |
| Africa | `africa` |
| North America | `namerica` |
| South America | `samerica` |
| Australia | `australia` |
| Oceania | `oceania` |
| Kamchatka | `kamchatka` |

Export the registered `vicglobal_root` as `VICGLOBAL_ROOT`. The template's flat Eurasia pair is an example, not a global default. For regional subdirectories, change both local INI paths, for example:

```ini
[paths]
source_parameters = ${VICGLOBAL_ROOT}/samerica/samerica_params.nc
source_domain = ${VICGLOBAL_ROOT}/samerica/samerica_domain.nc

[source]
dataset = VICGlobal_samerica
```

Alternatively use the actual `parameters` and `domain` from `vicglobal_sources`, resolving any relative paths against `vicglobal_root`. After moving sources, create a new attempt with updated configuration and preserve old manifests/path-migration evidence.

Target axes are one-dimensional, finite, strictly monotonic and each contain at least two centers; ascending/descending axes are supported. Spatial variables use `(lat,lon)`. `mask` is binary; `frac` lies in [0,1] and is positive in active cells. Full-cell `area` is positive and measured in m2.

### 2.2 Pairing and coverage checks

Required source structure includes three soil layers, 17 vegetation classes, three root zones and 12 months. DEM mode does not require source snow bands. Parameter/domain coordinates must match element for element. Target centers must remain within source-center coverage; no extrapolation is allowed.

Selected source `mask/run_cell` must be valid. New-basin defaults search a 5x5 neighbourhood for a complete valid profile where the nearest source cell is masked. Target dimensions, masks, fractions, areas and nonempty active-cell set are checked. Source path/size/mtime and target SHA-256 are recorded. Large source files are not fully hashed by default; a configured source SHA is verified, or `inventory --hash-source` explicitly computes one.

## 3. Outputs

```text
<paths.output_root>/<case.id>/<run_id>/
├── products/
│   ├── domain/domain.nc
│   └── params/params.nc
└── reports/
    ├── inventory.json
    ├── snow_band_report.json
    ├── build_manifest.json
    └── validation_report.json
```

Names follow `[build]`; these are the generic template names. Parameters contain source soil/vegetation profiles, DEM snow bands and recorded compatibility repairs. The candidate domain retains the shared grid/area weights. Inventory records sources, targets, source-cell indices and coordinate offsets. The manifest records configuration, environment, Git state, transformations/repairs and product hashes; validation reports status, errors, warnings and statistics.

### Variable mapping

Target `lat/lon` centers and order are retained. With `domain.mode=target`, `mask/frac/area` are preserved exactly and effective basin area remains `area*frac`. Parameter `run_cell` equals the target mask. Complete nonspatial dimensions of soil/vegetation parameters use the same source-cell indices. DEM mode generates `AreaFract`, `elevation`, `Pfactor` and `elev` at target locations, without reading/interpolating source snow bands. `gridcell` retains source IDs with integer restoration; several target cells may share one source ID.

Zero-based `lat_source_indices[i]` and `lon_source_indices[j]` identify the nearest source for target `(i,j)`; `source_lat/source_lon` give its center. Any replacement profile is recorded in `mapping.overrides`.

## 4. Processing and compatibility

The workflow inventories sources, maps nearest cells, reads per-variable bounding windows, extracts complete profiles, computes DEM snow bands, aligns the domain, applies candidate-only compatibility repairs, writes/validates products and optionally promotes them after explicit checks.

Nearest matching selects independently along the regular coordinate axes, without bilinear interpolation or weighted parameter averaging. Exact distance ties select the first source-axis index; the manifest records that index for reproducibility. For uncompressed, unfiltered HDF5 chunks, direct spatial slicing avoids caching a huge chunk for a small basin. Compressed/filtered variables retain the existing cached-read path. Mapping, fill interpretation and source contents are unchanged.

`Dsmax` must be finite and nonnegative. Original `Dsmax=0` passes without warning, source repair or replacement by a small positive value. Negative, missing and non-finite values fail. Parameter validity and calibration search bounds are separate; accepting zero here does not change the calibration range.

### 4.1 Candidate compatibility repairs

| Repair | Contract |
| --- | --- |
| Integer types | Restore `run_cell`, `gridcell`, `fs_active`, `Nveg`, `overstory`, `layer`, and snow/vegetation/root/month indices to int32. Reject non-finite/out-of-range values or a distance from the nearest integer above `integer_tolerance`. |
| Root fractions | Normalize along `root_zone` where `Cv>0`, assigning floating-point residue to the largest component. Reject negative/non-finite fractions or nonpositive sums. |
| Active-cell flag | Set `run_cell` to the candidate domain mask after checking selected source-cell validity. |

Repairs operate only on extracted arrays. `Cv` and soil physical values retain their validation rules; snow-band source remains explicit.

### 4.2 MERIT DEM snow bands

New-basin templates set `[snow_bands] mode=merit_dem`. Target-cell boundaries are midpoints between adjacent centers. Native DEM windows are read and weighted by spherical latitude area and exact pixel/cell intersection. Preserve original DEM resolution for its elevation distribution.

Each active target cell has five equal-elevation bins from its valid minimum to maximum, including the maximum in the final bin. If relief is no greater than `minimum_elevation_range_m` (default 40 m), one band is used and remaining slots are zero. Statistics use valid DEM land in the complete target rectangle, without reconstructing a subcell basin polygon. Target mask/fraction/area remain unchanged; band fractions normalize over valid DEM area. `dem_valid_fraction` and per-cell NoData statistics record the represented area.

Finite below-sea-level elevations are retained. NoData is excluded. No valid elevation, missing coverage tiles or overlapping tiles stop the build, with no fallback to VICGlobal snow bands. `minimum_valid_fraction` can require more valid DEM area relative to full-cell area; its default zero still requires at least one valid pixel.

Use official complete square tiles, not fragments clipped to coastlines. Gaps between tile bounds are distinguished from ocean NoData inside tiles. Each target axis still requires at least two centers.

Band elevation is the area-weighted mean. The same DEM gives grid mean `elev`, equal to `sum(AreaFract*elevation)`. With no precipitation-elevation gradient supplied by the DEM, precipitation is uniform: **input `Pfactor=AreaFract`**, both summing to one. VIC converts these input fractions into runtime multipliers; do not write one into every input band. See [VIC snow-band definitions](https://vic.readthedocs.io/en/master/Documentation/Drivers/Classic/SnowBand/).

Inventory records intersecting DEM paths/sizes/mtimes/bounds/resolution and algorithm settings. Build writes `snow_band_report.json`. Validation checks DEM provenance, coverage, fractions, weighted elevation and source fingerprints. Historical configurations without `[snow_bands]` retain `vicglobal` mode; new templates explicitly choose DEM.

Tile windows are read for active target cells and partitioned in memory, retaining native pixels and NoData. `dem_window_cache_max_mb` defaults to 256 MiB across the calculation; zero disables it. Tiles exceeding the cache allowance fall back to per-cell reads without source copies or changed weights/bins. Report `performance` records read count/time, cache bytes and total time; the build manifest separately times source extraction, snow bands, output and validation.

## 5. Usage

### 5.1 Environment

From the checkout root, create a missing independent environment and install local source:

```bash
conda env create --prefix "$PWD/.venv/vic-parameter-prep" \
  -f preprocessing/vic_parameter_prep/environment.yml
.venv/vic-parameter-prep/bin/python -m pip install --no-deps --no-build-isolation \
  -e preprocessing/vic_parameter_prep
```

Use this checkout's interpreter. See [environment.yml](environment.yml) and [pyproject.toml](pyproject.toml). For manual GIS commands, clear inherited GIS variables in a scoped subshell and use the selected environment's own data paths; do not globally export another environment's PROJ/GDAL paths. The [bootstrap guide](../../docs/setup/bootstrap.md) describes isolation.

### 5.2 Case configuration

```bash
cp preprocessing/vic_parameter_prep/configs/vicglobal_target.ini \
  preprocessing/vic_parameter_prep/configs/my_basin.local.ini
```

| Section | Important settings |
| --- | --- |
| `[case]` | `id`, `grid_id` |
| `[paths]` | `source_parameters`, `source_domain`, `target_grid` (final routing domain), `output_root`, optional `promote_root` |
| `[source]` | `dataset`, `version`, optional source SHA-256 fields |
| `[domain]` | New basins use `mode=target`, `mask_source=target` |
| `[build]` | `method=nearest_profile`, repair switches, `integer_tolerance`, output filenames and compression |
| `[validation]` | `strict`, coordinate/fraction tolerances; failed strict checks return nonzero |
| `[snow_bands]` | `mode=merit_dem`, `dem_root`, `dem_pattern`, five `band_count` slots, relief/valid-area thresholds and cache budget |
| `[source_repair]` | `mode`; target+DEM defaults to `nearest_valid_profile_5x5`, other combinations to `disabled` |

Paths resolve from the INI and support environment variables and `~`. Verify the regional pair, final domain and DEM coverage first.

### 5.3 Build and review

From the checkout root:

```bash
export VICGLOBAL_ROOT=/path/to/VICGlobal
export MERIT_DEM_ROOT=/path/to/MERIT/DEM/tiles
.venv/vic-parameter-prep/bin/vic-parameter-prep inventory preprocessing/vic_parameter_prep/configs/my_basin.local.ini --json
.venv/vic-parameter-prep/bin/vic-parameter-prep build preprocessing/vic_parameter_prep/configs/my_basin.local.ini --run-id candidate_001
.venv/vic-parameter-prep/bin/vic-parameter-prep validate preprocessing/vic_parameter_prep/configs/my_basin.local.ini \
  --run-dir preprocessing/vic_parameter_prep/outputs/my_basin/candidate_001
```

Build validates automatically. Preserve failed directories for diagnosis and use a new run ID after correction. Revalidation requires unchanged original configuration and target grid; old runs lacking target hashes must be rebuilt.

`snow-bands <config> --run-id <id>` independently diagnoses the same DEM calculation and writes `products/snow_bands/snow_bands.nc`. Its success does not establish that complete VIC parameters are ready.

After acceptance, explicitly copy to a new product directory:

```bash
.venv/vic-parameter-prep/bin/vic-parameter-prep promote preprocessing/vic_parameter_prep/configs/my_basin.local.ini \
  --run-dir preprocessing/vic_parameter_prep/outputs/my_basin/candidate_001 \
  --destination /path/to/new/vic-parameter-product
```

Promotion requires successful validation and unchanged hashes, refuses existing targets, and does not change simulation/calibration configurations. Explicit full source hashing uses:

```bash
.venv/vic-parameter-prep/bin/vic-parameter-prep inventory preprocessing/vic_parameter_prep/configs/my_basin.local.ini --hash-source --json
```

## 6. Validation and evidence limits

Checks cover target coordinates/mask/fraction/area and positive area; required parameter dimensions, integer types and run-cell consistency; finite soil values, depths/conductivity and density/moisture relationships; vegetation fractions/class counts, roots and monthly LAI/albedo/coverage; DEM coverage, snow-area/precipitation conservation and weighted elevation; source mapping, target/config/product hashes and repair statistics.

Local synthetic NetCDF/GeoTIFF tests cover extraction, DEM area conservation, negative elevation, tile crossings, NoData, partial intersections, integrated build, revalidation and promotion:

```bash
.venv/vic-parameter-prep/bin/python -m unittest discover \
  -s preprocessing/vic_parameter_prep/tests -v
```

These detailed local tests, real-data acceptance records and logs are not distributed with the repository. A public clone should use its published portable tests. Passing preprocessing establishes the documented structural/numerical checks only. VIC execution and observation accuracy require separate evidence in each case's run directory.

## 7. Supported scope

| Mode | Use and boundary |
| --- | --- |
| `nearest_profile` + `domain.mode=target` | Current new-basin path; target domain supplies VIC/RVIC area weights |
| `domain.mode=source_nearest` | Explicit reproduction of old parameter baselines; nearest source fraction, spherical area recalculated with `earth_radius_m`, and selected `mask_source` |
| `aggregate_by_variable` | Reserved configuration interface; not implemented and fails explicitly at build |

Omitted `domain.mode` means `target`. Old coordinate/mask-only templates must add required domain fields or explicitly choose the old mode. Arbitrary projected grids, two-dimensional latitude/longitude and matching across longitude seams are unsupported. Nearest profiles preserve complete selected source properties; their basin suitability still requires subsequent modeling/evaluation.

### 7.1 VICGlobal source mask gaps

After selecting the nearest source center, invalid source `mask` or `run_cell` at an active target is handled by `[source_repair] mode`:

| Mode | Rule |
| --- | --- |
| `nearest_valid_profile_5x5` | Default for target+DEM. Search two source rows/columns in every direction around the nearest cell, clipped to source bounds. The 5x5 window defines the search extent. |
| `nearest_valid_profile` | Explicit distance/fraction policy. Default and maximum `max_distance_km` are 15; default and maximum `max_repaired_cell_fraction` are 0.05, measured over active target cells. |
| `disabled` | Stop at an invalid nearest source cell; default outside target+DEM. |

Both replacement modes use the same regional parameter/domain pair. Candidates sort by WGS84 surface distance to the target center, then source row/column, and undergo integer, root, soil and vegetation checks. Soil/vegetation/monthly parameters come together from the first valid profile. Elevation and snow bands still use MERIT DEM at the target location.

Replacement and directly supported cells share the same `Dsmax` rule: finite nonnegative values are accepted, explicitly marked missing values are excluded, and zero is preserved. Output active cells also require finite nonnegative `Dsmax`; ARNO produces zero bottom-layer baseflow when it is zero.

If any gap lacks a valid donor, build stops and retains found candidates in the report. `reports/source_repair.json` records cell-specific source, distance, policy and implementation fingerprint, with `applied_to_candidate` after successful application. Validation/promotion verify the report, source metadata and implementation fingerprint. Production mapping always uses the selected policy on the final MERIT routing domain.

## 8. Code entrypoints

| File | Responsibility |
| --- | --- |
| [cli.py](src/vic_parameter_prep/cli.py) | Inventory, build, validation, promotion and snow-band diagnosis |
| [config.py](src/vic_parameter_prep/config.py) | Configuration and paths |
| [pipeline.py](src/vic_parameter_prep/pipeline.py) | Source checks, mapping, domain alignment, candidate repairs and provenance |
| [validation.py](src/vic_parameter_prep/validation.py) | Structural, numerical and consistency checks |
| [snow_bands.py](src/vic_parameter_prep/snow_bands.py) | DEM reads, exact area weighting, bands and input fingerprints |
| Local `tests/test_vic_parameter_prep.py` | Synthetic regressions; not distributed |

See the upstream [routing preparation guide](../rvic_route_prep/README.md). Real-data evidence belongs in each exact case's run directory.
