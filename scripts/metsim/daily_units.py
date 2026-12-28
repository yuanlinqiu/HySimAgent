"""Daily input units shared by preflight and MetSim input preparation."""
import math


def validate_daily_units(units_by_role, multiplier, source):
    """Require prepared Celsius temperatures, m/s wind and explicit rainfall units."""
    validate_precipitation_units(units_by_role.get('prec'), multiplier, source)
    accepted = {
        't_min': {'c', 'degc', 'degree_celsius', 'degrees_celsius', 'celsius'},
        't_max': {'c', 'degc', 'degree_celsius', 'degrees_celsius', 'celsius'},
        'wind': {'m s-1', 'm/s'},
    }
    for role, choices in accepted.items():
        # State contains precipitation and temperatures; wind is only required
        # in daily forcing. Callers check their required variable set first.
        if role not in units_by_role:
            continue
        raw = units_by_role.get(role)
        normalized = str(raw or '').strip().lower().replace('**', '').replace('^', '')
        normalized = ' '.join(normalized.split())
        if normalized not in choices:
            expected = 'C/degC' if role.startswith('t_') else 'm s-1'
            raise ValueError(f'{source}: {role} units must be {expected}, got {raw!r}')


def validate_precipitation_units(units, multiplier, source):
    """Reject missing/ambiguous units and inconsistent unit conversion factors.

    Callers separately enforce one sample per calendar day. Physical forcing
    adjustments are independent of this unit conversion.
    """
    unit = str(units or '').strip().lower().replace('**', '').replace('^', '')
    unit = ' '.join(unit.split())
    factors = {
        'mm': 1.0, 'mm/day': 1.0, 'mm day-1': 1.0, 'mm d-1': 1.0,
        'kg m-2': 1.0, 'kg m-2 day-1': 1.0,
        'mm/s': 86400.0, 'mm s-1': 86400.0, 'kg m-2 s-1': 86400.0,
        'mm/h': 24.0, 'mm hr-1': 24.0, 'mm h-1': 24.0,
        'm': 1000.0, 'm/day': 1000.0, 'm day-1': 1000.0,
    }
    if unit not in factors:
        raise ValueError(f'{source}: unsupported or missing daily precipitation units {units!r}')
    expected = factors[unit]
    try:
        actual = float(multiplier)
    except (TypeError, ValueError) as exc:
        raise ValueError(f'{source}: prec_multiplier_to_mm_day must be explicit and numeric') from exc
    if not math.isfinite(actual) or not math.isclose(actual, expected, rel_tol=1e-12, abs_tol=0):
        raise ValueError(
            f'{source}: precipitation units {units!r} require '
            f'prec_multiplier_to_mm_day={expected:g}, got {multiplier!r}'
        )
