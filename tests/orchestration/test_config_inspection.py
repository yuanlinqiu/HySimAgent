"""Configuration navigation must match execution parsing without starting a plan."""
import json
import os
from datetime import date, timedelta
from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts/orchestration'))
import config_inspection
from engine_json import read_config_json
import prepare_inputs
import request as model
import run_task
from storage_registration import STORAGE_CONFIG


@pytest.fixture
def configured(tmp_path, monkeypatch):
    """Separate request/registry/profile directories, with no model source data."""
    checkout = tmp_path / 'checkout'
    monkeypatch.setattr(model, 'ROOT', checkout)
    runtime = {}
    for key in ('routing_python', 'parameters_python', 'meteorology_python', 'python', 'metsim_python'):
        prefix = checkout / '.venv' / key
        (prefix / 'conda-meta').mkdir(parents=True)
        binary = prefix / 'bin/python'
        binary.parent.mkdir()
        binary.write_text('fixture, never executed')
        binary.chmod(0o755)
        runtime[key] = str(binary)
    binary = checkout / 'vic'
    binary.write_text('fixture, never executed')
    binary.chmod(0o755)
    runtime['vic_binary'] = str(binary)
    profiles = tmp_path / 'registration/profiles'
    profiles.mkdir(parents=True)
    route = {'basin': {'id': '123', 'path': '../../sources/basin.geojson'},
             'outlet': {'id': '123', 'mode': 'vector_reach', 'reach': '../../sources/reach.geojson'},
             'source': {'dataset': 'merit_hydro', 'version': 'hydro-fixed',
                        'direction': '../../sources/direction.tif', 'upstream_area': '../../sources/area.tif'},
             'rvic': {'uh_box': '../../sources/uh.txt'}}
    params = {'source': {'version': 'vg-fixed'},
              'paths': {'source_parameters': '../../sources/eurasia_params.nc',
                        'source_domain': '../../sources/eurasia_domain.nc', 'output_root': 'ignored'},
              'snow_bands': {'mode': 'merit_dem', 'dem_root': '../../sources/dem'},
              'domain': {'mode': 'target', 'mask_source': 'target'}}
    met = {'source': {'dataset': 'era5land', 'root': '../../sources/weather',
                      'temporal_mode': 'daily', 'precipitation_mode': 'daily_total',
                      'file_pattern': '{variable}_{year}{month:02}.nc'},
           'paths': {'elevation_root': '../../sources/dem'},
           'period': {'start': '1900-01-01', 'end': '1901-12-31'}}
    for name, data in [('routing', route), ('parameters', params), ('meteorology', met)]:
        model.write_ini(profiles / (name + '.ini'), data)
    registry = {'schema_version': 2, 'basins': {'123': {key: f'profiles/{key}.ini' for key in model.MODULES}},
                'vicglobal_root': '../sources', 'runtime': runtime,
                'templates': {'vic_global': '../../config/vic/global_param.txt',
                              'metsim': '../../config/metsim/metsim.ini',
                              'convolution': '../../config/rvic/convolution.cfg'},
                'data_versions': {'routing': 'hydro-fixed', 'vicglobal': 'vg-fixed',
                                  'merit_dem': 'dem-fixed', 'era5land': 'daily-fixed'}}
    (profiles.parent / 'registry.json').write_text(json.dumps(registry))
    path = tmp_path / 'requests/request.json'
    path.parent.mkdir()
    raw = {'schema_version': 2, 'task': 'simulate', 'task_id': 'selected', 'basin': {'comid': 123},
           'period': {'start': '2000-02-01', 'end': '2000-03-01'},
           'time_policy': {'purpose': 'engineering', 'warmup': None, 'evaluation': None},
           'forcing': {'mode': 'run'}, 'registry': '../registration/registry.json',
           'output_root': '../outputs', 'resources': {'threads': 2}}
    path.write_text(json.dumps(raw))
    return path


@pytest.fixture
def grdc_configured(configured):
    root = configured.parent.parent
    registry_path = root/'registration/registry.json'
    registry = read_config_json(registry_path)
    registry['basins']['123']['grdc'] = 'profiles/grdc.ini'
    registry['data_versions']['grdc'] = 'synthetic-catalog-v1'
    registry_path.write_text(json.dumps(registry))
    model.write_ini(root/'registration/profiles/grdc.ini', {
        'grdc': {'stations': '../../sources/stations.csv', 'station_ids': '99999'},
        'temporal': {'data_root': '${UNSET_GRDC_DAILY_ROOT}', 'calibration_start': '1900-01-01'}})
    (root/'sources').mkdir()
    (root/'sources/stations.csv').write_text('grdc_no,latitude,longitude,catchment_area_km2\n0012345,20,90,100\n')
    raw = read_config_json(configured)
    raw['station'] = {'source': 'grdc', 'station_id': '0012345'}
    configured.write_text(json.dumps(raw))
    return configured


@pytest.fixture
def calibration_configured(grdc_configured):
    path = grdc_configured
    root = path.parent.parent
    registry_path = root/'registration/registry.json'
    registry = read_config_json(registry_path)
    registry['basins']['123']['calibration'] = 'profiles/calibration.ini'
    prefix = root/'checkout/.venv/calibration'
    (prefix/'conda-meta').mkdir(parents=True)
    python = prefix/'bin/python'
    python.parent.mkdir()
    python.write_text('fixture, never executed')
    python.chmod(0o755)
    registry['runtime']['calibration_python'] = str(python)
    registry_path.write_text(json.dumps(registry))
    profiles = registry_path.parent/'profiles'
    grdc = model.ini(profiles/'grdc.ini')
    grdc['temporal']['data_root'] = '../../sources'
    model.write_ini(profiles/'grdc.ini', grdc)
    raw = read_config_json(path)
    raw.update(task='calibrate', calibration={'station_id': '0012345', 'missing_observations': 'block'},
               period={'start': '1999-01-01', 'end': '2000-12-31'},
               time_policy={'purpose': 'calibration', 'warmup': {'start': '1999-01-01', 'end': '1999-12-31'},
                            'evaluation': {'start': '2000-01-01', 'end': '2000-12-31'},
                            'calibration': {'start': '2000-01-01', 'end': '2000-12-31'}, 'validation': None})
    path.write_text(json.dumps(raw))
    profile = profiles/'calibration.ini'
    model.write_ini(profile, {'optimizer': {'max_evaluations': '5'}})
    return path, profile


@pytest.mark.parametrize('registered, override, expected', [(None, None, 'cmaes'), ('sceua', None, 'sceua'),
                                                          ('sceua', 'cmaes', 'cmaes'), ('cmaes', 'sceua', 'sceua')])
def test_unified_calibration_resolves_algorithm_in_inspection_and_stage_config(
        calibration_configured, registered, override, expected):
    path, profile = calibration_configured
    if registered is not None:
        model.write_ini(profile, {'optimizer': {'max_evaluations': '5', 'algorithm': registered}})
    if override is not None:
        raw = read_config_json(path)
        raw['calibration']['algorithm'] = override
        path.write_text(json.dumps(raw))
    inspected = config_inspection.inspect_request(path)
    assert inspected['overview']['calibration']['algorithm'] == expected
    request = model.normalize(path)
    config = model.configs(request, 'calibration', '/attempt',
                           {'grdc': {'eligible': 'true', 'run_dir': '/grdc'}, 'station_routing': {}})
    assert config['optimizer'] == {'algorithm': expected, 'max_evaluations': '5', 'candidate_workers': '1'}


def test_unified_candidate_resources_override_the_profile_and_inspect_without_hardware_probe(calibration_configured):
    path, profile = calibration_configured
    model.write_ini(profile, {'optimizer': {'max_evaluations': '5', 'candidate_workers': '4', 'max_total_cores': '8'}})
    assert config_inspection.inspect_request(path)['overview']['candidate_parallelism'] == dict(
        candidate_workers=4, model_threads=2, max_total_cores=8, available_cpu_threads=None,
        effective_candidate_workers=4)
    raw = read_config_json(path)
    raw['calibration'].update(candidate_workers=6, model_threads=3)
    path.write_text(json.dumps(raw))
    request = model.normalize(path)
    assert request['resources']['threads'] == 2
    assert request['profiles']['calibration']['optimizer'] == {
        'algorithm': 'cmaes', 'max_evaluations': '5', 'candidate_workers': '6', 'max_total_cores': '8'}
    assert model.calibration_parallelism(request)['effective_candidate_workers'] == 2
    raw['calibration']['max_total_cores'] = None
    path.write_text(json.dumps(raw))
    request = model.normalize(path)
    assert 'max_total_cores' not in request['profiles']['calibration']['optimizer']
    assert model.calibration_parallelism(request)['max_total_cores'] == 18
    raw['calibration']['max_total_cores'] = 2
    path.write_text(json.dumps(raw))
    with pytest.raises(ValueError, match='One VIC candidate'):
        model.normalize(path)


def test_implicit_resume_requires_unchanged_calibration_algorithm_and_resources(
        calibration_configured, tmp_path, monkeypatch, capsys):
    path, profile = calibration_configured
    task = tmp_path/'outputs/selected'
    task.mkdir(parents=True)
    revision = task/'request.json'
    revision.write_text(json.dumps(model.normalize(path)))
    (task/'state.json').write_text(json.dumps({'request': str(revision)}))

    def execute(request, target, **kwargs):
        assert request['calibration']['algorithm'] == 'cmaes'
        return dict(status='complete', active_stages=[], effective_task='calibration', not_evaluated=[])

    monkeypatch.setattr(run_task, 'execute', execute)
    assert run_task.main(['--resume', str(task)]) == 0
    model.write_ini(profile, {'optimizer': {'max_evaluations': '5', 'algorithm': 'sceua'}})
    assert run_task.main(['--resume', str(task)]) == 2
    assert 'Calibration algorithm changed' in capsys.readouterr().err
    model.write_ini(profile, {'optimizer': {'max_evaluations': '5', 'candidate_workers': '2'}})
    assert run_task.main(['--resume', str(task)]) == 2
    assert 'Calibration resource settings changed' in capsys.readouterr().err


@pytest.fixture
def mswep_configured(configured):
    root = configured.parent.parent
    profile_path = root/'registration/profiles/meteorology.ini'
    met = model.ini(profile_path)
    met['source'] = dict(dataset='mswep_mswx', file_layout='daily', root='../../sources/weather',
        temporal_mode='daily', precipitation_mode='daily_total', time_basis='utc',
        day_boundary_hour='0', allow_metadata_override='false', gap_fill='error',
        tp_file_pattern='MSWEP/V280/Past/Daily/{year:04d}{doy:03d}.nc',
        **{name+'_file_pattern': 'MSWX/V100/Past/'+name.capitalize()+'/Daily/{year:04d}{doy:03d}.nc'
           for name in ('tmin', 'tmax', 'wind')})
    model.write_ini(profile_path, met)
    registry_path = root/'registration/registry.json'
    registry = read_config_json(registry_path)
    registry['data_versions'].pop('era5land')
    registry['data_versions'].update(mswep='V280-fixed', mswx='V100-fixed')
    registry_path.write_text(json.dumps(registry))
    return configured


@pytest.mark.parametrize('outside', [False, True])
def test_runtime_uses_registered_environment_root_and_rejects_outside(configured, outside):
    root = configured.parent.parent
    link = root/'checkout/.venv'
    registered = root/'registered-environments'
    link.rename(registered)
    link.symlink_to(registered, target_is_directory=True)
    if outside:
        other = root/'unregistered-env'
        (other/'conda-meta').mkdir(parents=True)
        binary = other/'bin/python'
        binary.parent.mkdir()
        binary.touch(mode=0o755)
        registry = root/'registration/registry.json'
        value = read_config_json(registry)
        value['runtime']['routing_python'] = str(binary)
        registry.write_text(json.dumps(value))
        with pytest.raises(ValueError, match='checkout-local Conda'):
            model.normalize(configured)
    else:
        req = model.normalize(configured)
        assert Path(req['runtime']['routing_python']).is_relative_to(registered)


def test_mswep_mswx_normalization_and_metsim_handoff(mswep_configured):
    req = model.normalize(mswep_configured)
    assert model.meteorology_version_keys(req['profiles']['meteorology']['source']) == ('mswep', 'mswx')
    assert 'endpoint' not in req['provenance']['meteorology_padding']
    upstream = {
        'routing': {key: '/routing/'+key for key in ('parameters_template', 'domain', 'routing',
                                                  'stations', 'uh_box', 'parameter_file')},
        'parameters': dict(domain='/parameters/domain.nc', parameters='/parameters/parameters.nc'),
        'meteorology': dict(daily_dir='/weather/daily', domain='/weather/domain.nc', initial_state='/weather/state.nc')}
    cfg = model.simulation_config(req, '/output/forcing', upstream, prepare=True)
    assert cfg['forcing']['daily_template'] == 'mswep_mswx_metsim_daily_{year}.nc'
    assert cfg['forcing']['source_name'] == 'MSWEP V2.8 + MSWX V1.0'
    assert cfg['forcing']['mode'] == 'run'


@pytest.mark.parametrize('missing', ['mswep', 'mswx'])
def test_mswep_mswx_requires_both_source_versions(mswep_configured, missing):
    path = mswep_configured.parent.parent/'registration/registry.json'
    registry = read_config_json(path)
    registry['data_versions'].pop(missing)
    path.write_text(json.dumps(registry))
    with pytest.raises(ValueError, match='data_versions.'+missing):
        model.normalize(mswep_configured)


def test_mswep_mswx_inventory_covers_state_and_leap_day_without_endpoint(mswep_configured):
    req = model.normalize(mswep_configured)
    # Isolate date enumeration from the normalization policy of full forcing years.
    req['meteorology_period'] = dict(start='2000-02-28', end='2000-03-01')
    weather = req['profiles']['meteorology']
    dem = Path(weather['paths']['elevation_root'])
    dem.mkdir(parents=True)
    (dem/'dem.tif').write_text('fixture')
    weather['domain'] = dict(elevation_pattern='*.tif')
    source_root = Path(weather['source']['root'])
    expected = set()
    day = date(2000, 2, 28) - timedelta(days=90)
    while day <= date(2000, 3, 1):
        for variable, pattern in model.meteorology_source_patterns(weather['source']).items():
            path = source_root/pattern.format(year=day.year, month=day.month, day=day.day,
                                              doy=day.timetuple().tm_yday, variable=variable)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text('fixture')
            expected.add(str(path))
        day += timedelta(days=1)
    found = set(model.source_files(req, 'meteorology'))
    assert found == expected | {str(dem/'dem.tif')}
    assert len(expected) == (90 + 3) * 4
    assert str(source_root/'MSWEP/V280/Past/Daily/2000060.nc') in found
    assert str(source_root/'MSWEP/V280/Past/Daily/2000062.nc') not in found


def test_mswep_mswx_plan_rejects_repeated_daily_source_paths(mswep_configured):
    req = model.normalize(mswep_configured)
    weather = req['profiles']['meteorology']
    dem = Path(weather['paths']['elevation_root'])
    dem.mkdir(parents=True)
    (dem/'dem.tif').write_text('fixture')
    weather['domain'] = dict(elevation_pattern='*.tif')
    for variable, pattern in model.meteorology_source_patterns(weather['source']).items():
        constant = pattern.replace('{year:04d}{doy:03d}', '2000001')
        weather['source'][variable+'_file_pattern'] = constant
        path = Path(weather['source']['root'])/constant
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('fixture')
    with pytest.raises(ValueError, match='distinct native file for each variable and day'):
        model.source_files(req, 'meteorology')


@pytest.mark.parametrize('destination', ['source', 'symlink', 'protected'])
def test_mswep_mswx_rejects_shared_source_output(mswep_configured, destination, monkeypatch):
    root = mswep_configured.parent.parent
    source_root = root/'sources/weather'
    source_root.mkdir(parents=True)
    if destination == 'symlink':
        alias = root/'source_alias'
        alias.symlink_to(source_root, target_is_directory=True)
        output = alias/'results'
    elif destination == 'protected':
        monkeypatch.setenv('HYSIMAGENT_READONLY_ROOTS', str(root/'shared'))
        output = root/'shared/VIC5-rvic/results'
    else:
        output = source_root/'results'
    raw = read_config_json(mswep_configured)
    raw['output_root'] = str(output)
    mswep_configured.write_text(json.dumps(raw))
    with pytest.raises(ValueError, match='read-only'):
        model.normalize(mswep_configured)
    assert not (source_root/'results').exists()


def test_mswep_mswx_signature_tracks_both_versions_and_adapter(mswep_configured, monkeypatch):
    import engine
    req = model.normalize(mswep_configured)
    checkout = mswep_configured.parent.parent/'checkout'
    monkeypatch.setattr(engine, 'ROOT', checkout)
    monkeypatch.setattr(engine, 'configs', lambda *args: {})
    monkeypatch.setattr(engine, 'source_files', lambda *args: [])
    adapter = checkout/'preprocessing/met_forcing_prep/src/met_forcing_prep/mswep_mswx.py'
    adapter.parent.mkdir(parents=True)
    adapter.write_text('version = 1\n')
    before = engine.signature(req, 'meteorology', {})
    assert before['data_versions'] == dict(mswep='V280-fixed', mswx='V100-fixed', merit_dem='dem-fixed')
    assert engine.signature(req, 'forcing', {})['data_versions'] == dict(mswep='V280-fixed', mswx='V100-fixed')
    adapter.write_text('version = 2\n')
    after = engine.signature(req, 'meteorology', {})
    assert before['code'][str(adapter)]['sha256'] != after['code'][str(adapter)]['sha256']
    req['data_versions']['mswx'] = 'V100-new'
    assert after['data_versions'] != engine.signature(req, 'meteorology', {})['data_versions']


def test_mswep_mswx_refuses_swapped_temperature_directories(mswep_configured):
    path = mswep_configured.parent.parent/'registration/profiles/meteorology.ini'
    profile = model.ini(path)
    source = profile['source']
    source['tmin_file_pattern'], source['tmax_file_pattern'] = source['tmax_file_pattern'], source['tmin_file_pattern']
    model.write_ini(path, profile)
    with pytest.raises(ValueError, match='native MSWX/V100/Past/Tmin/Daily directory'):
        model.normalize(mswep_configured)


@pytest.mark.parametrize('flag', ['--result-out', '--plan-out'])
def test_cli_report_destination_refuses_read_only_alias(tmp_path, capsys, flag, monkeypatch):
    shared = tmp_path/'shared'
    shared.mkdir()
    monkeypatch.setenv('HYSIMAGENT_READONLY_ROOTS', str(shared))
    alias = tmp_path/'public-data'
    alias.symlink_to(shared, target_is_directory=True)
    result = run_task.main(['--draft', 'simulate', flag, str(alias/'vic_unwritten_fixture.json')])
    assert result == 2
    assert 'read-only data source' in capsys.readouterr().err
    assert not (shared/'vic_unwritten_fixture.json').exists()


def test_read_only_roots_are_explicit_and_directory_scoped(tmp_path, monkeypatch):
    shared = tmp_path/'shared'
    other = tmp_path/'other'
    monkeypatch.delenv('HYSIMAGENT_READONLY_ROOTS', raising=False)
    model.ensure_writable_output(shared/'results')
    monkeypatch.setenv('HYSIMAGENT_READONLY_ROOTS', os.pathsep.join(map(str, (shared, other))))
    for path in (shared, other/'results', tmp_path/'work/../shared/results'):
        with pytest.raises(ValueError, match='read-only'):
            model.ensure_writable_output(path)
    model.ensure_writable_output(tmp_path/'shared-results')
    monkeypatch.setenv('HYSIMAGENT_READONLY_ROOTS', 'relative')
    with pytest.raises(ValueError, match='absolute paths'):
        model.ensure_writable_output(tmp_path/'results')


@pytest.mark.parametrize('station', [True, False])
def test_grdc_target_planning_is_spatial_only_and_basin_requests_keep_outlet(grdc_configured, monkeypatch, station):
    raw = read_config_json(grdc_configured)
    if not station:
        raw.pop('station')
        grdc_configured.write_text(json.dumps(raw))
    req = model.normalize(grdc_configured)
    assert 'calibration_python' not in req['runtime']
    assert req['execution_policy'] == {'checks': 'inputs_once'}
    # Other model inputs are outside this configuration fixture. Their actual
    # preparation and full plan are exercised by test_input_preparation.py.
    sources = model.source_files
    monkeypatch.setattr(model, 'source_files', lambda r, s: sources(r, s) if s == 'grdc' else [])
    for name in ('execute', 'launch'):
        monkeypatch.setattr(run_task, name, forbidden)
    before = {p: p.read_bytes() for p in grdc_configured.parent.parent.rglob('*') if p.is_file()}
    plan = model.plan(req)
    assert plan['status'] == 'planned'
    assert ('station_routing' in plan['stages']) == station
    expected = '<station_routing.parameter_file>' if station else '<routing.parameter_file>'
    assert plan['stages']['simulation']['configuration_preview']['rvic']['parameter_file'] == expected
    if station:
        check = plan['stages']['grdc']['configuration_preview']
        assert 'temporal' not in check and check['grdc']['station_ids'] == '0012345'
        assert plan['stages']['grdc']['sources'] == [str(grdc_configured.parent.parent/'sources/stations.csv')]
        assert plan['routing_target']['station_id'] == '0012345'
    summary = config_inspection.inspect_request(grdc_configured)
    assert summary['status'] == 'inspected'
    assert summary['overview']['routing_target'] == plan['routing_target']
    assert before == {p: p.read_bytes() for p in grdc_configured.parent.parent.rglob('*') if p.is_file()}


@pytest.mark.parametrize('fault', ['missing_id', 'numeric_id', 'mixed_sources', 'metadata', 'missing_station'])
def test_grdc_configuration_rejects_ambiguous_identity(grdc_configured, fault):
    raw = read_config_json(grdc_configured)
    if fault == 'missing_id': raw['station'].pop('station_id')
    elif fault == 'numeric_id': raw['station']['station_id'] = 12345
    elif fault == 'mixed_sources': raw['custom_station'] = '/another/selection.json'
    else:
        row = '0012345,20,90,NaN' if fault == 'metadata' else '999,20,90,100'
        (grdc_configured.parent.parent/'sources/stations.csv').write_text(
            'grdc_no,latitude,longitude,catchment_area_km2\n' + row + '\n')
    grdc_configured.write_text(json.dumps(raw))
    with pytest.raises(ValueError):
        model.source_files(model.normalize(grdc_configured), 'grdc')


def test_grdc_calibration_still_requires_daily_source_and_matching_station(grdc_configured):
    req = model.normalize(grdc_configured)
    req['task'] = 'calibrate'
    req['calibration'] = {'station_id': '0012345', 'missing_observations': 'block'}
    req['profiles']['grdc']['temporal'] = {'data_root': str(grdc_configured.parent.parent/'sources')}
    with pytest.raises(ValueError, match='daily_path'):
        model.source_files(req, 'grdc')
    raw = read_config_json(grdc_configured)
    raw.update(task='calibrate', calibration={'station_id': '999', 'missing_observations': 'block'},
        period={'start': '1999-01-01', 'end': '2000-12-31'},
        time_policy={'purpose': 'calibration', 'warmup': {'start': '1999-01-01', 'end': '1999-12-31'},
                     'evaluation': {'start': '2000-01-01', 'end': '2000-12-31'},
                     'calibration': {'start': '2000-01-01', 'end': '2000-12-31'}, 'validation': None})
    grdc_configured.write_text(json.dumps(raw))
    with pytest.raises(ValueError, match='must match'):
        model.normalize(grdc_configured)


def forbidden(*args, **kwargs):
    raise AssertionError('Inspection must not plan, inventory sources, or launch anything')


def test_summary_uses_actual_path_bases_defaults_and_is_read_only(configured, monkeypatch):
    normalized = model.normalize(configured)
    root = configured.parent.parent
    before = {p: p.read_bytes() for p in root.rglob('*') if p.is_file()}
    for module, name in [(model, 'plan'), (model, 'source_files'), (run_task, 'plan'),
                         (run_task, 'execute'), (run_task, 'launch')]:
        monkeypatch.setattr(module, name, forbidden)
    summary = config_inspection.inspect_request(configured)
    assert summary['status'] == 'inspected'
    assert set(summary) & set(config_inspection.SECTIONS) == {'overview', 'references'}
    for section in ('paths', 'defaults', 'workflow'):
        summary[section] = config_inspection.inspect_request(configured, section)[section]
    assert summary['references']['registry'] == str(root / 'registration/registry.json')
    assert summary['paths']['inputs'][0] == {
        'profile': 'routing', 'field': 'basin.path',
        'source': str(root / 'registration/profiles/routing.ini'),
        'path': str(root / 'sources/basin.geojson')}
    assert summary['paths']['runtime'] == normalized['runtime']
    assert summary['paths']['templates'] == normalized['templates']
    assert summary['paths']['task_dir'] == str(root / 'outputs/selected')
    assert summary['defaults']['resources']['threads'] == {'value': 2, 'source': 'user'}
    assert summary['defaults']['resources']['max_file_gb']['source'] == 'project_default'
    assert summary['defaults']['execution_policy']['source'] == 'task_default'
    assert 'output_root' in summary['defaults']['profile_fields_managed_by_task']['fields']['paths']
    assert 'next-day' not in summary['defaults']['meteorology_padding']
    assert summary['overview']['period'] == normalized['period']
    assert summary['overview']['meteorology_period'] == {'start': '2000-01-01', 'end': '2000-12-31'}
    assert summary['overview']['meteorology_source']['temporal_mode'] == 'daily'
    assert summary['overview']['meteorology_source']['precipitation_mode'] == 'daily_total'
    assert set(summary['overview']['meteorology_source']['file_patterns']) == {'tp', 'tmin', 'tmax', 'wind'}
    assert summary['overview']['source_verification'] == {'mode': 'metadata'}
    assert ['parameters', 'meteorology'] in summary['workflow']['execution_batches']
    assert 'request_digest' not in summary
    assert 'model execution' in summary['not_evaluated']
    assert summary['next_action']['argv'][-3:] == ['--request', str(configured), '--validate']
    assert before == {p: p.read_bytes() for p in root.rglob('*') if p.is_file()}
    assert not (root / 'sources').exists()
    assert not (root / 'outputs').exists()


def test_cli_section_and_explicit_output(configured, tmp_path, capsys):
    target = tmp_path / 'summary.json'
    argv = ['--request', str(configured), '--inspect', '--section', 'references', '--result-out', str(target)]
    assert run_task.main(argv) == 0
    result = json.loads(capsys.readouterr().out)
    assert result == json.loads(target.read_text())
    assert set(result) & set(config_inspection.SECTIONS) == {'references'}
    assert 'validation_scope' in result and 'not_evaluated' in result
    before = target.read_bytes()
    assert run_task.main(argv) == 2
    assert target.read_bytes() == before


def register_storage(project, storage_root):
    storage_root.mkdir()
    registration = project / STORAGE_CONFIG
    registration.parent.mkdir(parents=True, exist_ok=True)
    content = read_config_json(ROOT / 'config/tasks/storage.example.json')
    content['storage_root'] = str(storage_root)
    registration.write_text(json.dumps(content))
    return registration


def test_request_inspection_and_validation_use_registered_results(configured, tmp_path, monkeypatch):
    raw = read_config_json(configured)
    del raw['output_root']
    configured.write_text(json.dumps(raw))
    missing = config_inspection.inspect_request(configured)
    assert missing['status'] == 'blocked'
    assert str(STORAGE_CONFIG) in missing['issues'][0]['reason']

    storage_root = tmp_path / 'storage'
    registration = register_storage(model.ROOT, storage_root)
    layout = read_config_json(registration)
    layout['cache_dir'] = '../outside'
    registration.write_text(json.dumps(layout))
    expected = str(storage_root / 'result')
    paths = config_inspection.inspect_request(configured, 'paths')['paths']
    defaults = config_inspection.inspect_request(configured, 'defaults')['defaults']
    assert paths['output_root'] == expected
    assert paths['task_dir'] == str(storage_root / 'result/selected')
    assert defaults['output_root'] == {'value': expected, 'source': str(STORAGE_CONFIG)}
    monkeypatch.setattr(run_task, 'plan', lambda request: {'blockers': [], 'output_root': request['output_root']})
    validated = run_task.validate(configured)
    assert validated['status'] == 'valid' and validated['plan']['output_root'] == expected
    assert not (storage_root / 'result').exists()

    (storage_root / 'result').mkdir()
    (storage_root / 'result/selected').symlink_to(tmp_path, target_is_directory=True)
    assert 'outside registered directory' in run_task.validate(configured)['issues'][0]['reason']

    registration.write_text('malformed storage registration')
    raw['output_root'] = '../explicit'
    configured.write_text(json.dumps(raw))
    assert model.normalize(configured)['output_root'] == str(tmp_path / 'explicit')
    raw['output_root'] = None
    configured.write_text(json.dumps(raw))
    assert run_task.validate(configured)['issues'][0]['field'] == 'output_root'


def test_input_preparation_with_explicit_results_checks_only_storage_root(tmp_path, monkeypatch):
    project = tmp_path / 'checkout'
    storage = tmp_path / 'storage'
    registration = register_storage(project, storage)
    layout = read_config_json(registration)
    layout['results_dir'] = '../outside'
    registration.write_text(json.dumps(layout))
    monkeypatch.setattr(prepare_inputs, 'ROOT', project)

    config = {'request': {'task_id': 'selected', 'output_root': 'explicit'}}
    prepare_inputs.resolve_output_paths(config, tmp_path)
    assert config['output_dir'] == str(storage / 'input_preparation/selected')
    assert config['request']['output_root'] == str(tmp_path / 'explicit')


def test_explicit_preparation_destinations_bypass_broken_storage(tmp_path, monkeypatch):
    project = tmp_path/'checkout'
    root = tmp_path/'storage'
    registration = register_storage(project, root)
    monkeypatch.setattr(prepare_inputs, 'ROOT', project)
    registration.write_text('invalid')
    config = {'output_dir': 'prepared', 'request': {'task_id': 'case', 'output_root': 'runs'}}
    prepare_inputs.resolve_output_paths(config, tmp_path)
    assert config['output_dir'] == str(tmp_path/'prepared')
    assert config['request']['output_root'] == str(tmp_path/'runs')

    registration.write_text(json.dumps({'schema_version': 1, 'storage_root': str(root),
                                        'results_dir': 'results', 'cache_dir': '../bad'}))
    del config['request']['output_root']
    prepare_inputs.resolve_output_paths(config, tmp_path)
    assert config['output_dir'] == str(tmp_path/'prepared')
    assert config['request']['output_root'] == str(root/'results')


def test_resume_pins_original_results_when_registration_changes(configured, tmp_path, monkeypatch):
    raw = read_config_json(configured)
    del raw['output_root']
    configured.write_text(json.dumps(raw))
    original_root = tmp_path / 'original_storage'
    register_storage(model.ROOT, original_root)
    saved = model.normalize(configured)
    task = Path(saved['output_root']) / saved['task_id']
    task.mkdir(parents=True)
    saved_request = task / 'request.json'
    saved_request.write_text(json.dumps(saved))
    (task / 'state.json').write_text(json.dumps({'request': str(saved_request)}))

    updated_root = tmp_path / 'updated_storage'
    register_storage(model.ROOT, updated_root)
    assert model.normalize(configured)['output_root'] == str(updated_root / 'result')

    def execute(request, directory, *, resume, strict_resume):
        assert request == saved and directory == task and resume and strict_resume
        return {'status': 'complete', 'effective_task': 'simulate', 'active_stages': [], 'not_evaluated': []}

    monkeypatch.setattr(run_task, 'execute', execute)
    assert run_task.main(['--resume', str(task), '--strict-resume']) == 0
    assert not (updated_root / 'result').exists()


def test_reuse_and_explicit_checks_are_not_replaced(configured):
    raw = read_config_json(configured)
    raw.update(forcing={'mode': 'reuse', 'prefix': '../forcing/forcing_'}, execution_policy={'checks': 'full'})
    configured.write_text(json.dumps(raw))
    registry = configured.parent.parent / 'registration/registry.json'
    data = read_config_json(registry)
    data['data_versions']['forcing'] = 'forcing-fixed'
    registry.write_text(json.dumps(data))
    result = config_inspection.inspect_request(configured)
    assert result['status'] == 'inspected'
    for section in ('paths', 'defaults', 'workflow'):
        result[section] = config_inspection.inspect_request(configured, section)[section]
    assert result['paths']['forcing_prefix'] == str(configured.parent.parent / 'forcing/forcing_')
    assert result['defaults']['execution_policy'] == {'value': {'checks': 'full'}, 'source': 'user'}
    assert 'meteorology' not in result['workflow']['depends_on']


@pytest.mark.parametrize('kind,raw', [
    ('normalized_request', {'profiles': {}, 'comid': '123', 'provenance': {'request': '/original/request.json'}}),
    ('registry', {'basins': {}, 'runtime': {}}),
    ('input_preparation', {'request': {}, 'sources': {}}),
    ('station_preparation', {'request': {}, 'sources': {}, 'station_config': 'station.ini'}),
    ('run_state', {'status': 'complete', 'stages': {}}),
    ('unknown', []),
])
def test_wrong_document_type_is_blocked_before_normalization(tmp_path, monkeypatch, kind, raw):
    path = tmp_path / 'request.json'
    path.write_text(json.dumps(raw))
    monkeypatch.setattr(config_inspection, 'normalize', forbidden)
    result = config_inspection.inspect_request(path)
    assert result['document_kind'] == kind and result['status'] == 'blocked'
    assert result['issues'] and result['next_action'] is None
    if kind == 'normalized_request':
        assert result['original_request_ref'] == '/original/request.json'


@pytest.mark.parametrize('raw', ['{"x": 1, "x": 2}', '{"resources": {"threads": 1, "threads": 2}}',
                               '{"x": NaN}', '{"x": Infinity}', '{"x": -Infinity}', '{"x": 1e999}'])
@pytest.mark.parametrize('reader', [read_config_json, model.normalize, run_task.validate,
                                  prepare_inputs.read_config])
def test_ambiguous_json_is_rejected_by_actual_config_readers(tmp_path, raw, reader):
    path = tmp_path / 'bad.json'
    path.write_text(raw)
    with pytest.raises(ValueError, match='Duplicate JSON key|Non-finite JSON number'):
        reader(path)


def test_registry_duplicate_and_unresolved_variables_are_structured(configured, capsys, monkeypatch):
    registry = configured.parent.parent / 'registration/registry.json'
    registry.write_text('{"schema_version": 2, "schema_version": 1}')
    assert run_task.main(['--request', str(configured), '--inspect']) == 2
    result = json.loads(capsys.readouterr().out)
    assert str(registry) in result['issues'][0]['reason']
    raw = read_config_json(configured)
    raw['registry'] = '${VIC_INSPECTION_TEST_UNSET}/registry.json'
    monkeypatch.delenv('VIC_INSPECTION_TEST_UNSET', raising=False)
    configured.write_text(json.dumps(raw))
    result = config_inspection.inspect_request(configured)
    assert result['status'] == 'blocked'
    assert 'Unresolved environment variable' in result['issues'][0]['reason']


@pytest.mark.parametrize('argv', [['--inspect'], ['--section', 'paths'],
    ['--inspect', '--request', 'request.json', '--confirm', 'x'],
    ['--inspect', '--request', 'request.json', '--execute'],
    ['--inspect', '--request', 'request.json', '--plan-out', 'plan.json']])
def test_inspection_cannot_mix_with_execution_or_plan_writes(argv):
    with pytest.raises(SystemExit) as exc:
        run_task.main(argv)
    assert exc.value.code == 2


def test_catalog_points_to_maintained_files_and_runtime_is_not_autoloaded():
    catalog = read_config_json(ROOT / 'config/tasks/catalog.json')
    for entry in catalog['documents'].values():
        for key in ('template', 'schema', 'entrypoint', 'guide', 'owner'):
            if key in entry:
                assert (ROOT / entry[key].split(':')[0].split('#')[0]).is_file()
    assert catalog['documents']['runtime_note']['auto_loaded_by_task_runner'] is False
    capabilities = read_config_json(ROOT / 'config/basins/capabilities.json')
    assert capabilities['configuration_discovery']['sections'] == list(config_inspection.SECTIONS)

def test_meteorology_registered_release_cannot_disagree_with_product(mswep_configured):
    path=mswep_configured.parent.parent/'registration/registry.json'
    registry=read_config_json(path)
    registry['data_versions']['mswep']='V999'
    path.write_text(json.dumps(registry))
    with pytest.raises(ValueError,match='version'):
        model.normalize(mswep_configured)
