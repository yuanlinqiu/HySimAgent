"""MSWEP V280 / MSWX V100 variable metadata and annual file layout."""
from pathlib import Path


VARIABLES = {'tp': 'precipitation', 'tmin': 'air_temperature', 'tmax': 'air_temperature', 'wind': 'wind_speed'}
UNITS = {'tp': {'mm d-1', 'mm day-1', 'mm/day', 'mm d**-1'},
         'tmin': {'degree celsius', 'degrees celsius', 'degc'},
         'tmax': {'degree celsius', 'degrees celsius', 'degc'}, 'wind': {'m s-1', 'm/s', 'm s**-1'}}
STATISTICS = {'tp': 'sum', 'tmin': 'minimum', 'tmax': 'maximum', 'wind': 'mean'}


PATTERNS = {
    'tp': 'MSWEP_Prec_{year:04d}.nc',
    'tmin': 'Tmin/Daily_ByYear/MSWX_Tmin_{year:04d}.nc',
    'tmax': 'Tmax/Daily_ByYear/MSWX_Tmax_{year:04d}.nc',
    'wind': 'Wind/Daily_ByYear/MSWX_Wind_{year:04d}.nc',
}


def validate(source):
    if not source.get('mswx_root') or source.get('file_pattern') != PATTERNS['tp']:
        raise ValueError('Annual MSWEP/MSWX requires mswx_root and file_pattern=' + PATTERNS['tp'])
    if any(role + '_file_pattern' in source for role in PATTERNS):
        raise ValueError('Annual MSWEP/MSWX cannot also declare daily file patterns')
    if source.get('mswep_version', 'V280') != 'V280' or source.get('mswx_version', 'V100') != 'V100':
        raise ValueError('Annual source must be MSWEP V280 and MSWX V100')
    reference = source.get('time_reference_source')
    if (source.get('time_reference') != 'UTC' or not isinstance(reference, str)
            or not reference.strip() or reference.strip().startswith('REPLACE_')):
        raise ValueError('Annual MSWEP/MSWX requires time_reference=UTC and an explicit time_reference_source')


def paths(mswep_root, mswx_root, year):
    return {role: Path(mswep_root if role == 'tp' else mswx_root) / pattern.format(year=year)
            for role, pattern in PATTERNS.items()}
