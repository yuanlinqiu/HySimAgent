"""Daily GRDC observation coverage and fixed masks for later calibration."""
from __future__ import annotations

from collections import Counter
import csv
from dataclasses import dataclass
from datetime import date, timedelta
import math
from pathlib import Path
import re

import numpy as np

from .utils import BuildError


def _date(value):
    if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', value):
        raise BuildError(f'Expected YYYY-MM-DD, got {value!r}')
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise BuildError(f'Invalid calendar date: {value}') from exc


@dataclass(frozen=True)
class TemporalPolicy:
    calibration_start: date
    calibration_end: date
    minimum_valid_fraction: float = .60
    validation_start: date | None = None
    validation_end: date | None = None

    def validate(self):
        if self.calibration_end < self.calibration_start:
            raise BuildError('Calibration end precedes start')
        if not math.isfinite(self.minimum_valid_fraction) or not 0 < self.minimum_valid_fraction <= 1:
            raise BuildError('minimum_valid_fraction must be in (0, 1]')
        if (self.validation_start is None) != (self.validation_end is None):
            raise BuildError('Specify both validation_start and validation_end, or neither')
        if self.validation_start is not None:
            if self.validation_end < self.validation_start:
                raise BuildError('Validation end precedes start')
            if max(self.calibration_start, self.validation_start) <= min(self.calibration_end, self.validation_end):
                raise BuildError('Calibration and validation periods overlap')

    def report(self):
        return dict(frequency='daily', calibration_start=str(self.calibration_start),
            calibration_end=str(self.calibration_end), minimum_valid_fraction=self.minimum_valid_fraction,
            validation_start=str(self.validation_start) if self.validation_start else None,
            validation_end=str(self.validation_end) if self.validation_end else None,
            endpoints='inclusive', validation_hard_gate=False,
            missing_values='retain_calendar_dates_exclude_from_metrics_no_filling')


def load_temporal_config(parser, base):
    from .config import _resolve_path
    if not parser.has_section('temporal'):
        return None
    section = parser['temporal']
    allowed = {'data_root', 'calibration_start', 'calibration_end', 'minimum_valid_fraction',
               'validation_start', 'validation_end'}
    if set(section)-allowed:
        raise BuildError(f'Unknown temporal settings: {sorted(set(section)-allowed)}')
    for name in ('data_root', 'calibration_start', 'calibration_end'):
        if not section.get(name, '').strip():
            raise BuildError(f'Missing [temporal] {name}')
    policy = TemporalPolicy(_date(section['calibration_start'].strip()),
        _date(section['calibration_end'].strip()), section.getfloat('minimum_valid_fraction', .60),
        *[_date(section[name].strip()) if section.get(name, '').strip() else None
          for name in ('validation_start', 'validation_end')])
    policy.validate()
    root = _resolve_path(section['data_root'], base)
    if not root.is_dir():
        raise BuildError(f'GRDC data_root is not a directory: {root}')
    return dict(policy=policy, data_root=root)


def daily_source(row, root):
    """Use the explicit catalog path, without inferring a file from a station name."""
    from .config import _resolve_path
    if 'daily_path' not in row:
        raise BuildError('Temporal checks require the daily_path column in the GRDC catalog')
    value = row['daily_path'].strip()
    return _resolve_path(value, root) if value else None


def read_daily(path, station_id):
    """Read original daily values; monthly or calculated products cannot substitute."""
    content = Path(path).read_bytes()
    try:
        text = content.decode('utf-8-sig')
    except UnicodeDecodeError:
        text = content.decode('latin-1')
    lines = text.splitlines()
    metadata = {}
    missing_value = None
    data = []
    for line in lines:
        line = line.strip()
        if not line:
            continue
        if line.startswith('#'):
            key, sep, value = line[1:].partition(':')
            if sep:
                metadata[key.strip()] = value.strip()
            match = re.search(r'missing values are indicated by\s+(\S+)', line, re.I)
            if match:
                missing_value = float(match[1])
        else:
            data.append(line)
    if metadata.get('GRDC-No.') != station_id:
        raise BuildError(f'GRDC station identity mismatch: expected {station_id}')
    if metadata.get('Data Set Content') != 'MEAN DAILY DISCHARGE (Q)':
        raise BuildError('Expected original GRDC mean daily discharge')
    unit = metadata.get('Unit of measure', '').replace(' ', '')
    if unit not in ('m³/s', 'm3/s', 'm^3/s'):
        raise BuildError(f'Unsupported GRDC discharge unit: {unit!r}')
    if missing_value is None or not math.isfinite(missing_value) or missing_value >= 0:
        raise BuildError('Missing or invalid GRDC missing-value declaration')
    reader = csv.reader(data, delimiter=';')
    header = [s.strip() for s in next(reader, [])]
    if header != ['YYYY-MM-DD', 'hh:mm', 'Value']:
        raise BuildError(f'Expected GRDC daily Value columns, got {header}')
    records = {}
    for fields in reader:
        if len(fields) != len(header):
            raise BuildError('Malformed GRDC daily row')
        day = _date(fields[0].strip())
        if day in records:
            raise BuildError(f'Duplicate GRDC daily date: {day}')
        raw = fields[2].strip()
        try:
            value = float(raw)
        except ValueError:
            value, reason = None, 'unparseable_value'
        else:
            if value == missing_value:
                value, reason = None, 'declared_missing'
            elif not math.isfinite(value):
                value, reason = None, 'nonfinite_value'
            elif value < 0:
                value, reason = None, 'negative_discharge'
            else:
                reason = 'valid'
        records[day] = dict(value=value, raw_value=raw, reason=reason)
    return records, dict(station_id=station_id, unit='m3/s', value_column='Value',
        source_rows=len(records), source_start=str(min(records)) if records else None,
        source_end=str(max(records)) if records else None, missing_value=missing_value,
        day_alignment='source_calendar_date_no_timezone_shift')


def _period_summary(rows, key, start, end, threshold=None):
    selected = [r for r in rows if r[key]]
    count = sum(r['observation_valid'] for r in selected)
    gap = longest = 0
    for row in selected:
        gap = 0 if row['observation_valid'] else gap+1
        longest = max(longest, gap)
    result = dict(start=str(start), end=str(end), total_days=len(selected), valid_days=count,
        missing_days=len(selected)-count, valid_fraction=count/len(selected),
        longest_missing_run_days=longest,
        missing_reasons=dict(Counter(r['reason'] for r in selected if not r['observation_valid'])),
        metric_availability='available_pairs' if count else 'no_valid_observations',
        hard_gate=threshold is not None)
    if threshold is not None:
        result.update(minimum_valid_fraction=threshold, coverage_passed=count/len(selected) >= threshold)
    return result


def prepare_observations(records, policy, output, missing_reason='date_absent_from_source'):
    """Keep a complete daily calendar, including dates outside the source record."""
    policy.validate()
    start = min(policy.calibration_start, policy.validation_start or policy.calibration_start)
    end = max(policy.calibration_end, policy.validation_end or policy.calibration_end)
    rows = []
    for offset in range((end-start).days+1):
        day = start+timedelta(days=offset)
        record = records.get(day, dict(value=None, raw_value='', reason=missing_reason))
        valid = record['value'] is not None
        calibration = policy.calibration_start <= day <= policy.calibration_end
        validation = policy.validation_start is not None and policy.validation_start <= day <= policy.validation_end
        rows.append(dict(date=str(day), discharge_m3_s=record['value'] if valid else 'NaN',
            raw_value=record['raw_value'], observation_valid=int(valid), reason=record['reason'],
            in_calibration=int(calibration), in_validation=int(validation),
            calibration_mask=int(calibration and valid), validation_mask=int(validation and valid)))
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open('w', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    calibration = _period_summary(rows, 'in_calibration', policy.calibration_start,
                                  policy.calibration_end, policy.minimum_valid_fraction)
    validation = (_period_summary(rows, 'in_validation', policy.validation_start, policy.validation_end)
                  if policy.validation_start else dict(status='not_configured', hard_gate=False))
    return dict(calibration=calibration, validation=validation)


def evaluation_pairs(observed, simulated, mask):
    """Filter already date-aligned arrays using the saved, observation-only mask.

    A failed simulation on a selected day raises instead of changing the sample
    between parameter trials. Empty validation samples return empty arrays; the
    caller must mark metrics unavailable, never assign them a zero score.
    """
    observed, simulated = np.asarray(observed, dtype=float), np.asarray(simulated, dtype=float)
    mask = np.asarray(mask)
    if observed.ndim != 1 or observed.shape != simulated.shape or observed.shape != mask.shape:
        raise BuildError('Evaluation arrays must share one aligned daily axis')
    if not np.all((mask == 0) | (mask == 1)):
        raise BuildError('Evaluation mask must contain only zero or one')
    selected = mask.astype(bool)
    if np.any(~np.isfinite(observed[selected])) or np.any(observed[selected] < 0):
        raise BuildError('Evaluation mask selects invalid observations')
    if np.any(~np.isfinite(simulated[selected])):
        raise BuildError('Nonfinite simulation on a selected observation date')
    return observed[selected], simulated[selected]
