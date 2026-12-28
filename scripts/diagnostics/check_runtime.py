#!/usr/bin/env python3
"""Inspect a checkout's normal-workflow runtimes without installing or running models."""

import argparse
import json
import math
import os
from pathlib import Path
import platform
import re
import subprocess
import tempfile


ENVIRONMENTS = {
    "rvic": ("rvic", "src/rvic", "environment.yml",
             ["numpy", "pandas", "xarray", "netCDF4", "matplotlib"]),
    "route-prep": ("rvic_route_prep", "preprocessing/rvic_route_prep/src/rvic_route_prep",
                   "preprocessing/rvic_route_prep/environment.yml",
                   ["rasterio", "pyproj", "pyflwdir", "pyogrio", "shapely", "netCDF4"]),
    "vic-parameter-prep": ("vic_parameter_prep", "preprocessing/vic_parameter_prep/src/vic_parameter_prep",
                           "preprocessing/vic_parameter_prep/environment.yml",
                           ["numpy", "xarray", "rasterio", "pyproj", "netCDF4"]),
    "met-forcing-prep": ("met_forcing_prep", "preprocessing/met_forcing_prep/src/met_forcing_prep",
                         "preprocessing/met_forcing_prep/environment.yml",
                         ["numpy", "pandas", "xarray", "rasterio", "netCDF4"]),
    "metsim": ("metsim", "src/metsim", "scripts/metsim/environment.yml",
               ["numpy", "pandas", "xarray", "netCDF4", "numba", "dask", "scipy"]),
}
ISOLATED_VARIABLES = ("PYTHONPATH", "PYTHONHOME", "PYTHONOPTIMIZE", "PROJ_DATA", "PROJ_LIB", "GDAL_DATA")

# Run inside the target interpreter, never importing scientific packages in the
# bootstrap interpreter. Assertions check runtime facts, not just file presence.
PROBE = r'''
import importlib
import json
import math
from pathlib import Path
import sys

root, prefix, role, module, source, dependencies = json.loads(sys.argv[1])
root, prefix = Path(root), Path(prefix)
assert Path(sys.prefix).resolve() == prefix.resolve(), "Interpreter prefix mismatch"
assert (prefix / "conda-meta").is_dir(), "Not a Conda prefix"
package = importlib.import_module(module)
actual = Path(package.__file__).resolve().parent
assert actual == (root / source).resolve(), "Package imports from another checkout: " + str(actual)
versions = {}
for name in dependencies:
    imported = importlib.import_module(name)
    versions[name] = str(getattr(imported, "__version__", "not exposed"))
details = {"python": sys.version.split()[0], "prefix": str(prefix),
           "package_source": str(actual), "dependencies": versions}
if role == "rvic":
    from rvic.core.convolution_wrapper import rvic_convolve, LIBPATH, SHAREDOBJECT
    extension = (Path(LIBPATH) / SHAREDOBJECT).resolve()
    assert root.resolve() in extension.parents, "RVIC extension is outside this checkout"
    from rvic.parameters import parameters
    from rvic.convolution import convolution
    from rvic.core.plot_style import setup_plot_style
    details.update(extension=str(extension), font=setup_plot_style())
if role == "metsim":
    sys.path.insert(0, str(root / "scripts/metsim"))
    from metsim_runtime import load_metsim
    load_metsim()
if "pyproj" in dependencies:
    from pyproj import Transformer
    point = Transformer.from_crs(4326, 3857, always_xy=True).transform(1, 1, errcheck=True)
    assert all(math.isfinite(v) for v in point), "PROJ transform failed"
if "rasterio" in dependencies:
    from rasterio.warp import transform
    x, y = transform("EPSG:4326", "EPSG:3857", [1], [1])
    assert all(math.isfinite(v) for v in x + y), "GDAL transform failed"
print(json.dumps(details))
'''


def run_probe(name, command, root, env, timeout):
    result = {"name": name, "status": "blocked", "executable": command[0]}
    try:
        process = subprocess.run(command, cwd=root, env=env, text=True,
                                 capture_output=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired) as exc:
        result["reason"] = str(exc)
        return result
    result.update(returncode=process.returncode,
                  stdout=process.stdout.strip(), stderr=process.stderr.strip())
    if process.returncode == 0:
        result["status"] = "passed"
    return result


def inspect(root, vic_binary, timeout):
    required = ["MODELING.md", "AGENTS.md", "scripts/workflow/run_simulation.py",
                "scripts/orchestration/run_task.py"]
    required.extend(item[2] for item in ENVIRONMENTS.values())
    missing = [name for name in required if not (root / name).is_file()]
    checks = [{"name": "checkout", "status": "blocked" if missing else "passed",
               "missing_files": missing}]
    with tempfile.TemporaryDirectory(prefix="vic-runtime-check-") as temporary:
        for role, (module, source, specification, dependencies) in ENVIRONMENTS.items():
            prefix = root / ".venv" / role
            python = prefix / "bin/python"
            if not (prefix / "conda-meta").is_dir() or not python.is_file() or not os.access(python, os.X_OK):
                checks.append({"name": role, "status": "blocked", "prefix": str(prefix),
                               "reason": "Missing executable checkout-local Conda Python",
                               "specification": specification})
                continue
            env = {key: value for key, value in os.environ.items() if key not in ISOLATED_VARIABLES}
            env.update(PYTHONNOUSERSITE="1", PYTHONDONTWRITEBYTECODE="1",
                       MPLCONFIGDIR=temporary, MPLBACKEND="Agg",
                       PATH=str(prefix / "bin") + os.pathsep + env.get("PATH", ""))
            for key, directory in (("PROJ_DATA", "proj"), ("GDAL_DATA", "gdal")):
                path = prefix / "share" / directory
                if path.is_dir():
                    env[key] = str(path)
            payload = [str(root), str(prefix), role, module, source, dependencies]
            check = run_probe(role, [str(python), "-B", "-c", PROBE, json.dumps(payload)], root, env, timeout)
            if check["status"] == "passed":
                try:
                    check["details"] = json.loads(check["stdout"])
                except ValueError:
                    check.update(status="blocked", reason="Runtime probe did not return JSON")
                else:
                    del check["stdout"]
            checks.append(check)

        cdo = root / ".venv/rvic/bin/cdo"
        checks.append(run_probe("cdo", [str(cdo), "-V"], root, os.environ.copy(), timeout))
        if vic_binary is None:
            checks.append({"name": "vic", "status": "blocked",
                           "reason": "Supply --vic-binary with the actual VIC Image executable"})
        else:
            check = run_probe("vic", [str(vic_binary), "-v"], root, os.environ.copy(), timeout)
            check["binary"] = str(vic_binary)
            version = check.get("stdout", "") + "\n" + check.get("stderr", "")
            if check["status"] == "passed" and not re.search(r"(?im)^\s*VIC Driver\s*:\s*Image\s*$", version):
                check.update(status="blocked", reason="Version output does not identify the VIC Image driver")
            checks.append(check)
    return {
        "schema_version": 1,
        "status": "runtime_ready" if all(item["status"] == "passed" for item in checks) else "blocked",
        "scope": "Runtime probes only; no installation, source-data scan or simulation",
        "repo_root": str(root),
        "platform": {"system": platform.system(), "machine": platform.machine()},
        "isolated_inherited_variables": [key for key in ISOLATED_VARIABLES if key in os.environ],
        "checks": checks,
        "not_evaluated": ["Source data and coverage", "Basin request validation",
                          "Simulation preflight", "End-to-end execution", "Hydrological accuracy"],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--vic-binary", type=Path, help="Explicit VIC Image executable; no path guessing")
    parser.add_argument("--timeout", type=float, default=30, help="Seconds per probe (default: 30)")
    args = parser.parse_args()
    if not math.isfinite(args.timeout) or args.timeout <= 0:
        parser.error("--timeout must be finite and positive")
    report = inspect(args.repo_root.expanduser().resolve(),
                     args.vic_binary.expanduser().resolve() if args.vic_binary else None, args.timeout)
    print(json.dumps(report, indent=2))
    return 0 if report["status"] == "runtime_ready" else 2


if __name__ == "__main__":
    raise SystemExit(main())
