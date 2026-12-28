"""Calibration must sample the accepted observed gauge, never a substitute outlet."""
import csv
import json
from pathlib import Path
import sys
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/calibration'))
sys.path.insert(0, str(ROOT/'scripts/orchestration'))
import adapters
from model import configure_station_routing
from observations import select_station, sha256
from request import write_ini


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value))


def products(root, spatial_status='upstream_routing_candidate', names=('GRDC_12345_OUTLET',)):
    check, run, parent = root/'check', root/'station', root/'parent'
    station = dict(grdc_no='12345', spatial_status=spatial_status,
                   spatial_temporal_eligible=True, temporal_suitability='supported',
                   snap={'selected': {'pixel': [46, 47], 'longitude': .11875, 'latitude': .1005}})
    save(check/'stations.json', {'stations': [station]})
    save(check/'manifest.json', dict(status='complete',
         artifacts={'stations.json': sha256(check/'stations.json')}))
    station_file = run/'inputs/Station.csv'
    station_file.parent.mkdir(parents=True)
    with station_file.open('w', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(['lons', 'lats', 'names'])
        for name in names:
            writer.writerow([.15, .15, name])
    for name in ('domain.nc', 'parameters.nc'):
        (run/name).write_bytes(b'accepted product fixture')
    manifest = dict(status='parameters_validated', grdc_no='12345',
        parent_routing_run=str(parent), spatial_run=str(check),
        comparison_domain=str(run/'domain.nc'), parameter_file=str(run/'parameters.nc'),
        rvic_validation={'status': 'passed', 'outlets': 1},
        artifacts={p: sha256(run/p) for p in ('domain.nc', 'parameters.nc', 'inputs/Station.csv')})
    save(run/'manifest.json', manifest)
    settings = SimpleNamespace(station_parameters=run, station_id='12345')
    return settings, station, parent, check, manifest


def test_prepared_calibration_uses_station_products_and_binds_provenance(tmp_path):
    settings, station, parent, check, manifest = products(tmp_path)
    rvic = dict(domain='parent_domain.nc', parameter_file='merit_outlet.nc',
                stations='parent_stations.csv', domain_scope='full')
    paths = configure_station_routing(settings, station, parent, rvic)
    assert rvic == dict(domain=manifest['comparison_domain'], parameter_file=manifest['parameter_file'],
                        stations=str(settings.station_parameters/'inputs/Station.csv'), domain_scope='subset')
    assert settings.station_parameters/'manifest.json' in paths
    assert check/'stations.json' in paths


def test_missing_station_parameters_cannot_fall_back_to_merit_outlet(tmp_path):
    settings, station, parent, _, _ = products(tmp_path)
    settings.station_parameters = None
    rvic = {'parameter_file': 'merit_outlet.nc'}
    with pytest.raises(ValueError, match='requires an accepted station_parameters'):
        configure_station_routing(settings, station, parent, rvic)
    assert rvic == {'parameter_file': 'merit_outlet.nc'}


@pytest.mark.parametrize('names', [('MERIT_OUTLET',), ('GRDC_12345_OUTLET', 'MERIT_OUTLET')])
def test_parent_outlet_or_additional_outlet_is_rejected(tmp_path, names):
    settings, station, parent, _, _ = products(tmp_path, names=names)
    with pytest.raises(ValueError, match='only the selected observed station'):
        configure_station_routing(settings, station, parent, {})


@pytest.mark.parametrize('fault', ['gauge', 'parent', 'snap', 'artifact'])
def test_station_provenance_and_products_cannot_be_substituted(tmp_path, fault):
    settings, station, parent, _, manifest = products(tmp_path)
    if fault == 'gauge':
        settings.station_id = '99999'
    elif fault == 'parent':
        parent = tmp_path/'other_parent'
    elif fault == 'snap':
        station['snap']['selected']['pixel'] = [47, 47]
    else:
        Path(manifest['parameter_file']).write_bytes(b'changed kernel')
    with pytest.raises(ValueError):
        configure_station_routing(settings, station, parent, {})


def test_eligible_flag_cannot_approve_a_station_awaiting_spatial_review(tmp_path):
    _, station, _, check, _ = products(tmp_path, spatial_status='needs_review')
    assert station['spatial_temporal_eligible'] is True
    with pytest.raises(ValueError, match='Station-specific GRDC spatial/temporal checks required'):
        select_station(check, '12345')


def test_unified_task_builds_and_collects_station_parameters(tmp_path):
    settings, _, _, check, manifest = products(tmp_path)
    attempt = tmp_path/'attempt'
    attempt.mkdir()
    settings.station_parameters.rename(attempt/'work')
    run = attempt/'work'
    manifest['parameter_file'] = str(run/'parameters.nc')
    manifest['comparison_domain'] = str(run/'domain.nc')
    save(run/'manifest.json', manifest)
    write_ini(attempt/'config.ini', {'station': {'grdc_run': str(check), 'station_id': '12345'}})
    request = {'runtime': {'routing_python': '/explicit/route-prep/bin/python'}}
    commands = list(adapters.commands(request, 'station_routing', attempt))
    assert len(commands) == 1
    assert commands[0] == ('build', ['/explicit/route-prep/bin/python', '-B', '-m', 'rvic_route_prep',
        'grdc-parameters', str(check), '--station-id', '12345', '--output-dir', str(run)])
    result = adapters.collect(request, 'station_routing', attempt)
    assert result['outputs']['station_parameters'] == str(run)
    assert json.loads((attempt/'station_report.json').read_text())['skipped'] is False


def test_explicit_uncalibrated_fallback_does_not_build_a_sampling_point(tmp_path):
    _, station, _, check, _ = products(tmp_path)
    station['spatial_temporal_eligible'] = False
    save(check/'stations.json', {'stations': [station]})
    write_ini(tmp_path/'config.ini', {'station': {'grdc_run': str(check), 'station_id': '12345'}})
    assert list(adapters.commands({}, 'station_routing', tmp_path)) == []
    assert adapters.collect({}, 'station_routing', tmp_path)['outputs']['station_parameters'] == ''
