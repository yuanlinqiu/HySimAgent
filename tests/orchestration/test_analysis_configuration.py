"""Observed-flow evaluation remains bound to the configured run, dates and sources."""
import hashlib
import json
from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts/orchestration'))
import config_inspection
import contracts
import engine
import evaluate_task
import prepare_inputs
import request as tasks
from test_config_inspection import configured, grdc_configured


def evaluation_request(path, *, outlet='merit123_OUTLET', source='custom', station_id='observed-gauge'):
    folder = path.parent / 'analysis'
    folder.mkdir(exist_ok=True)
    (folder / 'observations.csv').write_text('year,month,day,discharge_m3_s\n2001,1,1,10\n2001,1,2,20\n')
    evaluation = dict(schema_version=1,
        station=dict(id=station_id, source=source, outlet=outlet, observations='observations.csv',
                     format='csv_ymd', units='m3/s', day_timezone='UTC'),
        periods=[dict(name='evaluation', start='2001-01-01', end='2001-01-02')])
    config = folder / 'evaluation.json'
    config.write_text(json.dumps(evaluation))
    raw = json.loads(path.read_text())
    raw.update(period=dict(start='2000-01-01', end='2001-12-31'),
        time_policy=dict(purpose='evaluation', warmup=dict(start='2000-01-01', end='2000-12-31'),
                         evaluation=dict(start='2001-01-01', end='2001-12-31')),
        analysis=dict(evaluation_config='analysis/evaluation.json'))
    path.write_text(json.dumps(raw))
    return config


def upstream():
    return dict(routing={key: '/routing/'+key for key in
                         ('parameters_template', 'domain', 'routing', 'stations', 'uh_box', 'parameter_file')},
                parameters=dict(domain='/parameters/domain.nc', parameters='/parameters/params.nc'),
                forcing=dict(prefix='/forcing/final_'),
                simulation=dict(run_dir='/simulation/run', report='/simulation/report.json'))


def test_explicit_analysis_paths_and_handoff(configured):
    config = evaluation_request(configured)
    req = tasks.normalize(configured)
    assert req['analysis'] == {'evaluation_config': str(config)}
    assert contracts.draft_issues(json.loads(configured.read_text())) == []
    model = tasks.simulation_config(req, '/attempt', upstream())
    assert model['analysis'] == req['analysis']
    assert 'analysis' not in tasks.simulation_config(req, '/attempt', upstream(), prepare=True)
    evaluation = tasks.configs(req, 'evaluation', '/attempt', upstream())
    assert evaluation['evaluation']['evaluation_config'] == str(config)
    inspected = config_inspection.inspect_request(configured)
    assert inspected['status'] == 'inspected'
    assert inspected['references']['evaluation_config'] == str(config)
    assert inspected['overview']['analysis'] == req['analysis']
    inspected = config_inspection.inspect_request(configured, 'paths')
    assert set(inspected['paths']['analysis_inputs']) == {str(config), str(config.parent/'observations.csv')}


@pytest.mark.parametrize('value', [None, {}, {'evaluation_config': 'analysis/evaluation.json', 'nse': True}])
def test_analysis_requires_exact_fields(configured, value):
    evaluation_request(configured)
    raw = json.loads(configured.read_text())
    raw['analysis'] = value
    configured.write_text(json.dumps(raw))
    with pytest.raises(ValueError, match='analysis requires exactly'):
        tasks.normalize(configured)


def test_engineering_request_cannot_enable_scoring(configured):
    evaluation_request(configured)
    raw = json.loads(configured.read_text())
    raw['time_policy'] = dict(purpose='engineering', warmup=None, evaluation=None)
    configured.write_text(json.dumps(raw))
    with pytest.raises(ValueError, match='task=simulate and time_policy.purpose=evaluation'):
        tasks.normalize(configured)


@pytest.mark.parametrize('start,end', [('2000-12-31', '2001-01-02'), ('2001-01-01', '2002-01-01')])
def test_analysis_period_must_remain_inside_evaluation(configured, start, end):
    config = evaluation_request(configured)
    value = json.loads(config.read_text())
    value['periods'][0].update(start=start, end=end)
    config.write_text(json.dumps(value))
    with pytest.raises(ValueError, match='within time_policy.evaluation'):
        tasks.normalize(configured)


@pytest.mark.parametrize('outlet', ['merit124_OUTLET', 'GRDC_12345_OUTLET'])
def test_parent_outlet_mapping_is_explicit(configured, outlet):
    evaluation_request(configured, outlet=outlet)
    with pytest.raises(ValueError, match='exactly match the simulation target: merit123_OUTLET'):
        tasks.normalize(configured)


@pytest.mark.parametrize('outlet,station_id', [('merit123_OUTLET', '0012345'), ('GRDC_0012345_OUTLET', '99999')])
def test_grdc_evaluation_cannot_use_parent_outlet_or_other_station(grdc_configured, outlet, station_id):
    evaluation_request(grdc_configured, outlet=outlet, source='grdc', station_id=station_id)
    with pytest.raises(ValueError, match='Evaluation (outlet|station) must'):
        tasks.normalize(grdc_configured)


def test_registered_grdc_target_accepts_explicit_observations(grdc_configured):
    evaluation_request(grdc_configured, outlet='GRDC_0012345_OUTLET', source='grdc', station_id='0012345')
    req = tasks.normalize(grdc_configured)
    assert req['analysis']['evaluation_config'].endswith('/analysis/evaluation.json')


def test_simulation_signature_tracks_analysis_sources_and_code(configured, monkeypatch):
    config = evaluation_request(configured)
    req = tasks.normalize(configured)
    req['templates'] = {}
    paths = set(tasks.source_files(req, 'simulation'))
    observation = config.parent / 'observations.csv'
    assert {str(config), str(observation)} <= paths
    checkout = configured.parent.parent/'checkout'
    monkeypatch.setattr(engine, 'ROOT', checkout)
    monkeypatch.setattr(engine, 'configs', lambda *args: {})
    code = checkout/'scripts/workflow'
    code.mkdir(parents=True)
    for name in ('flow_evaluation.py', 'hydro_metrics.py'):
        (code/name).write_text('revision = 1\n')
    before = engine.signature(req, 'simulation', {})
    observation.write_text(observation.read_text().replace(',20', ',30'))
    (code/'hydro_metrics.py').write_text('revision = 2\n')
    after = engine.signature(req, 'simulation', {})
    assert before['sources'][str(observation)]['sha256'] != after['sources'][str(observation)]['sha256']
    assert before['code'][str(code/'hydro_metrics.py')]['sha256'] != after['code'][str(code/'hydro_metrics.py')]['sha256']
    assert str(code/'flow_evaluation.py') in after['code']
    assert str(ROOT/'preprocessing/rvic_route_prep/src/rvic_route_prep/station_csv.py') in after['code']


@pytest.mark.parametrize('stage', ['simulation', 'evaluation'])
def test_evaluation_signature_includes_grdc_reader_code(configured, monkeypatch, stage):
    config = evaluation_request(configured, source='grdc', station_id='12345')
    raw = json.loads(config.read_text())
    raw['station']['format'] = 'grdc_daily'
    config.write_text(json.dumps(raw))
    req = tasks.normalize(configured)
    req['templates'] = {}
    monkeypatch.setattr(engine, 'configs', lambda *args: {})
    signature = engine.signature(req, stage, {})
    source = ROOT/'preprocessing/rvic_route_prep/src/rvic_route_prep'
    for name in ('grdc_temporal.py', 'utils.py', '__init__.py'):
        assert str(source/name) in signature['code']


def test_existing_request_has_no_analysis_section(configured):
    req = tasks.normalize(configured)
    assert 'analysis' not in req
    assert 'analysis' not in tasks.simulation_config(req, '/attempt', upstream())


@pytest.mark.parametrize('use_storage', [False, True])
def test_input_preparation_resolves_analysis_before_generating_request(configured, tmp_path, monkeypatch, use_storage):
    evaluation_request(configured)
    raw = json.loads(configured.read_text())
    raw.pop('registry')
    content = json.loads((ROOT/'config/tasks/input-prep.example.json').read_text())
    content.update(request=raw, output_dir=str(tmp_path/'prepared'))
    fixture_root = configured.parent/'sources'
    fixture_root.mkdir()
    files = {}
    for name in ('rivers.geojson', 'catchments.geojson', 'direction.tif', 'area.tif', 'tile.tif',
                 'eurasia_params.nc', 'eurasia_domain.nc'):
        p = fixture_root/name
        p.write_text('configuration fixture, never read as model input')
        files[name] = str(p)
    content['sources'] = dict(merit_basins=dict(partitions=[dict(rivers=files['rivers.geojson'],
        catchments=files['catchments.geojson'])]), hydro=dict(direction=files['direction.tif'],
        upstream_area=files['area.tif'], area_provenance='official', area_units='km2'),
        merit_dem=dict(root=str(fixture_root), pattern='tile.tif'),
        vicglobal=dict(root=str(fixture_root), region='eurasia'),
        era5land=dict(root=str(fixture_root), file_pattern='{variable}_{year}{month:02}.nc'))
    content['runtime'] = {key: sys.executable for key in content['runtime']}
    content['data_versions'] = {key: 'fixture-v1' for key in content['data_versions']}
    if use_storage:
        from storage_registration import STORAGE_CONFIG, load_storage

        checkout = tmp_path / 'checkout'
        storage_root = tmp_path / 'storage'
        storage_root.mkdir()
        registration = checkout / STORAGE_CONFIG
        registration.parent.mkdir(parents=True)
        layout = json.loads((ROOT / 'config/tasks/storage.example.json').read_text())
        layout['storage_root'] = str(storage_root)
        registration.write_text(json.dumps(layout))
        monkeypatch.setattr(prepare_inputs, 'load_storage', lambda _, **options: load_storage(checkout, **options))
        del content['output_dir']
        del content['request']['output_root']
        output_dir = str(storage_root / 'input_preparation' / raw['task_id'])
        output_root = str(storage_root / layout['results_dir'])
    else:
        output_dir = content['output_dir']
        output_root = tasks.resolve(raw['output_root'], configured.parent)
    path = configured.parent/'preparation.json'
    path.write_text(json.dumps(content))
    actual = prepare_inputs.read_config(path)
    assert actual['output_dir'] == output_dir
    assert actual['request']['output_root'] == output_root
    assert not Path(output_dir).exists()
    assert actual['request']['analysis']['evaluation_config'] == str(configured.parent/'analysis/evaluation.json')
    recorded = {r['path'] for r in prepare_inputs.source_records(actual)}
    assert str(configured.parent/'analysis/observations.csv') in recorded
    generated_dir = tmp_path/'generated'
    generated_dir.mkdir()
    generated = prepare_inputs.generate_configs(actual, generated_dir)
    request = json.loads(generated.read_text())
    assert request['analysis'] == actual['request']['analysis']
    assert request['output_root'] == output_root


def test_catalog_materializes_grdc_and_yearly_forcing_with_file_provenance(configured, tmp_path):
    data = tmp_path/'library'
    data.mkdir()
    request = json.loads(configured.read_text())
    del request['registry']
    request['station'] = {'source': 'grdc', 'station_id': '123'}
    content = json.loads((ROOT/'config/tasks/input-prep.example.json').read_text())
    for name in ('r.shp', 'c.shp', 'dir.tif', 'upa.tif', 'dem.tif', 'stations.csv',
                 'eurasia_params.nc', 'eurasia_domain.nc'):
        (data/name).touch()
    (data/'Daily_ByYear').mkdir()
    (data/'mswx').mkdir()
    versions = {name: 'fixture' for name in ('routing', 'merit_basins', 'merit_dem', 'vicglobal', 'grdc')}
    sources = dict(merit_basins={'partitions': [{'rivers': 'r.shp', 'catchments': 'c.shp'}]},
                   hydro={'direction': 'dir.tif', 'upstream_area': 'upa.tif', 'area_units': 'km2', 'area_provenance': 'official'},
                   merit_dem={'root': '.', 'pattern': 'dem.tif'})
    weather = json.loads((ROOT/'config/tasks/data-sources.example.json').read_text())['meteorology']['mswep-mswx-yearly']
    weather['sources']['mswep_mswx'].update(root='Daily_ByYear', mswx_root='mswx', time_reference_source='fixture UTC metadata')
    weather['data_versions'] = {'mswep': 'fixture-v280', 'mswx': 'fixture-v100'}
    profile = data/'params.json'
    profile.write_text(json.dumps({'vicglobal_root': str(data), 'vicglobal_sources': {
        'eurasia': {'parameters': 'eurasia_params.nc', 'domain': 'eurasia_domain.nc'}}}))
    catalog = data/'catalog.json'
    catalog.write_text(json.dumps(dict(schema_version=1, spatial=dict(grdc_stations='stations.csv'),
        data_versions=versions, vicglobal_profile='params.json', sources=sources, meteorology={'yearly': weather})))
    content.update(request=request, output_dir='prepared', data_sources_profile=str(catalog), meteorology_source='yearly',
                   sources={'vicglobal': {'region': 'eurasia'}, 'era5land': {'root': 'stale'}},
                   data_versions={'era5land': 'unused'}, runtime={key: sys.executable for key in content['runtime']})
    config_path = configured.parent/'prepare.json'
    config_path.write_text(json.dumps(content))
    settings = prepare_inputs.read_config(config_path)
    assert settings['source_registrations'] == {str(f): hashlib.sha256(f.read_bytes()).hexdigest() for f in (catalog, profile)}
    assert settings['sources']['vicglobal']['root'] == str(data)
    assert 'era5land' not in settings['sources'] and 'era5land' not in settings['data_versions']
    assert settings['data_versions']['grdc'] == 'fixture'
    output = tmp_path/'generated'
    output.mkdir()
    prepare_inputs.generate_configs(settings, output)
    met = tasks.ini(output/'meteorology.local.ini')['source']
    assert met['file_layout'] == 'yearly' and met['root'] == str(data/'Daily_ByYear')
    assert met['mswx_root'] == str(data/'mswx') and 'tp_file_pattern' not in met
    assert tasks.ini(output/'grdc.local.ini')['grdc']['stations'] == str(data/'stations.csv')


@pytest.mark.parametrize('status', ['scored', 'unavailable'])
def test_evaluation_stage_forwards_scores_without_observation_reads(tmp_path, status):
    run = tmp_path/'run'
    run.mkdir()
    output = tmp_path/'export'
    output.mkdir()
    config = tmp_path/'evaluation.json'
    # This file deliberately does not exist: the stage forwards producer evidence
    # without re-opening historical configuration or observation inputs.
    metrics = run/'metrics.json'
    metrics.write_text('{}')
    evaluation = dict(status='complete', files=[str(metrics)],
        periods={'validation': dict(status=status, pairs=2)},
        provenance={'configuration': {'config_path': str(config)}})
    report = run/'report.json'
    report.write_text(json.dumps(dict(evaluation=evaluation)))
    flow = run/'streamflow.csv'
    flow.write_text('date,merit123_OUTLET\n2001-01-01,10\n2001-01-02,20\n')
    (run/'status.json').write_text(json.dumps({'status': 'complete'}))
    (run/'manifest.json').write_text(json.dumps({'stages': {'analysis': {
        'status': 'complete', 'outputs': dict(report=str(report), files=[str(report), str(flow), str(metrics)])}}}))
    ini = tmp_path/'evaluation.ini'
    tasks.write_ini(ini, {'evaluation': dict(purpose='evaluation', run_dir=str(run),
        start='2001-01-01', end='2001-01-02', evaluation_config=str(config),
        observation_spatial_support='explicit_parent_outlet_binding_not_spatially_verified')})
    result = evaluate_task.evaluate(ini, output)
    assert result['evaluation'] == evaluation
    assert result['metrics_reference'] == str(metrics)
    assert result['scoring'] == ('observed_flow_metrics' if status == 'scored' else 'observed_flow_metrics_unavailable')
    assert result['hydrological_accuracy_assessed'] is False
    assert result['observation_spatial_support'] == 'explicit_parent_outlet_binding_not_spatially_verified'
