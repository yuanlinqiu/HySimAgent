"""Verified station products, complete calendars and SPOTPY KGE scoring."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'workflow'))
from hydro_metrics import calculate_metrics

from observation_gate import validate_calibration_sample


def sha256(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024*1024), b''):
            h.update(chunk)
    return h.hexdigest()


def verified_product(run, status):
    run = Path(run).resolve()
    manifest_path = run if run.is_file() else run/'manifest.json'
    run = manifest_path.parent
    manifest = json.loads(manifest_path.read_text())
    if manifest['status'] != status:
        raise ValueError(f'Unaccepted station product: {run}')
    paths = [manifest_path]
    records = manifest.get('source_files', manifest.get('inputs', []))
    if not isinstance(records, list):
        raise ValueError('Station product requires an explicit input fingerprint list')
    for record in records:
        p = Path(record['path'])
        st = p.stat()
        metadata = 'size_bytes' in record and 'mtime_ns' in record
        if not metadata and record.get('sha256') is None:
            raise ValueError(f'Station input lacks a complete fingerprint: {p}')
        if metadata and (st.st_size != record['size_bytes'] or st.st_mtime_ns != record['mtime_ns']):
            raise ValueError(f'Station input changed: {p}')
        if record.get('sha256') is not None and sha256(p) != record['sha256']:
            raise ValueError(f'Station input checksum changed: {p}')
        paths.append(p)
    for name, checksum in manifest['artifacts'].items():
        p = (run/name).resolve()
        if not p.is_relative_to(run) or sha256(p) != checksum:
            raise ValueError(f'Station artifact changed or outside run: {name}')
        paths.append(p)
    return manifest, paths


def select_station(run, station_id):
    manifest, paths = verified_product(run, 'complete')
    stations = json.loads((Path(run)/'stations.json').read_text())['stations']
    matches = [s for s in stations if s['grdc_no'] == station_id]
    if len(matches) != 1 or not matches[0].get('spatial_temporal_eligible'):
        raise ValueError('Selected GRDC station must pass both spatial and calibration coverage checks')
    station = matches[0]
    if station['spatial_status'] != 'upstream_routing_candidate' or station['temporal_suitability'] != 'supported':
        raise ValueError('Station-specific GRDC spatial/temporal checks required; run a fresh grdc-check')
    return manifest, station, paths


def load_observations(run, station):
    info = station['temporal']
    path = (Path(run)/info['observation_file']).resolve()
    if not path.is_relative_to(Path(run).resolve()):
        raise ValueError('Observation file lies outside the accepted GRDC run')
    frame = pd.read_csv(path, parse_dates=['date']).set_index('date')
    policy = info['policy']
    return validate_observation_frame(frame, policy)


def validate_observation_frame(frame, policy):
    """Use the same calendar, coverage and scoring gates for either source."""
    start = min(policy['calibration_start'], policy['validation_start'] or policy['calibration_start'])
    end = max(policy['calibration_end'], policy['validation_end'] or policy['calibration_end'])
    expected = pd.date_range(start, end, freq='D', name='date')
    if not frame.index.equals(expected):
        raise ValueError('Observations must preserve every requested calendar date exactly once')
    q = frame['discharge_m3_s'].to_numpy(float)
    valid = np.isfinite(q) & (q >= 0)
    if not np.array_equal(frame['observation_valid'].to_numpy(), valid.astype(int)):
        raise ValueError('Observation validity flags disagree with discharge')
    for period in ('calibration', 'validation'):
        begin, finish = policy[period+'_start'], policy[period+'_end']
        inside = (expected >= begin) & (expected <= finish) if begin else np.zeros(len(frame), bool)
        mask = valid & inside
        if not np.array_equal(frame[period+'_mask'].to_numpy(), mask.astype(int)):
            raise ValueError(f'{period} mask disagrees with the fixed observation calendar')
        if period == 'calibration':
            calibration_days = int(inside.sum())
    if ((frame['calibration_mask'] == 1) & (frame['validation_mask'] == 1)).any():
        raise ValueError('Calibration and validation periods must be disjoint')
    sample = frame.loc[frame['calibration_mask'] == 1, 'discharge_m3_s'].to_numpy()
    validate_calibration_sample(sample, calibration_days, policy['minimum_valid_fraction'])
    return frame


def warmup_report(start, end, observations):
    """Require a calendar year before the first evaluation date, including leap days."""
    first = observations.index[0]
    required = first - pd.DateOffset(years=1)
    start, end = pd.Timestamp(start), pd.Timestamp(end)
    if start > required or end < observations.index[-1]:
        raise ValueError(f'Simulation requires a complete warm-up year: start <= {required.date()} '
                         f'and end >= {observations.index[-1].date()}')
    return dict(status='passed', rule='one_calendar_year_before_first_evaluation_date',
                latest_allowed_start=str(required.date()), start=str(start.date()),
                end=str((first-pd.Timedelta(days=1)).date()), days=int((first-start).days),
                excluded_from_scoring=True, hydrological_sufficiency_assessed=False)


def auxiliary_metrics(observed, simulated):
    """Daily NSE, signed volume error, and log NSE on exactly the fixed pairs."""
    result = calculate_metrics(observed, simulated, ['nse', 'pbias', 'volume_error_m3', 'log_nse'])
    # Preserve the established calibration schema and objective semantics.
    result['volume_bias_percent'] = result.pop('pbias')
    return result


def kge_report(observed, simulated):
    obs, sim = np.asarray(observed, float), np.asarray(simulated, float)
    if obs.shape != sim.shape or obs.ndim != 1:
        raise ValueError('KGE requires one matched observation/simulation axis')
    if not len(obs):
        return dict(status='unavailable', reason='no_valid_observations', pairs=0, kge=None)
    if not np.isfinite(obs).all() or not np.isfinite(sim).all():
        raise ValueError('Nonfinite value on a selected observation date; sample must not change')
    if len(obs) < 2 or obs.mean() <= 0 or obs.std() <= 0 or sim.std() <= 0:
        return dict(status='unavailable', reason='undefined_kge_moments', pairs=len(obs), kge=None)
    metric = calculate_metrics(obs, sim, ['kge_2009'])['kge_2009']
    if metric['status'] != 'scored':
        return dict(status='unavailable', reason=metric['reason'], pairs=len(obs), kge=None)
    score = metric['value']
    correlation, alpha, beta = (metric[key] for key in ('correlation', 'alpha', 'beta'))
    if not np.isfinite([score, correlation, alpha, beta]).all():
        return dict(status='unavailable', reason='nonfinite_kge', pairs=len(obs), kge=None)
    return dict(status='scored', kge=float(score), loss=float(1-score), pairs=len(obs),
                correlation=float(correlation), alpha=float(alpha), beta=float(beta), definition='KGE_2009')


def score_flow(flow, observations, outlet):
    """Preserve the full simulated Q; masks affect scoring only, never simulation."""
    if outlet not in flow or not flow.index.is_unique or not flow.index.is_monotonic_increasing:
        raise ValueError('Missing outlet or invalid simulated flow calendar')
    if not observations.index.isin(flow.index).all():
        raise ValueError('Simulation does not cover the complete observation periods')
    q = flow[outlet].to_numpy(float)
    if not np.isfinite(q).all():
        raise ValueError('Nonfinite full-period simulated discharge')
    if np.any(q < 0):
        raise ValueError('Negative simulated discharge')
    if not flow.index.equals(pd.date_range(flow.index[0], flow.index[-1], freq='D', name=flow.index.name)):
        raise ValueError('Simulation must preserve a complete daily calendar')
    aligned = observations.reindex(flow.index)
    table = pd.DataFrame({'Q_sim_m3_s': q, 'Q_obs_m3_s': aligned['discharge_m3_s'],
        'calibration_mask': aligned['calibration_mask'].fillna(0).astype(int),
        'validation_mask': aligned['validation_mask'].fillna(0).astype(int)}, index=flow.index)
    reports = {}
    for period in ('calibration', 'validation'):
        mask = table[period+'_mask'] == 1
        reports[period] = kge_report(table.loc[mask, 'Q_obs_m3_s'], table.loc[mask, 'Q_sim_m3_s'])
        reports[period]['auxiliary'] = auxiliary_metrics(table.loc[mask, 'Q_obs_m3_s'], table.loc[mask, 'Q_sim_m3_s'])
    return table, reports
