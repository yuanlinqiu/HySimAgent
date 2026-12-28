from __future__ import annotations

import numpy as np
import pandas as pd
from netCDF4 import Dataset

import checks

OBSERVED_COLOR = '#000000'
SIMULATED_COLOR = '#c72f37'
PRECIPITATION_COLOR = '#337f7f'


def precipitation_weights(case, grid):
    """Use the accepted routed catchment when the VIC grid contains extra cells."""
    vic_domain = case['vic']['domain']
    rvic = case.get('rvic', {})
    subset = rvic.get('domain_scope', 'full') == 'subset'
    domain = rvic['domain'] if subset else vic_domain
    mask = checks.routing_domain(vic_domain, domain, 'subset')[1][2] if subset else grid[2]
    with Dataset(domain) as ds:
        area = np.asarray(ds['area'][:], dtype=float)
        fraction = np.asarray(ds['frac'][:], dtype=float)
    weights = np.zeros_like(area)
    weights[mask] = area[mask] * fraction[mask]
    total = weights.sum()
    if not np.isfinite(total) or total <= 0:
        raise ValueError('Precipitation domain has no positive contributing area')
    return weights[grid[2]] / total, {
        'units': 'mm/day', 'source': 'VIC OUT_PREC', 'domain': str(domain),
        'area_basis': 'station_upstream' if subset else 'model_domain',
        'area_km2': float(total / 1.e6),
    }


def daily_precipitation(case, state):
    """Read an existing VIC run without changing its accepted results or files."""
    grid = checks.domain(case['vic']['domain'])
    weights, metadata = precipitation_weights(case, grid)
    start, end = case['case']['start'], case['case']['end']
    paths = state['stages']['vic']['outputs']['files']
    chunks = []
    checks.series(paths, grid, {'OUT_PREC': {'mm', 'mm/day'}}, start, end,
                  consume=lambda _, values: chunks.append(values @ weights),
                  cell_methods={'OUT_PREC': 'time: sum'})
    series = pd.Series(np.concatenate(chunks), index=pd.date_range(start, end, name='date'),
                       name='precipitation_mm_day')
    return series, metadata


def hydrograph(simulated, title, statistics, *, precipitation=None, observed=None):
    """Present each original day on aligned, independently scaled axes."""
    import matplotlib.dates as mdates
    import matplotlib.pyplot as plt

    if precipitation is not None:
        fig, (rain_ax, ax) = plt.subplots(
            2, 1, sharex=True, figsize=(11, 4.8), constrained_layout=True,
            gridspec_kw={'height_ratios': [1, 2.3]})
        rain_ax.bar(precipitation.index, precipitation, width=.9, color=PRECIPITATION_COLOR,
                    linewidth=0, label='Precipitation')
        rain_ax.set_ylim(max(1., float(precipitation.max()) * 1.05), 0)
        rain_ax.set_ylabel('Precipitation\n(mm/day)')
        rain_ax.grid(axis='y', alpha=.2)
        rain_ax.legend(frameon=False, loc='lower right')
        head = rain_ax
    else:
        fig, ax = plt.subplots(figsize=(11, 3.8), constrained_layout=True)
        head = ax
    fig.suptitle(title, x=.03, ha='left', fontweight='bold')
    head.set_title(statistics, loc='left', fontsize=9, pad=8)
    if observed is not None:
        ax.plot(observed.index, observed.values, color=OBSERVED_COLOR, lw=1, zorder=3,
                label='Observed')
    ax.plot(simulated.index, simulated.values, color=SIMULATED_COLOR, lw=1.1,
            ls='--' if observed is not None else '-', label='Simulated')
    ax.set(xlabel='Date', ylabel='Daily discharge (m³/s)')
    ax.set_ylim(bottom=0)
    ax.grid(axis='y', alpha=.2)
    ax.legend(frameon=False, loc='upper right')
    days = len(simulated)
    locator = (mdates.DayLocator(interval=max(1, (days + 6) // 7)) if days <= 31
               else mdates.AutoDateLocator(minticks=3, maxticks=7))
    ax.xaxis.set_major_locator(locator)
    ax.xaxis.set_major_formatter(mdates.DateFormatter('%m-%d') if days <= 31
                                else mdates.ConciseDateFormatter(locator))
    day_half = pd.Timedelta(hours=12)
    ax.set_xlim(simulated.index[0] - day_half, simulated.index[-1] + day_half)
    return fig
