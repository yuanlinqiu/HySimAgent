"""Numerical/metadata contracts for fixed post-simulation analysis."""
import json
import subprocess
from pathlib import Path
import sys

import numpy as np
import pandas as pd
import pytest
import xarray as xr

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'scripts/workflow'))
import analyze_results as analysis


def inputs(tmp_path, flow_values=None):
    lat, lon = [29.2, 29.1], [95.1, 95.2]
    coords = {'lat': lat, 'lon': lon}
    domain = tmp_path/'domain.nc'
    xr.Dataset({'mask': (('lat', 'lon'), [[1, 1], [1, 0]]),
                'area': (('lat', 'lon'), [[1., 2.], [3., 4.]]),
                'frac': (('lat', 'lon'), [[1., .5], [1., 0.]])}, coords=coords).to_netcdf(domain)
    times = pd.date_range('2000-02-28', '2000-03-01')
    data = np.array([[[1., 2.], [3., np.nan]], [[2., 4.], [6., np.nan]],
                     [[9., 18.], [27., np.nan]]])
    ds = xr.Dataset(coords={**coords, 'time': times})
    for name, spec in analysis.FIELDS.items():
        ds[name] = (('time', 'lat', 'lon'), data.copy())
        ds[name].attrs.update(units='C' if name == 'OUT_AIR_TEMP' else 'mm', cell_methods='time: '+spec[4])
    paths = [tmp_path/'first.nc', tmp_path/'second.nc']
    ds.isel(time=slice(0, 2)).to_netcdf(paths[0])
    ds.isel(time=slice(2, 3)).to_netcdf(paths[1])
    flow_path = tmp_path/'flow.nc'
    bounds = np.array([times.values, (times+pd.Timedelta(days=1)).values]).T
    if flow_values is None:
        flow_values = [[20., 1.], [30., 2.], [40., 3.]]
    flow = xr.Dataset({'streamflow': (('time', 'outlets'), np.asarray(flow_values)),
                       'outlet_name': ('outlets', np.array([b'B', b'A'], dtype='S1')),
                       'time_bnds': (('time', 'nv'), bounds)},
                      coords={'time': times+pd.Timedelta(hours=12)})
    flow.streamflow.attrs['units'] = 'm3/s'
    for name in ('time', 'time_bnds'):
        flow[name].encoding['units'] = 'hours since 2000-02-28 00:00:00'
    flow.to_netcdf(flow_path)
    return domain, paths, flow_path


def test_diagnostic_csv_netcdf_alignment(tmp_path):
    from scripts.diagnostics.analysis import compute
    from scripts.diagnostics.catalog import build

    source = tmp_path/'run'
    source.mkdir()
    _, _, flow = inputs(source)
    csv = source/'streamflow.csv'
    csv.write_text('date,A\n2000-02-28,1\n2000-02-29,2\n2000-03-01,3\n')

    def compare(outlet=1, rows=(0, 2)):
        catalog = build(dict(id='flow', task_dir=str(source), flow=str(flow), daily=str(csv)))
        request = dict(operation='calculate', expression='Q - D', inputs={
            'Q': dict(artifact='task.flow', variable='streamflow', selection=dict(time=[0, 2], outlets=outlet)),
            'D': dict(artifact='task.daily', variable='A', selection=dict(row=list(rows)))})
        return compute(catalog, request, tmp_path/'diagnostics')

    # The NetCDF labels are at noon, with explicit bounds for both full calendar days.
    assert compare()['values'] == [0., 0.]
    with pytest.raises(ValueError, match='dates differ'):
        compare(rows=(1, 3))
    with pytest.raises(ValueError, match='single outlet'):
        compare(outlet=[1, 2])
    with pytest.raises(ValueError, match='record counts'):
        compare(rows=(0, 1))
    csv.write_text('date,A\n2000-02-28,1\n,2\n')
    with pytest.raises(ValueError, match='complete dates'):
        compare()
    other = source/'other.csv'
    other.write_bytes(csv.read_bytes())
    catalog = build(dict(id='flow', task_dir=str(source), daily=str(csv), other=str(other)))
    request = dict(operation='calculate', expression='Q - D', inputs={
        'Q': dict(artifact='task.daily', variable='A'), 'D': dict(artifact='task.other', variable='A')})
    with pytest.raises(ValueError, match='complete dates'):
        compute(catalog, request, tmp_path/'diagnostics')
    request['inputs']['D']['artifact'] = 'task.daily'
    assert compute(catalog, request, tmp_path/'diagnostics')['values'] == [0., 0.]


def test_daily_weighting_mask_orientation_and_leap_day(tmp_path):
    domain, paths, _ = inputs(tmp_path)
    grid, means, count = analysis.mean_fields(paths, domain, '2000-02-28', '2000-03-01')
    assert count == 3
    np.testing.assert_array_equal(grid[0], [29.2, 29.1])
    np.testing.assert_allclose(means['OUT_PREC'], [[4., 8.], [12., np.nan]], equal_nan=True)


@pytest.mark.parametrize('fault', ['active_nan', 'unit', 'aggregation', 'duplicate'])
def test_invalid_analysis_data_rejected(tmp_path, fault):
    from netCDF4 import Dataset
    domain, paths, _ = inputs(tmp_path)
    with Dataset(paths[0], 'a') as ds:
        if fault == 'active_nan':
            ds['OUT_PREC'][0, 0, 0] = np.nan
        elif fault == 'unit':
            ds['OUT_PREC'].units = 'kg m-2 s-1'
        elif fault == 'aggregation':
            ds['OUT_PREC'].cell_methods = 'time: mean'
        else:
            ds['time'][1] = ds['time'][0]
    with pytest.raises(ValueError):
        analysis.mean_fields(paths, domain, '2000-02-28', '2000-03-01')


def test_real_figures_and_exported_statistics(tmp_path):
    discharge = np.array([[20.051584, 1.], [30., 2.], [40., 3.]], dtype=np.float32)
    domain, paths, flow = inputs(tmp_path, discharge)
    c = {'case': {'id': 'test', 'start': '2000-02-28', 'end': '2000-03-01'},
         'vic': {'domain': str(domain)}}
    state = {'preflight': {'stations': ['A', 'B']}, 'stages': {
        'vic': {'outputs': {'files': list(map(str, paths))}},
        'convolution': {'outputs': {'files': [str(flow)]}}}}
    work = tmp_path/'plots'; work.mkdir()
    result = analysis.generate(c, state, work)
    assert all(Path(p).stat().st_size > 0 for p in result['files'])
    hydrograph_svg = (work/'hydrograph_001.svg').read_text(encoding='utf-8')
    for text in ('Precipitation', 'Daily discharge', 'Total precipitation', 'Min ', 'Mean ', 'Peak '):
        assert text in hydrograph_svg
    fields_svg = (work/'mean_fields.svg').read_text(encoding='utf-8')
    for text in ('Mean daily air temperature', 'Mean of daily values', 'Longitude', 'Latitude'):
        assert text in fields_svg
    report = json.loads(Path(result['report']).read_text())
    assert report['fields']['OUT_PREC']['basin_area_weighted_mean'] == pytest.approx(9.6)
    assert [s['mean'] for s in report['streamflow']] == pytest.approx([2., discharge[:, 0].mean()])
    csv = pd.read_csv(work/'streamflow.csv', float_precision='round_trip')
    np.testing.assert_array_equal(csv[['A', 'B']].to_numpy(), discharge[:, ::-1].astype(float))
    rain = pd.read_csv(work/'precipitation.csv')
    assert rain['date'].tolist() == csv['date'].tolist()
    np.testing.assert_allclose(rain['precipitation_mm_day'], [2.4, 4.8, 21.6])
    assert report['precipitation']['area_basis'] == 'model_domain'
    assert report['precipitation']['units'] == 'mm/day'
    assert report['fields']['OUT_AIR_TEMP']['label'] == 'Daily mean air temperature (simulation-period mean)'
    assert csv['date'].tolist() == ['2000-02-28', '2000-02-29', '2000-03-01']
    with xr.open_dataset(work/'mean_fields.nc') as ds:
        assert ds.OUT_PREC.units == 'mm/day'
        assert np.isnan(ds.OUT_PREC.values[1, 1])
        assert ds.days == 3


def test_daily_rain_uses_station_area_and_routing_grid(tmp_path):
    from result_presentation import daily_precipitation

    domain, paths, _ = inputs(tmp_path)
    routed = tmp_path/'routed.nc'
    with xr.open_dataset(domain) as ds:
        subset = ds.load()
    subset['mask'].values[:] = [[0, 1], [1, 0]]
    subset['frac'].values[:] = [[0., .25], [.5, 0.]]
    subset.to_netcdf(routed)
    case = {'case': {'start': '2000-02-28', 'end': '2000-03-01'},
            'vic': {'domain': str(domain)},
            'rvic': {'domain': str(routed), 'domain_scope': 'subset'}}
    state = {'stages': {'vic': {'outputs': {'files': list(map(str, paths))}}}}
    rain, metadata = daily_precipitation(case, state)
    np.testing.assert_allclose(rain, [2.75, 5.5, 24.75])
    assert metadata['area_basis'] == 'station_upstream'
    assert metadata['domain'] == str(routed)
    assert rain.index.tolist() == list(pd.date_range('2000-02-28', '2000-03-01'))


def test_rain_axis_and_observation_gap_use_shared_dates():
    import matplotlib.pyplot as plt
    from result_presentation import OBSERVED_COLOR, SIMULATED_COLOR, hydrograph

    dates = pd.date_range('2000-01-01', periods=3)
    simulated = pd.Series([1., 3., 2.], index=dates)
    observed = pd.Series([1., np.nan, 3.], index=dates)
    precipitation = pd.Series([0., 1., 2.], index=dates)
    fig = hydrograph(simulated, 'Discharge', 'n = 2', precipitation=precipitation, observed=observed)
    try:
        rain, flow = fig.axes
        assert rain.get_shared_x_axes().joined(rain, flow)
        assert rain.get_ylim()[0] > rain.get_ylim()[1] == 0.
        assert [bar.get_height() for bar in rain.patches] == precipitation.tolist()
        assert [line.get_color() for line in flow.lines] == [OBSERVED_COLOR, SIMULATED_COLOR]
        assert np.isnan(flow.lines[0].get_ydata()[1])
    finally:
        plt.close(fig)


def test_analysis_reads_each_field_once(tmp_path, monkeypatch):
    from netCDF4 import Dataset
    domain, paths, _ = inputs(tmp_path)
    reads = {name: 0 for name in analysis.FIELDS}
    class Variable:
        def __init__(self, variable, name):
            self.variable, self.name = variable, name
        def __getattr__(self, name):
            return getattr(self.variable, name)
        def __getitem__(self, key):
            data = self.variable[key]
            if self.name in reads:
                reads[self.name] += data.size
            return data
    class Reader:
        def __init__(self, path):
            self.ds = Dataset(path)
            self.variables = {name: Variable(v, name) for name, v in self.ds.variables.items()}
        def __getattr__(self, name):
            return getattr(self.ds, name)
        def __enter__(self):
            return self
        def __exit__(self, *args):
            self.ds.close()
    monkeypatch.setattr(analysis.checks, 'Dataset', Reader)
    _, _, days = analysis.mean_fields(paths, domain, '2000-02-28', '2000-03-01')
    assert days == 3
    assert reads == {name: 12 for name in analysis.FIELDS}


@pytest.mark.parametrize('fault', ['gap', 'cross_file_overlap', 'masked', 'coordinates', 'calendar'])
def test_single_pass_analysis_preserves_validation(tmp_path, fault):
    from netCDF4 import Dataset
    domain, paths, _ = inputs(tmp_path)
    with Dataset(paths[0], 'a') as ds:
        if fault == 'gap':
            ds['time'].units = 'hours since 2000-02-28'
            ds['time'][:] = [0, 36]
        elif fault == 'cross_file_overlap':
            ds['time'][1] += 1
        elif fault == 'masked':
            ds['OUT_PREC'][0, 0, 0] = np.ma.masked
        elif fault == 'coordinates':
            ds['lat'][0] += .02
        else:
            ds['time'].calendar = '360_day'
    with pytest.raises(ValueError):
        analysis.mean_fields(paths, domain, '2000-02-28', '2000-03-01')


def test_configured_analysis_stage_and_retired_posthoc_command(tmp_path):
    import run_simulation as workflow
    domain, paths, flow = inputs(tmp_path)
    run = tmp_path/'run'; run.mkdir()
    c = {'case': {'id': 'test', 'start': '2000-02-28', 'end': '2000-03-01'},
         'vic': {'domain': str(domain)}}
    state = {'preflight': {'stations': ['A', 'B'], 'inputs': workflow.fingerprint([domain])},
             'stages': {}}
    for name, files in [('vic', paths), ('convolution', [flow])]:
        state['stages'][name] = {'status': 'complete', 'outputs': {'files': list(map(str, files))},
                                 'fingerprints': workflow.fingerprint(files)}
    for name, value in [('case', c), ('manifest', state), ('status', {'status': 'complete'})]:
        (run/(name+'.json')).write_text(json.dumps(value))
    before = {p: p.read_bytes() for p in run.iterdir()}
    obs = tmp_path/'obs.csv'
    obs.write_text('date,discharge_m3_s\n2000-02-28,1\n2000-02-29,\n2000-03-01,3\n')
    config = tmp_path/'evaluation.json'
    config.write_text(json.dumps({'schema_version': 1,
        'station': {'id': 'A', 'outlet': 'A', 'source': 'custom', 'observations': 'obs.csv',
                    'format': 'csv_date', 'units': 'm3/s', 'day_timezone': 'unknown'},
        'periods': [{'name': 'evaluation', 'start': '2000-02-28', 'end': '2000-03-01'}]}))
    out = tmp_path/'analysis'
    args = ['--run-dir', str(run), '--evaluation-config', str(config), '--output-dir', str(out)]
    result = subprocess.run([sys.executable, analysis.__file__, *args], capture_output=True, text=True)
    assert result.returncode != 0 and 'managed simulation' in result.stderr
    assert before == {p: p.read_bytes() for p in run.iterdir()}
    assert not out.exists()

    c['analysis'] = {'evaluation_config': str(config)}
    out.mkdir()
    outputs = workflow.stage_analysis(c, state, out)
    report = json.loads(Path(outputs['report']).read_text())
    period = report['evaluation']['periods']['evaluation']
    assert period['pairs'] == 2 and period['total_days'] == 3
    assert period['metrics']['nse']['value'] == pytest.approx(1)
    assert period['metrics']['pbias']['value'] == pytest.approx(0)
    assert report['evaluation']['time']['day_boundary_status'] == 'unverified'
    paired = pd.read_csv(report['evaluation']['paired_daily'])
    assert paired['evaluation_mask'].tolist() == [1, 0, 1]
    figure = out/'evaluation/evaluation_hydrograph.png'
    assert str(figure) in outputs['files'] and figure.stat().st_size > 0
