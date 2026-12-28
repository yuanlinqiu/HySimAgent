"""Local execution and unchanged VIC-to-RVIC runoff contracts."""
import hashlib
import json
import os
from datetime import datetime
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace

import numpy as np
from netCDF4 import Dataset
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts/workflow'))
sys.path.insert(0, str(ROOT / 'src'))
import run_simulation as workflow
from rvic.core.read_vic import VICDataModel


def recorded_file(path, **fields):
    path = Path(path)
    stat = path.stat()
    fingerprint = {'size': stat.st_size, 'mtime_ns': stat.st_mtime_ns,
                   'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}
    return {'path': str(path), 'fingerprint': fingerprint, **fields}


@pytest.fixture
def case():
    config = workflow.load_case(ROOT/'tests/workflow/fixtures/basin.ini')
    config['execution'] = {'checks': 'inputs_once'}
    return config


def test_explicit_empty_output_root_is_rejected(tmp_path):
    config = tmp_path / 'empty-output.ini'
    template = (ROOT / 'tests/workflow/fixtures/basin.ini').read_text()
    config.write_text(template.replace('output_root = result/simulation', 'output_root ='))
    with pytest.raises(ValueError, match=r'Missing \[case\] output_root'):
        workflow.load_case(config)


def test_registered_simulation_output_is_pinned_on_resume(tmp_path, monkeypatch):
    config = tmp_path / 'case.ini'
    template = (ROOT / 'tests/workflow/fixtures/basin.ini').read_text()
    config.write_text(template.replace('output_root = result/simulation\n', ''))
    results = tmp_path / 'registered-results'
    monkeypatch.setattr(workflow, 'load_storage', lambda _, *, directories: {'results_dir': results})
    settings = workflow.load_case(config)
    report = {'inputs': {}}
    run = workflow.initialize(settings, report)
    assert run.parent.parent == results / 'simulation'

    calls = []

    def command(argv, *_):
        assert Path(argv[-3]).name == '_simulation_worker.py' and argv[-2] == 'stage'
        attempt = Path(argv[-1])
        calls.append(attempt.parent.name)
        workflow.json_write(attempt / 'outputs.json', {'files': []})

    monkeypatch.setattr(workflow, 'preflight', lambda _: report)
    monkeypatch.setattr(workflow, 'run_command', command)
    monkeypatch.setattr(workflow, 'validate_stage', lambda *_: None)
    workflow.execute(run, initial_report=report)
    assert calls == list(workflow.STAGES)
    calls.clear()

    monkeypatch.setattr(workflow, 'load_storage',
                        lambda _, *, directories: {'results_dir': tmp_path / 'new-results'})
    assert workflow.load_case(config)['case']['output_root'] == str(tmp_path / 'new-results' / 'simulation')
    workflow.execute(run)
    assert calls == []

    config.write_text(template)
    with pytest.raises(ValueError, match='Case configuration changed'):
        workflow.execute(run)


def test_forcing_source_and_resumed_configuration(case, tmp_path, monkeypatch):
    forcing = case['forcing']
    daily_template = 'mswep_mswx_metsim_daily_{year}.nc'
    forcing.update(mode='run', publication='stage', prefix=str(tmp_path/'published_'),
                   daily_dir='/weather/daily', daily_template=daily_template)
    sources = []

    def capture(command, log, environment):
        metsim = workflow.read_ini(command[-1])
        sources.append((metsim['source']['name'], metsim['paths']['daily_file_template']))
        destination = Path(metsim['paths']['final_forcing_dir'])/(metsim['paths']['final_prefix']+'2000.nc')
        destination.parent.mkdir()
        destination.write_bytes(b'placeholder; this test checks the CLI handoff only')

    monkeypatch.setattr(workflow, 'run_command', capture)
    default = tmp_path/'manual'
    default.mkdir()
    workflow.stage_forcing(case, {}, default)
    forcing['source_name'] = 'MSWEP V2.8 + MSWX V1.0'
    generated = workflow.stage_forcing(case, {}, tmp_path)
    files = generated['configuration']['files']
    assert files['metsim_configuration'] == [recorded_file(tmp_path/'metsim_2000.ini', year=2000)]
    assert files['metsim_global'][0]['path'] == str(tmp_path/'global.txt')
    history = {'stages': {'forcing': {'history': [{'directory': str(tmp_path)}]}}}
    resumed = tmp_path/'second'
    resumed.mkdir()
    accepted = workflow.stage_forcing(case, history, resumed)
    assert accepted['configuration']['files']['metsim_configuration'] == files['metsim_configuration']
    assert accepted['configuration']['files']['forcing_files'][0]['path'] == accepted['files'][0]
    # A custom filename alone must not relabel the template's source.
    assert sources == [('ERA5-Land', daily_template), ('MSWEP V2.8 + MSWX V1.0', daily_template)]
    (tmp_path/'metsim_2000.ini').write_text('changed producer configuration')
    with pytest.raises(ValueError, match='configuration or input changed'):
        workflow.stage_forcing(case, history, tmp_path/'unused')


@pytest.mark.parametrize('section', ['unknown_section', 'slurm'])
def test_unsupported_configuration_is_rejected_before_execution(tmp_path, section):
    config = tmp_path / 'case.ini'
    config.write_text((ROOT / 'tests/workflow/fixtures/basin.ini').read_text()
                      + f'\n[{section}]\nenabled = true\n')
    with pytest.raises(ValueError, match='Unsupported simulation sections'):
        workflow.load_case(config)


@pytest.mark.parametrize('mode', ['sbatch', 'srun'])
def test_nonlocal_launch_mode_is_rejected(tmp_path, mode):
    config = tmp_path / 'case.ini'
    config.write_text((ROOT / 'tests/workflow/fixtures/basin.ini').read_text()
                      .replace('launch_mode = direct', f'launch_mode = {mode}'))
    with pytest.raises(ValueError, match='launch_mode must be direct'):
        workflow.load_case(config)


@pytest.mark.parametrize('exit_code', [0, 9])
def test_local_vic_launch_preserves_paths_threads_and_failure_log(case, tmp_path, monkeypatch, exit_code):
    work = tmp_path / 'attempt with spaces'
    work.mkdir()
    template = tmp_path / 'global.template.txt'
    template.write_text('RESULT_DIR unused\n')
    binary = tmp_path / 'local model'
    binary.write_text(f'#!{sys.executable}\n' + '''import json, os, pathlib, sys
gp = pathlib.Path(sys.argv[2])
(gp.parent / 'received.json').write_text(json.dumps({
    'args': sys.argv[1:], 'threads': os.environ['OMP_NUM_THREADS']}))
(gp.parent / 'fluxes.2000.nc').touch()
print('local process output')
sys.exit(int(os.environ['TEST_VIC_EXIT']))
''')
    binary.chmod(0o755)
    monkeypatch.setenv('TEST_VIC_EXIT', str(exit_code))
    monkeypatch.setenv('VIC_RUNNER', '/stale/runner')
    monkeypatch.setattr(workflow, 'ROOT', tmp_path)
    domain = tmp_path/'domain.nc'
    params = tmp_path/'parameters.nc'
    domain.touch()
    params.touch()
    case['case']['id'] = 'local-test'
    case['vic'].update(binary=str(binary), global_template=str(template), domain=str(domain), parameters=str(params))
    case['runtime']['threads'] = '2'
    state = {'stages': {'forcing': {'outputs': {'prefix': 'forcing_'}}}}
    before = dict(os.environ)
    if exit_code:
        with pytest.raises(RuntimeError, match='exit=9'):
            workflow.stage_vic(case, state, work)
        logs = list(work.glob('local-test_failed_*.log'))
        assert len(logs) == 1
        assert 'local process output' in logs[0].read_text()
        attempt = json.loads((work/'configuration_attempt.json').read_text())
        assert attempt['stage'] == 'vic' and attempt['attempt_directory'] == str(work)
        assert attempt['configuration']['files']['vic_global'] == [recorded_file(work/'global.txt')]
    else:
        outputs = workflow.stage_vic(case, state, work)
        assert outputs['files'] == [str(work / 'fluxes.2000.nc')]
        assert json.loads(Path(outputs['timing']).read_text())['launch_mode'] == 'direct'
        assert outputs['configuration'] == {'mode': 'executed', 'files': {
            'vic_global': [recorded_file(work/'global.txt')], 'vic_timing': [recorded_file(work/'vic_timing.json')],
            'vic_domain': [recorded_file(domain)], 'vic_parameters': [recorded_file(params)]}}
    assert json.loads((work / 'received.json').read_text()) == {
        'args': ['-g', str(work / 'global.txt')], 'threads': '2'}
    assert dict(os.environ) == before
    assert not (tmp_path / 'logs').exists()


def test_rvic_reads_native_daily_fluxes_and_checks_only_routing_source_cells(tmp_path):
    source = tmp_path / 'fluxes.nc'
    runoff = np.arange(12, dtype='f4').reshape(3, 2, 2)
    runoff[:, 1, 1] = np.nan
    baseflow = runoff / 10
    with Dataset(source, 'w') as ds:
        for name, size in [('time', 3), ('lat', 2), ('lon', 2)]:
            ds.createDimension(name, size)
        t = ds.createVariable('time', 'f8', ('time',))
        t.units = 'days since 2000-02-28 00:00:00'
        t[:] = [0, 1, 2]
        ds.createVariable('lat', 'f8', ('lat',))[:] = [29.1, 29.2]
        ds.createVariable('lon', 'f8', ('lon',))[:] = [95.1, 95.2]
        for name, values in [('OUT_RUNOFF', runoff), ('OUT_BASEFLOW', baseflow)]:
            v = ds.createVariable(name, 'f4', ('time', 'lat', 'lon'))
            v.units = 'mm'
            v[:] = values
    route = SimpleNamespace(source_y_ind=np.array([0, 1]), source_x_ind=np.array([0, 0]))
    selected = [datetime(2000, 2, 29), datetime(2000, 3, 1)]
    original = recorded_file(source)
    reader = VICDataModel([str(source)], start_date='2000-02-29', end_date='2000-03-01')
    try:
        reader.start(selected[0], route)
        actual = np.array([reader.read(stamp)['LIQ'] for stamp in selected])
        expected = runoff[1:].astype('f8') / 86400. + baseflow[1:].astype('f8') / 86400.
        np.testing.assert_allclose(actual, expected, rtol=0, atol=1e-18, equal_nan=True)
        assert reader.end == selected[-1]
    finally:
        reader.close()
    assert list(tmp_path.iterdir()) == [source]
    assert recorded_file(source) == original
    with Dataset(source, 'a') as ds:
        ds['OUT_RUNOFF'][2, 0, 0] = np.nan
    reader = VICDataModel([str(source)])
    try:
        reader.start(selected[0], route)
        reader.read(selected[0])
        with pytest.raises(ValueError, match='routing source cells'):
            reader.read(selected[-1])
    finally:
        reader.close()


@pytest.mark.parametrize('args', [['--submit'], ['--help'], ['--config', 'case.ini'],
                                  ['--config', 'case.ini', '--check-only'], ['--resume', 'run']])
def test_standalone_simulation_entry_is_retired(tmp_path, args):
    (tmp_path/'case.ini').write_text('[case]\n')
    result = subprocess.run([sys.executable, str(ROOT / 'scripts/workflow/run_simulation.py'), *args],
                            cwd=tmp_path, capture_output=True, text=True)
    assert result.returncode != 0 and 'managed task' in result.stderr
    assert list(tmp_path.iterdir()) == [tmp_path/'case.ini']


@pytest.mark.parametrize('layout', ['merit', 'point', 'trial'])
def test_simulation_worker_binds_preflight_execution_and_receipt(tmp_path, layout, monkeypatch):
    import _simulation_worker as worker

    stage = tmp_path/'stages/simulation'
    attempt = {'merit': stage/'abc', 'point': stage, 'trial': tmp_path/'trials/000001'}[layout]
    attempt.mkdir(parents=True)
    if layout == 'trial':
        workflow.json_write(attempt/'trial.json', {'status': 'running'})
        config, receipt, output = attempt/'simulation.ini', attempt/'simulation_receipt.json', attempt/'simulation'
    else:
        entry = {'status': 'running'}
        if layout == 'merit':
            entry['attempt'] = str(attempt)
        workflow.json_write(tmp_path/'state.json', {'stages': {'simulation': entry}})
        config, receipt, output = attempt/'config.ini', attempt/'receipt.json', attempt/'work'
    # Generate the same internal case that the stage / trial would hand to the model.
    case = workflow.read_ini(ROOT/'tests/workflow/fixtures/basin.ini')
    case['case']['output_root'] = str(output)
    workflow.write_ini(case, config)
    checks = []
    def preflight(c):
        checks.append(c['source_config'])
        return {'inputs': {}}
    monkeypatch.setattr(workflow, 'preflight', preflight)
    executions = []
    monkeypatch.setattr(workflow, 'execute', lambda run, initial_report=None: executions.append((run, initial_report)))
    worker.dispatch('preflight', attempt)
    assert not receipt.exists() and not output.exists()
    worker.dispatch('execute', attempt)
    run = Path(json.loads(receipt.read_text())['run_dir'])
    assert run.parent == output/case['case']['id']
    worker.dispatch('resume', attempt)
    assert executions == [(run, {'inputs': {}}), (run, None)]
    assert checks == [str(config), str(config)]
    workflow.json_write(receipt, {'run_dir': str(tmp_path/'unrelated')})
    with pytest.raises(ValueError, match='outside its owning attempt'):
        worker.dispatch('resume', attempt)
    with pytest.raises(ValueError, match='registered simulation attempt'):
        worker.dispatch('preflight', tmp_path)


def test_rvic_registers_built_and_reused_parameters_and_convolution_inputs(case, tmp_path, monkeypatch):
    from rvic import convolution, parameters

    routing = tmp_path/'parameters'
    routing.mkdir()

    def build(config):
        assert config == str(routing/'parameters.cfg')
        dest = routing/'rvic/params'
        dest.mkdir(parents=True)
        (dest/'built.nc').write_text('synthetic RVIC parameters')

    monkeypatch.setattr(parameters, 'parameters', build)
    built = workflow.stage_parameters(case, {}, routing)
    assert built['configuration'] == {'mode': 'generated', 'files': {
        'rvic_parameters_configuration': [recorded_file(routing/'parameters.cfg')]}}

    case['rvic']['parameter_file'] = built['parameter']
    reuse_dir = tmp_path/'reuse'
    reuse_dir.mkdir()
    reused = workflow.stage_parameters(case, {}, reuse_dir)
    assert reused['configuration'] == {'mode': 'reused', 'files': {
        'rvic_parameter_source': [recorded_file(built['parameter'])]}}

    fluxes = [str(tmp_path/'fluxes.2000.nc'), str(tmp_path/'fluxes.2001.nc')]
    state = {'stages': {'vic': {'outputs': {'files': fluxes}}, 'parameters': {'outputs': reused}}}

    def route(cfg):
        assert cfg == str(tmp_path/'convolution.cfg')
        settings = workflow.read_ini(cfg)
        assert settings['PARAM_FILE']['FILE_NAME'] == reused['parameter']
        assert json.loads(Path(settings['INPUT_FORCINGS']['DATL_FILE_LIST']).read_text()) == fluxes
        dest = tmp_path/'rvic/hist'
        dest.mkdir(parents=True)
        (dest/'routed.nc').write_text('synthetic routed output')

    monkeypatch.setattr(convolution, 'convolution', route)
    routed = workflow.stage_convolution(case, state, tmp_path)
    file_list = tmp_path/'vic_files.json'
    assert routed['configuration'] == {'mode': 'executed', 'files': {
        'rvic_convolution_configuration': [recorded_file(tmp_path/'convolution.cfg')],
        'vic_file_list': [recorded_file(file_list)]}}
    workflow.validate_stage('convolution', case, state, routed)
    file_list.write_text('[]')
    with pytest.raises(ValueError, match='configuration or input changed'):
        workflow.validate_stage('convolution', case, state, routed)


def test_prepared_forcing_registers_and_verifies_accepted_receipt(case, tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT/'scripts/orchestration'))
    import adapters
    import prepare_forcing
    case['forcing'].update(mode='reuse', prefix=str(tmp_path/'forcing_'))
    external = tmp_path/'forcing_2000.nc'
    external.write_bytes(b'prepared forcing')
    monkeypatch.setattr(workflow, 'load_case', lambda _: case)
    monkeypatch.setattr(workflow, 'preflight', lambda _: {'inputs': workflow.fingerprint([external])})
    attempt = tmp_path/'attempt'
    attempt.mkdir()
    ini = attempt/'config.ini'
    ini.write_text('[case]\n')
    prepare_forcing.prepare(ini, attempt/'work')
    request = {'execution_policy': {'checks': 'inputs_once'}}
    accepted = adapters.collect(request, 'forcing', attempt)
    receipt = Path(accepted['outputs']['configuration_evidence'])
    assert str(receipt) in accepted['files']
    assert json.loads(receipt.read_text()) == {
        'schema_version': 1, 'simulation_run': str(attempt/'work'),
        'stages': {'forcing': {'mode': 'reused', 'files': {'forcing_files': [recorded_file(external)]}}}}
    assert hashlib.sha256(receipt.read_bytes()).hexdigest() == accepted['outputs']['configuration_evidence_sha256']
    receipt.write_text('{}')
    with pytest.raises(ValueError, match='digest'):
        adapters.collect(request, 'forcing', attempt)


@pytest.mark.parametrize('failure', [None, ValueError, KeyboardInterrupt])
def test_execute_records_current_stage_clocks_without_retiming_reused_stages(case, tmp_path, monkeypatch, failure):
    report = {'inputs': {}}
    workflow.json_write(tmp_path/'case.json', case)
    workflow.json_write(tmp_path/'manifest.json', {'preflight': report, 'stages': {}})
    monkeypatch.setattr(workflow, 'load_case', lambda _, *, output_root_default: case)
    monkeypatch.setattr(workflow, 'preflight', lambda _: report)
    launched = []

    def launch(command, log, environment):
        assert command[-2] == 'stage' and Path(command[-1]) == log.parent
        stage = log.parent.parent.name
        launched.append(stage)
        manifest = json.loads((tmp_path/'manifest.json').read_text())
        entry = manifest['stages'][stage]
        assert entry['status'] == 'running'
        assert entry['timing']['execution_id'] == manifest['timing_execution_id']
        assert 'finished_offset_s' not in entry['timing']
        attempt = log.parent
        product = attempt/'report.json'
        product.write_text('{}')
        workflow.json_write(attempt/'outputs.json', {
            'files': [str(product)], 'configuration': {'mode': 'fixture', 'files': {}}})

    def validate(stage, config, state, outputs):
        assert Path(outputs['files'][0]).is_file()
        if failure is not None and stage == 'analysis':
            raise failure('fixture stopped during validation')

    monkeypatch.setattr(workflow, 'run_command', launch)
    monkeypatch.setattr(workflow, 'validate_stage', validate)
    if failure is None:
        workflow.execute(tmp_path, report)
    else:
        with pytest.raises(failure, match='fixture stopped during validation'):
            workflow.execute(tmp_path, report)

    original = json.loads((tmp_path/'manifest.json').read_text())
    assert launched == list(workflow.STAGES)
    final_status = {None: 'complete', ValueError: 'failed', KeyboardInterrupt: 'interrupted'}[failure]
    assert original['stages']['analysis']['status'] == final_status
    assert json.loads((tmp_path/'status.json').read_text())['status'] == final_status
    last_finish = 0
    for entry in original['stages'].values():
        timing = entry['timing']
        assert timing['execution_id'] == original['timing_execution_id']
        assert last_finish <= timing['started_offset_s'] <= timing['finished_offset_s']
        assert timing['wall_seconds'] == timing['finished_offset_s'] - timing['started_offset_s']
        assert datetime.fromisoformat(timing['started_utc']).tzinfo is not None
        assert datetime.fromisoformat(timing['finished_utc']).tzinfo is not None
        last_finish = timing['finished_offset_s']

    original_failure = failure
    failure = None
    launched.clear()
    workflow.execute(tmp_path)
    resumed = json.loads((tmp_path/'manifest.json').read_text())
    assert resumed['timing_execution_id'] != original['timing_execution_id']
    assert launched == ([] if original_failure is None else ['analysis'])
    for reused in ('forcing', 'vic', 'parameters', 'convolution'):
        assert resumed['stages'][reused] == original['stages'][reused]
    if original_failure is None:
        assert resumed['stages']['analysis'] == original['stages']['analysis']
    else:
        analysis = resumed['stages']['analysis']
        assert analysis['status'] == 'complete'
        assert analysis['timing']['execution_id'] == resumed['timing_execution_id']
        assert analysis['history'][-1]['timing'] == original['stages']['analysis']['timing']
