"""Configured observation comparison for completed daily RVIC discharge.

Configuration inspection uses only the standard library. Observation readers
are shared with station preparation; evaluation does not run a model or fit
parameters. Missing observations retain their dates and never become zero.
"""
from __future__ import annotations

import csv
from datetime import date
import hashlib
import json
import math
from pathlib import Path
import re
import sys

from hydro_metrics import calculate_metrics, metric_names


ROOT = Path(__file__).resolve().parents[2]
UTC_NAMES = ('UTC', 'Etc/UTC', 'Etc/GMT', 'GMT')
CONFIG_KEYS = {'schema_version', 'station', 'periods', 'metrics', 'minimum_valid_fraction', 'warmup'}


def _keys(value, allowed, required, label):
    if not isinstance(value, dict) or set(value)-set(allowed) or set(required)-set(value):
        raise ValueError(f'{label} requires {sorted(required)} and permits only {sorted(allowed)}')


def _date(value):
    if not isinstance(value, str) or not re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}', value):
        raise ValueError('Dates must use YYYY-MM-DD')
    date.fromisoformat(value)
    return value


def _period(value, named):
    required = {'name', 'start', 'end'} if named else {'start', 'end'}
    _keys(value, required, required, 'Period')
    result = {key: _date(value[key]) for key in ('start', 'end')}
    if result['end'] < result['start']:
        raise ValueError('Period end precedes start')
    if named:
        name = value['name']
        if not isinstance(name, str) or not re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]{0,63}', name):
            raise ValueError('Period name must be a simple identifier of at most 64 characters')
        result['name'] = name
    return result


def normalize_config(raw, base):
    """Validate an in-memory v1 specification; relative paths use ``base``."""
    _keys(raw, CONFIG_KEYS, {'schema_version', 'station', 'periods'}, 'Evaluation configuration')
    if type(raw['schema_version']) is not int or raw['schema_version'] != 1:
        raise ValueError('Evaluation schema_version must be 1')
    allowed = {'id', 'outlet', 'source', 'observations', 'format', 'units', 'day_timezone', 'sha256'}
    _keys(raw['station'], allowed, allowed-{'sha256'}, 'Station')
    station = dict(raw['station'])
    for key in ('id', 'outlet', 'observations'):
        if not isinstance(station[key], str) or not station[key].strip():
            raise ValueError(f'station.{key} must be an explicit nonempty string')
    if station['source'] not in ('custom', 'grdc'):
        raise ValueError('station.source must be custom or grdc')
    if station['format'] not in ('csv_ymd', 'csv_date', 'grdc_daily'):
        raise ValueError('Unsupported observation format')
    if station['format'] == 'grdc_daily' and station['source'] != 'grdc':
        raise ValueError('grdc_daily requires source=grdc')
    if station['source'] == 'grdc' and not re.fullmatch(r'[0-9]+', station['id']):
        raise ValueError('GRDC station.id must be a numeric string')
    if station['units'] != 'm3/s':
        raise ValueError('Daily discharge units must be m3/s')
    zone = station['day_timezone']
    if zone not in UTC_NAMES + ('unknown',):
        raise ValueError('day_timezone must be UTC or unknown; daily means cannot be shifted')
    station['day_timezone'] = 'UTC' if zone in UTC_NAMES else 'unknown'
    checksum = station.get('sha256')
    if checksum is not None and (not isinstance(checksum, str) or not re.fullmatch(r'[0-9a-fA-F]{64}', checksum)):
        raise ValueError('station.sha256 must contain 64 hexadecimal characters')
    if checksum is not None:
        station['sha256'] = checksum.lower()
    path = Path(station['observations']).expanduser()
    path = (path if path.is_absolute() else Path(base)/path).resolve()
    if not path.is_file():
        raise ValueError(f'Observation file does not exist: {path}')
    station['observations'] = str(path)
    if not isinstance(raw['periods'], list) or not raw['periods']:
        raise ValueError('Specify at least one evaluation period')
    periods = [_period(value, True) for value in raw['periods']]
    if len({value['name'] for value in periods}) != len(periods):
        raise ValueError('Period names must be unique')
    ordered = sorted(periods, key=lambda item: item['start'])
    if any(a['end'] >= b['start'] for a, b in zip(ordered, ordered[1:])):
        raise ValueError('Evaluation periods must not overlap')
    if (date.fromisoformat(ordered[-1]['end'])-date.fromisoformat(ordered[0]['start'])).days >= 73200:
        raise ValueError('Evaluation calendar must contain at most 73200 days')
    threshold = raw.get('minimum_valid_fraction', .6)
    if type(threshold) not in (int, float) or not math.isfinite(threshold) or not 0 <= threshold <= 1:
        raise ValueError('minimum_valid_fraction must be in [0, 1]')
    warmup = raw.get('warmup')
    if warmup is not None:
        warmup = _period(warmup, False)
        if warmup['end'] >= ordered[0]['start']:
            raise ValueError('Warmup must end before every evaluation period')
    names = raw.get('metrics')
    if names is not None and not isinstance(names, list):
        raise ValueError('metrics must be a list')
    return dict(schema_version=1, station=station, periods=periods,
                metrics=metric_names(names), minimum_valid_fraction=float(threshold), warmup=warmup)


def _sha256(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024*1024), b''):
            digest.update(block)
    return digest.hexdigest()


def load_config(path):
    """Reject duplicate JSON keys and NaN/Infinity instead of repairing input."""
    path = Path(path).expanduser().resolve()

    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError(f'Duplicate evaluation configuration key: {key}')
            result[key] = value
        return result

    def invalid(value):
        raise ValueError(f'Nonfinite JSON number: {value}')

    content = path.read_bytes()
    raw = json.loads(content.decode('utf-8-sig'), object_pairs_hook=pairs, parse_constant=invalid)
    result = normalize_config(raw, path.parent)
    result.update(config_path=str(path), config_sha256=hashlib.sha256(content).hexdigest())
    return result


def input_paths(config):
    """Exact files to bind into the parent workflow's input fingerprints."""
    paths = [config['station']['observations']]
    if config.get('config_path'):
        paths.append(config['config_path'])
    return paths


def code_paths(config):
    """Shared reader implementations that also affect the evaluation contract."""
    paths = [Path(__file__), ROOT/'scripts/workflow/hydro_metrics.py']
    base = ROOT/'preprocessing/rvic_route_prep/src/rvic_route_prep'
    names = {'csv_date': (), 'csv_ymd': ('__init__.py', 'station_csv.py'),
             'grdc_daily': ('__init__.py', 'grdc_temporal.py', 'utils.py')}
    return paths + [base/name for name in names[config['station']['format']]]


def _read_csv_date(path):
    records = {}
    try:
        with Path(path).open(encoding='utf-8-sig', newline='') as stream:
            reader = csv.reader(stream, strict=True)
            if next(reader, None) != ['date', 'discharge_m3_s']:
                raise ValueError('Observation CSV header must be exactly date,discharge_m3_s')
            for fields in reader:
                if len(fields) != 2:
                    raise ValueError('Observation CSV rows must contain exactly two columns')
                day = date.fromisoformat(_date(fields[0]))
                if day in records:
                    raise ValueError(f'Duplicate observation date: {day}')
                raw = fields[1]
                value = float(raw) if raw.strip() else None
                if value is not None and (not math.isfinite(value) or value < 0):
                    raise ValueError('Observation discharge must be finite and nonnegative')
                records[day] = dict(value=value, raw_value=raw,
                                    reason='valid' if value is not None else 'blank_discharge')
    except (UnicodeError, csv.Error) as exc:
        raise ValueError(f'Invalid UTF-8 observation CSV: {exc}') from exc
    if not records:
        raise ValueError('Observation CSV must contain at least one daily row')
    return records, dict(format='csv_date', units='m3/s', source_rows=len(records),
        source_start=str(min(records)), source_end=str(max(records)),
        day_alignment='source_calendar_date_no_timezone_shift')


def _observations(station):
    if station['format'] == 'csv_date':
        return _read_csv_date(station['observations'])
    source = str(ROOT/'preprocessing/rvic_route_prep/src')
    if source not in sys.path:
        sys.path.insert(0, source)
    if station['format'] == 'csv_ymd':
        from rvic_route_prep.station_csv import read_station_csv
        return read_station_csv(station['observations'])
    from rvic_route_prep.grdc_temporal import read_daily
    return read_daily(station['observations'], station['id'])


def read_observations(config):
    """Read shared observation contracts and verify declared source fingerprints."""
    station = config['station']
    before = {str(path): _sha256(path) for path in input_paths(config)}
    if station.get('sha256') and before[station['observations']] != station['sha256']:
        raise ValueError('Observation checksum differs from the configured sha256')
    if config.get('config_sha256') and before[config['config_path']] != config['config_sha256']:
        raise ValueError('Evaluation configuration changed after loading')
    records, metadata = _observations(station)
    if before != {str(path): _sha256(path) for path in input_paths(config)}:
        raise ValueError('Evaluation inputs changed while reading observations')
    return records, metadata


def _plots(table, periods, station, work, reports, precipitation):
    import numpy as np
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from result_presentation import OBSERVED_COLOR, SIMULATED_COLOR, hydrograph

    files = []

    def save(fig, name):
        try:
            for suffix in ('png', 'pdf', 'svg'):
                path = work/(name+'.'+suffix)
                fig.savefig(path, dpi=180)
                files.append(str(path))
        finally:
            plt.close(fig)

    for period in periods:
        name = period['name']
        part = table.loc[period['start']:period['end']]
        pairs = part.loc[part[name+'_mask'] == 1]
        station_label = f"GRDC {station['id']}" if station['source'] == 'grdc' else station['id']
        period_label = name.replace('_', ' ').capitalize()
        title = f"{station_label} | {period_label} | {period['start']} to {period['end']}"
        scores = reports[name]
        stats = [f"{scores['pairs']:,} / {scores['total_days']:,} paired days"]
        for key, label, unit, precision in [
            ('kge_2009', 'KGE-2009', '', '.3f'), ('nse', 'NSE', '', '.3f'),
            ('pbias', 'PBIAS', '%', '+.2f'), ('rmse', 'RMSE', ' m³/s', ',.1f'),
        ]:
            if key in scores['metrics']:
                value = scores['metrics'][key]['value']
                stats.append(f'{label} = {value:{precision}}{unit}' if value is not None else f'{label} = —')
        rain = None if precipitation is None else precipitation.loc[part.index]
        fig = hydrograph(part['Q_sim_m3_s'], title, '  |  '.join(stats),
                         precipitation=rain, observed=part['Q_obs_m3_s'])
        save(fig, name+'_hydrograph')
        fig, ax = plt.subplots(figsize=(5, 4.6), constrained_layout=True)
        if len(pairs):
            ax.scatter(pairs['Q_obs_m3_s'], pairs['Q_sim_m3_s'], s=13, alpha=.65, color='#167c80')
            maximum = max(float(pairs[['Q_obs_m3_s', 'Q_sim_m3_s']].to_numpy().max()), 1.)
            ax.plot([0, maximum], [0, maximum], color='#555555', ls='--', lw=.8, label='1:1')
            ax.set(xlim=(0, 1.02*maximum), ylim=(0, 1.02*maximum), aspect='equal')
            ax.legend(frameon=False)
        else:
            ax.text(.5, .5, 'No valid observation pairs', ha='center', transform=ax.transAxes)
        ax.set(title=title, xlabel='Observed discharge (m³/s)', ylabel='Simulated discharge (m³/s)')
        ax.grid(alpha=.2)
        save(fig, name+'_scatter')
        fig, ax = plt.subplots(figsize=(6, 4), constrained_layout=True)
        if len(pairs):
            exceedance = 100.*np.arange(1, len(pairs)+1)/(len(pairs)+1)
            for column, label, color in [('Q_obs_m3_s', 'Observed', OBSERVED_COLOR),
                                         ('Q_sim_m3_s', 'Simulated', SIMULATED_COLOR)]:
                ax.plot(exceedance, np.sort(pairs[column].to_numpy())[::-1], label=label, color=color)
            ax.legend(frameon=False)
        else:
            ax.text(.5, .5, 'No valid observation pairs', ha='center', transform=ax.transAxes)
        ax.set(title=title, xlabel='Exceedance probability (%)', ylabel='Daily discharge (m³/s)')
        ax.grid(alpha=.2)
        save(fig, name+'_fdc')
    return files


def generate_evaluation(flow, config, work, *, precipitation=None):
    """Score a complete daily flow table without changing the selected sample."""
    import numpy as np
    import pandas as pd

    normalized = normalize_config({key: value for key, value in config.items() if key in CONFIG_KEYS}, Path.cwd())
    normalized.update({key: config[key] for key in ('config_path', 'config_sha256') if key in config})
    config = normalized
    station, work = config['station'], Path(work).expanduser().resolve()
    if work.is_relative_to(Path('/mnt/w')):
        raise ValueError('W is a read-only source disk; evaluation outputs must be elsewhere')
    if work.exists() and (not work.is_dir() or any(work.iterdir())):
        raise ValueError('Evaluation requires a new or empty output directory')
    paths = input_paths(config)
    fingerprints = {str(path): _sha256(path) for path in paths}
    if station.get('sha256') and fingerprints[station['observations']] != station['sha256']:
        raise ValueError('Observation checksum differs from the configured sha256')
    if config.get('config_sha256') and fingerprints[config['config_path']] != config['config_sha256']:
        raise ValueError('Evaluation configuration changed after loading')
    if (not isinstance(flow.index, pd.DatetimeIndex) or flow.empty or not flow.index.is_unique
            or not flow.index.is_monotonic_increasing or station['outlet'] not in flow
            or not flow.columns.is_unique):
        raise ValueError('Simulation requires a nonempty unique daily calendar and the configured outlet')
    index = flow.index
    if index.tz is not None:
        if str(index.tz) not in UTC_NAMES:
            raise ValueError('Simulation day timezone must be UTC')
        index = index.tz_localize(None)
    if not index.equals(pd.date_range(index[0].normalize(), index[-1].normalize(), freq='D')):
        raise ValueError('Simulation must preserve a complete midnight-labelled daily calendar')
    q = flow[station['outlet']].to_numpy(float)
    if not np.isfinite(q).all() or np.any(q < 0):
        raise ValueError('Full-period simulated discharge must be finite and nonnegative')
    for period in config['periods'] + ([config['warmup']] if config['warmup'] else []):
        if pd.Timestamp(period['start']) < index[0] or pd.Timestamp(period['end']) > index[-1]:
            raise ValueError('Simulation does not cover the full evaluation and warmup periods')
    records, metadata = read_observations(config)
    observations = np.array([records.get(day.date(), {}).get('value') for day in index], dtype=float)
    table = pd.DataFrame(dict(Q_sim_m3_s=q, Q_obs_m3_s=observations), index=index)
    table.index.name = 'date'
    valid = np.isfinite(observations) & (observations >= 0)
    reports = {}
    for period in config['periods']:
        inside = (index >= period['start']) & (index <= period['end'])
        mask = inside & valid
        table[period['name']+'_mask'] = mask.astype(int)
        total, pairs = int(inside.sum()), int(mask.sum())
        fraction = pairs/total
        scored = calculate_metrics(observations[mask], q[mask], config['metrics'])
        coverage_ok = fraction >= config['minimum_valid_fraction']
        if not coverage_ok:
            for result in scored.values():
                # Keep definitions but never leave a numerical score for a rejected period.
                for key in ('correlation', 'alpha', 'beta'):
                    result.pop(key, None)
                result.update(status='unavailable', value=None, reason='insufficient_observation_coverage')
        payload = ''.join(f'{day.date().isoformat()},{int(keep)}\n'
                          for day, keep in zip(index[inside], mask[inside])).encode()
        reports[period['name']] = dict(start=period['start'], end=period['end'], total_days=total,
            pairs=pairs, missing_days=total-pairs, valid_fraction=fraction,
            minimum_valid_fraction=config['minimum_valid_fraction'], coverage_status='passed' if coverage_ok else 'insufficient',
            status='scored' if any(value['status'] == 'scored' for value in scored.values()) else 'unavailable',
            mask_sha256=hashlib.sha256(payload).hexdigest(), metrics=scored)
    work.mkdir(parents=True, exist_ok=True)
    paired = work/'paired_daily.csv'
    table.to_csv(paired, float_format='%.17g')
    csv_path, json_path = work/'metrics.csv', work/'metrics.json'
    with csv_path.open('w', encoding='utf-8', newline='') as stream:
        columns = ['period', 'start', 'end', 'pairs', 'total_days', 'valid_fraction', 'metric',
                   'status', 'value', 'reason', 'units', 'definition', 'sign', 'correlation', 'alpha', 'beta']
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writeheader()
        for name, period in reports.items():
            for metric, value in period['metrics'].items():
                row = dict(period=name, metric=metric,
                           **{key: period[key] for key in ('start', 'end', 'pairs', 'total_days', 'valid_fraction')})
                row.update({key: value[key] for key in value if key in columns})
                writer.writerow(row)
    files = [str(paired), str(csv_path), str(json_path)] + _plots(table, config['periods'], station, work, reports, precipitation)
    after = {str(path): _sha256(path) for path in paths}
    if fingerprints != after:
        raise ValueError('Evaluation inputs changed during reading or plotting')
    report = dict(schema_version=1, status='complete', station=station, periods=reports,
        files=files, paired_daily=str(paired), warmup=config['warmup'],
        provenance=dict(inputs=[dict(path=path, sha256=value) for path, value in fingerprints.items()],
                        observations=metadata, configuration=config,
                        simulation_series_sha256=hashlib.sha256(
                            table[['Q_sim_m3_s']].to_csv(float_format='%.17g').encode()).hexdigest()),
        time=dict(frequency='daily', aggregation='mean', units='m3/s', model_day_timezone='UTC',
                  observation_day_timezone=station['day_timezone'],
                  day_boundary_status='declared_utc' if station['day_timezone'] == 'UTC' else 'unverified',
                  alignment='source_calendar_date_no_timezone_shift', period_endpoints='inclusive',
                  warmup_excluded_from_metrics=True),
        sample_policy='fixed_observation_mask; no filling; invalid simulated values are errors',
        mask_hash_definition='SHA256 of YYYY-MM-DD,0|1 newline for every date in the period',
        flow_duration_definition='Separate descending ranks on identical valid pairs; exceedance=rank/(n+1)',
        hydrological_accuracy_threshold_assessed=False)
    json_path.write_text(json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False)+'\n', encoding='utf-8')
    return report
