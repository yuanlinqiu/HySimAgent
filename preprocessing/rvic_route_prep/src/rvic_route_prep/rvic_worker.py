"""Standalone worker, compatible with the separate Python 3.9 RVIC environment.

Invoked by filename so it does not import the preparation environment's GIS
dependencies. A successful RVIC exit alone is never treated as validation.
"""
import csv
import hashlib
import json
from pathlib import Path
import platform
import sys
import traceback

import numpy as np
from netCDF4 import Dataset, chartostring


def digest(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024*1024), b''):
            h.update(chunk)
    return h.hexdigest()


def validate_parameters(job):
    runtime = Path(job['runtime'])
    files = list((runtime/'params').glob('*.nc'))
    if len(files) != 1:
        raise ValueError('Expected exactly one RVIC parameter file, found {}'.format(len(files)))
    parameter = files[0]
    with Dataset(job['domain']) as d:
        lat = np.asarray(d['lat'][:]); lon = np.asarray(d['lon'][:])
        mask = np.asarray(d['mask'][:]) > 0
        area = np.asarray(d['area'][:]); fraction = np.asarray(d['frac'][:])
    with open(job['station'], newline='') as stream:
        stations = list(csv.DictReader(stream))
    if len(stations) != 1:
        raise ValueError('The fixed-basin workflow expects exactly one dataset outlet')
    station = stations[0]
    with Dataset(parameter) as p:
        if len(p.dimensions['outlets']) != 1:
            raise ValueError('Unexpected number of RVIC outlets')
        if getattr(p, 'RvicDomainFile', '') != Path(job['domain']).name:
            raise ValueError('RVIC parameter references another domain')
        names = np.asarray(p['outlet_name'][:])
        if names.dtype.kind == 'S' and names.ndim == 2:
            names = chartostring(names)
        name = names.ravel()[0]
        if isinstance(name, bytes):
            name = name.decode()
        if str(name).strip('\x00 ') != station['names']:
            raise ValueError('RVIC outlet name differs from Station.csv')
        for key, column in [('outlet_lon', 'lons'), ('outlet_lat', 'lats')]:
            if not np.isclose(float(p[key][0]), float(station[column]), rtol=0, atol=1e-8):
                raise ValueError('RVIC outlet coordinates differ from Station.csv')
        dt = float(p['unit_hydrograph_dt'][:])
        if dt != 86400:
            raise ValueError('Expected daily unit hydrographs')
        uh = np.ma.asarray(p['unit_hydrograph'][:])
        if np.ma.getmaskarray(uh).any() or not np.isfinite(uh).all() or np.any(uh < 0):
            raise ValueError('RVIC unit hydrograph contains masked/nonfinite/negative values')
        uh = np.asarray(uh)
        if uh.ndim != 3 or uh.shape[2] != 1:
            raise ValueError('Expected one liquid tracer in unit hydrographs')
        sx = np.asarray(p['source_x_ind'][:], dtype=int)
        north_y = np.asarray(p['source_y_ind'][:], dtype=int)
        sy = len(lat)-1-north_y
        if (np.any(sx < 0) or np.any(sx >= len(lon)) or np.any(sy < 0) or np.any(sy >= len(lat))):
            raise ValueError('Source indices outside domain')
        expected_cells = set(zip(*np.where(mask & (fraction > 0))))
        if len(sx) != len(expected_cells) or set(zip(sy.tolist(), sx.tolist())) != expected_cells:
            raise ValueError('RVIC sources omit or duplicate domain cells')
        if not (np.allclose(p['source_lat'][:], lat[sy], rtol=0, atol=1e-8)
                and np.allclose(p['source_lon'][:], lon[sx], rtol=0, atol=1e-8)):
            raise ValueError('Source coordinates differ from domain')
        ox = int(p['outlet_x_ind'][0]); oy = len(lat)-1-int(p['outlet_y_ind'][0])
        if not (0 <= oy < len(lat) and 0 <= ox < len(lon)):
            raise ValueError('Outlet index outside domain')
        if oy*len(lon)+ox != job['root']:
            raise ValueError('RVIC outlet index differs from the native terminal cell')
        if np.any(np.asarray(p['source2outlet_ind'][:]) != 0):
            raise ValueError('Source maps to an unexpected outlet')
        outlet_area = float(area[oy, ox])
        expected_weights = area[sy, sx]*fraction[sy, sx]/outlet_area
        integrals = uh[:, :, 0].sum(axis=0)
        if not np.allclose(integrals, expected_weights, rtol=1e-7, atol=1e-12):
            raise ValueError('RVIC unit-hydrograph area/fraction weights are incorrect')
        total_area = float(np.sum(area*fraction))
        if not np.isclose(float(p['outlet_upstream_area'][0]), total_area, rtol=1e-10):
            raise ValueError('RVIC outlet contributing area differs from full domain')
        offsets = np.asarray(p['source_time_offset'][:], dtype=int)
        if np.any(offsets < 0):
            raise ValueError('Negative source time offset')
        pulse = np.zeros(uh.shape[0]+int(offsets.max()))
        for k, offset in enumerate(offsets):
            pulse[offset:offset+uh.shape[0]] += uh[:, k, 0]*outlet_area*.001/dt
        volume = float(pulse.sum()*dt)
        expected_volume = total_area*.001
        if not np.isclose(volume, expected_volume, rtol=1e-7):
            raise ValueError('Uniform 1 mm impulse fails water-volume conservation')
    report = dict(status='passed', parameter_file=str(parameter), parameter_sha256=digest(parameter),
                  sources=len(sx), outlets=1, unit_hydrograph_shape=list(uh.shape),
                  unit_hydrograph_dt_seconds=dt, unit_hydrograph_all_finite=True,
                  unit_hydrograph_nonnegative=True, all_domain_cells_in_parameters=True,
                  outlet_upstream_area_km2=total_area/1e6,
                  source_weight_relative_error_max=float(np.max(np.abs(integrals/expected_weights-1))),
                  impulse_expected_volume_m3=expected_volume, impulse_integrated_volume_m3=volume,
                  impulse_relative_volume_error=(volume-expected_volume)/expected_volume,
                  impulse_peak_daily_mean_m3_s=float(pulse.max()),
                  impulse_first_day_fraction=float(pulse[0]/pulse.sum()),
                  validation_scope='Parameter generation and analytical kernel impulse; not VIC/observed-flow validation')
    with Path(job['pulse_csv']).open('w', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(['day_index', 'day_midpoint', 'daily_mean_m3_s', 'volume_m3'])
        for i, q in enumerate(pulse):
            writer.writerow([i, i+.5, q, q*dt])
    return report


def main():
    job = json.loads(Path(sys.argv[1]).read_text())
    report_path = Path(job['report'])
    try:
        if job['operation'] == 'parameters':
            import rvic
            from rvic.parameters import parameters
            parameters(job['config'], numofproc=1)
            implementation = {'rvic_module': rvic.__file__, 'python': platform.python_version()}
        else:
            implementation = {'python': platform.python_version()}
        if job.get('recheck_products', True):
            report = validate_parameters(job)
        else:
            files = list((Path(job['runtime'])/'params').glob('*.nc'))
            if len(files) != 1:
                raise ValueError('Expected exactly one generated RVIC parameter file')
            report = {'status': 'complete', 'parameter_file': str(files[0])}
        report['implementation'] = implementation
        report_path.write_text(json.dumps(report, indent=2)+'\n')
        print(json.dumps(report), flush=True)
    except Exception as exc:
        report_path.write_text(json.dumps(dict(status='failed', error=str(exc)), indent=2)+'\n')
        traceback.print_exc()
        raise


if __name__ == '__main__':
    main()
