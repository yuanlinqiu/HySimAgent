"""Observation acceptance shared by preparation and the calibration backend."""
import math

MINIMUM_VALID_FRACTION = {'default': .6, 'exclusiveMinimum': 0, 'maximum': 1}


def minimum_valid_fraction(section):
    bounds = MINIMUM_VALID_FRACTION
    value = float(section.get('minimum_valid_fraction', bounds['default']))
    if not math.isfinite(value) or not bounds['exclusiveMinimum'] < value <= bounds['maximum']:
        raise ValueError(f"minimum_valid_fraction must be in ({bounds['exclusiveMinimum']}, {bounds['maximum']}]")
    return value


def validate_calibration_sample(sample, calendar_days, threshold):
    """Check valid calibration samples only; missing days remain in the denominator."""
    import numpy as np

    sample = np.asarray(sample, dtype=float)
    if calendar_days <= 0 or len(sample)/calendar_days < threshold:
        raise ValueError('Calibration coverage does not meet the configured threshold')
    if len(sample) < 2 or sample.mean() <= 0 or sample.std() <= 0:
        raise ValueError('KGE requires at least two variable observations with positive mean')
