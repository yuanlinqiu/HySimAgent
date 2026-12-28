"""Read real NetCDF storage through the normal calibration preflight entry."""
from pathlib import Path
import sys

from netCDF4 import Dataset
import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts/calibration"))
from constraints import ParameterConstraints, ConstraintViolation
from settings import Parameter


def case_files(temp):
    parameters, domain = temp / "params.nc", temp / "domain.nc"
    for p in (parameters, domain):
        with Dataset(p, "w") as d:
            for dim, n in (("lat", 1), ("lon", 1), ("nlayer", 3), ("veg_class", 2), ("root_zone", 3)):
                d.createDimension(dim, n)
            spatial = ("lat", "lon")
            if p == domain:
                d.createVariable("mask", "i4", spatial)[:] = 1
                continue
            d.createVariable("run_cell", "i4", spatial)[:] = 1
            for name, value in dict(infilt=.2, Ds=.001, Dsmax=1., Ws=.9, c=2., dp=4.).items():
                d.createVariable(name, "f8", spatial)[:] = value
            for name, value in dict(bulk_density=1200., soil_density=2000., resid_moist=-99999.,
                                    Wpwp_FRACT=.3, Wcr_FRACT=.7, expt=10., Ksat=5., bubble=9.,
                                    quartz=.3, depth=1., init_moist=120.).items():
                d.createVariable(name, "f8", ("nlayer", *spatial), fill_value=-99999.)[:] = value
            d.createVariable("Cv", "f8", ("veg_class", *spatial))[:, 0, 0] = [1., 0.]
            for name in ("root_fract", "root_depth"):
                v = d.createVariable(name, "f8", ("veg_class", "root_zone", *spatial))
                v[:] = 1. if name == "root_depth" else .33333
    global_file = temp / "global.txt"
    constants = temp / "constants.txt"
    constants.write_text("SOIL_RESID_MOIST 0.01\n")
    global_file.write_text(f"FROZEN_SOIL FALSE\nCONSTANTS {constants}\n")
    binary = temp / "vic"
    binary.write_text("#!/bin/sh\nprintf 'VIC Driver : Image\\nVIC Git Tag : 5.1.0\\n'\n")
    binary.chmod(0o755)
    return {"vic": dict(domain=domain, parameters=parameters, global_template=global_file, binary=binary)}


def test_storage_sentinel_and_root_roundoff_use_audited_defaults(tmp_path):
    case = case_files(tmp_path)
    spec = Parameter("D3", "depth", 1., 1.5, 2)
    solver = ParameterConstraints.from_case(case, [spec])
    solver.validate({"D3": 1.1})
    warnings = solver.report()["native_warnings"]
    assert {w["rule"] for w in warnings} == {"image_residual_moisture_default", "image_root_fraction_roundoff"}
    assert np.all(solver.fields["resid_moist"] == .01)
    with Dataset(case["vic"]["parameters"]) as ds:
        assert np.all(ds["resid_moist"][:].data == -99999.)
    case["vic"]["binary"] = None
    with pytest.raises(ValueError, match="resid_moist"):
        ParameterConstraints.from_case(case, [spec])


def test_other_negative_values_or_lost_layer_roots_are_blocked(tmp_path):
    case = case_files(tmp_path)
    spec = Parameter("D3", "depth", 1., 1.5, 2)
    with Dataset(case["vic"]["parameters"], "a") as ds:
        ds["resid_moist"][:] = -9999.
    with pytest.raises(ConstraintViolation, match="soil_moisture_order"):
        ParameterConstraints.from_case(case, [spec])
    with Dataset(case["vic"]["parameters"], "a") as ds:
        ds["resid_moist"][:] = .01
        ds["root_fract"][0, :, 0, 0] = [.00006, .00006, .99988]
    solver = ParameterConstraints.from_case(case, [spec])
    with pytest.raises(ConstraintViolation, match="root_profile"):
        solver.validate({"D3": 1.1})


def test_zero_dsmax_fixed_preflight_preserves_source_and_search_bounds(tmp_path):
    case = case_files(tmp_path)
    with Dataset(case["vic"]["parameters"], "a") as ds:
        ds["Dsmax"][:] = 0.
    original = case["vic"]["parameters"].read_bytes()
    spec = Parameter("D3", "depth", 1., 1.5, 2)
    solver = ParameterConstraints.from_case(case, [spec])
    solver.validate({"D3": 1.1})
    assert np.all(solver.fields["Dsmax"] == 0.)
    assert all("Dsmax" not in str(w) for w in solver.report()["native_warnings"])
    assert case["vic"]["parameters"].read_bytes() == original
    assert (spec.lower, spec.upper) == (1., 1.5)
    with pytest.raises(ValueError):
        Parameter("Dsmax", "Dsmax", 0., 10.).validate()


@pytest.mark.parametrize("value", [-1., np.nan, np.inf, -np.inf])
def test_invalid_fixed_dsmax_is_still_rejected(tmp_path, value):
    case = case_files(tmp_path)
    with Dataset(case["vic"]["parameters"], "a") as ds:
        ds["Dsmax"][:] = value
    with pytest.raises((ValueError, ConstraintViolation)):
        ParameterConstraints.from_case(case, [Parameter("D3", "depth", 1., 1.5, 2)])


@pytest.mark.parametrize("name, marker", [("_FillValue", 0.), ("missing_value", 0.),
                                        ("_FillValue", 7.5), ("missing_value", 7.5)])
def test_declared_missing_fixed_dsmax_is_rejected(tmp_path, name, marker):
    case = case_files(tmp_path)
    with Dataset(case["vic"]["parameters"], "a") as ds:
        if name == "_FillValue":
            dimensions = ds["Dsmax"].dimensions
            ds.renameVariable("Dsmax", "Dsmax_original")
            ds.createVariable("Dsmax", "f8", dimensions, fill_value=marker)[:] = marker
        else:
            ds["Dsmax"][:] = marker
            ds["Dsmax"].missing_value = marker
        assert np.ma.getmaskarray(ds["Dsmax"][:]).all()
    with pytest.raises(ValueError, match="Missing or nonfinite active constraint field: Dsmax"):
        ParameterConstraints.from_case(case, [Parameter("D3", "depth", 1., 1.5, 2)])
