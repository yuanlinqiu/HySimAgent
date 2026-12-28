"""VIC-format handoff and configuration checks through the workflow adapter."""
import json
from pathlib import Path
import sys
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts/workflow'))
import run_simulation as workflow


def test_unknown_forcing_mode_is_rejected(tmp_path):
    text = (ROOT / 'tests/workflow/fixtures/basin.ini').read_text()
    config = tmp_path / 'case.ini'
    config.write_text(text.replace('mode = reuse', 'mode = guess'))
    with pytest.raises(ValueError, match='forcing.mode must be reuse or run'):
        workflow.load_case(config)


def test_convolution_uses_only_recorded_vic_files_without_copying(tmp_path, monkeypatch):
    files = [tmp_path / 'fluxes.2000-12-30.nc', tmp_path / 'fluxes.2001-01-02.nc']
    for source in files:
        source.write_bytes(b'unchanged native VIC product')
    before = workflow.fingerprint(files)
    case = workflow.load_case(ROOT / 'tests/workflow/fixtures/basin.ini')
    case['case'].update(start='2000-12-30', end='2001-01-03')
    state = {'stages': {
        'vic': {'outputs': {'files': list(map(str, files))}},
        'parameters': {'outputs': {'parameter': 'accepted-parameter.nc'}},
    }}
    work = tmp_path / 'convolution'
    work.mkdir()
    captured = {}

    def convolution(path):
        config = workflow.read_ini(path)
        section = config['INPUT_FORCINGS']
        captured.update(section)
        assert json.loads(Path(section['DATL_FILE_LIST']).read_text()) == list(map(str, files))
        hist = Path(config['OPTIONS']['CASE_DIR']) / 'hist'
        hist.mkdir(parents=True)
        (hist / 'flow.nc').touch()

    monkeypatch.setitem(sys.modules, 'rvic.convolution', SimpleNamespace(convolution=convolution))
    result = workflow.stage_convolution(case, state, work)
    assert captured['DATL_START_DATE'] == '2000-12-30'
    assert captured['DATL_END_DATE'] == '2001-01-03'
    assert captured['DATL_LIQ_FLDS'] == 'OUT_RUNOFF, OUT_BASEFLOW'
    assert not {'DATL_FILE', 'DATL_PATH', 'START', 'END'} & captured.keys()
    assert workflow.fingerprint(files) == before
    assert list(work.rglob('*.nc')) == [Path(result['files'][0])]
    assert 'convert' not in workflow.STAGES
    assert 'validate' not in workflow.STAGES


def test_output_checks_are_consumed_by_analysis_without_extra_flow_scans(tmp_path, monkeypatch):
    case = workflow.load_case(ROOT / 'tests/workflow/fixtures/basin.ini')
    case['execution'] = {'checks': 'full'}
    product = tmp_path / 'streamflow.nc'
    product.write_bytes(b'already produced; checked when analysis consumes it')

    def duplicate(*args, **kwargs):
        pytest.fail('Forcing/Q must not be rescanned by stage completion')

    monkeypatch.setattr(workflow.checks, 'streamflow', duplicate)
    monkeypatch.setattr(workflow.checks, 'series', duplicate)
    for stage in ('forcing', 'convolution', 'analysis'):
        workflow.validate_stage(stage, case, {}, {'files': [str(product)]})
    with pytest.raises(ValueError, match='missing output'):
        workflow.validate_stage('convolution', case, {}, {'files': [str(tmp_path / 'missing.nc')]})
