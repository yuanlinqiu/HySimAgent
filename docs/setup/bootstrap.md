# Environment setup

Run these commands from the HySimAgent repository root on Linux x86-64. A trial needs five [Conda environments](#2-five-independent-conda-environments) and the [VIC Image executable](#3-vic-image-and-fonts). The [runtime check](#check-the-installation) requires no basin data.

## 1. Host and storage

Check `uname -sm`, `command -v conda`, `conda --version`, `git status --short` and available space on the output disk. If needed, follow the [Linux installation instructions](https://docs.conda.io/projects/conda/en/stable/user-guide/install/linux.html) for Conda. Record the installer version and user-local prefix. Use that installation's shell hook if required.

Keep datasets, outputs and logs on a separate data disk. The environment specifications omit VIC source, its build toolchain and basin data. Obtain missing data separately under the provider's terms.

Before installation, system Python 3 can run the diagnostic below. Exit code 2 is expected for missing environments and the omitted VIC path. Use the project interpreters for all scientific commands.

```bash
python3 -B scripts/diagnostics/check_runtime.py
```

## 2. Five independent Conda environments

Create **only missing environments**. Inspect existing ones first. Preserve their package inventories and runtime records before any authorized rebuild.

```bash
conda env create --prefix "$PWD/.venv/rvic" -f environment.yml
conda env create --prefix "$PWD/.venv/route-prep" -f preprocessing/rvic_route_prep/environment.yml
conda env create --prefix "$PWD/.venv/vic-parameter-prep" -f preprocessing/vic_parameter_prep/environment.yml
conda env create --prefix "$PWD/.venv/met-forcing-prep" -f preprocessing/met_forcing_prep/environment.yml
conda env create --prefix "$PWD/.venv/metsim" -f scripts/metsim/environment.yml
```

The first RVIC environment solve can take several minutes. If channel mixing slows the solve, keep the log and retry the same specification with process-local `CONDA_CHANNEL_PRIORITY=strict`. Preserve dependency versions and the existing global Conda configuration.

If Conda tries to download a channel named `nodefaults`, see the [channel workaround](#conda-channel-error).

### Install the local packages

Install RVIC from the repository root. Use `conda run` to activate its compiler and point `compile_cext.sh` to the correct Python. The subshell isolates changes to Python and GIS environment variables.

```bash
(
  unset PYTHONPATH PYTHONHOME PROJ_DATA PROJ_LIB GDAL_DATA
  export PYTHONNOUSERSITE=1
  export RVIC_PYTHON="$PWD/.venv/rvic/bin/python"
  conda run --prefix "$PWD/.venv/rvic" --no-capture-output "$RVIC_PYTHON" -m pip install --no-deps --no-build-isolation -e .
  conda run --prefix "$PWD/.venv/rvic" --no-capture-output bash scripts/rvic/compile_cext.sh
  .venv/route-prep/bin/python -m pip install --no-deps --no-build-isolation -e preprocessing/rvic_route_prep
  .venv/vic-parameter-prep/bin/python -m pip install --no-deps --no-build-isolation -e preprocessing/vic_parameter_prep
  .venv/met-forcing-prep/bin/python -m pip install --no-deps --no-build-isolation -e 'preprocessing/met_forcing_prep[download]'
  .venv/metsim/bin/python -m pip install --no-deps --no-build-isolation -e src/metsim
)
```

The meteorology installation needs no CDS credentials and downloads no weather data. All five interpreters and three preprocessing profiles are required even for `forcing=reuse`. Add a calibration environment only for [calibration](../calibration/README.md).

### Register the checkout interpreters for the web launcher

For `frontend/launch.sh`, register the interpreters in the private `.venv/runtime.environments.local.json`. The launcher reads `environments.route-prep.python`. After installing all five environments, run this block only if the file is missing. The diagnostic does not create it.

```bash
.venv/route-prep/bin/python - <<'PY'
from pathlib import Path
import json
import os

root = Path.cwd().resolve()
profile = root / '.venv/runtime.environments.local.json'
specifications = {
    'rvic': 'environment.yml',
    'route-prep': 'preprocessing/rvic_route_prep/environment.yml',
    'vic-parameter-prep': 'preprocessing/vic_parameter_prep/environment.yml',
    'met-forcing-prep': 'preprocessing/met_forcing_prep/environment.yml',
    'metsim': 'scripts/metsim/environment.yml',
}
entries = {}
for name, specification in specifications.items():
    interpreter = root / '.venv' / name / 'bin/python'
    if not interpreter.is_file() or not os.access(interpreter, os.X_OK):
        raise SystemExit(f'Missing executable interpreter: {interpreter}')
    entries[name] = {'python': str(interpreter), 'specification': str(root / specification)}
with profile.open('x', encoding='utf-8') as stream:
    json.dump({'schema_version': 1, 'environments': entries}, stream, indent=2)
    stream.write('\n')
print(profile)
PY
```

Preserve existing settings. This file lists interpreters only. Configure [model connections](../configuration/harness.md) and [basin inputs](../configuration/basins.md#raw-source-registration) separately. See the [web launcher](../../frontend/README.md#launch) for port and registration options.

## 3. VIC Image and fonts

VIC is an external dependency. This repository does not contain its C source or a portable executable. Use the official [UW-Hydro/VIC repository](https://github.com/UW-Hydro/VIC), release [5.1.0](https://github.com/UW-Hydro/VIC/releases/tag/5.1.0), pinned to commit `14a371a8dbee7ea834152f8ac65e2d6d54a9c30a`.

### Prepare the build tools

The Image driver needs Git, Make, an OpenMP-capable C compiler, MPI C compiler/runtime and NetCDF-C headers/libraries with `nc-config`. They are separate from the RVIC Python environment. On Debian/Ubuntu, the corresponding system packages commonly include `git`, `build-essential`, `openmpi-bin`, `libopenmpi-dev` and `libnetcdf-dev`. Ask the machine owner to install missing packages or use a local toolchain. Check `make --version`, `mpicc --version`, `nc-config --version` and the actual library paths before building.

To build without administrator access, install the compiler and libraries in a separate Conda prefix. The NetCDF C library package is `libnetcdf` on Conda and `libnetcdf-dev` on Debian/Ubuntu. Activate the compiler/MPI environment before running the source-build commands below.

```bash
VIC_TOOLCHAIN=/absolute/path/to/tools/vic-build
conda create --prefix "$VIC_TOOLCHAIN" --override-channels --strict-channel-priority \
  -c conda-forge git make openmpi libnetcdf c-compiler pkg-config
conda activate "$VIC_TOOLCHAIN"
```

Only the [npm-based Coding Agent installation](../configuration/harness.md) needs Node.js here.

### Build VIC Image

Choose a new external source directory and substitute its absolute path below. Check the commit before running the build commands.

```bash
VIC_SOURCE=/absolute/path/to/external/VIC-5.1.0
git clone --branch 5.1.0 --single-branch https://github.com/UW-Hydro/VIC.git "$VIC_SOURCE"
git -C "$VIC_SOURCE" rev-parse HEAD
# The preceding result must be 14a371a8dbee7ea834152f8ac65e2d6d54a9c30a.
# Stop if it differs; do not continue with an unverified source revision.
(
  cd "$VIC_SOURCE/vic/drivers/image"
  make -j4 MPICC="$(command -v mpicc)" \
    NC_CFLAGS="$(nc-config --cflags) -fcommon" \
    NC_LIBS="$(nc-config --libs)" \
    ROUT=rout_stub GIT_VERSION=5.1.0-g14a371a
)
export VIC_BINARY="$VIC_SOURCE/vic/drivers/image/vic_image.exe"
"$VIC_BINARY" -v
```

If Git is unavailable, use the [official source archive at the same commit](https://codeload.github.com/UW-Hydro/VIC/tar.gz/14a371a8dbee7ea834152f8ac65e2d6d54a9c30a). Save it to a new file, inspect the paths and extract into a new external directory. Record the exact URL and local SHA-256. This hash tracks your copy. A locally computed hash cannot establish an upstream signature. The archive lacks Git metadata for `rev-parse`. Set `VIC_SOURCE` to the extracted directory and resume at the subshell that enters `vic/drivers/image`.

`ROUT=rout_stub` disables VIC's internal routing for this Image build. HySimAgent routes the VIC output with RVIC. The pinned source requires `-fcommon` with modern GCC defaults. Known working toolchains include GCC 11.4, OpenMPI 4.1.2 and NetCDF-C 4.8.1, and GCC 15.3.0, OpenMPI 5.0.11 and NetCDF-C 4.10.1. The latter reproduced all 60 daily flows in the [BLUMENAU reference](../../examples/blumenau/reference/README.md). VIC's displayed version text can differ from the release tag. Record the source commit, build arguments, executable checksum and full `-v` output.

For BLUMENAU, supply `VIC_BINARY` to the [case configuration script](../../examples/blumenau/README.md#configure-a-local-installation). For your own basin, set `input_preparation.runtime.vic_binary` in `config/tasks/workbench-workflow.local.json` or the registry for your task. Check that the executable can load its MPI and NetCDF libraries in the execution environment.

Use the bundled `src/rvic` and `src/metsim` from step 2. Substituting upstream [RVIC](https://github.com/UW-Hydro/RVIC) or [MetSim](https://github.com/UW-Hydro/MetSim) can change results. Retain the [third-party licenses and provenance notices](../../THIRD_PARTY_NOTICES.md).

### Check the installation

Plots use Matplotlib's bundled DejaVu Sans by default, including on headless systems. For other glyphs, set `VIC_PLOT_FONT` to an existing TTF or TTC file. Run the diagnostic with your VIC executable.

```bash
.venv/rvic/bin/python -B scripts/diagnostics/check_runtime.py --vic-binary "$VIC_BINARY"
```

The diagnostic checks each Conda prefix, package imports and source locations,
the RVIC C extension, plotting font, GIS transforms, CDO and VIC `-v`. It removes
inherited Python and GIS data variables for Python probes, uses each GIS prefix's
own PROJ/GDAL directories, and confines Matplotlib caches to a temporary directory.
It leaves the VIC process's library environment intact for MPI/module deployments.
Save its stdout JSON to a **new** local evidence file when needed. It does not
change the caller's shell environment or repair failed probes.

For manual routing use the scoped environment in
`preprocessing/rvic_route_prep/README.md`. The unified runner handles the route
child's PROJ database itself. Do not export one environment's GIS paths globally
for all five environments.

## 4. Entry points and reproducibility evidence

The following commands check CLI startup without basin data or a model run.

```bash
.venv/route-prep/bin/python -B -m rvic_route_prep --help
.venv/vic-parameter-prep/bin/python -B -m vic_parameter_prep --help
.venv/met-forcing-prep/bin/python -B -m met_forcing_prep --help
.venv/rvic/bin/python -B scripts/orchestration/run_task.py --help
.venv/route-prep/bin/python -B -m backend.run_cli --help
.venv/route-prep/bin/python -B scripts/orchestration/prepare_inputs.py --help
```

Record the platform, Conda version, environment specifications, import paths, Git revision and local changes. For each environment, save `conda list --prefix ... --explicit` privately and redact credentials before sharing. A successful `--help` or `runtime_ready` leaves basin coverage and simulation results untested.

When the diagnostic reports `runtime_ready`, continue with the [BLUMENAU case](../../examples/blumenau/README.md) or [register your own basin](FIRST_RUN.md#3-register-the-local-inputs-and-programs). For a setup-only request, finish with the environment and [input inventory](local-inputs.md). Obtain authorization before preparing or running a basin.

## Conda channel error

Miniforge with Conda 26.9.4 can interpret the `nodefaults` marker as a channel and return HTTP 503 for `conda.anaconda.org/nodefaults/linux-64/repodata.json`. If this exact channel appears in the error, check `conda config --show channels`. With `conda-forge` as the only configured channel, run the following from the checkout root. It removes the marker from temporary copies of the five specifications, preserves every dependency and creates only missing prefixes.

```bash
(
  set -eu
  mkdir -p .venv
  specs=$(mktemp -d "$PWD/.venv/channel-specs.XXXXXX")
  while read -r name source; do
    sed '/^  - nodefaults$/d' "$source" > "$specs/$name.yml"
    prefix="$PWD/.venv/$name"
    if [ ! -e "$prefix" ]; then
      conda env create --prefix "$prefix" -f "$specs/$name.yml" </dev/null
    fi
  done <<'SPECS'
rvic environment.yml
route-prep preprocessing/rvic_route_prep/environment.yml
vic-parameter-prep preprocessing/vic_parameter_prep/environment.yml
met-forcing-prep preprocessing/met_forcing_prep/environment.yml
metsim scripts/metsim/environment.yml
SPECS
)
```

Check the source column with `conda list --prefix "$PWD/.venv/rvic" --show-channel-urls`, substituting each prefix name. For this workaround, Conda package records should point to `conda-forge`. Inspect any existing or incomplete prefix before [installing the local packages](#install-the-local-packages).
