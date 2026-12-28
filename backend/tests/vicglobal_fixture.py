"""Small georeferenced VICGlobal pairs for workbench integration tests."""
from pathlib import Path

MODEL_DOMAIN = dict(geographic_bounds=[35.0, 9.0, 36.0, 10.0], model_interior_point=[35.55, 9.15])


def write_region(folder, name='africa', *, lon=(34., 35., 36., 37.), lat=(8., 9., 10., 11.), mask=1):
    from netCDF4 import Dataset
    directory = Path(folder)/name
    directory.mkdir(parents=True, exist_ok=True)
    for role in ('domain', 'params'):
        with Dataset(directory/f'{name}_{role}.nc', 'w', format='NETCDF3_CLASSIC') as ds:
            for dim, axis in [('lon', lon), ('lat', lat)]:
                ds.createDimension(dim, len(axis))
                ds.createVariable(dim, 'f8', (dim,))[:] = axis
            if role == 'domain':
                ds.createVariable('mask', 'i2', ('lat', 'lon'))[:] = mask
    return {name: str(directory)}
