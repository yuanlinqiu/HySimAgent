"""Fixed observation masks, metric definitions, strict inputs and real plot artifacts."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/workflow'))
import flow_evaluation as evaluation
from hydro_metrics import calculate_metrics, SUPPORTED_METRICS


def configuration(tmp_path, values=(1, '', 3, 4), **updates):
    source = tmp_path/'observations.csv'
    dates = pd.date_range('2000-02-27', periods=len(values))
    source.write_text('date,discharge_m3_s\n'+''.join(
        f'{day.date()},{value}\n' for day, value in zip(dates, values)))
    raw = dict(schema_version=1,
        station=dict(id='test-station', outlet='station', source='custom', observations=source.name,
                     format='csv_date', units='m3/s', day_timezone='UTC'),
        periods=[dict(name='evaluation', start='2000-02-27', end='2000-03-01')])
    raw.update(updates)
    return raw


def flow():
    return pd.DataFrame({'station': [10., 1., 20., 3., 4., 30.]},
                        index=pd.date_range('2000-02-26', periods=6, name='date'))


def test_metrics_match_independent_equations_and_declared_sign():
    obs = np.array([0., 1., 4., 9.])
    sim = obs*2
    metrics = calculate_metrics(obs, sim, SUPPORTED_METRICS)
    assert metrics['kge_2009']['value'] == pytest.approx(1-np.sqrt(2))
    assert metrics['kge_2009']['alpha'] == pytest.approx(2)
    assert metrics['kge_2009']['beta'] == pytest.approx(2)
    assert metrics['nse']['value'] == pytest.approx(1-np.sum(obs**2)/np.sum((obs-obs.mean())**2))
    assert metrics['pbias']['value'] == pytest.approx(100)
    assert metrics['pbias']['sign'] == 'positive_is_overprediction'
    assert metrics['volume_error_m3']['value'] == pytest.approx(obs.sum()*86400)
    assert metrics['rmse']['value'] == pytest.approx(np.sqrt(np.mean(obs**2)))
    assert metrics['mae']['value'] == pytest.approx(obs.mean())
    assert metrics['log_nse']['epsilon_m3_s'] == pytest.approx(.035)
    logged_obs, logged_sim = np.log(obs+.035), np.log(sim+.035)
    expected = 1-np.sum((logged_sim-logged_obs)**2)/np.sum((logged_obs-logged_obs.mean())**2)
    assert metrics['log_nse']['value'] == pytest.approx(expected)
    perfect = calculate_metrics(obs, obs)
    for name in ('nse', 'log_nse', 'kge_2009'):
        assert perfect[name]['value'] == pytest.approx(1)
    assert perfect['pbias']['value'] == perfect['rmse']['value'] == perfect['mae']['value'] == 0


def test_degenerate_samples_remain_explicitly_unavailable():
    assert all(item['value'] is None for item in calculate_metrics([], []).values())
    zero = calculate_metrics([0., 0.], [1., 2.])
    assert zero['pbias']['reason'] == 'zero_observed_volume'
    assert zero['log_nse']['reason'] == 'zero_observed_mean'
    assert zero['rmse']['status'] == 'scored'
    assert calculate_metrics([2, 2], [1, 2])['nse']['value'] is None
    assert calculate_metrics([1, 2], [3, 3])['kge_2009']['value'] is None
    for obs, sim in [([1, 2], [1]), ([1, 2], [1, np.nan]), ([1, 2], [-1, 2])]:
        with pytest.raises(ValueError):
            calculate_metrics(obs, sim)


def test_config_is_strict_relative_and_inspectable_without_scientific_packages(tmp_path):
    raw = configuration(tmp_path)
    config_path = tmp_path/'analysis.json'
    config_path.write_text(json.dumps(raw))
    config = evaluation.load_config(config_path)
    assert config['station']['observations'] == str(tmp_path/'observations.csv')
    assert set(evaluation.input_paths(config)) == {str(config_path), str(tmp_path/'observations.csv')}
    script = ('import sys; sys.path.insert(0, sys.argv[1]); import flow_evaluation; '
              'flow_evaluation.load_config(sys.argv[2]); '
              'assert not any(n in sys.modules for n in ("numpy", "pandas", "spotpy"))')
    subprocess.run([sys.executable, '-S', '-c', script, str(ROOT/'scripts/workflow'), str(config_path)], check=True)
    config_path.write_text('{"schema_version":1,"schema_version":1}')
    with pytest.raises(ValueError, match='Duplicate'):
        evaluation.load_config(config_path)
    config_path.write_text('{"minimum_valid_fraction":NaN}')
    with pytest.raises(ValueError, match='Nonfinite'):
        evaluation.load_config(config_path)


@pytest.mark.parametrize('mutation', [
    lambda raw: raw.update(extra=True),
    lambda raw: raw['station'].update(day_timezone='UTC+8'),
    lambda raw: raw['station'].update(units='mm/day'),
    lambda raw: raw['station'].update(sha256='bad'),
    lambda raw: raw.update(metrics=['kge_2012']),
    lambda raw: raw.update(metrics=['nse', 'nse']),
    lambda raw: raw.update(minimum_valid_fraction=-.1),
    lambda raw: raw.update(minimum_valid_fraction=True),
    lambda raw: raw.update(periods=[dict(name='bad/name', start='2000-02-27', end='2000-03-01')]),
    lambda raw: raw['periods'].append(dict(name='holdout', start='2000-03-01', end='2000-03-02')),
    lambda raw: raw.update(warmup=dict(start='1999-01-01', end='2000-02-27')),
])
def test_invalid_configuration_is_rejected(tmp_path, mutation):
    raw = configuration(tmp_path)
    mutation(raw)
    with pytest.raises(ValueError):
        evaluation.normalize_config(raw, tmp_path)


def test_evaluation_rejects_read_only_destination(tmp_path, monkeypatch):
    config = evaluation.normalize_config(configuration(tmp_path), tmp_path)
    protected = tmp_path/'shared'
    monkeypatch.setenv('HYSIMAGENT_READONLY_ROOTS', str(protected))
    with pytest.raises(ValueError, match='read-only data source'):
        evaluation.generate_evaluation(flow(), config, protected/'evaluation')
    assert not protected.exists()


def test_evaluation_preserves_calendar_fixed_masks_and_real_figures(tmp_path):
    raw = configuration(tmp_path, warmup=dict(start='2000-02-26', end='2000-02-26'))
    config = evaluation.normalize_config(raw, tmp_path)
    before = (tmp_path/'observations.csv').read_bytes()
    result = evaluation.generate_evaluation(flow(), config, tmp_path/'output')
    period = result['periods']['evaluation']
    assert result['status'] == 'complete' and period['status'] == 'scored'
    assert period['total_days'] == 4 and period['pairs'] == 3
    assert period['valid_fraction'] == .75
    assert period['metrics']['nse']['value'] == period['metrics']['kge_2009']['value'] == 1
    paired = pd.read_csv(result['paired_daily'])
    assert len(paired) == len(flow()) == 6
    assert paired['evaluation_mask'].tolist() == [0, 1, 0, 1, 1, 0]
    assert np.isnan(paired.loc[2, 'Q_obs_m3_s'])
    payload = b'2000-02-27,1\n2000-02-28,0\n2000-02-29,1\n2000-03-01,1\n'
    assert period['mask_sha256'] == hashlib.sha256(payload).hexdigest()
    assert json.loads((tmp_path/'output/metrics.json').read_text()) == result
    assert len(result['files']) == 12
    for path in map(Path, result['files']):
        assert path.is_absolute() and path.stat().st_size > 0
        if path.suffix == '.png':
            assert path.read_bytes().startswith(b'\x89PNG')
        if path.suffix == '.pdf':
            assert path.read_bytes().startswith(b'%PDF-')
        if path.suffix == '.svg':
            assert '<svg' in path.read_text()
    assert (tmp_path/'observations.csv').read_bytes() == before
    with pytest.raises(ValueError, match='new or empty'):
        evaluation.generate_evaluation(flow(), config, tmp_path/'output')


def test_insufficient_coverage_and_unknown_day_boundary_are_reported(tmp_path, monkeypatch):
    raw = configuration(tmp_path, minimum_valid_fraction=1)
    raw['station']['day_timezone'] = 'unknown'
    config = evaluation.normalize_config(raw, tmp_path)
    monkeypatch.setattr(evaluation, '_plots', lambda *args: [])
    report = evaluation.generate_evaluation(flow(), config, tmp_path/'output')
    assert report['time']['day_boundary_status'] == 'unverified'
    period = report['periods']['evaluation']
    assert period['status'] == 'unavailable'
    assert period['coverage_status'] == 'insufficient'
    assert all(item['value'] is None and item['reason'] == 'insufficient_observation_coverage'
               for item in period['metrics'].values())
    assert period['pairs'] == 3


def test_zero_coverage_threshold_does_not_fabricate_scores(tmp_path, monkeypatch):
    raw = configuration(tmp_path, values=('', '', '', ''), minimum_valid_fraction=0)
    monkeypatch.setattr(evaluation, '_plots', lambda *args: [])
    report = evaluation.generate_evaluation(flow(), evaluation.normalize_config(raw, tmp_path), tmp_path/'output')
    period = report['periods']['evaluation']
    assert period['coverage_status'] == 'passed'
    assert period['status'] == 'unavailable' and period['pairs'] == 0
    assert all(item['value'] is None for item in period['metrics'].values())


@pytest.mark.parametrize('mutation', [
    lambda frame: frame.drop(frame.index[0]),
    lambda frame: frame.drop(frame.index[3]),
    lambda frame: pd.concat([frame, frame.iloc[[-1]]]),
    lambda frame: frame.assign(station=[np.nan, 1, 2, 3, 4, 5]),
    lambda frame: frame.assign(station=[-1, 1, 2, 3, 4, 5]),
    lambda frame: frame.set_axis(frame.index+pd.Timedelta(hours=12)),
])
def test_bad_simulation_never_changes_scoring_sample(tmp_path, mutation):
    raw = configuration(tmp_path, warmup=dict(start='2000-02-26', end='2000-02-26'))
    with pytest.raises(ValueError):
        evaluation.generate_evaluation(mutation(flow()), evaluation.normalize_config(raw, tmp_path), tmp_path/'output')
    assert not (tmp_path/'output').exists()


@pytest.mark.parametrize('content', [
    'date,discharge_m3_s\n2000-02-27,1\n2000-02-27,2\n',
    'date,discharge_m3_s\n2000-02-27,NaN\n',
    'date,discharge_m3_s\n2000-02-27,-1\n',
    'date,discharge_m3_s\n2000-02-30,1\n',
    'date,discharge_m3_s,ignored\n2000-02-27,1,2\n',
])
def test_date_csv_rejects_invalid_rows(tmp_path, content):
    raw = configuration(tmp_path)
    (tmp_path/'observations.csv').write_text(content)
    with pytest.raises(ValueError):
        evaluation.read_observations(evaluation.normalize_config(raw, tmp_path))


def test_reuses_ymd_reader_and_enforces_source_checksum(tmp_path):
    raw = configuration(tmp_path)
    source = tmp_path/'observations.csv'
    source.write_text('year,month,day,discharge_m3_s\n2000,2,27,1\n2000,2,29,0\n2000,3,1,\n')
    raw['station'].update(format='csv_ymd', sha256=hashlib.sha256(source.read_bytes()).hexdigest())
    config = evaluation.normalize_config(raw, tmp_path)
    records, metadata = evaluation.read_observations(config)
    assert len(records) == 3 and metadata['format'] == 'csv_ymd'
    source.write_text(source.read_text().replace('27,1', '27,2'))
    with pytest.raises(ValueError, match='checksum'):
        evaluation.read_observations(config)


def test_reuses_grdc_reader_and_checks_station_identity(tmp_path):
    raw = configuration(tmp_path)
    source = tmp_path/'observations.csv'
    source.write_text('# GRDC-No.: 12345\n# Data Set Content: MEAN DAILY DISCHARGE (Q)\n'
        '# Unit of measure: m3/s\n# missing values are indicated by -999.000\n'
        'YYYY-MM-DD;hh:mm;Value\n2000-02-27;--:--;1\n2000-02-28;--:--;-999\n'
        '2000-02-29;--:--;0\n2000-03-01;--:--;4\n')
    raw['station'].update(id='12345', source='grdc', format='grdc_daily', day_timezone='unknown')
    config = evaluation.normalize_config(raw, tmp_path)
    records, metadata = evaluation.read_observations(config)
    assert len(records) == 4 and metadata['station_id'] == '12345'
    assert records[pd.Timestamp('2000-02-28').date()]['value'] is None
    config['station']['id'] = '54321'
    with pytest.raises((ValueError, RuntimeError), match='identity'):
        evaluation.read_observations(config)


def test_configuration_mutation_is_detected_before_reading(tmp_path):
    raw = configuration(tmp_path)
    path = tmp_path/'config.json'
    path.write_text(json.dumps(raw))
    config = evaluation.load_config(path)
    path.write_text(json.dumps(raw)+'\n')
    with pytest.raises(ValueError, match='configuration changed'):
        evaluation.read_observations(config)
