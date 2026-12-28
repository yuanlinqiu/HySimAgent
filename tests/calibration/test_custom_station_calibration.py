"""Custom station identity, fixed discharge schema and calibration isolation."""
from datetime import date
import json
from pathlib import Path
import sys

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/calibration'))
sys.path.insert(0, str(ROOT/'preprocessing/rvic_route_prep/src'))
from rvic_route_prep.station_csv import read_station_csv
from custom_observations import load_custom_observations
from observations import score_flow, sha256, warmup_report
from settings import load_settings, observation_policy
from test_d8_station_calibration import products, record, save


HEADER = 'year,month,day,discharge_m3_s\n'


def selection(tmp_path, timezone='UTC'):
    settings, _, _, source = products(tmp_path)
    manifest = json.loads(settings.custom_station.read_text())
    source.write_text(HEADER+'2000,2,27,0\n2000,2,28,\n2000,2,29,3\n2000,3,2,100\n2000,3,3,50\n')
    manifest['observations'] = dict(**record(source), day_timezone=timezone)
    save(settings.custom_station, manifest)
    settings.observation_policy = observation_policy(dict(calibration_start='2000-02-27', calibration_end='2000-03-01',
        validation_start='2000-03-02', validation_end='2000-03-03', minimum_valid_fraction='.5'))
    return settings, manifest


def test_four_column_csv_accepts_leap_day_zero_and_blank_without_grdc(tmp_path):
    path = tmp_path/'daily.csv'
    path.write_text('\ufeff'+HEADER+'2000,2,29,0\n2000,3,1,  \n2000,3,2,1.25e2\n', encoding='utf-8')
    rows, meta = read_station_csv(path)
    assert rows[date(2000, 2, 29)]['value'] == 0
    assert rows[date(2000, 3, 1)]['value'] is None
    assert rows[date(2000, 3, 2)]['value'] == 125
    assert meta['units'] == 'm3/s'
    assert meta['aggregation'] == 'mean'


@pytest.mark.parametrize('content', [
    'date,discharge_m3_s\n2000-02-29,1\n',
    HEADER+'1900,2,29,1\n', HEADER+'2000,13,1,1\n', HEADER+'2000.0,2,1,1\n',
    HEADER+'2000,2,1,1\n2000,2,1,2\n', HEADER+'2000,2,1,-1\n',
    HEADER+'2000,2,1,nan\n', HEADER+'2000,2,1,inf\n', HEADER+'2000,2,1,NA\n',
    HEADER+'2000,2,1,1,extra\n', HEADER,
])
def test_four_column_csv_rejects_invalid_dates_values_duplicates_and_schema(tmp_path, content):
    path = tmp_path/'daily.csv'
    path.write_text(content)
    with pytest.raises(ValueError):
        read_station_csv(path)


def test_custom_masks_preserve_missing_dates_and_isolate_validation(tmp_path):
    settings, _ = selection(tmp_path)
    _, station, obs, paths = load_custom_observations(settings)
    assert list(obs.index) == list(pd.date_range('2000-02-27', '2000-03-03'))
    assert obs['calibration_mask'].tolist() == [1, 0, 1, 0, 0, 0]
    assert obs['validation_mask'].tolist() == [0, 0, 0, 0, 1, 1]
    assert obs['discharge_m3_s'].isna().tolist() == [False, True, False, True, False, False]
    assert station['station_id'] == settings.station_id and 'grdc_no' not in station
    assert settings.custom_station in paths
    flow = pd.DataFrame({'gauge': [0, 2, 3, 9, 5, 6]}, index=obs.index)
    _, original = score_flow(flow, obs, 'gauge')
    obs.loc[obs['validation_mask'] == 1, 'discharge_m3_s'] *= 7
    _, changed = score_flow(flow, obs, 'gauge')
    assert changed['calibration'] == original['calibration']
    assert changed['validation'] != original['validation']
    with pytest.raises(ValueError, match='warm-up year'):
        warmup_report('1999-02-28', '2000-03-03', obs)
    assert warmup_report('1999-02-27', '2000-03-03', obs)['excluded_from_scoring']


def test_custom_coverage_is_a_fixed_gate(tmp_path):
    settings, _ = selection(tmp_path)
    settings.observation_policy['minimum_valid_fraction'] = .6
    with pytest.raises(ValueError, match='coverage'):
        load_custom_observations(settings)


@pytest.mark.parametrize('values', [('5', ''), ('5', '5'), ('0', '0')])
def test_custom_backend_rejects_unscorable_calibration_despite_variable_validation(tmp_path, values):
    settings, manifest = selection(tmp_path)
    source = Path(manifest['observations']['path'])
    source.write_text(HEADER+f'2000,2,27,{values[0]}\n2000,2,28,{values[1]}\n'
                      '2000,3,2,100\n2000,3,3,50\n')
    manifest['observations']['sha256'] = sha256(source)
    save(settings.custom_station, manifest)
    settings.observation_policy['calibration_end'] = '2000-02-28'
    with pytest.raises(ValueError, match='KGE requires'):
        load_custom_observations(settings)


def test_custom_timezone_does_not_silently_shift_daily_means(tmp_path):
    settings, _ = selection(tmp_path, timezone='Asia/Shanghai')
    with pytest.raises(ValueError, match='UTC daily means'):
        load_custom_observations(settings)


def test_inputs_once_parent_requires_explicit_custom_opt_in_and_recorded_files(tmp_path):
    from model import accepted_parent
    artifacts, metadata = {}, {}
    for name in ('outputs/domain.nc', 'outputs/rout_params.nc', 'inputs/Station.csv'):
        path = tmp_path/name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b'accepted parent fixture')
        artifacts[name] = None
        metadata[name] = dict(size=path.stat().st_size, mtime_ns=path.stat().st_mtime_ns)
    save(tmp_path/'manifest.json', dict(status='parameters_generated', artifacts=artifacts,
        artifact_metadata=metadata, rvic=dict(status='complete', returncode=0)))
    with pytest.raises(ValueError, match='must be accepted'):
        accepted_parent(tmp_path)
    assert tmp_path/'outputs/domain.nc' in accepted_parent(tmp_path, allow_generated=True)
    (tmp_path/'outputs/domain.nc').write_bytes(b'changed')
    with pytest.raises(ValueError, match='artifact changed'):
        accepted_parent(tmp_path, allow_generated=True)


def custom_config(tmp_path, extra='', observations=''):
    path = tmp_path/'calibration.ini'
    path.write_text('[calibration]\noutput_dir=output\nsimulation_config=simulation.ini\n'
                    'observation_source=custom_d8\ncustom_station=selection\nstation_id=local-A\n'
                    'station_parameters=routing\n'+extra+
                    '\n[optimizer]\nmax_evaluations=10\n'
                    '[parameter:infilt]\nlower=.01\nupper=.4\n'
                    '[observations]\ncalibration_start=2000-01-01\ncalibration_end=2000-01-03\n'+observations)
    return path


def test_custom_settings_are_independent_of_grdc(tmp_path):
    settings = load_settings(custom_config(tmp_path))
    assert settings.observation_source == 'custom_d8'
    assert settings.grdc_check is None
    assert settings.custom_station == tmp_path/'selection'
    assert settings.observation_policy['minimum_valid_fraction'] == .6
    with pytest.raises(ValueError, match='not grdc_check'):
        load_settings(custom_config(tmp_path, extra='grdc_check=not_allowed\n'))


def test_retired_independent_template_cannot_start_calibration():
    with pytest.raises(ValueError, match='observation_source'):
        load_settings(ROOT/'config/calibration/custom-station.example.ini')


@pytest.mark.parametrize('policy', [
    'validation_start=2000-01-03\nvalidation_end=2000-01-05\n',
    'validation_start=2000-01-05\n', 'minimum_valid_fraction=nan\n',
])
def test_custom_time_policy_rejects_overlap_partial_dates_and_invalid_coverage(tmp_path, policy):
    with pytest.raises(ValueError):
        load_settings(custom_config(tmp_path, observations=policy))
