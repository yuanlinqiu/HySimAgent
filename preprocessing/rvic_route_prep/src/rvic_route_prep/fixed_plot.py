"""Standalone scientific overview of the generated geographic grid and kernels."""
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.lines import Line2D
from netCDF4 import Dataset
import numpy as np
from shapely.geometry import shape


def plot_run(run: Path):
    report = json.loads((run/'outputs/routing_diagnostics.json').read_text())
    polygon = shape(json.loads((run/'inputs/basin.geojson').read_text())['features'][0]['geometry'])
    rivers = json.loads((run/'outputs/river_segments.geojson').read_text())['features']
    with Dataset(run/'outputs/domain.nc') as d:
        lat, lon = np.asarray(d['lat'][:]), np.asarray(d['lon'][:])
        mask, fraction = np.asarray(d['mask'][:]) > 0, np.asarray(d['frac'][:])
    has_parameters = (run/'reports/rvic_validation.json').is_file()
    if has_parameters:
        check = json.loads((run/'reports/rvic_validation.json').read_text())
        has_parameters = check.get('status') == 'passed'
    fig, axes = plt.subplots(1, 2 if has_parameters else 1,
                             figsize=(15, 6.5) if has_parameters else (10, 7), layout='constrained', squeeze=False)
    ax = axes[0, 0]
    ax.pcolormesh(np.r_[lon-.05, lon[-1]+.05], np.r_[lat-.05, lat[-1]+.05],
                  np.ma.masked_where(~mask, fraction), cmap='Greys', vmin=0, vmax=2.8,
                  edgecolors='0.75', linewidth=.4)
    parts = list(polygon.geoms) if hasattr(polygon, 'geoms') else [polygon]
    for part in parts:
        x, y = part.exterior.xy
        ax.plot(x, y, color='black', lw=.8)
    ax.add_collection(LineCollection([feature['geometry']['coordinates'] for feature in rivers],
                                     colors='#176aac', linewidths=.8))
    cols = len(lon)
    for link in report['selected_links']:
        a, b = link['source'], link['target']
        if a != b:
            ax.annotate('', xy=(lon[b % cols], lat[b//cols]), xytext=(lon[a % cols], lat[a//cols]),
                         arrowprops=dict(arrowstyle='->', color='#c96926', lw=.8, shrinkA=3, shrinkB=3))
    ax.scatter(report['outlet_lon'], report['outlet_lat'], marker='*', s=140, c='gold', edgecolors='black', zorder=9)
    ax.set_aspect(1/np.cos(np.deg2rad(lat.mean())))
    ax.set(xlabel='Longitude (°E)', ylabel='Latitude (°N)', title='0.1° geographic D8 and centre distances')
    ax.legend(handles=[Line2D([0], [0], color='black', label='Published basin boundary'),
                       Line2D([0], [0], color='#176aac', label='Centre distances (virtual neighbour at outlet)'),
                       Line2D([0], [0], color='#c96926', label='Coarse D8'),
                       Line2D([0], [0], color='gold', marker='*', linestyle='', label='Dataset outlet')], fontsize=8)
    if has_parameters:
        ax = axes[0, 1]
        pulse = np.genfromtxt(run/'reports/impulse.csv', delimiter=',', names=True)
        q, t = pulse['daily_mean_m3_s'], pulse['day_midpoint']
        end = max(6, int(np.flatnonzero(q > q.max()*1e-4)[-1])+2)
        ax.bar(t[:end], q[:end], width=.88, color='#2878ad')
        ax.set(xlabel='Days after uniform 1 mm runoff input', ylabel='Daily mean discharge (m³/s)',
               title='Response from generated RVIC parameters\nPilot values; no observed-flow comparison')
        ax.grid(axis='y', alpha=.25)
    fig.suptitle(f"{report['active_cells']} geographic cells; {report['grid_fractional_area_km2']:,.2f} km²; one dataset outlet")
    fig.savefig(run/'reports/overview.png', dpi=180)
    plt.close(fig)
