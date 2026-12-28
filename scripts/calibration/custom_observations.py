"""Daily observations bound to an accepted managed station."""
from __future__ import annotations

from pathlib import Path
import sys

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
ROUTE_SOURCE = ROOT/'preprocessing/rvic_route_prep/src'
if str(ROUTE_SOURCE) not in sys.path:
    sys.path.insert(0, str(ROUTE_SOURCE))
from rvic_route_prep.station_csv import read_station_csv

from observations import sha256, validate_observation_frame
from settings import observation_policy


def load_custom_observations(settings):
    """Read the required four-column CSV and build fixed masks without filling."""
    from d8_observations import select_d8_station
    manifest, station, paths = select_d8_station(settings.custom_station, settings.station_id)
    info = station['observations']
    # select_d8_station validates the day convention. Pair the supplied
    # calendar dates without attempting a time shift on daily means.
    policy = observation_policy({key: '' if value is None else str(value)
                                 for key, value in settings.observation_policy.items()})
    records, metadata = read_station_csv(info['path'])
    metadata.update(source_day_timezone=info.get('source_day_timezone', info['day_timezone']),
                    day_boundary_status='declared_utc' if info['day_timezone'] == 'UTC' else 'unverified')
    if sha256(info['path']) != info['sha256']:
        raise ValueError('Custom discharge CSV changed while it was being read')
    start = min(policy['calibration_start'], policy['validation_start'] or policy['calibration_start'])
    end = max(policy['calibration_end'], policy['validation_end'] or policy['calibration_end'])
    index = pd.date_range(start, end, freq='D', name='date')
    values = [records.get(day.date(), {}).get('value') for day in index]
    frame = pd.DataFrame({'discharge_m3_s': values}, index=index, dtype=float)
    valid = np.isfinite(frame['discharge_m3_s'].to_numpy())
    frame['observation_valid'] = valid.astype(int)
    coverage = {}
    for period in ('calibration', 'validation'):
        begin, finish = policy[period+'_start'], policy[period+'_end']
        inside = (index >= begin) & (index <= finish) if begin else np.zeros(len(index), bool)
        frame[period+'_mask'] = (inside & valid).astype(int)
        total, count = int(inside.sum()), int((inside & valid).sum())
        gap = longest = 0
        for available in valid[inside]:
            gap = 0 if available else gap+1
            longest = max(longest, gap)
        coverage[period] = dict(status='configured' if total else 'not_configured',
            total_days=total, valid_days=count, missing_days=total-count,
            valid_fraction=count/total if total else None, longest_missing_run_days=longest,
            hard_gate=period == 'calibration',
            metric_availability='available_pairs' if count else 'no_valid_observations')
    frame = validate_observation_frame(frame, policy)
    station['temporal'] = dict(policy=policy, metadata=metadata,
                               coverage=coverage,
                               day_timezone=info['day_timezone'], model_day_timezone='UTC',
                               missing_values='retain_calendar_dates_exclude_from_metrics_no_filling')
    return manifest, station, frame, paths
