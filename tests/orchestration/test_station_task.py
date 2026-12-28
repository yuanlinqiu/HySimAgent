"""GRDC and independent station tasks retain parent domains and station sampling."""
import hashlib
import json
from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/orchestration'))
import adapters
import evaluate_task
import request as tasks


def station_request(tmp_path, task='simulate'):
    req = dict(task=task, comid='123', station={'source': 'grdc', 'station_id': '12345'},
        forcing={'mode': 'run'}, period={'start': '2000-01-01', 'end': '2001-01-02'},
        templates={key: key+'.ini' for key in ('vic_global', 'convolution', 'metsim')},
        runtime={key: '/explicit/'+key for key in ('python', 'routing_python', 'metsim_python', 'vic_binary')},
        resources=dict(tasks.DEFAULTS), execution_policy={'checks': 'full' if task == 'calibrate' else 'inputs_once'},
        calibration={'station_id': '12345', 'missing_observations': 'block'},
        profiles={'calibration': {'calibration': {}, 'optimizer': {'max_evaluations': '10'}}},
        time_policy={'calibration': {'start': '2001-01-01', 'end': '2001-01-02'}, 'validation': None})
    upstream = dict(routing=dict(config='/parent/routing.ini', domain='/parent/domain.nc',
        routing='/parent/routing.nc', stations='/parent/Station.csv', parameter_file='/parent/params.nc',
        uh_box='/parent/uh.csv', parameters_template='/parent/parameters.cfg'),
        parameters=dict(domain='/vic/domain.nc', parameters='/vic/parameters.nc'),
        meteorology=dict(daily_dir='/daily', domain='/weather/domain.nc', initial_state='/state.nc'),
        station_routing=dict(station_parameters='/station', domain='/station/domain.nc',
            parameter_file='/station/params.nc', stations='/station/Station.csv'),
        forcing={'prefix': '/forcing/vic_'})
    return req, upstream


def test_independent_station_manifest_is_rejected_before_reading_inputs(tmp_path):
    request = tmp_path/'request.json'
    request.write_text(json.dumps({'custom_station': 'missing.json'}))
    with pytest.raises(ValueError, match='Unknown request fields: custom_station'):
        tasks.normalize(request)


def test_grdc_simulation_samples_station_and_keeps_parent_vic_domain(tmp_path):
    req, upstream = station_request(tmp_path)
    config = tasks.simulation_config(req, tmp_path, upstream)
    assert config['vic']['domain'] == '/vic/domain.nc'
    assert config['rvic']['domain'] == '/station/domain.nc'
    assert config['rvic']['parameter_file'] == '/station/params.nc'
    assert config['rvic']['stations'] == '/station/Station.csv'
    assert config['rvic']['domain_scope'] == 'subset'
    forcing = tasks.simulation_config(req, tmp_path, upstream, prepare=True)
    assert forcing['rvic']['domain'] == '/parent/domain.nc'


def test_calibration_model_threads_do_not_override_forcing_or_ordinary_simulation(tmp_path):
    req, upstream = station_request(tmp_path, 'calibrate')
    req['calibration']['model_threads'] = 7
    assert tasks.simulation_config(req, tmp_path, upstream, calibrate=True)['runtime']['threads'] == '7'
    assert tasks.simulation_config(req, tmp_path, upstream, prepare=True)['runtime']['threads'] == '1'
    upstream['grdc'] = {'eligible': 'false'}
    assert tasks.configs(req, 'calibration', tmp_path, upstream)['runtime']['threads'] == '1'


def grdc_products(root):
    """Small adapter fixtures; actual RVIC generation lives in route-prep tests."""
    check, run = root/'check', root/'work'
    check.mkdir()
    (run/'inputs').mkdir(parents=True)
    station = dict(grdc_no='12345', spatial_status='upstream_routing_candidate',
                   spatial_temporal_eligible=None, snap={'selected': {'pixel': [46, 47]}})
    (check/'stations.json').write_text(json.dumps({'stations': [station]}))
    (check/'manifest.json').write_text(json.dumps(dict(status='complete', routing_run='/parent')))
    (run/'inputs/Station.csv').write_text('lons,lats,names\n.15,.15,GRDC_12345_OUTLET\n')
    for name in ('domain.nc', 'parameters.nc'):
        (run/name).write_text('adapter fixture')
    manifest = dict(status='parameters_validated', grdc_no='12345', spatial_run=str(check),
        parent_routing_run='/parent', snapped_station=station['snap']['selected'],
        comparison_domain=str(run/'domain.nc'), parameter_file=str(run/'parameters.nc'),
        rvic_validation={'status': 'passed'},
        artifacts={name: hashlib.sha256((run/name).read_bytes()).hexdigest()
                   for name in ('domain.nc', 'parameters.nc', 'inputs/Station.csv')})
    (run/'manifest.json').write_text(json.dumps(manifest))
    tasks.write_ini(root/'config.ini', {'station': {'grdc_run': str(check), 'station_id': '12345'}})
    return {'task': 'simulate', 'runtime': {'routing_python': '/explicit/python'}}, manifest, station


@pytest.mark.parametrize('fault', [None, 'identity', 'parent', 'snap', 'outlet', 'artifact'])
def test_grdc_station_handoff_preserves_target_without_observations(tmp_path, fault):
    req, manifest, _ = grdc_products(tmp_path)
    run = tmp_path/'work'
    if fault == 'identity': manifest['grdc_no'] = '999'
    elif fault == 'parent': manifest['parent_routing_run'] = '/other'
    elif fault == 'snap': manifest['snapped_station']['pixel'] = [47, 47]
    elif fault == 'outlet':
        path = run/'inputs/Station.csv'
        path.write_text('lons,lats,names\n.15,.15,MERIT_OUTLET\n')
        manifest['artifacts']['inputs/Station.csv'] = hashlib.sha256(path.read_bytes()).hexdigest()
    elif fault == 'artifact': (run/'parameters.nc').write_text('changed kernel')
    (run/'manifest.json').write_text(json.dumps(manifest))
    if fault:
        with pytest.raises(ValueError): adapters.collect(req, 'station_routing', tmp_path)
    else:
        assert 'grdc-parameters' in list(adapters.commands(req, 'station_routing', tmp_path))[0][1]
        output = adapters.collect(req, 'station_routing', tmp_path)['outputs']
        assert output['domain'] == str(run/'domain.nc')
        assert output['parameter_file'] == str(run/'parameters.nc')
        assert output['stations'] == str(run/'inputs/Station.csv')


@pytest.mark.parametrize('status', ['unsupported', 'needs_review', 'outlet_equivalent'])
def test_grdc_spatial_failure_cannot_fall_back_to_parent(tmp_path, status):
    req, _, station = grdc_products(tmp_path)
    station['spatial_status'] = status
    (tmp_path/'check/stations.json').write_text(json.dumps({'stations': [station]}))
    with pytest.raises(tasks.TaskBlocked, match='spatial checks'):
        list(adapters.commands(req, 'station_routing', tmp_path))
    with pytest.raises(tasks.TaskBlocked, match='spatial checks'):
        adapters.collect(req, 'station_routing', tmp_path)


def grdc_check_products(root, spatial, reason, temporal, temporal_reason, eligible=False):
    run = root/'work'
    run.mkdir()
    station = dict(grdc_no='2182250', spatial_status=spatial, reason=reason,
                   temporal_suitability=temporal, temporal={'reason': temporal_reason},
                   spatial_temporal_eligible=eligible)
    report = run/'stations.json'
    report.write_text(json.dumps({'stations': [station]}))
    (run/'manifest.json').write_text(json.dumps(dict(status='complete',
        artifacts={'stations.json': hashlib.sha256(report.read_bytes()).hexdigest()})))
    tasks.write_ini(root/'config.ini', {'grdc': {'station_ids': '2182250'}})
    return dict(task='calibrate', calibration={'station_id': '2182250', 'missing_observations': 'block'})


@pytest.mark.parametrize('spatial,reason,temporal,temporal_reason', [
    ('needs_review', 'snap_window_outside_source_coverage', 'supported', 'calibration_coverage_passed'),
    ('upstream_routing_candidate', 'station_at_parent_native_pixel', 'unsupported',
     'insufficient_calibration_coverage'),
    ('unsupported', 'station_downstream_of_parent_domain', 'unsupported', 'daily_file_missing'),
])
def test_grdc_calibration_rejection_reports_actual_spatial_and_temporal_causes(
        tmp_path, spatial, reason, temporal, temporal_reason):
    req = grdc_check_products(tmp_path, spatial, reason, temporal, temporal_reason)
    with pytest.raises(tasks.TaskBlocked) as caught:
        adapters.collect(req, 'grdc', tmp_path)
    message = str(caught.value)
    for expected in ('2182250', 'calibration blocked', f'spatial_status={spatial}',
                     f'spatial_reason={reason}', f'temporal_suitability={temporal}',
                     f'temporal_reason={temporal_reason}', str((tmp_path/'work/stations.json').resolve())):
        assert expected in message
    if reason == 'snap_window_outside_source_coverage':
        assert 'native D8/upstream-area data do not cover the full station search window' in message
        assert 'no qualified spatial/temporal observations' not in message


@pytest.mark.parametrize('eligible,missing_observations', [(True, 'block'), (False, 'simulate')])
def test_grdc_calibration_acceptance_and_explicit_fallback_are_unchanged(
        tmp_path, eligible, missing_observations):
    req = grdc_check_products(tmp_path, 'upstream_routing_candidate', 'station_at_parent_native_pixel',
                              'supported' if eligible else 'unsupported',
                              'calibration_coverage_passed' if eligible else 'daily_file_missing', eligible)
    req['calibration']['missing_observations'] = missing_observations
    result = adapters.collect(req, 'grdc', tmp_path)['outputs']
    assert result['eligible'] == ('true' if eligible else 'false')
    assert result['fallback'] == ('none' if eligible else 'explicitly_permitted_simulation')


@pytest.mark.parametrize('name', ['GRDC_12345_OUTLET', 'MERIT_OUTLET'])
def test_grdc_evaluation_checks_identity_and_keeps_descriptive_scope(tmp_path, name):
    flow = tmp_path/'streamflow.csv'
    flow.write_text(f',{name}\n2000-01-01,1\n2000-01-02,2\n')
    (tmp_path/'status.json').write_text(json.dumps({'status': 'complete'}))
    (tmp_path/'manifest.json').write_text(json.dumps({'stages': {'analysis': {
        'status': 'complete', 'outputs': {'files': [str(flow)]}}}}))
    config = tmp_path/'evaluation.ini'
    tasks.write_ini(config, {'evaluation': {'purpose': 'evaluation', 'run_dir': str(tmp_path),
        'start': '2000-01-01', 'end': '2000-01-02', 'station_source': 'grdc', 'station_id': '12345',
        'parent_comid': '123', 'station_parameters': '/accepted/station'}})
    if name == 'MERIT_OUTLET':
        with pytest.raises(ValueError, match='selected GRDC station'):
            evaluate_task.evaluate(config, tmp_path)
    else:
        report = evaluate_task.evaluate(config, tmp_path)
        assert report['routing_target']['station_id'] == '12345'
        assert report['scoring'] == 'descriptive_only_without_observations'
        assert report['hydrological_accuracy_assessed'] is False
