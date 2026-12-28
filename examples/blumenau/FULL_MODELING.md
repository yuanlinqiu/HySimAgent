# BLUMENAU full-period calibration and validation

[Planning request](prompts/full-modeling.md) · [Station configuration](full-calibration.json) · [Historical run](historical/README.md)

Use this guide to plan a new run at GRDC station 3653352. It requires additional weather data, authorized discharge observations and a separate execution budget. The current release has not repeated the [historical experiment](historical/provenance.json).

| Stage | Dates, inclusive | Use |
| --- | --- | --- |
| MetSim initialization | 2000-10-03 to 2000-12-31 | 90 preceding days of weather |
| VIC warm-up | 2001-01-01 to 2002-12-31 | Initialize each candidate before observation scoring |
| Calibration | 2003-01-01 to 2010-12-31 | Select the parameter set using calibration-period KGE 2009 |
| Independent validation | 2011-01-01 to 2015-12-31 | Score the selected parameters on held-out observations |

## Register the required local inputs

### Basin and weather

Register the spatial inputs in the [data-source profile](../../config/tasks/data-sources.example.json). Use the [v6 spatial inputs](DATA.md#spatial-coverage) for partition 64 and VICGlobal v1.6d for South America. The following paths are relative to the unpacked v6 directory. Set absolute paths in your profile as in [configure.py](configure.py).

| Field | Regional input |
| --- | --- |
| `spatial.merit_root` | `MERIT/Basins/pfaf_level_02` |
| `sources.hydro.direction` | `MERIT/Hydro/direction.tif` |
| `sources.hydro.upstream_area` | `MERIT/Hydro/upstream_area.tif` |
| `sources.merit_dem.root` and `pattern` | `MERIT/DEM` and `*_dem.vrt` |

Use the regional spatial paths with your own weather and station profiles. The station marker in the short example has no observed flows.

- The archive covers [2009 and 2010 only](source-package-manifest.json). Obtain authorized daily [MSWEP V280 precipitation](https://www.gloh2o.org/mswep/) and [MSWX V100 temperature extremes and wind](https://www.gloh2o.org/mswx/) for the remaining years.
- [Prepare complete annual files](../../preprocessing/met_forcing_prep/README.md#blumenau-prepared-annual-files) for 2000–2015. Keep daily values, units, missing flags and native coordinates. The first required weather day is 3 October 2000.
- Check all four variables against the daily sources, including leap days and provenance, before registering `mswep-mswx-yearly`. Record the [MSWEP UTC-day assumption](DATA.md#daily-meteorology-stored-by-year).

### Observed discharge

Obtain BLUMENAU metadata and daily discharge from the [GRDC Data Portal](https://grdc.bafg.de/data/data_portal/). Verify the [station identity, coordinates and area](VERIFICATION.md#station-and-outlet). Preserve the original `Value` field, dates, units, missing flags, valid zeros and gaps. Keep observations, the station catalog and paired data private.

1. Create `<grdc-root>/index/stations.csv` with `grdc_no`, `station_name`, `river_name`, `country`, `longitude`, `latitude`, `catchment_area_km2` and `daily_path`.
2. Store the files under `<grdc-root>`. Resolve `daily_path` relative to that root and register the index as `spatial.grdc_stations`.
3. Check [daily coverage](../../preprocessing/rvic_route_prep/GRDC.md) separately for each scoring period. The draft requires at least 60% valid calendar days for calibration. Record validation coverage separately.

### Execution settings

Install [the model environments and VIC](../../docs/setup/bootstrap.md) and the [calibration environment](../../scripts/calibration/environment.yml). The short-run setup script omits the calibration interpreter.

Create a separate [workflow profile](../../config/tasks/workbench-workflow.example.json). Enable it and set `calibration_python`, the runtime paths, data-source profile, `vicglobal_regions["64"]` to `samerica` and writable output locations. Link the workflow and spatial profiles in an [execution registration](../../config/tasks/workbench-execution.example.json). Check available storage and resource limits.

## Prepare the station draft

From the repository root, set `FULL_REGISTRATION` to the absolute path of the local full-period execution registration. The following commands inspect capabilities and save a draft.

```sh
.venv/route-prep/bin/python -m backend.run_cli --registration "$FULL_REGISTRATION" capabilities
.venv/route-prep/bin/python -m backend.run_cli --registration "$FULL_REGISTRATION" draft --input examples/blumenau/full-calibration.json
```

Use the returned draft ID and revision to [review the reach and native outlet](../../docs/orchestration/WORKBENCH.md#requirements-spatial-review-and-final-configuration). Verify the upstream domain, observation binding and weather coverage. Check for a 0.1° grid, six-hour VIC calculations and daily routed flows.

## Review the calibration plan

| Setting | Historical design |
| --- | --- |
| Search | CMA-ES, six parameter bounds, 50 candidate evaluations |
| Objective | Minimize `1 − KGE(2009)` over the calibration period |
| Optimizer | Seed 42, population of nine for six enabled parameters |
| Concurrency | Three candidates, two VIC threads each, six cores in total |
| Independent rerun | One full-period run with the selected parameters and two VIC threads |
| Total deadline | 86,400 seconds for the original submission |

Check the [optimizer defaults](../../config/calibration/managed-point.defaults.ini) against the generated plan. Obtain approval for the new plan and its actual time budget before submission. Reserve validation observations for independent evaluation.

Record the run IDs, resolved outlet, input versions, candidate count, separate rerun receipt, coverage and period scores. Follow the [calibration checks](../../docs/calibration/README.md) to verify the manifest, selected parameters and independent acceptance.
