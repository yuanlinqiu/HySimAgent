"""Read-only result provenance, artifact boundaries and early input availability."""
from datetime import date, datetime, timedelta
import json
import hashlib
import importlib.util
import os
from pathlib import Path
import sys
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch

from run_configuration import configuration_view
from backend.workbench_readiness import _weather, _native_daily_header
from run_details import artifact, parameter_summary, report_summary, readiness, results
from backend.workflow import BasinWorkflow, fingerprint


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value), encoding='utf-8')


class RunDetailsTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name).resolve()
        self.run_id = 'a' * 32
        self.output = self.root / 'outputs' / ('wb_17042505_' + self.run_id[:12])
        self.task = self.output / 'tasks' / self.output.name
        self.model = self.task / 'stages' / 'simulation' / 'attempt' / 'run'
        self.analysis = self.model / 'stages' / 'analysis' / 'accepted'
        self.config = self.root / 'workflow.json'
        self.record_path = self.root / 'record.json'
        self.settings = dict(enabled=True, output_root=str(self.root / 'outputs'),
            vicglobal_regions={'1': 'africa'}, input_preparation={'sources': {}})
        write(self.config, self.settings)
        self.record = dict(id=self.run_id, status='completed', output_dir=str(self.output),
            task_dir=str(self.task), contract=dict(comid=17042505, period={'start':'2000-01-01','end':'2000-12-31'}))
        preparation = dict(output_dir=str(self.output/'inputs'), request=dict(
            task_id=self.output.name, basin={'comid': 17042505}, output_root=str(self.output/'tasks')))
        write(self.root/'input-prep.json', preparation)
        self.record.update(config=str(self.root/'input-prep.json'), config_hash=fingerprint(preparation))
        write(self.record_path, self.record)
        self.report = dict(stations=['outlet'], units='m3/s', start='2000-01-01', end='2000-01-04',
                          streamflow=[dict(station='outlet', mean=2, max=3)])
        write(self.analysis / 'report.json', self.report)
        (self.analysis / 'streamflow.csv').write_text('date,outlet\n2000-01-01,0\n2000-01-02,\n2000-01-03,nan\n2000-01-04,3\n')
        (self.analysis / 'hydrograph_001.png').write_bytes(b'fixture-image')
        self.files = [str(self.analysis / name) for name in ('report.json','streamflow.csv','hydrograph_001.png')]
        self.manifest = dict(stages={'analysis':dict(status='complete',outputs=dict(report=self.files[0],files=self.files))})
        write(self.model / 'manifest.json', self.manifest)
        write(self.model / 'status.json', dict(status='complete', report=self.files[0]))
        write(self.task / 'state.json',dict(status='complete', stages={'simulation':dict(status='complete',outputs={'status':str(self.model / 'status.json')})}))
        self.job = dict(comid=17042505,result={'report':{'station':{'id':'point_x'}, 'geographic_bounds':[35.51,9.12,35.56,9.17]}})
        self.draft = {'period': {'start':'2000-01-01','end':'2000-12-31'}}
        self.app = SimpleNamespace(workflow=SimpleNamespace(config_path=self.config, record_path=lambda key:self.record_path),
            chat=SimpleNamespace(job=lambda key:self.job, configuration=lambda key:{'configuration':self.draft}, runs=lambda key:[]))

    def tearDown(self):
        self.tmp.cleanup()

    def native_result(self):
        workflow = BasinWorkflow(None, self.root/'cli', self.config)
        self.record.update(key='result-plan', settings_hash=fingerprint(self.settings))
        write(self.record_path, self.record)
        with patch.object(workflow, 'record_path', return_value=self.record_path):
            return workflow.result(self.run_id)

    def accept_configuration(self, source, run, stages):
        from engine import fingerprints
        records = {}
        for name, (mode, roles) in stages.items():
            files = {role: [dict(path=path, fingerprint=fp) for path, fp in fingerprints(paths, full=True).items()]
                     for role, paths in roles.items()}
            records[name] = dict(mode=mode, files=files)
        receipt = run / 'configuration_evidence.json'
        write(receipt, dict(schema_version=1, simulation_run=str(run), stages=records))
        state_path = self.task / 'state.json'
        state = json.loads(state_path.read_text())
        stage = state['stages'].setdefault(source, {'status': 'complete', 'outputs': {}})
        if source == 'simulation':
            stage['outputs']['run_dir'] = str(run)
        stage['outputs'].update(configuration_evidence=str(receipt),
                                configuration_evidence_sha256=hashlib.sha256(receipt.read_bytes()).hexdigest())
        stage['artifacts'] = fingerprints([receipt], metadata_only=True)
        write(state_path, state)

    def test_run_configuration_reads_accepted_vic_options_and_rejects_changed_bytes(self):
        global_file = self.model / 'global.txt'
        global_file.write_text('MODEL_STEPS_PER_DAY 4\nOUTVAR OUT_RUNOFF\nOUTVAR OUT_BASEFLOW\n'
                               'INIT_STATE /private/states/start.nc\nRESULT_DIR /private/path\n')
        external = self.root / 'private' / 'fluxes.2000.nc'
        file_list = self.model / 'vic_files.json'
        flux = self.model / 'fluxes.2001.nc'
        write(file_list, [str(external), str(flux)])
        self.accept_configuration('simulation', self.model, {
            'vic': ('executed', {'vic_global': [global_file]}),
            'convolution': ('executed', {'vic_file_list': [file_list]}),
        })
        view = configuration_view(self.app, self.run_id, 'vic')['sources']['simulation']
        self.assertEqual((view['status'], view['mode']), ('recorded', 'executed'))
        row, = view['files']
        self.assertEqual((row['path'], row['external']), (str(global_file.relative_to(self.task)), False))
        detail = configuration_view(self.app, self.run_id, 'vic', row['file_id'])
        self.assertEqual(detail['settings'], {'MODEL_STEPS_PER_DAY': ['4'], 'OUTVAR': ['OUT_RUNOFF', 'OUT_BASEFLOW'],
                                              'INIT_STATE': [{'path': 'start.nc', 'external': True}]})
        registered, = configuration_view(self.app, self.run_id, 'convolution')['sources']['simulation']['files']
        files = configuration_view(self.app, self.run_id, 'convolution', registered['file_id'])
        self.assertEqual(files['settings'], [
            {'path': external.name, 'external': True}, {'path': str(flux.relative_to(self.task)), 'external': False}])
        for path, original, replacement in ((global_file, b'DAY 4', b'DAY 8'),
                                            (self.model / 'configuration_evidence.json', b'executed', b'rejected')):
            with self.subTest(path=path.name):
                data, stamp = path.read_bytes(), path.stat()
                self.assertIn(original, data)
                path.write_bytes(data.replace(original, replacement))
                os.utime(path, ns=(stamp.st_atime_ns, stamp.st_mtime_ns))
                with self.assertRaisesRegex(ValueError, 'fingerprint'):
                    configuration_view(self.app, self.run_id, 'vic', row['file_id'])
                path.write_bytes(data)
                os.utime(path, ns=(stamp.st_atime_ns, stamp.st_mtime_ns))
        global_file.unlink()
        row, = configuration_view(self.app, self.run_id, 'vic')['sources']['simulation']['files']
        self.assertEqual(row['availability'], 'missing')
        self.assertNotIn('file_id', row)

    def test_run_configuration_historic_run_does_not_adopt_unregistered_evidence(self):
        write(self.model / 'configuration_evidence.json', {'schema_version': 1, 'stages': {}})
        sources = configuration_view(self.app, self.run_id, 'forcing')['sources']
        self.assertEqual(sources['simulation']['status'], 'unrecorded')
        self.assertEqual(sources['forcing']['status'], 'not_accepted')

    def test_run_configuration_distinguishes_generated_and_reused_forcing(self):
        work = self.task / 'stages/forcing/attempt/work'
        work.mkdir(parents=True)
        metsim = work / 'metsim_2000.ini'
        metsim.write_text('[source]\nname=mswep_mswx\n[time]\nstart_year=2000\nend_year=2000\n')
        external = self.root / 'forcing.2000.nc'
        external.write_bytes(b'forcing')
        self.accept_configuration('forcing', work, {
            'forcing': ('generated', {'metsim_configuration': [metsim], 'forcing_files': [external]})})
        self.accept_configuration('simulation', self.model, {
            'forcing': ('reused', {'forcing_files': [external]})})
        view = configuration_view(self.app, self.run_id, 'forcing')['sources']
        self.assertEqual((view['forcing']['mode'], view['simulation']['mode']), ('generated', 'reused'))
        row, = view['simulation']['files']
        self.assertTrue(row['external'])
        self.assertEqual(row['path'], external.name)
        self.assertNotIn('file_id', row)
        ini = next(r for r in view['forcing']['files'] if r['role'] == 'metsim_configuration')
        detail = configuration_view(self.app, self.run_id, 'forcing', ini['file_id'])
        self.assertEqual(detail['settings'], {'source': {'name': 'mswep_mswx'},
                                              'time': {'start_year': '2000', 'end_year': '2000'}})

    def accept_report(self, purpose, report, **outputs):
        from engine import fingerprints
        self.record['contract'].update(purpose=purpose, period={'start': '2000-01-01', 'end': '2000-01-04'})
        write(self.record_path, self.record)
        path = self.analysis / 'report.json'
        write(path, report)
        stage = dict(status='complete', outputs=dict(outputs, report=str(path)),
                     artifacts=fingerprints([path], full=True))
        kind = 'calibration' if purpose == 'calibration' else 'simulation'
        write(self.task/'state.json', dict(status='complete', stages={kind: stage}))
        return path

    def test_chat_report_uses_only_accepted_report_and_rejects_changed_bytes(self):
        report = dict(self.report, days=4, sources={'vic': ['/private/source.nc']},
                      fields={'OUT_RUNOFF': {'units': 'mm/day', 'basin_area_weighted_mean': .25}})
        path = self.accept_report('engineering', report)
        view = report_summary(self.app, self.run_id)
        self.assertEqual(view['streamflow'][0]['mean'], 2)
        self.assertEqual(view['fields'], report['fields'])
        self.assertNotIn('/private', json.dumps(view))
        state_path = self.task/'state.json'
        state = json.loads(state_path.read_text())
        state['stages']['simulation']['report'] = str(self.analysis / 'another-report.json')
        write(state_path, state)
        with self.assertRaisesRegex(ValueError, 'fingerprint'):
            report_summary(self.app, self.run_id)
        state['stages']['simulation']['report'] = str(path)
        write(state_path, state)
        stamp = path.stat()
        path.write_bytes(path.read_bytes().replace(b'"mean": 2', b'"mean": 8'))
        os.utime(path, ns=(stamp.st_atime_ns, stamp.st_mtime_ns))
        with self.assertRaisesRegex(ValueError, 'fingerprint'):
            report_summary(self.app, self.run_id)

    def test_chat_calibration_summary_keeps_separate_periods_and_checks_best_run(self):
        periods = {p: dict(pairs=i, metrics={'kge': .25}) for p, i in [('calibration', 3), ('validation', 1)]}
        report = dict(status='passed', periods=periods, simulation_run='exact-run', validation_used_for_selection=False)
        self.accept_report('calibration', report, outcome='calibration', best_simulation='exact-run')
        self.assertEqual(report_summary(self.app, self.run_id)['periods'], periods)
        self.accept_report('calibration', report, outcome='calibration', best_simulation='other-run')
        with self.assertRaisesRegex(ValueError, 'best-parameter rerun'):
            report_summary(self.app, self.run_id)

    def parameter_stage(self, *, full):
        from engine import fingerprints
        from netCDF4 import Dataset
        paths = {role: self.task / 'stages' / 'parameters' / (role + '.nc') for role in ('domain', 'parameters')}
        paths['domain'].parent.mkdir(parents=True)
        for role, path in paths.items():
            with Dataset(path, 'w') as ds:
                for dim, values in [('lat', [32., 33.]), ('lon', [105., 106., 107.])]:
                    ds.createDimension(dim, len(values))
                    ds.createVariable(dim, 'f8', (dim,))[:] = values
                if role == 'domain':
                    ds.createVariable('mask', 'i4', ('lon', 'lat'))[:] = [[1, 1], [0, 0], [1, 0]]
                else:
                    ds.createVariable('run_cell', 'i4', ('lat', 'lon'))[:] = [[1, 0, 1], [1, 0, 0]]
                    ds.createDimension('nlayer', 2)
                    ds.createVariable('nlayer', 'i4', ('nlayer',))[:] = [1, 2]
                    var = ds.createVariable('depth', 'f4', ('lon', 'nlayer', 'lat'), fill_value=-999.)
                    var.units = 'm'
                    var[:, 0, :] = [[1, 3], [900, 900], [float('nan'), 900]]
                    var[:, 1, :] = [[-999, -999], [900, 900], [-999, 900]]
        stage = dict(status='complete', outputs={k: str(v) for k, v in paths.items()},
                     artifacts=fingerprints(paths.values(), full=full, metadata_only=not full))
        write(self.task / 'state.json', dict(stages={'parameters': stage}))
        return paths, stage

    def test_parameter_summary_preserves_layers_and_excludes_inactive_and_missing_cells(self):
        self.parameter_stage(full=False)
        result = parameter_summary(self.app, self.run_id, 'depth')
        self.assertEqual((result['run_id'], result['units'], result['active_cells'], result['grid_cells']),
                         (self.run_id, 'm', 3, 6))
        self.assertEqual(result['coordinates'], {'nlayer': [1, 2]})
        self.assertEqual(result['layers'], [
            dict(indices={'nlayer': 0}, valid_count=2, missing_count=1, minimum=1., median=2., maximum=3., mean=2.),
            dict(indices={'nlayer': 1}, valid_count=0, missing_count=3, minimum=None, median=None, maximum=None, mean=None)])
        self.assertEqual(result['artifacts']['parameters']['path'], 'stages/parameters/parameters.nc')
        json.dumps(result, allow_nan=False)
        with self.assertRaisesRegex(ValueError, 'does not contain infilt'):
            parameter_summary(self.app, self.run_id, 'infilt')
        self.record['contract']['purpose'] = 'calibration'
        write(self.record_path, self.record)
        with self.assertRaisesRegex(ValueError, 'best parameters'):
            parameter_summary(self.app, self.run_id, 'depth')

    def test_parameter_summary_checks_accepted_hash_even_when_metadata_matches(self):
        from netCDF4 import Dataset
        paths, stage = self.parameter_stage(full=True)
        path = paths['parameters']
        original = path.stat()
        with Dataset(path, 'a') as ds:
            ds['depth'][0, 0, 0] = 8.
        os.utime(path, ns=(original.st_atime_ns, original.st_mtime_ns))
        self.assertEqual(path.stat().st_size, original.st_size)
        with self.assertRaisesRegex(ValueError, 'fingerprint'):
            parameter_summary(self.app, self.run_id, 'depth')
        del stage['artifacts'][str(path)]
        write(self.task / 'state.json', dict(stages={'parameters': stage}))
        with self.assertRaisesRegex(ValueError, 'registered'):
            parameter_summary(self.app, self.run_id, 'depth')

    def test_parameter_summary_requires_matching_domain(self):
        from engine import fingerprints
        from netCDF4 import Dataset
        paths, stage = self.parameter_stage(full=False)
        with Dataset(paths['domain'], 'a') as ds:
            ds['mask'][1, 0] = 1
        stage['artifacts'] = fingerprints(paths.values(), metadata_only=True)
        write(self.task / 'state.json', dict(stages={'parameters': stage}))
        with self.assertRaisesRegex(ValueError, 'active-cell'):
            parameter_summary(self.app, self.run_id, 'depth')

    def test_exact_report_and_series_preserve_zero_and_missing(self):
        value = results(self.app, self.run_id)
        self.assertEqual(value['total_rows'],4)
        self.assertEqual([r['discharge_m3_s'] for r in value['series']], [0,None,None,3])
        self.assertEqual(value['missing_rows'],2)
        identity = next(x['id'] for x in value['files'] if x['kind']=='csv')
        path,mime,name = artifact(self.app,self.run_id,identity)
        self.assertEqual(name,'streamflow.csv')
        self.assertEqual(path.read_text().count('\n'),5)
        self.assertTrue(mime.startswith('text/csv'))
        # Unreferenced newer attempts never replace the producer-selected analysis.
        write(self.model / 'stages/analysis/newest/report.json', dict(self.report,units='bogus'))
        self.assertEqual(results(self.app,self.run_id)['total_rows'],4)

    def evaluated_result(self):
        folder = self.analysis / 'evaluation'
        folder.mkdir()
        paired = folder / 'paired_daily.csv'
        paired.write_text('date,Q_sim_m3_s,Q_obs_m3_s,evaluation_mask\n'
                          '2000-01-01,0,0,1\n2000-01-02,,1,0\n2000-01-03,nan,,0\n2000-01-04,3,2,1\n')
        score = lambda value: dict(status='available', value=value)
        evaluation = dict(schema_version=1, status='complete', station=dict(id='example', outlet='outlet', source='custom'),
            observation_source='/private/observations/source.csv', paired_daily=str(paired), files=[str(paired)],
            periods={'evaluation': dict(start='2000-01-01', end='2000-01-04', total_days=4, pairs=2,
                valid_fraction=.5, status='scored', metrics=dict(nse=score(.5), kge_2009=score(.4), pbias=score(50.))),
                'validation': dict(start='2000-01-01', end='2000-01-01', total_days=1, pairs=1,
                    valid_fraction=1., status='unavailable', metrics=dict(nse=dict(status='unavailable', value=None, reason='不足两个有效配对日')))} )
        self.report['evaluation'] = evaluation
        write(self.analysis/'report.json', self.report)
        self.files.append(str(paired))
        write(self.model/'manifest.json', self.manifest)
        return evaluation, paired

    def test_full_daily_series_carries_precipitation_past_previous_preview_cap(self):
        first = date(2000, 1, 1)
        days = [(first + timedelta(days=i)).isoformat() for i in range(5478)]
        flow = self.analysis/'streamflow.csv'
        rain = self.analysis/'precipitation.csv'
        flow.write_text('date,outlet\n' + ''.join(f'{day},2.3\n' for day in days))
        rain.write_text('date,precipitation_mm_day\n' + ''.join(f'{day},0.5\n' for day in days))
        self.report.update(start=days[0], end=days[-1], precipitation=dict(
            file=str(rain), units='mm/day', area_basis='station_upstream'))
        self.files.append(str(rain))
        write(self.analysis/'report.json', self.report)
        write(self.model/'manifest.json', self.manifest)
        value = results(self.app, self.run_id)
        self.assertEqual(len(value['series']), len(days))
        self.assertEqual(value['series'][-1]['date'], days[-1])
        self.assertEqual(value['series'][-1]['precipitation_mm_day'], .5)
        self.assertEqual(value['precipitation']['area_basis'], 'station_upstream')
        self.assertFalse(value['truncated'])
        rain.write_text(rain.read_text().replace(days[0], '1900-01-01', 1))
        with self.assertRaisesRegex(ValueError, 'Precipitation and discharge dates'):
            results(self.app, self.run_id)

    def test_historical_figure_manifest_is_bound_to_the_exact_simulation(self):
        directory = self.output/'result_figures'
        directory.mkdir()
        rain = directory/'precipitation.csv'
        rain.write_text('date,precipitation_mm_day\n2000-01-01,1\n2000-01-02,0\n2000-01-03,4\n2000-01-04,2\n')
        figure = directory/'hydrograph_001.png'
        figure.write_bytes(b'new-figure')
        companion = dict(self.report, precipitation=dict(file=str(rain), units='mm/day', area_basis='model_domain'))
        report = directory/'report.json'
        write(report, companion)
        files = [str(p) for p in (report, rain, figure)]
        checks = {str(p):dict(size=p.stat().st_size, mtime_ns=p.stat().st_mtime_ns,
                  sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in (report, rain, figure)}
        manifest = dict(status='complete', run_dir=str(self.model), fingerprints=checks,
                        outputs=dict(report=str(report), files=files))
        write(directory/'manifest.json', manifest)
        result = results(self.app, self.run_id)
        self.assertEqual([r['precipitation_mm_day'] for r in result['series']], [1, 0, 4, 2])
        replacement, = [f for f in result['files'] if f['name']=='hydrograph_001.png']
        self.assertEqual(artifact(self.app, self.run_id, replacement['id'])[0], figure)
        manifest['run_dir'] = str(self.model.with_name('other_run'))
        write(directory/'manifest.json', manifest)
        with self.assertRaisesRegex(ValueError, 'additional plots directory does not match the accepted simulation'):
            results(self.app, self.run_id)

    def test_evaluation_shows_paired_observations_coverage_metrics_and_reasons_without_source_paths(self):
        _, paired = self.evaluated_result()
        self.record['contract']['purpose'] = 'evaluation'
        write(self.record_path, self.record)
        value = results(self.app, self.run_id)
        self.assertEqual([row['observed_m3_s'] for row in value['series']], [0, 1, None, 2])
        self.assertIn({'label': 'Purpose', 'value': 'Evaluation'}, value['summary'])
        periods = value['evaluation']['periods']
        self.assertEqual((periods[0]['pairs'], periods[0]['coverage']), (2, '50.0%'))
        self.assertEqual([item['value'] for item in periods[0]['metrics']], ['0.5000', '0.4000', '50.0000%'])
        self.assertIn('不足两个', periods[1]['metrics'][0]['reason'])
        self.assertIn('Positive PBIAS means overestimation', value['evaluation']['bias_note'])
        self.assertNotIn('/private/', json.dumps(value))
        self.assertNotIn(str(paired), json.dumps(value))
        identity = next(item['id'] for item in value['files'] if item['name'] == paired.name)
        self.assertEqual(artifact(self.app, self.run_id, identity)[0], paired)

    def test_evaluation_reads_exact_round_trip_discharge_in_web_and_cli(self):
        _, paired = self.evaluated_result()
        streamflow = self.analysis/'streamflow.csv'
        formatted = format(20.051584243774414, '.17g')
        streamflow.write_text(streamflow.read_text().replace('2000-01-04,3', f'2000-01-04,{formatted}'))
        paired.write_text(paired.read_text().replace('2000-01-04,3,2', f'2000-01-04,{formatted},2'))
        row = results(self.app, self.run_id)['series'][-1]
        self.assertEqual(row['discharge_m3_s'], 20.051584243774414)
        self.assertEqual(row['observed_m3_s'], 2)
        self.assertEqual(self.native_result()['acceptance_status'], 'accepted')

    def test_evaluation_requires_manifest_registration_for_all_products_before_reading(self):
        evaluation, paired = self.evaluated_result()
        self.files.remove(str(paired))
        write(self.model/'manifest.json', self.manifest)
        with self.assertRaisesRegex(ValueError, 'manifest does not list'):
            results(self.app, self.run_id)
        self.files.append(str(paired))
        write(self.model/'manifest.json', self.manifest)
        evaluation['paired_daily'] = str(self.root/'private-observations.csv')
        write(self.analysis/'report.json', self.report)
        with self.assertRaisesRegex(ValueError, 'manifest does not list'):
            results(self.app, self.run_id)

    def test_evaluation_directory_allowance_does_not_open_other_attempts_or_symlinks(self):
        evaluation, paired = self.evaluated_result()
        elsewhere = self.analysis/'arbitrary/paired_daily.csv'
        elsewhere.parent.mkdir()
        paired.rename(elsewhere)
        evaluation['files'] = [str(elsewhere)]
        evaluation['paired_daily'] = str(elsewhere)
        self.files[-1] = str(elsewhere)
        write(self.analysis/'report.json', self.report)
        write(self.model/'manifest.json', self.manifest)
        with self.assertRaisesRegex(ValueError, 'different run directory'):
            results(self.app, self.run_id)
        elsewhere.rename(paired)
        paired.rename(paired.with_suffix('.original'))
        paired.symlink_to(paired.with_suffix('.original'))
        evaluation.update(files=[str(paired)], paired_daily=str(paired))
        self.files[-1] = str(paired)
        write(self.analysis/'report.json', self.report)
        write(self.model/'manifest.json', self.manifest)
        with self.assertRaisesRegex(ValueError, 'path'):
            results(self.app, self.run_id)

    def test_evaluation_rejects_another_outlet_and_changed_or_duplicate_paired_values(self):
        evaluation, paired = self.evaluated_result()
        evaluation['station']['outlet'] = 'another'
        write(self.analysis/'report.json', self.report)
        with self.assertRaisesRegex(ValueError, 'outlet'):
            results(self.app, self.run_id)
        evaluation['station']['outlet'] = 'outlet'
        write(self.analysis/'report.json', self.report)
        content = paired.read_text()
        self.assertEqual(self.native_result()['acceptance_status'], 'accepted')
        paired.write_text(content.replace('2000-01-04,3,2', '2000-01-04,4,2'))
        with self.assertRaisesRegex(ValueError, 'Simulated values'):
            results(self.app, self.run_id)
        evidence = self.native_result()
        self.assertEqual(evidence['acceptance_status'], 'blocked')
        self.assertIn('Simulated values', evidence['acceptance_error'])
        paired.write_text(content + '2000-01-04,3,2,1\n')
        with self.assertRaisesRegex(ValueError, 'Dates'):
            results(self.app, self.run_id)

    def test_evaluation_rejects_missing_calendar_rows_instead_of_inventing_missing_observations(self):
        _, paired = self.evaluated_result()
        paired.write_text('date,Q_sim_m3_s,Q_obs_m3_s\n2000-01-04,3,2\n')
        with self.assertRaisesRegex(ValueError, 'all simulation dates'):
            results(self.app, self.run_id)

    def test_evaluation_displays_only_requested_metrics_including_error_units(self):
        evaluation, _ = self.evaluated_result()
        evaluation['periods'] = {'evaluation': dict(start='2000-01-01', end='2000-01-04', total_days=4,
            pairs=2, valid_fraction=.5, metrics={'rmse': dict(status='scored', value=.8),
                                               'mae': dict(status='scored', value=.5)})}
        write(self.analysis/'report.json', self.report)
        value = results(self.app, self.run_id)['evaluation']
        self.assertEqual([column['label'] for column in value['columns']], ['RMSE (m³/s)', 'MAE (m³/s)'])
        self.assertEqual([metric['value'] for metric in value['periods'][0]['metrics']], ['0.8000', '0.5000'])
        self.assertNotIn('PBIAS', value['bias_note'])

    def test_registered_evaluation_svg_is_downloadable_without_inline_document_execution(self):
        evaluation, _ = self.evaluated_result()
        vector = self.analysis/'evaluation/hydrograph.svg'
        vector.write_text('<svg xmlns="http://www.w3.org/2000/svg"></svg>')
        evaluation['files'].append(str(vector))
        self.files.append(str(vector))
        write(self.analysis/'report.json', self.report)
        write(self.model/'manifest.json', self.manifest)
        value = results(self.app, self.run_id)
        identity = next(item['id'] for item in value['files'] if item['name'] == vector.name)
        self.assertEqual(artifact(self.app, self.run_id, identity), (vector, 'application/octet-stream', vector.name))

    @unittest.skipUnless(importlib.util.find_spec('pandas'), 'Real evaluator integration needs a model environment with pandas')
    def test_real_evaluator_products_feed_the_bounded_frontend_without_observation_paths(self):
        import pandas as pd
        workflow_scripts = str(Path(__file__).resolve().parents[2]/'scripts/workflow')
        with patch.object(sys, 'path', [workflow_scripts, *sys.path]):
            import flow_evaluation
        observations = self.root/'station-observations.csv'
        observations.write_text('date,discharge_m3_s\n2000-01-01,0\n2000-01-02,\n2000-01-03,2\n2000-01-04,3\n')
        config = dict(schema_version=1, station=dict(id='point_x', outlet='outlet', source='custom',
            observations=str(observations), format='csv_date', units='m3/s', day_timezone='unknown'),
            periods=[dict(name='evaluation', start='2000-01-01', end='2000-01-04')])
        flow = pd.DataFrame({'outlet': [0., 1., 2., 3.]}, index=pd.date_range('2000-01-01', periods=4, name='date'))
        with patch.object(flow_evaluation, '_plots', return_value=[]):
            evaluation = flow_evaluation.generate_evaluation(flow, config, self.analysis/'evaluation')
        flow.to_csv(self.analysis/'streamflow.csv')
        self.report['evaluation'] = evaluation
        write(self.analysis/'report.json', self.report)
        self.files.extend(evaluation['files'])
        write(self.model/'manifest.json', self.manifest)
        value = results(self.app, self.run_id)
        self.assertEqual(value['evaluation']['periods'][0]['coverage'], '75.0%')
        self.assertEqual([metric['value'] for metric in value['evaluation']['periods'][0]['metrics'][:3]],
                         ['1.0000', '1.0000', '0.0000%'])
        self.assertEqual([column['key'] for column in value['evaluation']['columns']],
                         ['nse', 'kge_2009', 'pbias', 'rmse', 'mae', 'log_nse'])
        self.assertEqual([row['observed_m3_s'] for row in value['series']], [0., None, 2., 3.])
        self.assertIn('day boundary has not been verified', value['evaluation']['time_note'])
        self.assertNotIn(str(observations), json.dumps(value))

    def test_changing_output_registration_keeps_bound_historic_results_readable(self):
        value = results(self.app, self.run_id)
        csv_id = next(item['id'] for item in value['files'] if item['kind'] == 'csv')
        self.settings['output_root'] = str(self.root/'new-outputs')
        write(self.config, self.settings)
        self.assertEqual(results(self.app, self.run_id)['total_rows'], 4)
        self.assertEqual(artifact(self.app, self.run_id, csv_id)[0], self.analysis/'streamflow.csv')

    def test_historic_root_requires_original_config_hash_and_exact_binding(self):
        self.settings['output_root'] = str(self.root/'new-outputs')
        write(self.config, self.settings)
        original = json.loads((self.root/'input-prep.json').read_text())
        changed = dict(original, output_dir=str(self.root/'elsewhere'/self.output.name/'inputs'))
        write(self.root/'input-prep.json', changed)
        with self.assertRaisesRegex(ValueError, 'preparation settings have changed'):
            results(self.app, self.run_id)
        write(self.root/'input-prep.json', original)
        copied = self.root/'copied-input.json'
        write(copied, original)
        self.record['config'] = str(copied)
        write(self.record_path, self.record)
        with self.assertRaisesRegex(ValueError, 'path differs from the original plan'):
            results(self.app, self.run_id)
        self.record['config'] = str(self.root/'input-prep.json')
        self.record['output_dir'] = str(self.root/'elsewhere'/self.output.name)
        write(self.record_path, self.record)
        with self.assertRaisesRegex(ValueError, 'path differs from the original plan'):
            results(self.app, self.run_id)

    def test_historic_output_parent_cannot_be_replaced_with_symlink(self):
        self.settings['output_root'] = str(self.root/'new-outputs')
        write(self.config, self.settings)
        original_parent = self.output.parent
        moved = self.root/'moved-outputs'
        original_parent.rename(moved)
        original_parent.symlink_to(moved, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, 'path'):
            results(self.app, self.run_id)

    def test_result_paths_cannot_escape_or_follow_symlinks(self):
        outside = self.root/'secret.csv'; outside.write_text('secret')
        self.manifest['stages']['analysis']['outputs']['files'].append(str(outside))
        write(self.model/'manifest.json',self.manifest)
        with self.assertRaisesRegex(ValueError,'path'):
            results(self.app,self.run_id)
        self.manifest['stages']['analysis']['outputs']['files'].pop()
        link = self.analysis/'linked.csv'; link.symlink_to(outside)
        self.manifest['stages']['analysis']['outputs']['files'].append(str(link))
        write(self.model/'manifest.json',self.manifest)
        with self.assertRaisesRegex(ValueError,'path'):
            results(self.app,self.run_id)

    def test_cleared_incomplete_mismatched_and_bad_artifacts_rejected(self):
        self.record['status']='cleared'; write(self.record_path,self.record)
        with self.assertRaisesRegex(ValueError,'cleared'): results(self.app,self.run_id)
        self.record['status']='running'; write(self.record_path,self.record)
        self.assertEqual(results(self.app,self.run_id)['files'],[])
        self.record['status']='completed'; write(self.record_path,self.record)
        self.report['stations']=['different'];write(self.analysis/'report.json',self.report)
        with self.assertRaisesRegex(ValueError,'station'): results(self.app,self.run_id)
        with self.assertRaisesRegex(ValueError,'result file ID'): artifact(self.app,self.run_id,'../../secret')

    def calibrated_result(self):
        calibration = self.task / 'stages/calibration/work'
        full = calibration / 'best/full_000001'
        acceptance = dict(status='passed', validation_used_for_selection=False,
            simulation_run=str(self.model), full_trial=str(full),
            periods={'calibration': {'pairs': 3, 'metrics': {'kge': .75, 'nse': .6, 'volume_bias_percent': 12.5}}},
            full_products={'analysis': {p: hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in self.files}})
        report = calibration / 'independent_acceptance.json'
        write(report, acceptance)
        write(calibration/'best/manifest.json', dict(status='verified', full_trial=str(full),
            acceptance_sha256=hashlib.sha256(report.read_bytes()).hexdigest()))
        self.record['contract']['purpose'] = 'calibration'
        write(self.record_path, self.record)
        write(self.task/'state.json', dict(status='complete', stages={'calibration': dict(status='complete',
            outputs=dict(run_dir=str(calibration), report=str(report), best_simulation=str(self.model)))}))
        return acceptance, report

    def test_calibration_results_follow_verified_best_rerun_and_detect_changed_products(self):
        self.calibrated_result()
        value = results(self.app, self.run_id)
        self.assertIn({'label': 'Purpose', 'value': 'Calibration'}, value['summary'])
        self.assertIn({'label': 'Calibration KGE', 'value': '0.7500'}, value['summary'])
        self.assertIn({'label': 'Calibration PBIAS (positive means overestimation)', 'value': '12.5000%'}, value['summary'])
        self.assertTrue(any(f['name'] == 'independent_acceptance.json' for f in value['files']))
        accepted = self.native_result()
        self.assertEqual(accepted['acceptance_status'], 'accepted')
        self.assertEqual(accepted['evidence']['analysis_report'], str(self.analysis/'report.json'))
        (self.analysis/'streamflow.csv').write_text('date,outlet\n2000-01-01,999\n')
        with self.assertRaisesRegex(ValueError, 'fingerprint'):
            results(self.app, self.run_id)
        refused = self.native_result()
        self.assertEqual(refused['numerical_run_status'], 'completed')
        self.assertEqual(refused['acceptance_status'], 'blocked')
        self.assertIn('fingerprint', refused['acceptance_error'])
        self.assertNotIn('analysis_report', refused['evidence'])

    def test_calibration_archive_links_stay_inside_the_exact_run(self):
        self.calibrated_result()
        config = self.model/'global.txt'
        config.write_text('BASEFLOW ARNO\n')
        self.accept_configuration('calibration', self.model, {'vic': ('executed', {'vic_global': [config]})})
        archived = self.output/'archive/model'
        archived.parent.mkdir(parents=True)
        self.model.rename(archived)
        self.model.symlink_to(archived, target_is_directory=True)
        # Archived copies retain their content hashes but acquire new timestamps.
        for name in ('global.txt', 'configuration_evidence.json'):
            os.utime(archived/name, ns=(0, 0))
        self.assertEqual(results(self.app, self.run_id)['total_rows'], 4)
        row, = configuration_view(self.app, self.run_id, 'vic')['sources']['calibration']['files']
        self.assertEqual(row['path'], str(config.relative_to(self.task)))
        detail = configuration_view(self.app, self.run_id, 'vic', row['file_id'])
        self.assertEqual(detail['settings'], {'BASEFLOW': ['ARNO']})
        self.model.unlink()
        outside = self.root/'outside'
        archived.rename(outside)
        self.model.symlink_to(outside, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, 'path'):
            results(self.app, self.run_id)
        with self.assertRaisesRegex(ValueError, 'path'):
            configuration_view(self.app, self.run_id, 'vic', row['file_id'])

    def test_readiness_bounds_reject_single_column_not_small_area(self):
        value=readiness(self.app,'job')
        grid=next(x for x in value['items'] if x['label']=='Model grid')
        self.assertEqual(grid['status'],'blocked')
        self.job['result']['report']['geographic_bounds']=[35.49,9.12,35.56,9.17]
        grid=next(x for x in readiness(self.app,'job')['items'] if x['label']=='Model grid')
        self.assertEqual(grid['status'],'unknown')
        self.assertIn('valid cells',grid['detail'])

    def test_readiness_period_override_is_validated_without_saving(self):
        value=readiness(self.app,'job',{'start':'2001-01-01','end':'2001-12-31'})
        self.assertEqual(value['period']['start'],'2001-01-01')
        self.assertEqual(self.draft['period']['start'],'2000-01-01')
        for period in ({'start':'invalid','end':'2001-12-31'}, {'start':'2001-01-01','end':'2001-01-01'}, {'start':'2000-01-01','end':'2010-01-01'}):
            with self.assertRaises(ValueError):readiness(self.app,'job',period)

    def test_readiness_rejects_retired_evaluation_purpose_for_saved_and_preview_config(self):
        self.draft.update(purpose='evaluation', evaluation={'config': '/registered/evaluation.json'})
        with self.assertRaisesRegex(ValueError, 'Select a trial run or calibration'):
            readiness(self.app, 'job')
        with self.assertRaisesRegex(ValueError, 'Select a trial run or calibration'):
            readiness(self.app, 'job', self.draft['period'], purpose='evaluation')

    def test_readiness_reports_the_complete_model_grid_instead_of_the_station_subset(self):
        self.job['result']['report']['geographic_bounds'] = [35.49, 9.12, 35.56, 9.17]
        wrapper = self.task/'stages/routing/work/manifest.json'
        parent = self.task/'stages/routing/work/parent/manifest.json'
        station = self.task/'stages/routing/work/station/manifest.json'
        write(wrapper, dict(handoff=dict(model_routing_manifest=str(parent), routing_manifest=str(station))))
        write(parent, dict(domain=dict(active_cells=12)))
        write(station, dict(domain=dict(active_cells=9)))
        write(self.task/'state.json', dict(stages=dict(routing=dict(status='complete', manifest=str(wrapper)))))
        self.app.chat.runs = lambda key: [self.run_id]
        grid = next(x for x in readiness(self.app, 'job')['items'] if x['label']=='Model grid')
        self.assertEqual(grid['status'], 'ready')
        self.assertIn('12 active grid cells', grid['detail'])
        self.job['result']['report']['station_geographic_bounds'] = [35.51, 9.12, 35.56, 9.17]
        grid = next(x for x in readiness(self.app, 'job')['items'] if x['label'] == 'Model grid')
        self.assertEqual(grid['status'], 'blocked')

    def test_larger_model_domain_does_not_hide_the_station_kernel_width_requirement(self):
        report = self.job['result']['report']
        report.update(scope='merit_unit_upstream', geographic_bounds=[35.2, 9., 35.6, 9.3],
                      station_geographic_bounds=[35.51, 9.12, 35.56, 9.17])
        grid = next(x for x in readiness(self.app, 'job')['items'] if x['label']=='Model grid')
        self.assertEqual(grid['status'], 'blocked')
        self.assertIn('station routing extent', grid['detail'])

    def test_daily_weather_checks_history_and_time_holes(self):
        source=dict(root=str(self.root/'met'),temporal_mode='daily',file_pattern='{variable}/{year:04d}.nc')
        for year in (1999,2000):
            for variable in ('tp','tmin','tmax','wind'):
                path=Path(source['root'])/variable/f'{year}.nc';path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(b'fake')
        def metadata(path,*_):
            year=int(Path(path).stem)
            start=date(year,1,1);end=date(year+1,1,1)
            return {str(start+timedelta(days=x)) for x in range((end-start).days)}
        with patch('backend.workbench_readiness._time_values',side_effect=metadata):
            status,detail,span=_weather(source,date(2000,5,1),date(2000,7,1))
        self.assertEqual(status,'ready')
        self.assertEqual(span,{'start':'1999-10-03','end':'2000-12-31'})
        with patch('backend.workbench_readiness._time_values',return_value={'2000-01-01'}):
            self.assertEqual(_weather(source,date(2000,1,1),date(2000,12,31))[0],'blocked')
        (Path(source['root'])/'tp/1999.nc').unlink()
        self.assertEqual(_weather(source,date(2000,1,1),date(2000,12,31))[0],'blocked')

    def native_weather_source(self):
        example = Path(__file__).resolve().parents[2]/'config/tasks/mswep-mswx-daily.source.example.json'
        source = json.loads(example.read_text())['sources']['mswep_mswx']
        source['root'] = str(self.root/'native')
        return source

    def test_native_weather_enumerates_daily_history_and_samples_only_role_endpoints(self):
        source = self.native_weather_source()
        day = date(1999, 10, 3)
        while day <= date(2000, 12, 31):
            for role in ('tp', 'tmin', 'tmax', 'wind'):
                path = Path(source['root'])/source[role+'_file_pattern'].format(year=day.year, doy=day.timetuple().tm_yday)
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text('header fixture')
            day += timedelta(days=1)
        def header(path, size, mtime, role):
            return {datetime.strptime(Path(path).stem, '%Y%j').strftime('%Y-%m-%d')}
        with patch('backend.workbench_readiness._native_daily_header', side_effect=header) as headers, \
             patch('backend.workbench_readiness._time_values', side_effect=AssertionError('native data must not use ERA time inspection')):
            status, detail, span = _weather(source, date(2000, 2, 28), date(2000, 3, 1))
        self.assertEqual(status, 'ready')
        self.assertEqual(span, dict(start='1999-10-03', end='2000-12-31'))
        self.assertIn('1824 daily filenames', detail)
        self.assertIn('UTC days are assumed', detail)
        self.assertIn('first and last files for each variable', detail)
        self.assertIn('All files are checked during preparation', detail)
        self.assertEqual(headers.call_count, 8)
        leap = Path(source['root'])/source['tp_file_pattern'].format(year=2000, doy=60)
        leap.unlink()
        with patch('backend.workbench_readiness._native_daily_header', side_effect=AssertionError('file coverage must stop first')):
            status, detail, _ = _weather(source, date(2000, 2, 28), date(2000, 3, 1))
        self.assertEqual(status, 'blocked')
        self.assertIn('2000060.nc', detail)

    def test_native_weather_rejects_wrong_roles_and_repeated_daily_paths(self):
        source = self.native_weather_source()
        source['tmin_file_pattern'] = source['tmax_file_pattern']
        self.assertEqual(_weather(source, date(2000, 1, 1), date(2000, 1, 2))[0], 'blocked')
        source = self.native_weather_source()
        for role in ('tp', 'tmin', 'tmax', 'wind'):
            source[role+'_file_pattern'] = source[role+'_file_pattern'].replace('{year:04d}{doy:03d}', '2000001')
        status, detail, _ = _weather(source, date(2000, 1, 1), date(2000, 1, 2))
        self.assertEqual(status, 'blocked')
        self.assertIn('each variable and day', detail)

    def test_annual_weather_checks_whole_files_including_the_state_year(self):
        from netCDF4 import Dataset
        source = dict(dataset='mswep_mswx', file_layout='yearly', root=str(self.root/'rain'),
                      mswx_root=str(self.root/'weather'), file_pattern='MSWEP_Prec_{year:04d}.nc',
                      time_reference='UTC', time_reference_source='fixture midnight labels')
        for year in (1999, 2000):
            for role in ('Prec', 'Tmin', 'Tmax', 'Wind'):
                if role == 'Prec':
                    path = self.root/'rain'/f'MSWEP_Prec_{year}.nc'
                    variable, unit = 'precipitation', 'mm d-1'
                else:
                    path = self.root/'weather'/role/'Daily_ByYear'/f'MSWX_{role}_{year}.nc'
                    variable, unit = ('wind_speed', 'm/s') if role == 'Wind' else ('air_temperature', 'degree_Celsius')
                path.parent.mkdir(parents=True, exist_ok=True)
                with Dataset(path, 'w') as ds:
                    count = (date(year + 1, 1, 1) - date(year, 1, 1)).days
                    for dim, length in (('time', count), ('lat', 1), ('lon', 1)):
                        ds.createDimension(dim, length)
                    axis = ds.createVariable('time', 'i4', ('time',))
                    axis.units = f'days since {year}-01-01'
                    axis[:] = range(count)
                    ds.createVariable(variable, 'f4', ('time','lat','lon')).units = unit
        period = (date(2000, 2, 29), date(2000, 3, 1))
        status, detail, span = _weather(source, *period)
        self.assertEqual((status, span['start']), ('ready', '1999-10-03'))
        self.assertIn('8 annual files', detail)
        self.assertIn('UTC days are assumed', detail)
        path = self.root/'rain/MSWEP_Prec_1999.nc'
        with Dataset(path, 'a') as ds:
            ds['time'][2] = 1
        self.assertEqual(_weather(source, *period)[0], 'blocked')
        path.unlink()
        self.assertIn('MSWEP_Prec_1999.nc', _weather(source, *period)[1])

    def test_native_header_preserves_native_units_and_rejects_wrong_unit_or_day_boundary(self):
        from netCDF4 import Dataset
        path = self.root/'native-header.nc'
        with Dataset(path, 'w') as dataset:
            for name in ('time', 'lat', 'lon'):
                dataset.createDimension(name, 1)
            axis = dataset.createVariable('time', 'f8', ('time',))
            axis.units = 'days since 2000-01-01 00:00:00'
            axis[:] = [0]
            variable = dataset.createVariable('air_temperature', 'f4', ('time', 'lat', 'lon'))
            variable.units = 'degree_Celsius'
        read_header = _native_daily_header.__wrapped__
        self.assertEqual(read_header(str(path), 0, 0, 'tmin'), {'2000-01-01'})
        with Dataset(path, 'a') as dataset:
            dataset['air_temperature'].units = 'K'
        with self.assertRaisesRegex(ValueError, 'units'):
            read_header(str(path), 0, 0, 'tmin')
        with Dataset(path, 'a') as dataset:
            dataset['air_temperature'].units = 'degree_Celsius'
            dataset['time'][:] = [.5]
        with self.assertRaisesRegex(ValueError, '00:00 UTC'):
            read_header(str(path), 0, 0, 'tmin')
        with Dataset(path, 'a') as dataset:
            dataset['time'][:] = [0]
            dataset.createDimension('nv', 2)
            dataset['time'].bounds = 'time_bounds'
            dataset.createVariable('time_bounds', 'f8', ('time', 'nv'))[:] = [[0, 1]]
        self.assertEqual(read_header(str(path), 0, 0, 'tmin'), {'2000-01-01'})
        with Dataset(path, 'a') as dataset:
            dataset['time_bounds'][0, 1] = 0.5
        with self.assertRaisesRegex(ValueError, 'time bounds'):
            read_header(str(path), 0, 0, 'tmin')

    def test_readiness_selects_mswep_mswx_and_requires_both_versions(self):
        self.settings['input_preparation'].update(
            sources={'mswep_mswx': self.native_weather_source()},
            data_versions=dict(mswep='V280-fixed', mswx='V100-fixed'))
        write(self.config, self.settings)
        with patch('backend.workbench_readiness._weather', return_value=('ready', 'native coverage', {})) as weather:
            value = readiness(self.app, 'job')
        self.assertEqual(weather.call_args.args[0]['dataset'], 'mswep_mswx')
        version = next(item for item in value['items'] if item['label'] == 'Meteorological versions')
        self.assertEqual(version['status'], 'ready')
        self.settings['input_preparation']['data_versions'].pop('mswx')
        write(self.config, self.settings)
        with patch('backend.workbench_readiness._weather', return_value=('ready', 'native coverage', {})):
            value = readiness(self.app, 'job')
        version = next(item for item in value['items'] if item['label'] == 'Meteorological versions')
        self.assertEqual(version['status'], 'blocked')
        self.assertIn('mswx', version['detail'])

    def test_missing_metadata_is_unknown_not_full_validation_pass(self):
        source=dict(root=str(self.root),temporal_mode='daily',file_pattern='shared.nc')
        (self.root/'shared.nc').write_bytes(b'not-netcdf')
        with patch('backend.workbench_readiness._time_values',side_effect=ValueError('unreadable')):
            self.assertEqual(_weather(source,date(2000,1,1),date(2000,12,31))[0],'unknown')

    def test_hourly_precipitation_needs_next_year_endpoint(self):
        source=dict(root=str(self.root/'hourly'),temporal_mode='hourly',file_pattern='{variable}_{year:04d}.nc')
        Path(source['root']).mkdir()
        for year in (1999,2000):
            for variable in ('tp','t2m','u10','v10'):
                (Path(source['root'])/f'{variable}_{year}.nc').write_bytes(b'fixture')
        status,detail,span=_weather(source,date(2000,1,1),date(2000,12,31))
        self.assertEqual(status,'blocked')
        self.assertIn('tp_2001.nc',detail)
        self.assertEqual(span['end'],'2001-01-01')


if __name__=='__main__':
    unittest.main()
