"""Strict, dependency-free daily discharge CSV contract for independent stations."""
from __future__ import annotations

import csv
from datetime import date
import math
from pathlib import Path
import re


COLUMNS = ('year', 'month', 'day', 'discharge_m3_s')


def read_station_csv(path):
    """Read daily mean m3/s values; only empty discharge cells mean missing.

    Station identity and the source day timezone belong to the surrounding
    configuration. Dates retain their supplied calendar labels without shifts.
    The returned records match the generic value/raw_value/reason contract.
    """
    records = {}
    try:
        with Path(path).open(encoding='utf-8-sig', newline='') as stream:
            reader = csv.reader(stream, strict=True)
            if next(reader, None) != list(COLUMNS):
                raise ValueError('Station CSV header must be exactly year,month,day,discharge_m3_s')
            for fields in reader:
                line = reader.line_num
                if len(fields) != len(COLUMNS):
                    raise ValueError(f'Station CSV line {line} must contain exactly four columns')
                if any(not re.fullmatch(r'[0-9]+', part) for part in fields[:3]):
                    raise ValueError(f'Station CSV line {line} requires integer year,month,day')
                try:
                    day = date(*(int(part) for part in fields[:3]))
                except (ValueError, OverflowError) as exc:
                    raise ValueError(f'Invalid station CSV calendar date at line {line}') from exc
                if day in records:
                    raise ValueError(f'Duplicate station CSV date: {day}')
                raw = fields[3]
                if not raw.strip():
                    value, reason = None, 'blank_discharge'
                else:
                    try:
                        value = float(raw)
                    except ValueError as exc:
                        raise ValueError(f'Invalid station discharge at line {line}: {raw!r}') from exc
                    if not math.isfinite(value) or value < 0:
                        raise ValueError(f'Station discharge must be finite and nonnegative at line {line}')
                    reason = 'valid'
                records[day] = dict(value=value, raw_value=raw, reason=reason)
    except (UnicodeError, csv.Error) as exc:
        raise ValueError(f'Invalid UTF-8 station CSV: {exc}') from exc
    if not records:
        raise ValueError('Station CSV must contain at least one daily row')
    return records, dict(format='csv_ymd', columns=list(COLUMNS), units='m3/s', frequency='daily',
        aggregation='mean', source_rows=len(records), source_start=str(min(records)),
        source_end=str(max(records)), missing_values='empty_discharge_cell',
        day_alignment='source_calendar_date_no_timezone_shift')
