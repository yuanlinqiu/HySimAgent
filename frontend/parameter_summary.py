"""Read a single VIC parameter over the accepted active cells."""
from itertools import product


PARAMETERS = ('infilt', 'Ds', 'Dsmax', 'Ws', 'c', 'depth', 'Ksat', 'expt', 'bubble',
              'quartz', 'bulk_density', 'Wcr_FRACT', 'Wpwp_FRACT', 'init_moist',
              'resid_moist', 'phi_s', 'dp', 'avg_T', 'off_gmt', 'annual_prec',
              'elev', 'elevation', 'Nveg')


def summarize(parameters, domain, name):
    import numpy as np
    from netCDF4 import Dataset

    if name not in PARAMETERS:
        raise ValueError('Querying this VIC parameter is unsupported.')
    with Dataset(parameters) as ds, Dataset(domain) as grid:
        if 'run_cell' not in ds.variables or 'mask' not in grid.variables:
            raise ValueError('The parameters or domain are missing an active-cell mask.')
        cells, mask = ds['run_cell'], grid['mask']
        spatial = cells.dimensions
        if len(spatial) != 2 or len(set(spatial)) != 2 or set(spatial) != set(mask.dimensions) or mask.ndim != 2:
            raise ValueError('The parameter and domain spatial dimensions do not match.')
        for dim in spatial:
            if any(dim not in src.variables or src[dim].dimensions != (dim,) for src in (ds, grid)):
                raise ValueError('The parameters or domain are missing spatial coordinates.')
            a, b = ds[dim][:], grid[dim][:]
            if (np.ma.getmaskarray(a).any() or np.ma.getmaskarray(b).any() or
                    not np.isfinite(a).all() or not np.array_equal(a, b)):
                raise ValueError('The parameter and domain spatial coordinates do not match.')
        active = np.ma.filled(cells[:] > 0, False)
        domain_active = np.ma.filled(mask[:] > 0, False).transpose([mask.dimensions.index(d) for d in spatial])
        if not np.array_equal(active, domain_active) or not active.any():
            raise ValueError('run_cell and the domain have different or empty active-cell sets.')
        if name not in ds.variables:
            raise ValueError(f'The registered parameter file does not contain {name}.')
        variable = ds[name]
        dims = variable.dimensions
        if len(set(dims)) != len(dims) or not set(spatial).issubset(dims):
            raise ValueError(f'{name} has spatial dimensions that do not match the active cells.')
        remaining = [dim for dim in dims if dim not in spatial]
        plane_dims = [dim for dim in dims if dim in spatial]
        coordinates = {dim: ds[dim][:].tolist() for dim in remaining
                       if dim in ds.variables and ds[dim].dimensions == (dim,)}
        count = int(active.sum())
        layers = []
        for index in product(*(range(len(ds.dimensions[dim])) for dim in remaining)):
            indices = dict(zip(remaining, index))
            plane = np.ma.asarray(variable[tuple(indices.get(d, slice(None)) for d in dims)], dtype=float)
            plane = plane.transpose([plane_dims.index(d) for d in spatial])
            values = np.ma.masked_invalid(plane[active]).compressed()
            valid = len(values)
            layers.append(dict(indices=indices, valid_count=valid, missing_count=count - valid,
                               minimum=float(values.min()) if valid else None,
                               median=float(np.median(values)) if valid else None,
                               maximum=float(values.max()) if valid else None,
                               mean=float(values.mean()) if valid else None))
        return dict(parameter=name, units=getattr(variable, 'units', None), active_cells=count,
                    grid_cells=int(active.size), spatial_dimensions=list(spatial), remaining_dimensions=remaining,
                    coordinates=coordinates, weighting='unweighted_active_cells', layers=layers)
