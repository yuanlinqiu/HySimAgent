#!/usr/bin/env python
"""Analyze daily or monthly RVIC convolution streamflow output.

Combine h0a (daily) or h1a (monthly) NetCDF files, plot outlet hydrographs and
monthly climatologies, and export summary statistics to CSV.

Usage: python scripts/plotting/analyze_streamflow.py --hist-dir /path/to/hist
Select --freq daily (default) or --freq monthly."""

import os
import sys
import argparse
import glob
import numpy as np
import pandas as pd
from netCDF4 import Dataset, num2date

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.dates import DateFormatter, MonthLocator, DayLocator

# --------------------------------------------------------------------------- #
# Configure fonts and plot style.
# --------------------------------------------------------------------------- #
plt.rcParams['font.family'] = 'serif'
plt.rcParams['mathtext.fontset'] = 'stix'
plt.rcParams['axes.labelsize'] = 16
plt.rcParams['axes.titlesize'] = 17
plt.rcParams['xtick.labelsize'] = 14
plt.rcParams['ytick.labelsize'] = 14
plt.rcParams['legend.fontsize'] = 13
plt.rcParams['figure.titlesize'] = 18
plt.rcParams['lines.linewidth'] = 2
plt.rcParams['lines.markersize'] = 5
plt.rcParams['figure.dpi'] = 200


def read_all_nc_files(hist_dir, freq='daily'):
    """Read and combine RVIC output files from hist_dir.

    freq selects daily h0a files or monthly h1a files. Return times, streamflow
    with shape (time, outlet), outlet names, outlet longitudes, and latitudes."""
    prefix = 'h0a' if freq == 'daily' else 'h1a'
    pattern = os.path.join(hist_dir, f'vic5_rvic.rvic.{prefix}.*.nc')
    files = sorted(glob.glob(pattern))

    if not files:
        raise FileNotFoundError(f'No {prefix} files found in {hist_dir}')

    print(f'  Found {len(files)} {prefix} file(s)')

    all_times = []
    all_flow = []
    outlet_names = None
    outlet_lon = None
    outlet_lat = None

    for f in files:
        with Dataset(f, 'r') as nc:
            # Streamflow: (time, outlets)
            sf = nc.variables['streamflow'][:]
            all_flow.append(sf)

            # Time
            t_var = nc.variables['time']
            cf_times = num2date(t_var[:], t_var.units,
                               calendar=getattr(t_var, 'calendar', 'standard'))
            from datetime import datetime as _dt
            times = np.array([
                _dt(t.year, t.month, t.day, t.hour, t.minute, t.second)
                for t in np.atleast_1d(cf_times)
            ])
            all_times.append(times)

            # Outlet metadata (same across files, read once)
            if outlet_names is None:
                names_arr = nc.variables['outlet_name'][:]
                outlet_names = []
                for i in range(names_arr.shape[0]):
                    row = names_arr[i]
                    s = ''.join(
                        c.decode('utf-8', 'ignore').strip()
                        if isinstance(c, (bytes, np.bytes_)) else str(c)
                        for c in row
                    ).strip().rstrip('-').strip()
                    outlet_names.append(s)
                outlet_lon = nc.variables['lon'][:].filled()
                outlet_lat = nc.variables['lat'][:].filled()

    times = np.concatenate(all_times)
    streamflow = np.concatenate(all_flow, axis=0)

    # Sort by time
    sort_idx = np.argsort(times)
    times = times[sort_idx]
    streamflow = streamflow[sort_idx]

    return times, streamflow, outlet_names, outlet_lon, outlet_lat


def plot_streamflow_timeseries(times, streamflow, outlet_names, output_path):
    """Plot one hydrograph panel per outlet and an additional total panel."""
    n_outlets = streamflow.shape[1]
    n_plots = n_outlets + 1  # One panel per outlet, plus the total.

    ncols = 2
    nrows = (n_plots + 1) // 2
    fig, axes = plt.subplots(nrows, ncols, figsize=(16, 4 * nrows),
                             constrained_layout=True)
    axes = axes.flatten()

    # Plot individual outlets.
    for i in range(n_outlets):
        ax = axes[i]
        ax.plot(times, streamflow[:, i], 'b-', linewidth=1.5)
        ax.set_ylabel('Streamflow (m³/s)')
        ax.set_title(f'({chr(97+i)}) {outlet_names[i]}', loc='left', fontsize=15)
        ax.grid(True, alpha=0.3)
        ax.xaxis.set_major_formatter(DateFormatter('%Y-%m'))

    # Plot the total.
    ax = axes[n_outlets]
    total = np.nansum(streamflow, axis=1)
    ax.plot(times, total, 'r-', linewidth=1.5, label='Sum of outlets')
    ax.set_ylabel('Streamflow (m³/s)')
    ax.set_title(f'({chr(97+n_outlets)}) Total', loc='left', fontsize=15)
    ax.legend(loc='upper right', fontsize=12)
    ax.grid(True, alpha=0.3)
    ax.xaxis.set_major_formatter(DateFormatter('%Y-%m'))

    # Hide unused panels.
    for j in range(n_plots, len(axes)):
        axes[j].set_visible(False)

    plt.savefig(output_path, dpi=200, bbox_inches='tight')
    plt.close()
    print(f'  Plot saved: {output_path}')


def plot_monthly_climatology(times, streamflow, outlet_names, output_path):
    """Plot monthly climatological mean streamflow for outlets and their total."""
    n_outlets = streamflow.shape[1]

    fig, axes = plt.subplots(1, 2, figsize=(16, 6), constrained_layout=True)

    months = np.array([t.month for t in times])

    # Left panel: monthly means for each outlet.
    ax = axes[0]
    month_vals = np.arange(1, 13)
    for i in range(n_outlets):
        monthly_mean = []
        for m in month_vals:
            mask = months == m
            if mask.any():
                monthly_mean.append(np.nanmean(streamflow[mask, i]))
            else:
                monthly_mean.append(np.nan)
        ax.plot(month_vals, monthly_mean, 'o-', linewidth=2,
                markersize=5, label=outlet_names[i])
    ax.set_xticks(month_vals)
    ax.set_xticklabels(['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun',
                         'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'])
    ax.set_xlabel('Month')
    ax.set_ylabel('Streamflow (m³/s)')
    ax.set_title('(a) Monthly Climatology by Outlet', loc='left')
    ax.legend(loc='upper right', fontsize=12)
    ax.grid(True, alpha=0.3)

    # Right panel: total monthly mean.
    ax = axes[1]
    total = np.nansum(streamflow, axis=1)
    monthly_mean_total = []
    for m in month_vals:
        mask = months == m
        if mask.any():
            monthly_mean_total.append(np.nanmean(total[mask]))
        else:
            monthly_mean_total.append(np.nan)
    ax.bar(month_vals, monthly_mean_total, color='steelblue', alpha=0.8,
           edgecolor='navy')
    ax.set_xticks(month_vals)
    ax.set_xticklabels(['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun',
                         'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'])
    ax.set_xlabel('Month')
    ax.set_ylabel('Streamflow (m³/s)')
    ax.set_title('(b) Monthly Climatology (Total)', loc='left')
    ax.grid(True, alpha=0.3, axis='y')

    plt.savefig(output_path, dpi=200, bbox_inches='tight')
    plt.close()
    print(f'  Plot saved: {output_path}')


def plot_stacked_outlet(times, streamflow, outlet_names, output_path):
    """Plot a stacked area chart of outlet contributions."""
    fig, ax = plt.subplots(1, 1, figsize=(12, 6))

    ax.stackplot(times, *[streamflow[:, i] for i in range(streamflow.shape[1])],
                 labels=outlet_names, alpha=0.85)
    ax.set_xlabel('Time')
    ax.set_ylabel('Streamflow (m³/s)')
    ax.set_title('Stacked Streamflow by Outlet', loc='left')
    ax.legend(loc='upper right', fontsize=12)
    ax.grid(True, alpha=0.3)
    ax.xaxis.set_major_formatter(DateFormatter('%Y-%m'))

    plt.tight_layout()
    plt.savefig(output_path, dpi=200, bbox_inches='tight')
    plt.close()
    print(f'  Plot saved: {output_path}')


def compute_statistics(times, streamflow, outlet_names):
    """Compute statistics for each outlet and their total."""
    n_outlets = streamflow.shape[1]
    total = np.nansum(streamflow, axis=1)

    df = pd.DataFrame({'time': times, 'total_flow': total})
    for i in range(n_outlets):
        df[f'outlet_{i}'] = streamflow[:, i]

    df['year'] = df['time'].apply(lambda x: x.year)
    df['month'] = df['time'].apply(lambda x: x.month)

    all_stats = []

    for i in range(n_outlets):
        col = f'outlet_{i}'
        s = df[col]
        annual_mean = df.groupby('year')[col].mean()
        monthly_mean = df.groupby('month')[col].mean()

        all_stats.append({
            'outlet': outlet_names[i],
            'outlet_idx': i,
            'mean_flow': float(np.nanmean(s)),
            'max_flow': float(np.nanmax(s)),
            'min_flow': float(np.nanmin(s)),
            'std_flow': float(np.nanstd(s)),
            'annual_mean_mean': float(annual_mean.mean()),
            'annual_mean_std': float(annual_mean.std()),
            'n_years': len(annual_mean),
        })

    # Total
    annual_mean = df.groupby('year')['total_flow'].mean()
    monthly_mean = df.groupby('month')['total_flow'].mean()

    all_stats.append({
        'outlet': 'Total',
        'outlet_idx': -1,
        'mean_flow': float(np.nanmean(total)),
        'max_flow': float(np.nanmax(total)),
        'min_flow': float(np.nanmin(total)),
        'std_flow': float(np.nanstd(total)),
        'annual_mean_mean': float(annual_mean.mean()),
        'annual_mean_std': float(annual_mean.std()),
        'n_years': len(annual_mean),
    })

    stats_df = pd.DataFrame(all_stats)

    # Monthly mean statistics.
    monthly_df = pd.DataFrame({'month': range(1, 13)})
    for i in range(n_outlets):
        col = f'outlet_{i}'
        mmean = df.groupby('month')[col].mean()
        monthly_df = monthly_df.merge(
            mmean.reset_index().rename(columns={col: outlet_names[i]}),
            on='month', how='left'
        )
    mmean_total = df.groupby('month')['total_flow'].mean()
    monthly_df = monthly_df.merge(
        mmean_total.reset_index().rename(columns={'total_flow': 'Total'}),
        on='month', how='left'
    )

    return stats_df, monthly_df


def main():
    parser = argparse.ArgumentParser(
        description='Analyze RVIC streamflow output')
    parser.add_argument('--hist-dir', type=str,
                        default=os.path.join(
                            os.path.dirname(os.path.dirname(os.path.dirname(
                                os.path.abspath(__file__)))),
                            'result', 'rvic', 'conv', 'hist'),
                        help='RVIC hist output directory')
    parser.add_argument('--output-dir', help='Directory for generated plots and summary CSV')
    parser.add_argument('--freq', type=str, default='daily',
                        choices=['daily', 'monthly'],
                        help='File frequency: daily (h0a) or monthly (h1a)')
    args = parser.parse_args()

    hist_dir = args.hist_dir
    if not os.path.isdir(hist_dir):
        print(f'ERROR: hist directory not found: {hist_dir}')
        sys.exit(1)

    print('=' * 70)
    print('RVIC Streamflow Analysis')
    print('=' * 70)
    print(f'Hist dir: {hist_dir}')
    print(f'Frequency: {args.freq}')

    # Read and combine all files.
    print('\nReading and concatenating files...')
    times, streamflow, outlet_names, outlet_lon, outlet_lat = \
        read_all_nc_files(hist_dir, freq=args.freq)

    print(f'  Time range: {times[0]} ~ {times[-1]}')
    print(f'  Time steps: {len(times)}')
    print(f'  Outlets ({len(outlet_names)}): {outlet_names}')

    # Write figures to conv/fig/.
    output_dir = args.output_dir or os.path.join(os.path.dirname(hist_dir), 'fig')
    os.makedirs(output_dir, exist_ok=True)

    # Print summary statistics for each outlet.
    print('\n' + '-' * 70)
    print(f'{"Outlet":<12} {"Mean (m³/s)":>14} {"Max (m³/s)":>14} {"Min (m³/s)":>14}')
    print('-' * 70)
    for i, name in enumerate(outlet_names):
        print(f'{name:<12} {np.nanmean(streamflow[:,i]):>14.2f} '
              f'{np.nanmax(streamflow[:,i]):>14.2f} '
              f'{np.nanmin(streamflow[:,i]):>14.2f}')
    total = np.nansum(streamflow, axis=1)
    print(f'{"Total":<12} {np.nanmean(total):>14.2f} '
          f'{np.nanmax(total):>14.2f} {np.nanmin(total):>14.2f}')

    # Generate figures.
    print('\nGenerating plots...')
    freq_tag = 'daily' if args.freq == 'daily' else 'monthly'

    plot_streamflow_timeseries(
        times, streamflow, outlet_names,
        os.path.join(output_dir, f'streamflow_timeseries_{freq_tag}.png'))

    plot_monthly_climatology(
        times, streamflow, outlet_names,
        os.path.join(output_dir, f'streamflow_monthly_climatology_{freq_tag}.png'))

    plot_stacked_outlet(
        times, streamflow, outlet_names,
        os.path.join(output_dir, f'streamflow_stacked_{freq_tag}.png'))

    # Export CSV statistics.
    print('\nComputing statistics...')
    stats_df, monthly_df = compute_statistics(times, streamflow, outlet_names)

    csv_path = os.path.join(output_dir, f'streamflow_statistics_{freq_tag}.csv')
    stats_df.to_csv(csv_path, index=False)
    print(f'  Statistics saved: {csv_path}')

    monthly_csv = os.path.join(output_dir, f'streamflow_monthly_mean_{freq_tag}.csv')
    monthly_df.to_csv(monthly_csv, index=False)
    print(f'  Monthly mean saved: {monthly_csv}')

    print('\n' + '=' * 70)
    print('Analysis complete.')
    print('=' * 70)


if __name__ == '__main__':
    main()
