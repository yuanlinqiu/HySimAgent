"""Image source checks exercised on a complete, synthetic VICGlobal grid cell."""
from configparser import ConfigParser
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest

import netCDF4
import numpy as np
import xarray as xr

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from vic_parameter_prep.config import NEAREST_VALID_PROFILE_5X5, SourceRepairConfig, load_config
from vic_parameter_prep.pipeline import TargetGrid, _sample_variable
from vic_parameter_prep.source_repair import SourcePair
from vic_parameter_prep.validation import _check_parameters


def source_cell():
    dataset = xr.Dataset(coords=dict(lat=[1.], lon=[2.]))
    sizes = dict(nlayer=3, root_zone=3, veg_class=17, snow_band=5, month=12, lat=1, lon=1)

    def add(name, dims, value):
        dims = tuple(dims.split()) + ("lat", "lon")
        dataset[name] = dims, np.full(tuple(sizes[d] for d in dims), value)

    for name in ("run_cell", "gridcell", "fs_active", "Nveg"):
        add(name, "", 1)
    for name in ("infilt", "Ds", "Dsmax", "Ws", "c", "elev"):
        add(name, "", .5)
    for name, value in (("depth", 1.), ("Ksat", 1.), ("bulk_density", 1.),
                        ("soil_density", 2.), ("Wcr_FRACT", .5), ("Wpwp_FRACT", .3),
                        ("resid_moist", 0.)):
        add(name, "nlayer", value)
    add("overstory", "veg_class", 0)
    add("Cv", "veg_class", np.nan)
    dataset.Cv.values[0] = .99999
    for name in ("AreaFract", "Pfactor"):
        add(name, "snow_band", .19999)
    add("root_depth", "veg_class root_zone", 1.)
    add("root_fract", "veg_class root_zone", 1./3)
    dataset.root_fract.values[0, 0] -= .00002
    for name in ("LAI", "albedo", "fcanopy"):
        add(name, "veg_class month", .5)
    return dataset


def issues_for(dataset, mode="vicglobal"):
    target = TargetGrid(dataset.lat.values, dataset.lon.values, None)
    config = SimpleNamespace(validation=SimpleNamespace(fraction_tolerance=1e-6, coordinate_tolerance_deg=1e-9),
                             snow_bands=SimpleNamespace(mode=mode, minimum_valid_fraction=.5))
    issues = []
    _check_parameters(config, Path("test.nc"), None, issues, in_memory=dataset, target=target)
    return issues


class TestImageDefaults(unittest.TestCase):
    def test_inherited_roundoff_warns_and_preserves_source(self):
        data = source_cell()
        data.resid_moist.values[0] = -99999.
        issues = issues_for(data)
        self.assertFalse([i for i in issues if i["severity"] == "error"], issues)
        for name in ("Cv", "AreaFract", "Pfactor", "root_fract", "SOIL_RESID_MOIST"):
            self.assertTrue(any(name in i["message"] for i in issues), (name, issues))
        self.assertEqual(data.Cv.values[0, 0, 0], .99999)
        self.assertEqual(data.resid_moist.values[0, 0, 0], -99999.)

    def test_malformed_active_profiles_and_infeasible_snow_block(self):
        for variable, value in (("Cv", 0.), ("Cv", np.nan), ("Cv", -.1), ("Pfactor", np.nan),
                                ("AreaFract", 0.), ("AreaFract", -.1), ("Pfactor", 0.),
                                ("root_fract", np.nan), ("root_fract", .3),
                                ("resid_moist", -9999.), ("resid_moist", np.nan)):
            with self.subTest(variable=variable, value=value):
                data = source_cell()
                data[variable].values[:] = value
                self.assertTrue(any(i["severity"] == "error" for i in issues_for(data)))
        data = source_cell()
        data.AreaFract.values[0] = 0.
        self.assertIn("snow_precipitation_without_area", [i["code"] for i in issues_for(data)])
        data.AreaFract.values[0] = np.nextafter(0., 1.)
        self.assertIn("snow_precipitation_multiplier", [i["code"] for i in issues_for(data)])
        data = source_cell()
        data.root_fract.values[0, :, 0, 0] = [.00006, .00006, .99988]
        self.assertIn("root_fraction_sum", [i["code"] for i in issues_for(data)])

    def test_dem_generated_fractions_keep_generation_contract(self):
        data = source_cell()
        data["elevation"] = xr.ones_like(data.AreaFract)
        data["dem_valid_fraction"] = xr.ones_like(data.elev)
        data.attrs["snow_band_source"] = "MERIT_DEM"
        errors = [i for i in issues_for(data, "merit_dem") if i["severity"] == "error"]
        self.assertTrue(any(i["code"] == "fraction_sum" for i in errors))

    def test_sampler_keeps_only_exact_native_default(self):
        with TemporaryDirectory() as temp, netCDF4.Dataset(Path(temp) / "source.nc", "w") as ds:
            ds.createDimension("lat", 1)
            ds.createDimension("lon", 1)
            variable = ds.createVariable("resid_moist", "f8", ("lat", "lon"), fill_value=-99999.)
            variable.missing_value = -9999.
            for source, expected in ((-99999., -99999.), (-9999., np.nan), (0., 0.)):
                variable[:] = source
                value = _sample_variable(variable, np.array([0]), np.array([0]))[0, 0]
                np.testing.assert_equal(value, expected)

    def test_target_with_merit_dem_defaults_to_5x5_source_repair(self):
        template = Path(__file__).resolve().parents[1] / "configs/vicglobal_target.ini"
        settings = ConfigParser(interpolation=None)
        settings.read(template)
        self.assertEqual(load_config(template).source_repair.mode, NEAREST_VALID_PROFILE_5X5)
        settings.remove_section("source_repair")
        with TemporaryDirectory() as temp:
            path = Path(temp) / "case.ini"
            with path.open("w") as stream:
                settings.write(stream)
            self.assertEqual(load_config(path).source_repair.mode, NEAREST_VALID_PROFILE_5X5)
            settings["source_repair"] = {"mode": "disabled"}
            with path.open("w") as stream:
                settings.write(stream)
            self.assertEqual(load_config(path).source_repair.mode, "disabled")

    def test_5x5_source_repair_checks_nearest_profiles_inside_clipped_window(self):
        lat = 1. - np.arange(4) * .0625
        lon = 2. + np.arange(4) * .0625
        parameters = source_cell().isel(lat=[0] * 4, lon=[0] * 4).assign_coords(lat=lat, lon=lon)
        parameters["Ksat"].values[:, 1, 1] = -1
        mask = np.zeros((4, 4), dtype=int)
        mask[1, 1] = mask[0, 3] = 1
        domain = xr.Dataset({"mask": (("lat", "lon"), mask)}, coords=dict(lat=lat, lon=lon))
        policy = SourceRepairConfig(NEAREST_VALID_PROFILE_5X5)
        with TemporaryDirectory() as temp:
            parameter_path, domain_path = Path(temp) / "params.nc", Path(temp) / "domain.nc"
            parameters.to_netcdf(parameter_path)
            domain.to_netcdf(domain_path)
            with SourcePair(parameter_path, domain_path) as source:
                report = source.screen(lat[:1], lon[:1], policy)
            self.assertFalse(report["screen_pass"])
            mapping, = report["mappings"]
            self.assertEqual(mapping["status"], "no_valid_profile_in_5x5_window")
            rejected, = mapping["rejected_candidates"]
            self.assertEqual((rejected["row"], rejected["col"]), (1, 1))

            domain["mask"].values[2, 2] = 1
            domain.to_netcdf(domain_path)
            with SourcePair(parameter_path, domain_path) as source:
                report = source.screen(lat[:1], lon[:1], policy)
            self.assertTrue(report["screen_pass"])
            self.assertEqual(report["repaired_cell_fraction"], 1.)
            mapping, = report["mappings"]
            self.assertEqual((mapping["source_row"], mapping["source_col"]), (2, 2))
            self.assertGreater(mapping["distance_km"], 15.)

            domain["mask"].values[1, 2] = domain["mask"].values[2, 0] = 1
            domain.to_netcdf(domain_path)
            with SourcePair(parameter_path, domain_path) as source:
                report = source.screen(lat[:1], lon[:1], policy)
            mapping, = report["mappings"]
            self.assertEqual((mapping["source_row"], mapping["source_col"]), (2, 0))

    def test_dsmax_zero_validates_without_warning_and_rejects_negative_or_nonfinite(self):
        data = source_cell()
        data.Cv.values[0] = 1.
        data.AreaFract.values[:] = .2
        data.Pfactor.values[:] = .2
        data.root_fract.values[:] = 1./3
        data.Dsmax.values[:] = 0.
        self.assertEqual(issues_for(data), [])
        self.assertEqual(data.Dsmax.item(), 0.)
        for value in (-1., np.nan, np.inf, -np.inf):
            with self.subTest(value=value):
                invalid = data.copy(deep=True)
                invalid.Dsmax.values[:] = value
                self.assertTrue(any(i["severity"] == "error" and "Dsmax" in i["message"]
                                    for i in issues_for(invalid)))

    def test_zero_dsmax_is_supported_and_can_supply_an_inactive_nearest_cell(self):
        lat, lon = np.array([1., .9375, .875]), np.array([2., 2.0625, 2.125])
        parameters = source_cell().isel(lat=[0]*3, lon=[0]*3).assign_coords(lat=lat, lon=lon)
        parameters.Cv.values[0] = 1.
        parameters.root_fract.values[:] = 1./3
        parameters.Dsmax.values[1, 1] = 0.
        mask = np.zeros((3, 3), dtype=int)
        mask[1, 1] = 1
        domain = xr.Dataset({"mask": (("lat", "lon"), mask)}, coords=dict(lat=lat, lon=lon))
        with TemporaryDirectory() as temp:
            parameter_path, domain_path = Path(temp)/"params.nc", Path(temp)/"domain.nc"
            parameters.to_netcdf(parameter_path)
            domain.to_netcdf(domain_path)
            source_bytes = parameter_path.read_bytes()
            with SourcePair(parameter_path, domain_path) as source:
                nearest = source.screen(lat[1:2], lon[1:2], SourceRepairConfig(NEAREST_VALID_PROFILE_5X5))
                self.assertTrue(nearest["baseline_pass"])
                self.assertTrue(nearest["screen_pass"])
                self.assertEqual(nearest["zero_Dsmax_cells"], 1)
                self.assertEqual(nearest["invalid_Dsmax_cells"], 0)
                self.assertEqual(nearest["mappings"], [])
                self.assertEqual(source.check_profile(1, 1)["issues"], [])
                self.assertEqual(source.profile(1, 1).Dsmax.item(), 0.)
                repaired = source.screen(lat[:1], lon[:1], SourceRepairConfig(NEAREST_VALID_PROFILE_5X5))
                self.assertTrue(repaired["screen_pass"])
                mapping, = repaired["mappings"]
                self.assertEqual((mapping["source_row"], mapping["source_col"]), (1, 1))
                self.assertEqual(mapping["rejected_candidates"], [])
            self.assertEqual(parameter_path.read_bytes(), source_bytes)

    def test_supported_invalid_dsmax_and_declared_missing_still_block(self):
        parameters = source_cell().isel(lat=[0, 0], lon=[0, 0]).assign_coords(lat=[1., .9375], lon=[2., 2.0625])
        domain = xr.Dataset({"mask": (("lat", "lon"), np.ones((2, 2), dtype=int))}, coords=dict(lat=[1., .9375], lon=[2., 2.0625]))
        with TemporaryDirectory() as temp:
            parameter_path, domain_path = Path(temp)/"params.nc", Path(temp)/"domain.nc"
            domain.to_netcdf(domain_path)
            for value in (-1., np.nan, np.inf, -np.inf, -9999.):
                with self.subTest(value=value):
                    parameters.Dsmax.values[:] = value
                    parameters.to_netcdf(parameter_path)
                    with SourcePair(parameter_path, domain_path) as source:
                        report = source.screen([1.], [2.], SourceRepairConfig(NEAREST_VALID_PROFILE_5X5))
                    self.assertFalse(report["screen_pass"])
                    self.assertEqual(report["invalid_Dsmax_cells"], 1)
                    self.assertEqual(report["mappings"], [])
            parameters.Dsmax.values[:] = 0.
            parameters.to_netcdf(parameter_path, encoding={"Dsmax": {"_FillValue": 0.}})
            with SourcePair(parameter_path, domain_path) as source:
                report = source.screen([1.], [2.], SourceRepairConfig(NEAREST_VALID_PROFILE_5X5))
            self.assertFalse(report["screen_pass"])
            self.assertEqual(report["invalid_Dsmax_cells"], 1)

    def test_build_keeps_zero_dsmax_and_original_source_bytes(self):
        from vic_parameter_prep.pipeline import build
        lat, lon = np.array([1., .9375]), np.array([2., 2.0625])
        parameters = source_cell().isel(lat=[0]*2, lon=[0]*2).assign_coords(lat=lat, lon=lon)
        parameters.Cv.values[0] = 1.
        parameters.AreaFract.values[:] = .2
        parameters.Pfactor.values[:] = .2
        parameters.root_fract.values[:] = 1./3
        parameters.Dsmax.values[:] = 0.
        domain = xr.Dataset({key: (("lat", "lon"), np.ones((2, 2), dtype=int if key == "mask" else float))
                             for key in ("mask", "frac", "area")}, coords=dict(lat=lat, lon=lon))
        with TemporaryDirectory() as temp:
            root = Path(temp)
            parameter_path, domain_path = root/"params.nc", root/"domain.nc"
            parameters.to_netcdf(parameter_path)
            domain.to_netcdf(domain_path)
            source_bytes = parameter_path.read_bytes()
            config = root/"case.ini"
            config.write_text("[case]\nid = zero_baseflow\ngrid_id = test\n"
                              "[paths]\nsource_parameters = params.nc\nsource_domain = domain.nc\n"
                              "target_grid = domain.nc\noutput_root = output\n"
                              "[source]\ndataset = test\nversion = test\n"
                              "[domain]\nmode = target\nmask_source = target\n"
                              "[build]\nparameter_filename = params.nc\ndomain_filename = domain.nc\n"
                              "[validation]\nstrict = true\n")
            manifest = build(load_config(config), run_id="zero")
            self.assertEqual(manifest["validation"]["status"], "passed")
            self.assertEqual(parameter_path.read_bytes(), source_bytes)
            with netCDF4.Dataset(root/"output/zero_baseflow/zero/products/params/params.nc") as built:
                np.testing.assert_array_equal(built["Dsmax"][:], np.zeros((2, 2)))

    def test_build_reports_zero_as_not_repaired_and_actual_override_as_applied(self):
        import json
        import rasterio
        from rasterio.transform import from_origin
        from vic_parameter_prep.pipeline import build
        lat, lon = np.array([1., .9375]), np.array([2., 2.0625])
        parameters = source_cell().isel(lat=[0]*2, lon=[0]*2).assign_coords(lat=lat, lon=lon)
        parameters.Cv.values[0] = 1.
        parameters.root_fract.values[:] = 1./3
        parameters.Dsmax.values[:] = 0.
        domain = xr.Dataset({key: (("lat", "lon"), np.ones((2, 2), dtype=int if key == "mask" else float))
                             for key in ("mask", "frac", "area")}, coords=dict(lat=lat, lon=lon))
        with TemporaryDirectory() as temp:
            root = Path(temp)
            parameter_path, domain_path = root/"params.nc", root/"domain.nc"
            parameters.to_netcdf(parameter_path)
            domain.to_netcdf(domain_path)
            domain.to_netcdf(root/"target.nc")
            source_bytes = parameter_path.read_bytes()
            dem = root/"dem"
            dem.mkdir()
            with rasterio.open(dem/"tile.tif", "w", driver="GTiff", height=4, width=4, count=1,
                               dtype="float32", crs="EPSG:4326",
                               transform=from_origin(1.96875, 1.03125, .03125, .03125)) as ds:
                ds.write(np.arange(16, dtype=np.float32).reshape(4, 4)*20+100, 1)
            config = root/"case.ini"
            config.write_text("[case]\nid = zero_baseflow\ngrid_id = test\n"
                              "[paths]\nsource_parameters = params.nc\nsource_domain = domain.nc\n"
                              "target_grid = target.nc\noutput_root = output\n"
                              "[source]\ndataset = test\nversion = test\n"
                              "[domain]\nmode = target\nmask_source = target\n"
                              "[build]\nparameter_filename = params.nc\ndomain_filename = domain.nc\n"
                              "[snow_bands]\nmode = merit_dem\ndem_root = dem\ndem_pattern = *.tif\n"
                              "[source_repair]\nmode = nearest_valid_profile_5x5\n"
                              "[validation]\nstrict = true\n")
            unchanged = build(load_config(config), run_id="unchanged")
            repair = unchanged["transformations"]["source_repair"]
            self.assertEqual(repair["application_status"], "not_applied")
            self.assertEqual((repair["invalid_Dsmax_cells"], repair["gap_cells"], repair["candidate_cells"]), (0, 0, 0))
            self.assertEqual(repair["mappings"], [])
            report = json.loads((root/"output/zero_baseflow/unchanged/reports/validation_report.json").read_text())
            self.assertFalse([i for i in report["issues"] if "Dsmax" in i["message"]])
            with netCDF4.Dataset(root/"output/zero_baseflow/unchanged/products/params/params.nc") as built:
                np.testing.assert_array_equal(built["Dsmax"][:], np.zeros((2, 2)))
            self.assertEqual(parameter_path.read_bytes(), source_bytes)
            domain["mask"].values[1, 1] = 0
            domain.to_netcdf(domain_path)
            original_domain = domain_path.read_bytes()
            actual = build(load_config(config), run_id="actual_override")
            repair = actual["transformations"]["source_repair"]
            self.assertEqual(repair["application_status"], "applied_to_candidate")
            self.assertEqual((repair["gap_cells"], repair["candidate_cells"]), (1, 1))
            self.assertEqual(len(repair["mappings"]), 1)
            with netCDF4.Dataset(root/"output/zero_baseflow/actual_override/products/params/params.nc") as built:
                np.testing.assert_array_equal(built["Dsmax"][:], np.zeros((2, 2)))
            self.assertEqual(parameter_path.read_bytes(), source_bytes)
            self.assertEqual(domain_path.read_bytes(), original_domain)

    def test_candidate_dsmax_declared_missing_values_are_rejected(self):
        parameters = source_cell()
        parameters.Cv.values[0] = 1.
        parameters.AreaFract.values[:] = .2
        parameters.Pfactor.values[:] = .2
        parameters.root_fract.values[:] = 1./3
        target = TargetGrid(parameters.lat.values, parameters.lon.values, None)
        config = SimpleNamespace(validation=SimpleNamespace(fraction_tolerance=1e-6, coordinate_tolerance_deg=1e-9),
                                 snow_bands=SimpleNamespace(mode="vicglobal", minimum_valid_fraction=.5))
        with TemporaryDirectory() as temp:
            path = Path(temp)/"candidate.nc"
            parameters.Dsmax.values[:] = 0.
            parameters.to_netcdf(path)
            issues = []
            _check_parameters(config, path, None, issues, target=target)
            self.assertEqual(issues, [])
            for name, marker in (("_FillValue", 0.), ("missing_value", 0.),
                                 ("_FillValue", 7.5), ("missing_value", 7.5),
                                 ("missing_value", np.array([1., 7.5]))):
                with self.subTest(name=name, marker=marker):
                    value = float(np.asarray(marker).ravel()[-1])
                    parameters.Dsmax.values[:] = value
                    encoding = {"Dsmax": {"_FillValue": marker if name == "_FillValue" else None}}
                    parameters.to_netcdf(path, encoding=encoding)
                    if name == "missing_value":
                        with netCDF4.Dataset(path, "a") as ds:
                            ds["Dsmax"].missing_value = marker
                    with netCDF4.Dataset(path) as ds:
                        self.assertTrue(np.ma.getmaskarray(ds["Dsmax"][:]).all())
                    issues = []
                    _check_parameters(config, path, None, issues, target=target)
                    self.assertTrue(any(i["severity"] == "error" and i["code"] == "active_missing"
                                        and "Dsmax" in i["message"] for i in issues), issues)

    def test_declared_missing_dsmax_outside_active_cells_is_ignored(self):
        parameters = source_cell().isel(lat=[0, 0], lon=[0, 0]).assign_coords(lat=[1., .9375], lon=[2., 2.0625])
        parameters.Cv.values[0] = 1.
        parameters.AreaFract.values[:] = .2
        parameters.Pfactor.values[:] = .2
        parameters.root_fract.values[:] = 1./3
        parameters.run_cell.values[:] = 0
        parameters.run_cell.values[0, 0] = 1
        parameters.Dsmax.values[:] = 0.
        parameters.Dsmax.values[0, 0] = 1.
        parameters.Dsmax.attrs["missing_value"] = 0.
        self.assertEqual(issues_for(parameters), [])


if __name__ == "__main__":
    unittest.main()
