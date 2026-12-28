#!/usr/bin/env python3
"""Fixed daily VIC maps, RVIC hydrographs and configured evaluation for the active run."""
from __future__ import annotations

if __name__ == '__main__':
    import sys
    sys.exit('Standalone fixed analysis is retired. Reports are generated during the managed simulation.')

import json
from pathlib import Path

import numpy as np
import pandas as pd
from netCDF4 import Dataset

import checks
from result_presentation import hydrograph, precipitation_weights

FIELDS = {
    'OUT_PREC': ('Precipitation', 'mm/day', 'Blues', {'mm', 'mm/day'}, 'sum'),
    'OUT_AIR_TEMP': ('Mean daily air temperature', 'degC', 'coolwarm', {'C', 'degC'}, 'mean'),
    'OUT_RUNOFF': ('Surface runoff (VIC)', 'mm/day', 'YlGnBu', {'mm', 'mm/day'}, 'sum'),
    'OUT_BASEFLOW': ('Baseflow (VIC)', 'mm/day', 'PuBuGn', {'mm', 'mm/day'}, 'sum'),
}

FIELD_TITLES = {'OUT_PREC': 'Precipitation', 'OUT_AIR_TEMP': 'Daily mean air temperature (simulation-period mean)',
                   'OUT_RUNOFF': 'Surface runoff (VIC)', 'OUT_BASEFLOW': 'Baseflow (VIC)'}
FIELD_DISPLAY_UNITS = {'mm/day': 'mm/day', 'degC': '°C'}


def evaluation_config(c, stations):
    """Bind a requested observation comparison to this exact run and outlet."""
    from flow_evaluation import load_config
    config = load_config(c['analysis']['evaluation_config'])
    if config['station']['outlet'] not in stations:
        raise ValueError('Evaluation outlet is not a routed station in this simulation')
    start, end = c['case']['start'], c['case']['end']
    for period in config['periods']:
        if not start <= period['start'] <= period['end'] <= end:
            raise ValueError('Evaluation period lies outside the recorded simulation')
    warmup = config.get('warmup')
    if warmup and not start <= warmup['start'] <= warmup['end'] <= end:
        raise ValueError('Evaluation warmup lies outside the recorded simulation')
    return config


def mean_fields(paths, domain, start, end, *, grid=None, consume_precipitation=None):
    """Stream daily records; weight all days equally, including leap days."""
    if grid is None:
        grid = checks.domain(domain)
    totals = {name: np.zeros(grid[2].shape, dtype='float64') for name in FIELDS}

    def accumulate(name, values):
        totals[name][grid[2]] += values.sum(axis=0)
        if name == 'OUT_PREC' and consume_precipitation is not None:
            consume_precipitation(values)

    report = checks.series(paths, grid, {n: spec[3] for n, spec in FIELDS.items()}, start, end,
                           consume=accumulate,
                           cell_methods={n: 'time: '+spec[4] for n, spec in FIELDS.items()})
    count = report['records']
    means = {name: np.where(grid[2], values / count, np.nan) for name, values in totals.items()}
    return grid, means, count


def flow_table(paths, stations, start, end, check=True):
    frames = []

    def collect(dates, names, values):
        frames.append(pd.DataFrame(np.asarray(values), index=dates, columns=names))

    if check:
        checks.streamflow(paths, stations, start, end, consume=collect)
    else:
        for path in paths:
            with Dataset(path) as ds:
                # RVIC time is the daily midpoint; use the interval start.
                dates = checks.timestamps(ds) - pd.Timedelta(hours=12)
                collect(dates, checks.names(ds.variables['outlet_name']), ds.variables['streamflow'][:])
    frame = pd.concat(frames)[stations]
    if not check:
        expected = pd.date_range(start, end, freq='D')
        if not frame.index.equals(expected) or not np.isfinite(frame.values).all() or np.any(frame.values < 0):
            raise ValueError('Streamflow input has incomplete dates or invalid values')
    frame.index.name = 'date'
    return frame


def cell_edges(centres):
    if len(centres) == 1:
        return np.array([centres[0] - .05, centres[0] + .05])
    mid = (centres[1:] + centres[:-1]) / 2
    return np.r_[2 * centres[0] - mid[0], mid, 2 * centres[-1] - mid[-1]]


def generate(c, state, work):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    work = Path(work)
    start, end = c['case']['start'], c['case']['end']
    vic_paths = state['stages']['vic']['outputs']['files']
    flow_paths = state['stages']['convolution']['outputs']['files']
    stations = state['preflight']['stations']
    grid = checks.domain(c['vic']['domain'])
    precipitation_weight, precipitation_metadata = precipitation_weights(c, grid)
    rain_chunks = []
    # Compute basin-average precipitation from validated daily VIC blocks in the same read used for mean fields.
    _, means, days = mean_fields(
        vic_paths, c['vic']['domain'], start, end, grid=grid,
        consume_precipitation=lambda values: rain_chunks.append(values @ precipitation_weight))
    table = flow_table(flow_paths, stations, start, end,
                       check=c.get('execution', {}).get('checks') != 'inputs_once')
    lat, lon, mask = grid
    with Dataset(c['vic']['domain']) as ds:
        weights = np.asarray(ds['area'][:], dtype=float)[mask] * np.asarray(ds['frac'][:], dtype=float)[mask]
    if weights.sum() <= 0:
        raise ValueError('Analysis domain has no positive contributing area')
    weights /= weights.sum()
    products = []

    def save(fig, name):
        try:
            for suffix in ('png', 'pdf', 'svg'):
                path = work / f'{name}.{suffix}'
                fig.savefig(path, dpi=180)
                products.append(str(path))
        finally:
            plt.close(fig)

    path = work/'streamflow.csv'
    table.astype(float).to_csv(path, float_format='%.17g')
    products.append(str(path))
    precipitation = pd.Series(np.concatenate(rain_chunks), index=table.index, name='precipitation_mm_day')
    path = work/'precipitation.csv'
    precipitation.to_csv(path, float_format='%.17g')
    products.append(str(path))
    precipitation_metadata.update(file=str(path), total_mm=float(precipitation.sum()))
    case_id = c['case']['id']
    plain_point = case_id.startswith('point_')
    display_case = 'Trial run' if plain_point else case_id.replace('merit', 'Basin ')
    if c.get('analysis') and case_id.startswith('trial_full_'):
        display_case = 'Best-parameter full simulation'
    flow_stats = []
    for index, station in enumerate(stations, 1):
        q = table[station]
        display_station = ('Station outlet' if plain_point and station == f'{case_id}_OUTLET'
                           else station.replace('GRDC_', 'GRDC ').replace('merit', 'Basin ').replace('_OUTLET', ' outlet'))
        stats = {'min': float(q.min()), 'mean': float(q.mean()), 'max': float(q.max()),
                 'peak_date': str(q.idxmax().date())}
        stat_line = (f"{days:,} days  |  Min {stats['min']:,.3f} · Mean {stats['mean']:,.2f} · "
                     f"Peak {stats['max']:,.2f} m³/s ({stats['peak_date']})  |  Total precipitation {precipitation.sum():,.1f} mm")
        fig = hydrograph(q, f'{display_case} | {display_station} | {start} to {end}',
                         stat_line, precipitation=precipitation)
        name = f'hydrograph_{index:03d}'
        save(fig, name)
        flow_stats.append({'station': station, 'figure': name+'.png', 'units': 'm3/s',
                           **stats})

    fig, axes = plt.subplots(2, 2, figsize=(11, 8), constrained_layout=True)
    fields = {}
    for ax, (name, spec) in zip(axes.flat, FIELDS.items()):
        values = means[name]
        mesh = ax.pcolormesh(cell_edges(lon), cell_edges(lat), np.ma.masked_invalid(values),
                             cmap=spec[2], shading='flat')
        ax.set(title=spec[0], xlabel='Longitude (°)', ylabel='Latitude (°)',
               xlim=sorted(cell_edges(lon)[[0, -1]]), ylim=sorted(cell_edges(lat)[[0, -1]]))
        ax.set_aspect(1 / max(np.cos(np.deg2rad(lat.mean())), .01))
        fig.colorbar(mesh, ax=ax, label=FIELD_DISPLAY_UNITS[spec[1]], shrink=.8)
        fields[name] = {'label': FIELD_TITLES[name], 'units': spec[1], 'min': float(values[mask].min()),
                        'max': float(values[mask].max()),
                        'basin_area_weighted_mean': float(values[mask] @ weights)}
    fig.suptitle(f'{display_case}\nMean of daily values | {start} to {end} ({days:,} days)', fontsize=12)
    save(fig, 'mean_fields')
    path = work/'mean_fields.nc'
    with Dataset(path, 'w') as ds:
        ds.createDimension('lat', len(lat))
        ds.createDimension('lon', len(lon))
        for name, values, units in [('lat', lat, 'degrees_north'), ('lon', lon, 'degrees_east')]:
            v = ds.createVariable(name, 'f8', (name,))
            v[:] = values
            v.units = units
        ds.createVariable('mask', 'i1', ('lat', 'lon'))[:] = mask
        for name, spec in FIELDS.items():
            v = ds.createVariable(name, 'f8', ('lat', 'lon'), fill_value=np.nan, zlib=True)
            v[:] = means[name]
            v.units, v.long_name, v.cell_methods = spec[1], spec[0], 'time: mean'
        ds.period_start, ds.period_end, ds.days = start, end, days
        ds.source = 'VIC daily outputs'
    products.append(str(path))
    report = {'case': c['case']['id'], 'start': start, 'end': end, 'days': days,
              'stations': stations, 'units': 'm3/s',
              'precipitation': precipitation_metadata,
              'min': float(table.values.min()), 'max': float(table.values.max()),
              'fields': fields, 'streamflow': flow_stats,
              'spatial_source': 'VIC daily outputs',
              'temporal_mean': 'Equal weight per daily record; all simulation days, no spin-up excluded',
              'basin_weight': 'domain area * frac, within active mask',
              'scope': 'Descriptive results; no observation comparison or skill assessment',
              'sources': {'vic': vic_paths, 'convolution': flow_paths, 'domain': c['vic']['domain']}}
    if c.get('analysis'):
        from flow_evaluation import generate_evaluation
        evaluation = generate_evaluation(table, evaluation_config(c, stations), work/'evaluation',
                                         precipitation=precipitation)
        report['evaluation'] = evaluation
        report['scope'] = 'Descriptive fields and configured observation comparison; no accuracy threshold or convergence acceptance'
        products.extend(evaluation['files'])
    path = work/'report.json'
    path.write_text(json.dumps(report, indent=2, ensure_ascii=False)+'\n')
    products.append(str(path))
    return {'report': str(path), 'files': products}
