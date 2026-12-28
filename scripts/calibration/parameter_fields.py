"""Apply basin-wide values or vegetation multipliers to immutable source fields."""
import numpy as np

VEGETATION = ('LAI', 'rmin', 'root_depth')
VEGETATION_DIMS = {'LAI': ('veg_class', 'month', 'lat', 'lon'),
                   'rmin': ('veg_class', 'lat', 'lon'),
                   'root_depth': ('veg_class', 'root_zone', 'lat', 'lon')}


def field_mask(spec, shape, vegetation=None):
    """Select compact fields whose final dimension enumerates active cells."""
    mask = np.zeros(shape, bool)
    if spec.layer is not None:
        mask[spec.layer] = True
    elif spec.root_zone is not None:
        mask[:, spec.root_zone] = True
    else:
        mask[:] = True
    if spec.variable in VEGETATION:
        if vegetation is None:
            raise ValueError('Vegetation multipliers require active vegetation tiles')
        mask &= vegetation if len(shape) == 2 else vegetation[:, None, :]
    return mask


def vegetation_tiles(ds, active):
    cv = np.ma.asarray(ds['Cv'][:][..., active])
    if cv.ndim != 2 or np.any(~np.isfinite(cv.compressed())):
        raise ValueError('Invalid vegetation cover Cv')
    # Native image driver reserves the final class for bare soil.
    present = np.asarray(cv.filled(0) > 0)
    present[-1] = False
    return present


def validate_layout(ds, spec, active):
    spec.validate()
    v = ds[spec.variable]
    if v.dtype.kind != 'f' or v.dimensions[-2:] != ('lat', 'lon') or v.shape[-2:] != active.shape:
        raise ValueError(f'{spec.name}: require floating-point fields aligned to lat/lon')
    if spec.variable in VEGETATION:
        if v.dimensions != VEGETATION_DIMS[spec.variable]:
            raise ValueError(f'{spec.name}: unexpected vegetation dimensions')
        if spec.root_zone is not None and spec.root_zone >= v.shape[1]:
            raise ValueError(f'{spec.name}: root_zone is outside the root profile')
    elif spec.layer is None:
        if v.dimensions != ('lat', 'lon'):
            raise ValueError(f'{spec.name}: specify layer for a soil layer variable')
    elif v.dimensions != ('nlayer', 'lat', 'lon') or spec.layer >= v.shape[0]:
        raise ValueError(f'{spec.name}: invalid soil layer dimensions or index')


def apply_fields(fields, specs, values, dtypes, vegetation=None):
    """Quantize each change to storage precision; never modify the source arrays."""
    result = fields.copy()
    for spec in specs:
        value = spec.value(values[spec.name])
        old = result[spec.variable]
        mask = field_mask(spec, old.shape, vegetation)
        new = old.copy()
        proposal = old[mask]*value if spec.mode == 'scale' else value
        new[mask] = np.asarray(proposal, dtype=dtypes.get(spec.variable, 'f8'))
        result[spec.variable] = new
    layers = [p.layer for p in specs if p.variable == 'depth']
    if layers:
        initial = result['init_moist'].copy()
        for layer in layers:
            # VIC consumes doubles even when parameter NetCDF storage uses floats.
            source_water = np.asarray(fields['init_moist'][layer], dtype=float)
            depth_ratio = (np.asarray(result['depth'][layer], dtype=float) /
                           np.asarray(fields['depth'][layer], dtype=float))
            initial[layer] = np.asarray(source_water * depth_ratio, dtype=dtypes.get('init_moist', 'f8'))
        result['init_moist'] = initial
    return result
