"""Native cold-start clipping is allowed only for identifiable inherited water."""
from pathlib import Path
import sys

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/calibration'))
from constraints import ConstraintViolation, ParameterConstraints, global_options
from parameter_fields import apply_fields
from settings import Parameter
from vic_soil_state import check_initial_water, image_soil_options


def source_water(specs=(), *, soil_options=None, initial=(20., 40., 300.)):
    options = global_options('FROZEN_SOIL FALSE')
    if soil_options is None:
        soil_options = dict(COLD_START=True, IMAGE_DRIVER=True, AUDITED_IMAGE_DRIVER=True)
    options.update(soil_options)
    source = {k:np.array([v]) for k,v in dict(infilt=.2, Ds=.001, Dsmax=1.,
              Ws=.9, c=2., dp=4.).items()}
    source.update({k:np.full((3,1), v) for k,v in dict(bulk_density=1200., soil_density=2000.,
            resid_moist=.01, Wpwp_FRACT=.3, Wcr_FRACT=.7, expt=10., Ksat=5., bubble=9.,
            quartz=.3).items()})
    source.update(depth=np.array([[.1], [.2], [.7]]), init_moist=np.array(initial)[:, None])
    return ParameterConstraints(specs, source, options)


def vic_binary(tmp_path, driver='Image', tag=''):
    binary = tmp_path/'vic'
    binary.write_text(
        "#!/bin/sh\ncat >&2 <<'EOF'\n"
        f"VIC Driver  : {driver}\n"
        "VIC Version : 5.0.1 February 1, 2017\n"
        f"VIC Git Tag : {tag}\n"
        "Compiled    : by example on LINUX\nEOF\n"
    )
    binary.chmod(0o755)
    return binary


@pytest.mark.parametrize('tag', ['5.1.0-g14a371a', ''], ids=['tagged', 'untagged'])
def test_only_inherited_third_layer_supersaturation_is_allowed(tmp_path, tag):
    options = image_soil_options('INIT_STATE FALSE', vic_binary(tmp_path, tag=tag))
    depth = Parameter('D3', 'depth', .3, 2., 2)
    constraints = source_water([depth], soil_options=options)
    assert options['IMAGE_DRIVER']
    assert options['AUDITED_IMAGE_DRIVER'] == bool(tag)
    assert constraints.report()['native_warnings'][0]['per_layer'] == [0, 0, 1]
    constraints.validate({'D3':1.4})
    assert constraints.initial_water_warning({'D3':1.4})['max_excess_mm'] == pytest.approx(40.)
    density = Parameter('density', 'bulk_density', 900., 1600., 2)
    constraints = source_water([density], soil_options=options)
    constraints.validate({'density':1100.})
    with pytest.raises(ConstraintViolation, match='initial_moisture'):
        constraints.validate({'density':1250.})
    dry_source = source_water([density], soil_options=options, initial=(20., 40., 230.))
    with pytest.raises(ConstraintViolation, match='initial_moisture'):
        dry_source.validate({'density':1500.})
    explicit = Parameter('water', 'init_moist', 0., 330., 2)
    constraints = source_water([explicit], soil_options=options)
    for val in [0., 300.]:
        with pytest.raises(ConstraintViolation, match='initial_moisture'):
            constraints.validate({'water':val})
    constraints.validate({'water':230.})


def test_new_oversaturation_is_rejected_in_previously_valid_layer():
    density = Parameter('density', 'bulk_density', 1200., 1900., 0)
    constraints = source_water([density])
    with pytest.raises(ConstraintViolation, match='initial_moisture'):
        constraints.validate({'density':1800.})


def test_depth_derivation_preserves_explicit_initial_water_in_other_layers():
    depth = Parameter('D3', 'depth', .3, 2., 2)
    water = Parameter('water', 'init_moist', 0., 80., 0)
    f = dict(depth=np.array([[.1], [.2], [.7]]), init_moist=np.array([[20.], [40.], [140.]]))
    result = apply_fields(f, [depth, water], {'D3':1.4, 'water':50.}, {})
    np.testing.assert_allclose(result['init_moist'].ravel(), [50., 40., 280.])
    np.testing.assert_allclose(f['init_moist'].ravel(), [20., 40., 140.])


@pytest.mark.parametrize('initial', [(41., 40., 300.), (20., 81., 300.)])
def test_untagged_image_keeps_upper_layer_checks(tmp_path, initial):
    untagged = image_soil_options('', vic_binary(tmp_path))
    with pytest.raises(ConstraintViolation, match='initial_moisture'):
        source_water(soil_options=untagged, initial=initial)
    audited = image_soil_options('', vic_binary(tmp_path, tag='5.1.0'))
    assert source_water(soil_options=audited, initial=initial).initial_water_warning()['affected_cells'] == 1


@pytest.mark.parametrize('tag', ['', '5.1.0'])
def test_warm_start_rejects_supersaturation(tmp_path, tag):
    binary = vic_binary(tmp_path, tag=tag)
    assert image_soil_options('# INIT_STATE history', binary)['COLD_START']
    options = image_soil_options('init_state history', binary)
    assert not options['COLD_START']
    with pytest.raises(ConstraintViolation, match='initial_moisture'):
        source_water(soil_options=options)


@pytest.mark.parametrize('driver', ['Classic', 'Unknown'])
def test_non_image_driver_rejects_supersaturation(tmp_path, driver):
    options = image_soil_options('', vic_binary(tmp_path, driver=driver, tag='5.1.0'))
    assert not options['IMAGE_DRIVER']
    assert not options['AUDITED_IMAGE_DRIVER']
    with pytest.raises(ConstraintViolation, match='initial_moisture'):
        source_water(soil_options=options)


def test_normal_preflight_uses_active_cells_and_records_native_residual(tmp_path):
    from netCDF4 import Dataset

    active = np.array([[True, False]])
    grid = (np.array([-26.15]), np.array([140.95, 141.05]), active)
    path = tmp_path/'params.nc'
    with Dataset(path, 'w') as ds:
        for name, size in [('nlayer', 3), ('lat', 1), ('lon', 2)]:
            ds.createDimension(name, size)
        sample = source_water()
        for name in ('bulk_density', 'soil_density', 'depth', 'init_moist', 'resid_moist'):
            v = ds.createVariable(name, 'f8', ('nlayer','lat','lon'), fill_value=-99999.)
            v[:,0,0] = sample.fields[name][:,0]
        ds['resid_moist'][1,0,0] = -99999.
        result = check_initial_water(ds, grid, sample.options)
        assert result['status'] == 'warning'
        assert result['residual_default'] == {'rule': 'image_residual_moisture_default', 'source_value': -99999.,
                                               'effective_value': 0., 'layer_cells': 1, 'constants': 'MISSING'}
        assert result['warning']['per_layer'] == [0,0,1]
        assert result['warning']['largest']['longitude'] == 140.95
        assert result['warning']['max_excess_mm'] == pytest.approx(20.)
        ds['resid_moist'][1,0,0] = -9999.
        with pytest.raises(ValueError, match='residual'):
            check_initial_water(ds, grid, sample.options)


def test_depth_ratio_matches_constraints_at_float32_storage_precision():
    depth = Parameter('D3', 'depth', .1, 2., 2)
    fields = dict(depth=np.array([[.1],[.2],[.7]], dtype='f4'),
                  init_moist=np.array([[20.],[40.],[252.]], dtype='f4'))
    doubles = {key: value.astype('f8') for key,value in fields.items()}
    dtypes = {key: value.dtype for key,value in fields.items()}
    values = {'D3': .10442}
    writer = apply_fields(fields, [depth], values, dtypes)
    precheck = apply_fields(doubles, [depth], values, dtypes)
    np.testing.assert_array_equal(writer['init_moist'], precheck['init_moist'])
