"""VIC Image forcing written directly by MetSim's chunked output writer."""

import numpy as np
from cftime import date2num
from netCDF4 import Dataset


OUTPUTS = {
    'temp': {'out_name': 'AIR_TEMP', 'units': 'C'},
    'prec': {'out_name': 'PREC', 'units': 'mm timestep-1'},
    'shortwave': {'out_name': 'SWDOWN', 'units': 'W m-2'},
    'longwave': {'out_name': 'LWDOWN', 'units': 'W m-2'},
    'vapor_pressure': {'out_name': 'VP', 'units': 'kPa'},
    'air_pressure': {'out_name': 'PRESSURE', 'units': 'kPa'},
    'wind': {'out_name': 'WIND', 'units': 'm s-1'},
}


def setup_netcdf(ms, filename, times, variable_attrs):
    """Create the final annual VIC file; workers fill their existing chunks."""
    year = times[0].year
    if times[-1].year != year:
        raise ValueError('VIC forcing files must contain only one calendar year')
    dims = ('time', 'lat', 'lon')
    shape = ms.domain['mask'].shape
    chunks = (len(times),) + tuple(
        min(int(ms.params['chunks'].get(dim, size)), size)
        for dim, size in zip(dims[1:], shape)
    )
    # A failed attempt remains evidence and cannot silently replace a product.
    with Dataset(filename, mode='x') as output:
        output.createDimension('time', None)
        for dim, size in zip(dims[1:], shape):
            output.createDimension(dim, size)
        for name, specification in OUTPUTS.items():
            variable = output.createVariable(
                specification['out_name'], 'f4', dims,
                fill_value=np.float32(np.nan), chunksizes=chunks,
            )
            variable.setncatts({
                'units': 'mm' if name == 'prec' else specification['units'],
                'long_name': variable_attrs[name]['long_name'],
                'standard_name': variable_attrs[name]['standard_name'],
                'missing_value': np.float32(np.nan),
            })
        time = output.createVariable('time', 'f8', ('time',), fill_value=False)
        time.setncatts({
            'units': f'days since {year}-01-01', 'calendar': 'standard',
            'long_name': 'local time at grid location', 'standard_name': 'local_time',
        })
        time[:] = date2num(times.to_pydatetime(), time.units, time.calendar)
        for name, standard_name, units in (
            ('lat', 'latitude', 'degrees_north'),
            ('lon', 'longitude', 'degrees_east'),
        ):
            values = ms.domain[name].values
            coordinate = output.createVariable(name, values.dtype, (name,))
            coordinate[:] = values
            coordinate.setncatts({
                'standard_name': standard_name,
                'long_name': standard_name.capitalize(), 'units': units,
            })
        output.setncatts({
            'Conventions': 'CF-1.6',
            'title': 'VIC5 Meteorological Forcing Data (6hr)',
            'source': 'MetSim disaggregation from {} daily data'.format(
                ms.params.get('vic_source', 'prepared daily forcing')),
            'time_step_minutes': str(ms.params['time_step']),
            'forcing_prec_mult': f"{ms.params.get('forcing_prec_mult', 1.0):.8g}",
            'forcing_temp_add_C': f"{ms.params.get('forcing_temp_add', 0.0):.8g}",
        })
