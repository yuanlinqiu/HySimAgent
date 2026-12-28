# Project-maintained MetSim

The `metsim` Python package is maintained in `src/metsim/`, alongside
`src/rvic/`. This is version `2.4.4-x`, based on upstream MetSim 2.4.4.
Python package metadata uses `2.4.4+x` to comply with PEP 440; the model and
`ms --version` display `2.4.4-x`.
Upstream revision and source checksums are recorded in `UPSTREAM.json`.
The upstream GPL-3.0-or-later license and copyright notices are retained.

## Installation

Manage dependencies in the independent project Conda prefix. From the repository
root:

```bash
conda env create --prefix "$PWD/.venv/metsim" -f scripts/metsim/environment.yml
.venv/metsim/bin/python -m pip install --no-deps --no-build-isolation -e src/metsim
.venv/metsim/bin/python -c "import metsim; print(metsim.__version__, metsim.__file__)"
```

For an existing environment containing the upstream Conda `metsim` package,
export its specification and preserve a rollback copy before migration. Remove
that package with Conda, retain its dependencies, then install this source:

```bash
conda remove --prefix "$PWD/.venv/metsim" --force-remove metsim
.venv/metsim/bin/python -m pip install --no-deps --no-build-isolation -e src/metsim
```

Set `[runtime] metsim_python` to this prefix's interpreter. Both normal-simulation
preflight and the shared forcing entrypoint require the imported module to resolve to
this checkout's `src/metsim/`. They reject upstream installations and other
checkouts. No `PYTHONPATH` override is needed. The standalone upstream `ms` CLI
is also installed. RVIC remains independently installed with `-e .` in `.venv/rvic`.

## Maintained changes

- Use signed bytes for the sunrise/sunset binary mask and its differences.
- Compile local-time shortwave accumulation with the existing Numba dependency,
  preserving multiplication and sequential summation order without `fastmath`.
  Daily weights are not expanded into a complete 30-second record. UTC shifting
  retains the original implementation.
- Cache solar-geometry and shortwave machine code between compatible processes.
  The first call still compiles. Keep the cache on a writable local filesystem;
  clear it after changing imported constants or runtime dependencies.
- `out_format=vic5` writes the final `out_prefix` + year + `.nc` files directly,
  using the existing chunk writer. The profile fixes seven float32 VIC forcing
  variables, six-hour period-beginning local time labels, Gregorian dates,
  float64 time coordinates and explicit NaN missing values. Precipitation is
  the amount in each six-hour step (`mm`); VP and pressure are `kPa`.
- Convert vapor pressure at the output boundary using its actual internal unit.
  Subdaily disaggregated values are already kPa: the VIC profile writes these
  values with one float32 rounding. Daily MTCLIM values are Pa and are converted
  to kPa when that output unit is requested. Humidity and longwave calculations
  keep their existing internal kPa values; the physical kernel is unchanged.
  Unit handling uses no magnitude threshold. The former two-stage VP rounding
  is retired and has no compatibility mode.

`scripts/metsim/run_metsim.py` prepares checked daily inputs and 90-day
history, then selects the native VIC output profile. It no longer creates a
raw annual output followed by a second annual rewrite. Remove the old
`vp_multiplier_to_kpa` setting; `--convert-existing` and
`--keep-metsim-output` now give explicit migration errors. Regenerate old raw
outputs in a new attempt. The prepared precipitation conversion factor remains
explicit and must match the input units; prepared temperatures must be C/degC
and wind must be m/s.

Normal-simulation and orchestration fingerprints include both model source
trees. Source or environment changes require a new attempt; historical manifests
and runs are preserved.

Build the independent wheel from the repository root:

```bash
.venv/metsim/bin/python -m pip wheel --no-deps --no-build-isolation \
  --wheel-dir dist src/metsim
```

The repository's root source distribution also includes this
tree, its packaging metadata and license. The root RVIC wheel and MetSim wheel
have separate dependencies and installation targets.

## Numerical regression

Given a pristine 2.4.4 snapshot containing a `metsim/` package:

```bash
.venv/metsim/bin/python src/metsim/tests/check_upstream_equivalence.py \
  --baseline-dir /path/to/pristine-snapshot
```

The check covers polar and temperate latitudes, leap and non-leap dates,
float32/float64 daily inputs, five time steps, local/UTC time and missing values.
This solar-geometry and radiation check requires exact array equality. Test the
native VIC writer and daily/subdaily vapor-pressure boundary with the project's
MetSim interpreter:

```bash
.venv/metsim/bin/python tests/models/test_metsim_vic_output.py
```

That test runs small masked domains across leap-day and year boundaries, checks
values against the internal model results with a single final float32 rounding,
verifies precipitation conservation and the file contract, and rejects overwriting
existing products. Acceptance requires correct units, decoded times, grid
coordinates, masks and active-cell values. Historical forcing and downstream
products are comparison baselines for assessing numerical differences; reproducing
their former VP rounding is not an acceptance target. Report forcing differences
and their downstream effects separately, and use identical forcing to isolate
the VIC/RVIC handoff from changes in forcing precision.
Cold compilation and cached timings must be reported separately. Numerical
equivalence and reproducible execution do not establish hydrological accuracy.
