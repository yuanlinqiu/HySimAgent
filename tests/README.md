# Regression tests

The root `tests/` directory is grouped by responsibility and checks behavior and failure boundaries with synthetic inputs.
These tests do not replace real basin execution, hydrological accuracy evaluation or optimizer convergence assessment.

| Directory | Coverage | Project-local Conda environment |
| --- | --- | --- |
| `workflow/` | Normal simulation, forcing publication and recovery, fixed analysis, configuration constraints | `.venv/rvic` |
| `models/` | Model source provenance, native MetSim VIC forcing, direct RVIC reading and restart | `.venv/rvic`; actual MetSim tests use `.venv/metsim` |
| `orchestration/` | Configuration parsing, GRDC task handoff, disabled legacy station-export entry point, VRT source inventory | `.venv/rvic`; VRT uses `.venv/route-prep` with rasterio |
| `calibration/` | Parameters and constraints, observations and station routing, SPOTPY, recovery and storage | `.venv/calibration` |

From the repository root, run the tests in their installed environments:

```bash
.venv/rvic/bin/python -m pytest -q tests/workflow tests/models tests/orchestration \
    --ignore=tests/models/test_metsim_vic_output.py --ignore=tests/orchestration/test_vrt_sources.py
.venv/metsim/bin/python tests/models/test_metsim_vic_output.py
.venv/route-prep/bin/python -m unittest discover -s tests/orchestration -p test_vrt_sources.py
.venv/calibration/bin/python -m pytest -q tests/calibration
```

To run one file, replace the directory with its path; add `--collect-only` to check collection without running tests.
The RVIC and calibration groups use pytest, which recursively collects pytest functions and unittest classes.
Do not substitute `unittest discover -s tests` for the directory commands above.
`test_metsim_vic_output.py` runs a small-grid calculation in the MetSim environment.
`test_vrt_sources.py` reads synthetic VRT rasters with rasterio in the routing environment. The commands above run these two tests separately.

Station configuration and observation thresholds are checked in `orchestration/test_config_inspection.py`; GRDC task identity and historical station-export boundaries are checked in `orchestration/test_station_task.py`.
Real RVIC parameter generation and unit-pulse checks remain in the preprocessing module's `test_grdc_station_parameters.py` and are not rerun in unified-task tests.
Regressions for supplemental GRDC search-window reads, genuinely insufficient coverage, pixel budgets and parent-domain pixel binding are in the preprocessing module's `test_grdc_search_window.py`; run them with `unittest discover` in `.venv/route-prep`.

`.gitignore` explicitly allows the distributed test files, including agent handoff, native MetSim output, direct RVIC reading and workflow-interface regressions. Local extension tests remain in their groups and are not distributed through Git.
Directory commands run all tests actually present locally, so test counts may differ between a fresh checkout and a workspace with local extensions.

Cross-year forcing publication, copying on filesystems without symlinks, partial failures and recovery belong in `workflow/test_simulation_workflow.py`; publication atomicity and ownership checks belong in `workflow/test_forcing_publication.py`. Do not add standalone scripts that merely duplicate these scenarios.

Preprocessing module tests remain in `preprocessing/*/tests/`; consult their module READMEs for environments and commands. Distributed unified-task regressions are in `tests/orchestration/` and `tests/workflow/`, using the commands above. Shared backend and CLI tests run with:

```bash
.venv/route-prep/bin/python -B -m unittest discover -s backend/tests -v
```

Native Harness tests require the corresponding explicitly configured local executable; the default backend command reports those skips. It does not make paid model calls.
