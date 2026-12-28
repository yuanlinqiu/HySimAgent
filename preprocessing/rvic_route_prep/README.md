# MERIT basin grids and RVIC parameter preparation

[Configure a basin](#configure-a-merit-case) · [Run and verify](#execute-and-recheck) · [Check outputs](#products-and-acceptance) · [GRDC stations](#grdc-station-suitability)

`rvic_route_prep` uses complete upstream MERIT-Basins polygons, the outlet reach and matching native MERIT Hydro D8/upstream area to construct a shared **0.1-degree latitude/longitude grid**, then invokes RVIC to build and validate unit hydrographs.

Start with the [MERIT template](configs/merit_vector_basin.ini), using `vector_reach` to identify the outlet. This module prepares grids/routing parameters; other entrypoints prepare meteorology, execute VIC and convolve runoff in RVIC.

GRDC, custom stations and coordinate requests select a MERIT reach through the [managed modeling entrypoint](../../MODELING.md). The backend models its complete upstream COMID domain and verifies station outlet/area on native D8.

## Input preparation

| Input | Requirement |
| --- | --- |
| Complete upstream polygons | All upstream MERIT-Basins unit catchments for the target COMID, merged with explicit CRS and a unique integer/string ID |
| Outlet reach | One `LineString` with the same COMID and explicit CRS |
| Native D8 | MERIT Hydro three-arcsecond direction, `encoding = arcgis`, covering basin and buffer |
| Upstream drainage area | Official MERIT Hydro `upa` in km2, matching D8 version/grid and basin/buffer coverage |
| UH_BOX | Within-cell runoff unit hydrograph; shared example [UH_all.txt](unit_hydrographs/UH_all.txt) |

A pre-existing domain or elevation raster is not required by this module. If only source partitions are available, [automatic input preparation](../../docs/orchestration/INPUT_PREPARATION.md) traces upstream topology, checks both link directions, merges polygons, extracts paired D8/upa windows and creates normal-simulation configuration.

## Install checkout-local environments

Run from the **repository root**. Routing and RVIC use independent prefixes; RVIC needs a C compiler activated for installation.

```bash
conda env create --prefix "$PWD/.venv/route-prep" \
  -f preprocessing/rvic_route_prep/environment.yml
"$PWD/.venv/route-prep/bin/python" -m pip install --no-deps --no-build-isolation \
  -e preprocessing/rvic_route_prep
conda env create --prefix "$PWD/.venv/rvic" \
  -f environment.yml
conda run --prefix "$PWD/.venv/rvic" --no-capture-output "$PWD/.venv/rvic/bin/python" -m pip install --no-deps --no-build-isolation -e .
conda run --prefix "$PWD/.venv/rvic" --no-capture-output bash scripts/rvic/compile_cext.sh
```

`.venv/route-prep` handles vectors, rasters, grids and checks; `.venv/rvic` runs bundled RVIC, its C extension and CDO. Specify the appropriate interpreter explicitly.

## Configure a MERIT case

```bash
cp preprocessing/rvic_route_prep/configs/merit_vector_basin.ini \
  preprocessing/rvic_route_prep/configs/my_merit.local.ini
```

Fill actual values. **Data paths resolve relative to the INI directory**, with environment-variable and `~` expansion.

| Section | Fields to check |
| --- | --- |
| `[case]` | `id`, `run_id`, `output_root`; put large data/products on the data disk |
| `[basin]` | Complete upstream `path`, `id_field`, `id`; `layer` for multilayer files |
| `[source]` | `dataset`, `version`, `direction`, `upstream_area`, `area_units`; MERIT uses `encoding = arcgis` |
| `[outlet]` | `mode = vector_reach`, `reach`, `id_field`, `id`; reach and basin IDs must match |
| `[build]` | `buffer_m`, `max_native_pixels`, `plots`, based on window/memory budget |
| `[rvic]` | Absolute checkout `.venv/rvic/bin/python` in `command`; verify `uh_box` and routing parameters |

The template uses a 0.1-degree grid and 10,000 m outlet search radius; buffer distance must be at least the search radius. Keep outlet rules consistent within a validation batch; stop and preserve diagnostics for ambiguous candidates or inconsistent inputs.

Example RVIC settings are velocity 1.5 m/s, diffusivity 800 m2/s, daily time step, 50-day basin unit hydrograph and five-day within-cell hydrograph. Confirm suitability for the target basin rather than treating examples as calibrated values.

## Execute and recheck

Verify COMID, versions, paths, outputs and memory budget, then inspect with `inventory`. Use a scoped shell for interpreter/GIS/CDO settings so they do not contaminate other environments:

```bash
(
ROUTE_PREP_PREFIX="$PWD/.venv/route-prep"
ROUTE_RVIC_PREFIX="$PWD/.venv/rvic"
unset PYTHONPATH PYTHONHOME PROJ_LIB LD_LIBRARY_PATH
export PYTHONNOUSERSITE=1
export PROJ_DATA="$ROUTE_PREP_PREFIX/share/proj"
export GDAL_DATA="$ROUTE_PREP_PREFIX/share/gdal"
export PATH="$ROUTE_RVIC_PREFIX/bin:/usr/bin:/bin"
ROUTE_CONFIG=preprocessing/rvic_route_prep/configs/my_merit.local.ini

"$ROUTE_PREP_PREFIX/bin/python" -m rvic_route_prep inventory "$ROUTE_CONFIG" --json
"$ROUTE_PREP_PREFIX/bin/python" -m rvic_route_prep run "$ROUTE_CONFIG" --run-id candidate_001
"$ROUTE_PREP_PREFIX/bin/python" -m rvic_route_prep validate "$ROUTE_CONFIG" \
  --run-id candidate_001 --parameters
)
```

`run` constructs grids then RVIC parameters. For separate inspection, use `build` followed by `parameters` with the same configuration/Run ID. `validate --parameters` checks existing unit hydrographs without rebuilding them.

Outputs go to `<output_root>/<case.id>/<run_id>/`. Changed configuration, data or implementation requires a new Run ID; retain failed directories/logs.

## Products and acceptance

| Product | Purpose |
| --- | --- |
| `outputs/domain.nc` | Final common coordinates, full cell area, basin fractions and active mask for VIC/RVIC |
| `outputs/rout_params.nc` | Coarse D8, routing distance and accumulated area for RVIC parameter generation |
| `rvic/params/*.nc` | Generated unit hydrographs for convolution |
| `inputs/Station.csv` | Known outlet's coarse-cell center; a dataset outlet, not necessarily an observation station |
| `manifest.json`, `reports/` | Status, fingerprints, validation and model logs |

The final MERIT domain comes from the selected outlet's complete native D8 upstream footprint. `domain_polygon.nc` is only a comparison with input polygons; original D8 is unchanged. Routing distance uses coarse-cell center distances; the outlet uses a virtual neighboring center along the native direction.

Check all three records: manifest status `parameters_validated`, base validation `passed`, and `reports/rvic_validation.json` `passed`. Checks cover polygon/native-D8 consistency, acyclic single-outlet topology, positive distances, source-cell coverage, finite nonnegative unit hydrographs and area weights. Hydrological accuracy requires subsequent simulation/observation evaluation.

## Historical validation records

On 2026-10-05, routing construction, actual RVIC parameter generation and checks were completed for 31 original MERIT cases and 12 additional larger basins. The latter covered 18,736-42,044 km2 with 191-854 active cells. See the [original-case summary](configs/merit_20261005.reference.json) and [holdout summary](configs/merit_holdout_20261005.reference.json).

Detailed configurations, manifests, reports and logs remain at their recorded output locations and are not bundled public evidence. New cases require independent acceptance; these historical checks do not certify this release candidate.

## GRDC station suitability

`grdc-check` evaluates geometry and calibration observation coverage. `grdc-parameters` builds routing inputs for eligible upstream stations. See [grdc_spatial.ini](configs/grdc_spatial.ini), [GRDC rules](GRDC.md) and the [calibration entrypoint](../../docs/calibration/README.md).
