"""Explicit CSV adapters for custom daily mean discharge observations."""
from __future__ import annotations

from collections import Counter
import csv
from datetime import date, timedelta
import math
from pathlib import Path
import re

from .utils import BuildError


def _calendar_date(value: str) -> date:
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise BuildError(f"Expected custom observation date YYYY-MM-DD, got {value!r}")
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise BuildError(f"Invalid custom observation calendar date: {value}") from exc


def read_custom_daily(
    path: Path,
    *,
    date_column: str,
    discharge_column: str,
    missing_values: tuple[str, ...],
    station_id: str,
    station_column: str | None = None,
):
    """Read one explicitly bound station without converting units or dates.

    The caller must declare and validate daily mean discharge in m3/s. Missing
    markers match exact CSV cell strings; numeric parsing tolerates whitespace.
    A station column, when supplied, must match the requested identity on every
    row. Otherwise the request binds the entire file to this station.
    """
    bindings = [date_column, discharge_column]
    if station_column is not None:
        bindings.append(station_column)
    if any(not isinstance(name, str) or not name.strip() for name in bindings):
        raise BuildError("Custom daily column bindings must be nonempty strings")
    if len(set(bindings)) != len(bindings):
        raise BuildError("Custom daily column bindings must be distinct")
    if not isinstance(station_id, str) or not station_id.strip():
        raise BuildError("Custom daily station_id must be a nonempty string")
    if not isinstance(missing_values, tuple) or any(not isinstance(v, str) for v in missing_values):
        raise BuildError("Custom daily missing_values must be an explicit tuple of strings")
    missing = set(missing_values)
    records = {}
    try:
        with Path(path).open(encoding="utf-8-sig", newline="") as stream:
            reader = csv.reader(stream, strict=True)
            header = next(reader, [])
            if not header or any(not name.strip() for name in header) or len(set(header)) != len(header):
                raise BuildError("Custom daily CSV requires unique nonempty headers")
            absent = set(bindings) - set(header)
            if absent:
                raise BuildError(f"Custom daily CSV is missing columns: {sorted(absent)}")
            date_index, discharge_index = header.index(date_column), header.index(discharge_column)
            station_index = header.index(station_column) if station_column is not None else None
            for fields in reader:
                if len(fields) != len(header):
                    raise BuildError(f"Malformed custom daily CSV row ending at line {reader.line_num}")
                if station_index is not None and fields[station_index] != station_id:
                    raise BuildError(f"Custom station identity mismatch at line {reader.line_num}: expected {station_id!r}")
                day = _calendar_date(fields[date_index])
                if day in records:
                    raise BuildError(f"Duplicate custom daily date: {day}")
                raw = fields[discharge_index]
                if raw in missing:
                    value, reason = None, "declared_missing"
                else:
                    try:
                        value = float(raw.strip())
                    except ValueError:
                        value, reason = None, "unparseable_value"
                    else:
                        if not math.isfinite(value):
                            value, reason = None, "nonfinite_value"
                        elif value < 0:
                            value, reason = None, "negative_discharge"
                        else:
                            reason = "valid"
                records[day] = dict(value=value, raw_value=raw, reason=reason)
    except (UnicodeError, csv.Error) as exc:
        raise BuildError(f"Invalid UTF-8 custom daily CSV: {exc}") from exc
    if not records:
        raise BuildError("Custom daily CSV must contain at least one observation row")
    return records, dict(
        station_id=station_id,
        date_column=date_column,
        discharge_column=discharge_column,
        station_column=station_column,
        identity_verification="source_column" if station_column is not None else "request_file_binding",
        source_rows=len(records),
        source_start=str(min(records)),
        source_end=str(max(records)),
        missing_values=list(missing_values),
        day_alignment="source_calendar_date_no_timezone_shift",
    )


def normalize_custom_daily(records, start: date, end: date, output: Path | None = None):
    """Report a complete daily calendar and optionally persist it without filling.

    ``records`` uses the same value/raw_value/reason structure as the GRDC
    adapter. The caller bounds the requested span before calling this function.
    """
    if type(start) is not date or type(end) is not date:
        raise BuildError("Custom observation period endpoints must be calendar dates")
    if end < start:
        raise BuildError("Custom observation end precedes start")
    for day, record in records.items():
        if type(day) is not date:
            raise BuildError("Custom observation record keys must be calendar dates")
        if not isinstance(record, dict) or not {"value", "raw_value", "reason"}.issubset(record):
            raise BuildError("Malformed normalized custom observation record")
        value = record["value"]
        if value is not None:
            try:
                valid = not isinstance(value, (bool, str)) and math.isfinite(value) and value >= 0
            except (TypeError, ValueError, OverflowError):
                valid = False
            if not valid:
                raise BuildError("Custom observation records require finite nonnegative values or None")
        if not isinstance(record["raw_value"], str) or not isinstance(record["reason"], str) or not record["reason"]:
            raise BuildError("Custom observation records require raw strings and nonempty reasons")
    rows = []
    missing_reasons = Counter()
    valid_days = gap = longest_gap = 0
    for offset in range((end - start).days + 1):
        day = start + timedelta(days=offset)
        record = records.get(day, dict(value=None, raw_value="", reason="date_absent_from_source"))
        valid = record["value"] is not None
        valid_days += int(valid)
        gap = 0 if valid else gap + 1
        longest_gap = max(longest_gap, gap)
        if not valid:
            missing_reasons[record["reason"]] += 1
        rows.append(dict(
            date=str(day),
            discharge_m3_s=record["value"] if valid else "NaN",
            raw_value=record["raw_value"],
            observation_valid=int(valid),
            reason=record["reason"],
        ))
    if output is not None:
        output = Path(output)
        output.parent.mkdir(parents=True, exist_ok=True)
        with output.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
    total = len(rows)
    return dict(
        start=str(start),
        end=str(end),
        total_days=total,
        valid_days=valid_days,
        missing_days=total - valid_days,
        valid_fraction=valid_days / total,
        longest_missing_run_days=longest_gap,
        missing_reasons=dict(missing_reasons),
        source_rows=len(records),
        source_rows_outside_period=sum(day < start or day > end for day in records),
        missing_values="retain_calendar_dates_no_filling",
        day_alignment="source_calendar_date_no_timezone_shift",
    )
