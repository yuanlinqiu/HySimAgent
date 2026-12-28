"""The D8 adapter keeps the actual accepted gauge, products and observation masks."""
import hashlib
import json
from pathlib import Path
import sys
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/calibration'))
sys.path.insert(0, str(ROOT/'scripts/workflow'))
from d8_observations import select_d8_station, configure_d8_routing
from custom_observations import load_custom_observations
from observations import sha256


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value))


def record(path):
    return dict(path=str(path), sha256=sha256(path))


def products(root):
    source = root/'daily.csv'
    source.write_text('year,month,day,discharge_m3_s\n2000,1,1,0\n2000,1,2,3\n2000,1,3,\n2000,1,4,9\n')
    selected = dict(longitude=1.1, latitude=2.2, upstream_area_km2=100)
    producer = ROOT/'preprocessing/rvic_route_prep/src/rvic_route_prep/custom_basin.py'
    implementation = {producer.name: sha256(producer)}
    station = root/'station.json'; save(station, dict(status='snapped'))
    geometry = root/'basin.geojson'; save(geometry, {'type': 'FeatureCollection', 'features': []})
    request = dict(station={'station_id': 'point_abc'})
    delineation = root/'delineation.json'
    save(delineation, dict(schema_version=1, status='delineated', request=request,
        request_digest=hashlib.sha256(json.dumps(request, sort_keys=True).encode()).hexdigest(),
        handoff=dict(station_id='point_abc', basin_source='custom_station_d8', snapped_outlet=selected),
        inputs={'station_manifest': record(station)}, artifacts={'basin_geometry': record(geometry)},
        implementation=implementation))
    parent = root/'routing/parent'
    for name in ('outputs/domain.nc', 'outputs/rout_params.nc', 'inputs/Station.csv', 'rvic/parameters.nc'):
        path = parent/name; path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('lons,lats,names\n1.1,2.2,point_abc_OUTLET\n' if name.endswith('.csv') else 'fixture')
    pmanifest = parent/'manifest.json'
    save(pmanifest, dict(status='parameters_validated',
        artifacts={name: sha256(parent/name) for name in ('outputs/domain.nc', 'outputs/rout_params.nc', 'inputs/Station.csv')},
        rvic=dict(status='passed', artifacts={'rvic/parameters.nc': sha256(parent/'rvic/parameters.nc')})))
    wrapper = root/'routing/manifest.json'
    save(wrapper, dict(status='parameters_validated', basin_source='custom_station_d8',
        inputs={'delineation_manifest': record(delineation)}, implementation=implementation,
        artifacts={'routing_manifest': record(pmanifest), 'rvic_parameters': record(parent/'rvic/parameters.nc'),
                   'domain': record(parent/'outputs/domain.nc')},
        handoff=dict(station_id='point_abc', snapped_outlet=selected, routing_manifest=str(pmanifest),
                     domain=str(parent/'outputs/domain.nc'), rvic_parameters=str(parent/'rvic/parameters.nc'))))
    binding = root/'binding.json'
    save(binding, dict(schema_version=1, kind='custom_d8_observations', station_source='custom', station_id='point_abc',
        observations=dict(**record(source), day_timezone='UTC'), delineation=record(delineation), routing=record(wrapper)))
    settings = SimpleNamespace(custom_station=binding, observation_source='custom_d8', station_id='point_abc',
        station_parameters=wrapper.parent, observation_policy=dict(calibration_start='2000-01-01', calibration_end='2000-01-03',
        validation_start='2000-01-04', validation_end='2000-01-04', minimum_valid_fraction=.6))
    return settings, parent, wrapper, source


def test_d8_binding_uses_original_products_and_preserves_missing_dates(tmp_path):
    settings, parent, wrapper, _ = products(tmp_path)
    _, station, observations, paths = load_custom_observations(settings)
    rvic = {}
    actual, verified = configure_d8_routing(settings, station, rvic)
    assert actual == parent
    assert rvic['stations'] == str(parent/'inputs/Station.csv')
    assert rvic['parameter_file'] == str(parent/'rvic/parameters.nc')
    assert observations['calibration_mask'].tolist() == [1, 1, 0, 0]
    assert observations['validation_mask'].tolist() == [0, 0, 0, 1]
    assert wrapper in paths and settings.custom_station in verified


def test_managed_csv_with_unknown_day_boundary_keeps_dates_and_masks(tmp_path):
    settings, _, _, _ = products(tmp_path)
    _, _, expected, _ = load_custom_observations(settings)
    binding = json.loads(settings.custom_station.read_text())
    info = binding['observations']
    info.update(day_timezone='unknown')
    save(settings.custom_station, binding)
    with pytest.raises(ValueError, match='UTC daily means'):
        load_custom_observations(settings)
    info.update(source='custom', model_day_timezone='UTC', source_day_timezone='America/Sao_Paulo',
                day_alignment='source_calendar_date_no_timezone_shift')
    save(settings.custom_station, binding)
    _, station, actual, _ = load_custom_observations(settings)
    assert station['temporal']['day_timezone'] == 'unknown'
    assert station['temporal']['metadata']['day_boundary_status'] == 'unverified'
    assert station['temporal']['metadata']['source_day_timezone'] == 'America/Sao_Paulo'
    assert actual.equals(expected)


def test_d8_changed_observations_or_wrong_station_block(tmp_path):
    settings, _, _, source = products(tmp_path)
    with pytest.raises(ValueError, match='different station'):
        select_d8_station(settings.custom_station, 'another')
    source.write_text(source.read_text()+'2000,1,5,3\n')
    with pytest.raises(ValueError, match='changed'):
        load_custom_observations(settings)


def test_d8_different_routing_native_outlet_cannot_be_substituted(tmp_path):
    settings, _, wrapper, _ = products(tmp_path)
    data = json.loads(wrapper.read_text())
    data['handoff']['snapped_outlet']['longitude'] = 1.2
    save(wrapper, data)
    binding = json.loads(settings.custom_station.read_text())
    binding['routing'] = record(wrapper)
    save(settings.custom_station, binding)
    _, station, _ = select_d8_station(settings.custom_station, settings.station_id)
    with pytest.raises(ValueError, match='accepted station outlet'):
        configure_d8_routing(settings, station, {})


def test_d8_changed_parameter_product_is_rejected(tmp_path):
    settings, parent, _, _ = products(tmp_path)
    _, station, _ = select_d8_station(settings.custom_station, settings.station_id)
    (parent/'rvic/parameters.nc').write_text('changed')
    with pytest.raises(ValueError, match='changed'):
        configure_d8_routing(settings, station, {})


def merit_products(root):
    settings, _, wrapper, source = products(root)
    model = root/'model_parent'
    for name in ('outputs/domain.nc', 'outputs/rout_params.nc', 'inputs/Station.csv', 'routing.ini'):
        path = model/name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('accepted full MERIT domain')
    save(model/'manifest.json', dict(status='validated', artifacts={
        name: sha256(model/name) for name in ('outputs/domain.nc', 'outputs/rout_params.nc', 'inputs/Station.csv')}))
    save(model/'reports/validation_report.json', {'status': 'passed'})
    aligned_domain, aligned_kernel = root/'station_subset.nc', root/'aligned_kernel.nc'
    aligned_domain.write_text('station fractions on the full parent grid')
    aligned_kernel.write_text('station-only kernel on the full parent grid')
    data = json.loads(wrapper.read_text())
    data.update(domain_scope='subset', rvic_validation={'status': 'passed'})
    data['handoff'].update(model_routing_manifest=str(model/'manifest.json'),
        model_routing_config=str(model/'routing.ini'), model_domain=str(model/'outputs/domain.nc'),
        domain=str(aligned_domain), rvic_parameters=str(aligned_kernel))
    for key in ('model_routing_manifest', 'model_routing_config', 'model_domain', 'domain', 'rvic_parameters'):
        data['artifacts'][key] = record(Path(data['handoff'][key]))
    save(wrapper, data)
    binding = json.loads(settings.custom_station.read_text())
    binding['routing'] = record(wrapper)
    save(settings.custom_station, binding)
    return settings, model, wrapper, source


def test_merit_station_calibration_keeps_full_model_domain_and_selected_pixel_kernel(tmp_path):
    from model import accepted_parent
    settings, parent, wrapper, _ = merit_products(tmp_path)
    _, station, _ = select_d8_station(settings.custom_station, settings.station_id)
    rvic = {}
    actual, verified = configure_d8_routing(settings, station, rvic)
    assert actual == parent
    assert rvic['domain'] == str(tmp_path/'station_subset.nc')
    assert rvic['parameter_file'] == str(tmp_path/'aligned_kernel.nc')
    assert rvic['domain_scope'] == 'subset'
    assert Path(json.loads(wrapper.read_text())['handoff']['model_domain']) in verified
    with pytest.raises(ValueError, match='must be accepted'):
        accepted_parent(parent)
    assert parent/'outputs/domain.nc' in accepted_parent(parent, allow_domain_only=True)


@pytest.mark.parametrize('fault', ['missing_parent', 'unaligned_kernel', 'wrong_parent_domain', 'changed_parent'])
def test_merit_station_calibration_rejects_unbound_or_changed_parent(tmp_path, fault):
    settings, parent, wrapper, _ = merit_products(tmp_path)
    data = json.loads(wrapper.read_text())
    if fault == 'missing_parent':
        del data['handoff']['model_routing_manifest']
    elif fault == 'unaligned_kernel':
        data['rvic_validation']['status'] = 'failed'
    elif fault == 'wrong_parent_domain':
        data['handoff']['model_domain'] = str(tmp_path/'station_subset.nc')
    else:
        (parent/'outputs/domain.nc').write_text('changed')
    save(wrapper, data)
    binding = json.loads(settings.custom_station.read_text())
    binding['routing'] = record(wrapper)
    save(settings.custom_station, binding)
    _, station, _ = select_d8_station(settings.custom_station, settings.station_id)
    with pytest.raises(ValueError):
        configure_d8_routing(settings, station, {})


def test_subset_calibration_still_requires_validated_parent_products(tmp_path):
    from model import accepted_parent
    _, parent, _, _ = merit_products(tmp_path)
    save(parent/'reports/validation_report.json', {'status': 'failed'})
    with pytest.raises(ValueError, match='passed routing validation'):
        accepted_parent(parent, allow_domain_only=True)
    save(parent/'reports/validation_report.json', {'status': 'passed'})
    (parent/'outputs/domain.nc').write_text('changed')
    with pytest.raises(ValueError, match='artifact changed'):
        accepted_parent(parent, allow_domain_only=True)
