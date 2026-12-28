"""VIC 5.1.0 Image cold-start water storage and diagnostics."""
from functools import lru_cache
from pathlib import Path
import re
import subprocess

import numpy as np


@lru_cache(maxsize=8)
def _image_version(binary, mtime_ns, size):
    try:
        run = subprocess.run([binary, '-v'], capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=10,
                             errors='replace', check=False)
    except (OSError, subprocess.TimeoutExpired):
        return False, False
    text = run.stdout + '\n' + run.stderr
    # This release's binary can still print 5.0.1 on the legacy VIC Version line.
    image = run.returncode == 0 and bool(re.search(r'^VIC Driver[ \t]*:[ \t]*Image[ \t]*$', text, re.M))
    tag = re.search(r'^VIC Git Tag[ \t]*:[ \t]*(\S+)', text, re.M)
    supported = (re.fullmatch(r'v?5\.1\.0(?:-g[0-9a-f]+)?', tag[1]) if tag else
                 re.search(r'^VIC Version[ \t]*:[ \t]*5\.1\.0(?:\s|$)', text, re.M))
    return image, image and bool(supported)


def image_soil_options(template, binary):
    options = {'COLD_START': True, 'IMAGE_DRIVER': False, 'AUDITED_IMAGE_DRIVER': False, 'ORGANIC_FRACT': False,
               'BULK_DENSITY_COMB': False, 'NLAYER': 3}
    for line in template.splitlines():
        row = line.partition('#')[0].split()
        if not row:
            continue
        key = row[0].upper()
        if key == 'INIT_STATE':
            options['COLD_START'] = len(row) == 2 and row[1].upper() == 'FALSE'
        elif key == 'CONSTANTS' and len(row) == 2:
            if row[1] == 'MISSING':
                options.pop(key, None)
            else:
                options[key] = row[1]
        elif key in ('ORGANIC_FRACT', 'BULK_DENSITY_COMB'):
            if len(row) != 2 or row[1].upper() not in ('TRUE', 'FALSE'):
                raise ValueError(f'Expected TRUE or FALSE for {key}')
            options[key] = row[1].upper() == 'TRUE'
        elif key == 'NLAYER':
            options[key] = int(row[1])
    if binary:
        executable = Path(binary)
        if executable.is_file():
            stat = executable.stat()
            options['IMAGE_DRIVER'], options['AUDITED_IMAGE_DRIVER'] = _image_version(
                str(executable.resolve()), stat.st_mtime_ns, stat.st_size)
    return options


def soil_densities(fields, options):
    bulk, soil = fields['bulk_density'], fields['soil_density']
    if options['ORGANIC_FRACT']:
        organic = fields['organic']
        soil = (1-organic)*soil + organic*fields['soil_density_org']
        if not options['BULK_DENSITY_COMB']:
            bulk = (1-organic)*bulk + organic*fields['bulk_density_org']
    if options['BULK_DENSITY_COMB']:
        bulk = fields['bulk_density_comb']
    return bulk, soil


def clip_report(initial, capacity, coordinates=None, *, layers=None):
    excess = initial - capacity
    affected = (capacity > 0) & np.isfinite(excess) & (excess > 0)
    if layers is not None:
        affected[~layers] = False
    if not np.any(affected):
        return None
    largest_excess = np.where(affected, excess, 0.)
    layer, cell = np.unravel_index(np.argmax(largest_excess), excess.shape)
    largest = {'layer': int(layer + 1), 'active_cell_index': int(cell),
               'input_mm': float(initial[layer, cell]), 'effective_mm': float(capacity[layer, cell])}
    if coordinates is not None:
        largest.update(latitude=float(coordinates[0][cell]), longitude=float(coordinates[1][cell]))
    return {'rule': 'vic_image_cold_start_clips_inherited_water', 'unit': 'mm',
            'active_cells': initial.shape[1], 'affected_cells': int(np.any(affected, axis=0).sum()),
            'per_layer': affected.sum(axis=1).tolist(), 'max_excess_mm': float(largest_excess[layer, cell]),
            'largest': largest}


def check_initial_water(ds, grid, options):
    """Check normal-run inputs only under the audited Image cold-start contract."""
    if not options['COLD_START'] or not options['AUDITED_IMAGE_DRIVER']:
        return {'status': 'not_applicable'}
    active = grid[2]
    nlayers = options['NLAYER']
    fields = {}
    residual_default = None
    names = ['bulk_density', 'soil_density', 'depth', 'init_moist', 'resid_moist']
    if options['ORGANIC_FRACT']:
        names += ['organic', 'soil_density_org']
        if not options['BULK_DENSITY_COMB']:
            names.append('bulk_density_org')
    if options['BULK_DENSITY_COMB']:
        names.append('bulk_density_comb')
    for name in names:
        v = ds[name]
        if v.dimensions != ('nlayer', 'lat', 'lon') or v.shape[0] < nlayers or v.shape[1:] != active.shape:
            raise ValueError(f'Invalid {name} dimensions for the Image cold start')
        data = np.ma.asarray(v[:nlayers])[..., active]
        missing = np.ma.getmaskarray(data)
        values = np.array(data.data, dtype=float, copy=True)
        if name == 'resid_moist':
            sentinel = values == -99999.
            if sentinel.any():
                from vic_residual_default import residual_default_warning, residual_moisture_default
                effective = residual_moisture_default(options)
                values[sentinel] = effective
                residual_default = residual_default_warning(options, effective, int(sentinel.sum()))
                missing = missing & ~sentinel
        if missing.any() or not np.isfinite(values).all():
            raise ValueError(f'Missing or nonfinite {name} in active soil layer')
        fields[name] = values
    if options['ORGANIC_FRACT'] and np.any((fields['organic'] < 0) | (fields['organic'] > 1)):
        raise ValueError('Invalid organic fraction in active soil layer')
    bulk, soil = soil_densities(fields, options)
    if np.any((bulk <= 0) | (soil <= bulk) | (fields['depth'] <= 0)):
        raise ValueError('Invalid soil density or thickness in active soil layer')
    porosity = 1-bulk/soil
    capacity = fields['depth']*porosity*1000.
    residual = fields['resid_moist']*(fields['depth']*1000.)
    if (not np.isfinite(capacity).all() or not np.isfinite(residual).all()
            or np.any((residual < 0) | (residual >= capacity) | (fields['init_moist'] < residual))):
        raise ValueError('Invalid residual storage or initial water below residual storage')
    row, col = np.nonzero(active)
    warning = clip_report(fields['init_moist'], capacity, (np.asarray(grid[0])[row], np.asarray(grid[1])[col]))
    return {'status': 'warning' if warning or residual_default else 'passed',
            'warning': warning, 'residual_default': residual_default}
