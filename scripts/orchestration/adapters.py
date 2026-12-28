"""Narrow CLI adapters and exact output contracts for the normal MERIT workflow."""
from pathlib import Path
import csv
import hashlib
import json

from request import ROOT, MODULES, grdc_station_id, read_json, require, ini, TaskBlocked
from engine_json import write_json


def candidate(request, stage, attempt):
    return Path(attempt) / 'work' / ('merit' + request['comid']) / 'candidate'


def commands(request, stage, attempt, resume=False):
    attempt = Path(attempt)
    config = str(attempt / 'config.ini')
    inputs_once = request.get('execution_policy', {}).get('checks') == 'inputs_once'
    if stage in MODULES:
        base = [request['runtime'][stage + '_python'], '-B', '-m', MODULES[stage]]
        # Meteorology build performs and records the full read-only inventory
        # before creating products. A separate CLI would repeat that source scan.
        if stage != 'meteorology' and not inputs_once:
            yield 'inventory', base + ['inventory', config, '--json']
        if stage == 'routing':
            yield 'build', base + ['run', config]
            if not inputs_once:
                yield 'validate', base + ['validate', config, '--parameters']
        else:
            yield 'build', base + ['build', config, '--run-id', 'candidate']
            if not inputs_once:
                yield 'validate', base + ['validate', config, '--run-dir', str(candidate(request, stage, attempt))]
    elif stage == 'forcing':
        base = [request['runtime']['python'], '-B', str(ROOT / 'scripts/orchestration/prepare_forcing.py')]
        argv = base + ['--config', config, '--work', str(attempt / 'work')]
        if (attempt / 'forcing_history.json').is_file():
            argv += ['--history', str(attempt / 'forcing_history.json')]
        yield 'prepare', argv
    elif stage == 'grdc':
        yield 'check', [request['runtime']['routing_python'], '-B', '-m', 'rvic_route_prep', 'grdc-check', config]
    elif stage == 'station_routing':
        c = ini(config)['station']
        station = selected_station(c['grdc_run'], c['station_id'])
        if station_eligible(request, station):
            yield 'build', [request['runtime']['routing_python'], '-B', '-m', 'rvic_route_prep',
                            'grdc-parameters', c['grdc_run'], '--station-id', c['station_id'],
                            '--output-dir', str(attempt / 'work')]
    elif stage == 'evaluation':
        yield 'validate', [request['runtime']['python'], '-B', str(ROOT / 'scripts/orchestration/evaluate_task.py'),
                           '--config', config, '--output', str(attempt)]
    elif stage == 'calibration' and 'calibration' in ini(config):
        base = [request['runtime']['calibration_python'], '-B', str(ROOT / 'scripts/calibration/run_calibration.py')]
        if resume:
            yield 'resume', base + ['--resume', str(attempt / 'work')]
        else:
            yield 'preflight', base + ['--config', config, '--check-only']
            yield 'optimize', base + ['--config', config, '--optimize']
        yield 'validate', [request['runtime']['calibration_python'], '-B', str(ROOT / 'scripts/calibration/verify_calibration.py'), '--run', str(attempt / 'work')]
    else:
        base = [request['runtime']['python'], '-B', str(ROOT / 'scripts/workflow/_simulation_worker.py')]
        if resume:
            yield 'resume', base + ['resume', str(attempt)]
        else:
            if not inputs_once:
                yield 'preflight', base + ['preflight', str(attempt)]
            yield 'execute', base + ['execute', str(attempt)]


def configuration_evidence(run, status, files):
    """Bind only the receipt explicitly published by this producer, including archived best runs."""
    if 'configuration_evidence' not in status and 'configuration_evidence_sha256' not in status:
        return {}
    path = run / 'configuration_evidence.json'
    require(status.get('configuration_evidence') == str(path) and path.is_file() and not path.is_symlink(),
            'Configuration evidence does not belong to the accepted run')
    data = path.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    require(digest == status.get('configuration_evidence_sha256'), 'Configuration evidence digest differs')
    receipt = json.loads(data)
    require(receipt.get('schema_version') == 1 and receipt.get('simulation_run') == str(run),
            'Configuration evidence identifies another run')
    files.append(path)
    return {'configuration_evidence': str(path), 'configuration_evidence_sha256': digest}


def collect(request, stage, attempt):
    """No newest-file discovery: paths follow configured runs and their manifests."""
    attempt = Path(attempt)
    files = [attempt / 'config.ini']
    inputs_once = request.get('execution_policy', {}).get('checks') == 'inputs_once'
    if stage == 'routing':
        run = candidate(request, stage, attempt)
        manifest_path = run / 'manifest.json'
        manifest = read_json(manifest_path)
        require(manifest.get('status') == ('parameters_generated' if inputs_once else 'parameters_validated'),
                'Routing has not reached ' + ('parameters_generated' if inputs_once else 'parameters_validated'))
        report_path = run / ('reports/rvic_generation.json' if inputs_once else 'reports/rvic_validation.json')
        report = read_json(report_path)
        if inputs_once:
            require(report.get('status') == 'complete' and manifest['rvic'].get('returncode') == 0,
                    'Routing worker did not complete')
        else:
            require(report.get('status') == 'passed' and read_json(run / 'reports/validation_report.json').get('status') == 'passed', 'Routing validation did not pass')
        for artifacts in (manifest['artifacts'], manifest['rvic']['artifacts']):
            files.extend(run / p for p in artifacts)
        files += [manifest_path, report_path, run / ('reports/build_report.json' if inputs_once else 'reports/validation_report.json')]
        outputs = {'domain': str(run / 'outputs/domain.nc'), 'routing': str(run / 'outputs/rout_params.nc'),
                   'stations': str(run / 'inputs/Station.csv'), 'uh_box': str(run / 'inputs/UH_box.csv'),
                   'parameters_template': str(run / 'rvic/parameters.cfg'), 'parameter_file': report['parameter_file'], 'config': str(attempt / 'config.ini')}
        # The parameters configuration location is recorded by the routing producer.
        configs = [run / p for p in manifest['rvic']['artifacts'] if p.endswith('/parameters.cfg')]
        require(len(configs) == 1, 'Routing manifest must identify exactly one parameters.cfg')
        outputs['parameters_template'] = str(configs[0])
    elif stage in ('parameters', 'meteorology'):
        run = candidate(request, stage, attempt)
        manifest_path = run / 'reports/build_manifest.json'
        manifest = read_json(manifest_path)
        completion = manifest['build'] if inputs_once else manifest['validation']
        report_path = run / completion['report']
        expected_status = 'complete' if inputs_once else 'passed'
        require(completion['status'] == expected_status and read_json(report_path)['status'] == expected_status,
                f'{stage} did not complete')
        files += [manifest_path, report_path]
        files.extend(run / p['path'] for p in manifest['products'])
        if stage == 'parameters':
            build = request['profiles'][stage]['build']
            outputs = {'parameters': str(run / 'products/params' / build.get('parameter_filename', 'params.nc')),
                       'domain': str(run / 'products/domain' / build.get('domain_filename', 'domain.nc'))}
        else:
            outputs = {'daily_dir': str(run / 'products/daily'), 'domain': str(run / 'products/static/domain_metsim.nc'),
                       'initial_state': str(run / 'products/state' / ('state_' + request['meteorology_period']['start'] + '.nc'))}
    elif stage == 'forcing':
        path = attempt / 'forcing_manifest.json'
        manifest = read_json(path)
        require(manifest.get('status') == 'complete' and
                (manifest.get('inputs_checked') is True if inputs_once else manifest.get('validated') is True),
                'Forcing preparation incomplete')
        if not inputs_once:
            verify_recorded_artifacts(attempt, manifest['outputs_sha256'])
        files += [path] + list(map(Path, manifest['outputs']['files']))
        configuration_evidence(attempt / 'work', manifest['outputs'], files)
        return result(manifest['outputs'], files, path, path)
    elif stage == 'grdc':
        run = attempt / 'work'
        path = run / 'manifest.json'
        manifest = read_json(path)
        require(manifest.get('status') == 'complete', 'GRDC check incomplete')
        verify_recorded_artifacts(run, manifest['artifacts'])
        station = selected_station(run, grdc_station_id(request))
        eligible = station_eligible(request, station)
        if request['task'] == 'simulate':
            c = ini(attempt / 'config.ini')
            require(Path(manifest['routing_config']).resolve() == Path(c['routing']['config']).resolve(),
                    'GRDC check belongs to a different parent routing configuration')
            require(manifest.get('temporal_suitability') == 'not_evaluated',
                    'Ordinary GRDC simulation requires a spatial-only check')
        elif not eligible and request['calibration']['missing_observations'] != 'simulate':
            spatial_reason = station.get('reason', 'unknown')
            temporal = station.get('temporal') or {}
            coverage_detail = ('; native D8/upstream-area data do not cover the full station search window'
                               if spatial_reason == 'snap_window_outside_source_coverage' else '')
            raise TaskBlocked(
                f'GRDC station {station["grdc_no"]} calibration blocked; '
                f'spatial_status={station.get("spatial_status", "unknown")}; '
                f'spatial_reason={spatial_reason}; '
                f'temporal_suitability={station.get("temporal_suitability", "unknown")}; '
                f'temporal_reason={temporal.get("reason", "unknown")}'
                f'{coverage_detail}; report={(run / "stations.json").resolve()}')
        files += [path] + [run / p for p in manifest['artifacts']]
        outputs = {'run_dir': str(run), 'eligible': 'true' if eligible else 'false',
                   'relationship': station['spatial_status'],
                   'fallback': 'none' if eligible else 'explicitly_permitted_simulation'}
        return result(outputs, files, path, path)
    elif stage == 'station_routing':
        c = ini(attempt / 'config.ini')['station']
        if c.get('source') == 'custom':
            run = attempt / 'work'
            path = run / 'manifest.json'
            manifest = read_json(path)
            require(manifest.get('status') == 'parameters_validated' and manifest['rvic_validation']['status'] == 'passed',
                    'Custom station routing validation failed')
            require(manifest.get('station_source') == 'custom' and manifest['station_id'] == c['station_id'],
                    'Custom station routing identity mismatch')
            require(Path(manifest['selection_manifest']).resolve() == Path(c['selection_manifest']).resolve(),
                    'Custom station routing selection mismatch')
            verify_recorded_artifacts(run, manifest['artifacts'])
            files += [path] + [run / p for p in manifest['artifacts']]
            outputs = {'station_parameters': str(run), 'domain': manifest['comparison_domain'],
                       'parameter_file': manifest['parameter_file'], 'stations': str(run/'inputs/Station.csv')}
            return result(outputs, files, path, path)
        station = selected_station(c['grdc_run'], c['station_id'])
        path = attempt / 'station_report.json'
        outputs = {'station_parameters': ''}
        if station_eligible(request, station):
            run = attempt / 'work'
            manifest_path = run / 'manifest.json'
            manifest = read_json(manifest_path)
            require(manifest['status'] == 'parameters_validated' and manifest['rvic_validation']['status'] == 'passed', 'Station routing validation failed')
            verify_recorded_artifacts(run, manifest['artifacts'])
            files += [manifest_path] + [run / p for p in manifest['artifacts']] + [Path(manifest['parameter_file'])]
            outputs['station_parameters'] = str(run)
            if request.get('task') == 'simulate':
                spatial = read_json(Path(c['grdc_run']) / 'manifest.json')
                require(manifest.get('grdc_no') == c['station_id'], 'GRDC station routing identity mismatch')
                require(Path(manifest['spatial_run']).resolve() == Path(c['grdc_run']).resolve()
                        and Path(manifest['parent_routing_run']).resolve() == Path(spatial['routing_run']).resolve(),
                        'GRDC station routing belongs to a different spatial check or parent')
                require(manifest.get('snapped_station') == station.get('snap', {}).get('selected')
                        and bool(manifest.get('snapped_station')), 'GRDC station routing native outlet mismatch')
                require('inputs/Station.csv' in manifest['artifacts'], 'Station CSV is not bound to its manifest')
                station_file = run / 'inputs/Station.csv'
                with station_file.open(newline='') as stream:
                    rows = list(csv.DictReader(stream))
                require(len(rows) == 1 and rows[0].get('names') == 'GRDC_' + c['station_id'] + '_OUTLET',
                        'Routing must contain only the selected GRDC station')
                for name in ('comparison_domain', 'parameter_file'):
                    product = Path(manifest[name]).resolve()
                    require(run.resolve() in product.parents and
                            str(product.relative_to(run.resolve())) in manifest['artifacts'],
                            'Station routing product is not bound to its manifest: ' + name)
                outputs.update(domain=manifest['comparison_domain'], parameter_file=manifest['parameter_file'],
                               stations=str(station_file))
        write_json(path, {'status': 'complete', 'relationship': station['spatial_status'],
                          'station_parameters': outputs['station_parameters'],
                          'skipped': not bool(outputs['station_parameters'])})
        return result(outputs, files + [path], path, path)
    elif stage == 'evaluation':
        path = attempt / 'evaluation_report.json'
        report = read_json(path)
        require(report['status'] == 'complete', 'Evaluation export failed')
        return result({'report': str(path), 'scoring': report['scoring']}, files + [path] + list(map(Path, report['files'])), path, path)
    elif stage == 'calibration' and 'calibration' in ini(attempt / 'config.ini'):
        run = attempt / 'work'
        path = run / 'manifest.json'
        manifest = read_json(path)
        require(manifest.get('status') == 'complete' and manifest.get('validation_used_for_selection') is False, 'Calibration incomplete or validation selected parameters')
        report_path = run / 'independent_acceptance.json'
        acceptance = read_json(report_path)
        require(acceptance.get('status') == 'passed' and acceptance.get('validation_used_for_selection') is False, 'Independent calibration acceptance failed')
        for records in acceptance['full_products'].values():
            verify_recorded_artifacts(run, records)
        best = read_json(run / 'best/manifest.json')
        require(best.get('status') == 'verified', 'Best rerun not independently verified')
        verify_recorded_artifacts(run / 'best', best['artifacts'])
        full = Path(best['full_trial'])
        require(full.parent == run / 'best', 'Best full rerun outside calibration attempt')
        require(acceptance['full_trial'] == str(full), 'Independent acceptance references another rerun')
        for folder in (Path(best['source_trial']), full):
            require(folder.parent in (run / 'trials', run / 'best'), 'Trial outside calibration attempt')
            receipt = read_json(folder / 'persistence.json')
            require(receipt['status'] == 'verified', 'Trial persistence not verified')
            verify_recorded_artifacts(folder, receipt['artifacts'])
        trial = read_json(full / 'trial.json')
        require(trial['status'] == 'complete' and trial['purpose'] == 'best_full_rerun', 'Full rerun not complete')
        sim = Path(trial['simulation_run'])
        require(acceptance['simulation_run'] == str(sim), 'Independent acceptance references another simulation')
        sim_status = read_json(sim / 'status.json')
        require(sim_status['status'] == 'complete', 'Best simulation incomplete')
        files += [path, report_path, run / 'best/manifest.json', attempt / 'simulation.ini', full / 'trial.json']
        for folder in (run / 'best', full):
            files += [folder / p for p in ('Q.csv', 'metrics.json', 'parameters.json', 'vic_parameters.nc')]
        simmanifest = sim / 'manifest.json'
        files += [simmanifest, sim / 'status.json', sim / 'case.json']
        for entry in read_json(simmanifest)['stages'].values():
            require(entry['status'] == 'complete', 'Incomplete best rerun stage')
            files += list(map(Path, entry['outputs']['files']))
        evidence = configuration_evidence(sim, sim_status, files)
        return result({'run_dir': str(run), 'report': str(report_path), 'outcome': 'calibration',
                       'best_simulation': str(sim), **evidence}, files, path, report_path)
    else:
        receipt = attempt / 'receipt.json'
        run = Path(read_json(receipt)['run_dir'])
        require(attempt in run.parents, 'Simulation receipt points outside its task attempt')
        manifest_path = run / 'manifest.json'
        status = read_json(run / 'status.json')
        require(status.get('status') == 'complete', 'Simulation has not completed')
        manifest = read_json(manifest_path)
        for name in ('forcing', 'vic', 'parameters', 'convolution', 'analysis'):
            entry = manifest['stages'][name]
            require(entry['status'] == 'complete', 'Incomplete simulation stage: ' + name)
            files.extend(Path(p) for p in entry['outputs']['files'])
        files += [receipt, manifest_path, run / 'status.json', run / 'case.json']
        outputs = {'run_dir': str(run), 'status': str(run / 'status.json'), 'report': status['report'], 'analysis': status['analysis']}
        outputs.update(configuration_evidence(run, status, files))
        report_path = Path(status['report'])
    for key, value in outputs.items():
        if key not in ('daily_dir', 'analysis', 'run_dir', 'configuration_evidence_sha256'):
            require(Path(value).is_file(), f'Missing {stage} output {key}: {value}')
            files.append(Path(value))
    if stage == 'calibration':
        outputs['outcome'] = 'simulation_fallback'
    return result(outputs, files, manifest_path, report_path)


def selected_station(run, station_id):
    require(read_json(Path(run) / 'manifest.json')['status'] == 'complete', 'GRDC manifest not complete')
    matches = [s for s in read_json(Path(run) / 'stations.json')['stations'] if s['grdc_no'] == station_id]
    require(len(matches) == 1, 'Selected station must occur exactly once')
    return matches[0]


def station_eligible(request, station):
    if request.get('task') == 'simulate':
        if station.get('spatial_status') != 'upstream_routing_candidate':
            raise TaskBlocked('Requested GRDC station failed spatial checks: ' +
                              station.get('reason', station.get('spatial_status', 'unknown')))
        return True
    return bool(station.get('spatial_temporal_eligible'))


def result(outputs, files, manifest, report):
    require(all(Path(p).is_file() for p in files), 'Missing referenced CLI product')
    return {'outputs': outputs, 'files': sorted(set(map(str, files))), 'manifest': str(manifest), 'report': str(report)}


def verify_recorded_artifacts(root, records):
    for raw, expected in records.items():
        p = Path(root) / raw
        require(p.is_file(), 'Missing producer-recorded artifact: ' + str(p))
        h = hashlib.sha256()
        with p.open('rb') as f:
            for block in iter(lambda: f.read(8 * 1024**2), b''):
                h.update(block)
        require(h.hexdigest() == expected, 'Producer artifact checksum mismatch: ' + str(p))
