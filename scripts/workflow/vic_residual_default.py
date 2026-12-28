"""Residual soil moisture used by VIC Image 5.1.0 for the exact MISSING constant."""
from pathlib import Path
import math


def residual_moisture_default(options):
    """Resolve the driver's compiled default and any global CONSTANTS override."""
    value = 0.0
    source = options.get('CONSTANTS')
    if source and source != 'MISSING':
        # VIC opens this file relative to the simulation process working directory.
        path = Path(__file__).resolve().parents[2] / source
        for line in path.read_text().splitlines():
            fields = line.partition('#')[0].split()
            if fields and fields[0].upper() == 'SOIL_RESID_MOIST':
                if len(fields) != 2:
                    raise ValueError(f'Invalid SOIL_RESID_MOIST in {path}')
                value = float(fields[1])
    if not math.isfinite(value) or value < 0:
        raise ValueError('SOIL_RESID_MOIST must be finite and nonnegative')
    return value


def residual_default_warning(options, default, count):
    return {'rule': 'image_residual_moisture_default', 'source_value': -99999.,
            'effective_value': default, 'layer_cells': int(count),
            'constants': str(options.get('CONSTANTS', 'MISSING'))}
