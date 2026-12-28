#!/usr/bin/env python3
"""Managed simulation stages shared by orchestration and calibration.

All relative paths in case files resolve against the project root. Stage attempts
are immutable directories; only manifest.json and status.json are updated.
"""
from __future__ import annotations
if __name__ == '__main__':
    import sys
    sys.exit('Standalone simulation is retired. Submit or resume the simulation through its managed task.')

import configparser
from datetime import date, datetime, timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
import time
import uuid

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import checks
from forcing_publication import owns_target, publish as publish_forcing
sys.path.insert(0, str(ROOT / 'scripts/orchestration'))
from engine_json import ensure_writable_output
from storage_registration import load_storage, storage_subdirectory
sys.path.insert(0, str(ROOT / 'scripts/metsim'))
from daily_units import validate_daily_units
import numpy as np
from netCDF4 import Dataset

STAGES = ('forcing', 'vic', 'parameters', 'convolution', 'analysis')
PATH_KEYS = {
    'case': ('output_root',),
    'vic': ('global_template', 'domain', 'parameters', 'binary'),
    'rvic': ('parameters_template', 'convolution_template', 'domain', 'routing',
             'stations', 'uh_box', 'parameter_file'),
    'forcing': ('config', 'prefix', 'daily_dir', 'elevation', 'initial_state'),
    'runtime': ('python', 'metsim_python'),
}


def read_ini(path):
    cp = configparser.ConfigParser(interpolation=None, inline_comment_prefixes=('#',))
    cp.optionxform = str
    with open(path) as f:
        cp.read_file(f)
    return cp


def write_ini(cp, path):
    with open(path, 'w') as f:
        cp.write(f)
    return str(path)


def absolute(value):
    p = Path(os.path.expandvars(value)).expanduser()
    return str(p if p.is_absolute() else ROOT / p)


def load_case(path, *, output_root_default=None):
    cp = read_ini(path)
    c = {s: dict(cp[s]) for s in cp.sections()}
    unsupported = set(c) - {'case', 'vic', 'rvic', 'forcing', 'runtime', 'execution', 'analysis'}
    if unsupported:
        raise ValueError('Unsupported simulation sections: ' + ', '.join(sorted(unsupported)))
    if 'analysis' in c:
        if set(c['analysis']) != {'evaluation_config'} or not c['analysis']['evaluation_config'].strip():
            raise ValueError('analysis requires only an explicit evaluation_config JSON path')
        c['analysis']['evaluation_config'] = absolute(c['analysis']['evaluation_config'])
    checks_mode = c.get('execution', {}).get('checks', 'full')
    if checks_mode not in ('full', 'inputs_once'):
        raise ValueError('execution.checks must be full or inputs_once')
    defaults = {
        'forcing': {'mode': 'reuse', 'suffix': '.nc', 'daily_template': 'era5land_metsim_daily_{year}.nc',
                    'config': 'config/metsim/metsim.ini', 'daily_dir': '',
                    'elevation': '', 'initial_state': '', 'prefix': '', 'publication': 'shared'},
        'rvic': {'parameter_file': ''},
        'runtime': {'python': sys.executable, 'metsim_python': '',
                    'launch_mode': 'direct', 'threads': '1'},
    }
    for section, values in defaults.items():
        c.setdefault(section, {})
        for k, v in values.items():
            c[section].setdefault(k, v)
    c['runtime']['python'] = c['runtime']['python'] or sys.executable
    for section, keys in PATH_KEYS.items():
        for k in keys:
            if c.get(section, {}).get(k):
                c[section][k] = absolute(c[section][k])
    for section, keys in {
        'case': ('id', 'start', 'end'),
        'vic': ('global_template', 'domain', 'parameters', 'binary'),
        'rvic': ('parameters_template', 'convolution_template', 'domain', 'routing', 'stations', 'uh_box'),
    }.items():
        for key in keys:
            if not c.get(section, {}).get(key):
                raise ValueError(f'Missing [{section}] {key}')
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]*', c['case']['id']):
        raise ValueError('case.id must contain only letters, digits, _, . and -')
    if 'output_root' not in c['case']:
        output_root = output_root_default
        if output_root is None:
            storage = load_storage(ROOT, directories=('results_dir',))
            if storage:
                output_root = storage_subdirectory(storage['results_dir'], 'simulation')
                storage_subdirectory(output_root, c['case']['id'])
            else:
                output_root = 'result/simulation'
        c['case']['output_root'] = absolute(str(output_root))
    elif not c['case']['output_root']:
        raise ValueError('Missing [case] output_root')
    start, end = date.fromisoformat(c['case']['start']), date.fromisoformat(c['case']['end'])
    if start >= end:
        raise ValueError('Simulation requires at least two days (start < end)')
    if c['forcing']['mode'] == 'convert-existing' or c['forcing'].get('existing_dir'):
        raise ValueError('convert-existing is retired: regenerate VIC forcing with mode=run, '
                         'or use mode=reuse for validated VIC forcing')
    c['forcing'].pop('existing_dir', None)
    if c['forcing']['mode'] not in ('reuse', 'run'):
        raise ValueError('forcing.mode must be reuse or run')
    if c['forcing']['publication'] not in ('shared', 'stage'):
        raise ValueError('forcing.publication must be shared or stage')
    if c['forcing']['mode'] == 'reuse' and c['forcing']['publication'] != 'shared':
        raise ValueError('forcing.publication=stage requires generated forcing')
    if not c['forcing']['prefix']:
        raise ValueError('forcing.prefix is required for every forcing mode')
    if c['runtime']['launch_mode'] != 'direct':
        raise ValueError('runtime.launch_mode must be direct')
    if int(c['runtime']['threads']) < 1:
        raise ValueError('runtime.threads must be positive')
    if c['forcing']['suffix'] != '.nc':
        raise ValueError('VIC forcing suffix must be .nc')
    c['source_config'] = str(Path(path).resolve())
    return c


def years(c):
    first = int(c['case']['start'][:4])
    return list(range(first, int(c['case']['end'][:4]) + 1))


def annual(prefix, selected, suffix='.nc'):
    return [f'{prefix}{y}{suffix}' for y in selected]


def require_unused_forcing_targets(prefix, selected):
    targets = annual(prefix, selected)
    existing = [path for path in targets if os.path.lexists(path)]
    if existing:
        shown = ', '.join(existing[:3])
        extra = f' (and {len(existing)-3} more)' if len(existing) > 3 else ''
        raise ValueError('Generated forcing target already exists; refusing to overwrite: '
                         f'{shown}{extra}. Set a new forcing.prefix or remove the exact files explicitly.')
    return targets


def fingerprint(paths, *, full=False):
    result = {}
    for raw in sorted(set(map(str, paths))):
        p = Path(raw)
        st = p.stat()
        if not p.is_file():
            raise ValueError(f'Expected file: {p}')
        item = {'size': st.st_size, 'mtime_ns': st.st_mtime_ns}
        # Hash small inputs/configs; forcing files are recorded by size and nanosecond mtime.
        if full or st.st_size <= 4 * 1024 * 1024:
            with p.open('rb') as stream:
                digest = hashlib.sha256()
                for block in iter(lambda: stream.read(1024 * 1024), b''):
                    digest.update(block)
            item['sha256'] = digest.hexdigest()
            after = p.stat()
            if (st.st_size, st.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
                raise ValueError(f'File changed while fingerprinting: {p}')
        result[raw] = item
    return result


def json_write(path, value):
    p = Path(path)
    tmp = p.with_name(p.name + '.tmp')
    tmp.write_text(json.dumps(value, indent=2, ensure_ascii=False) + '\n')
    tmp.replace(p)


def configuration(mode, *, accepted_inputs=None, **roles):
    """Bind small effective configurations and lists by content, large model inputs by the normal policy."""
    files = {}
    for role, paths in roles.items():
        data = role in ('forcing_files', 'vic_parameters', 'vic_domain', 'rvic_parameter_source')
        records = accepted_inputs if data and accepted_inputs is not None else fingerprint(paths, full=not data)
        files[role] = [{'path': str(path), 'fingerprint': records[str(path)]} for path in paths]
    return {'mode': mode, 'files': files}


def verify_configuration(record):
    for entries in record['files'].values():
        for item in entries:
            path, expected = item['path'], item['fingerprint']
            if fingerprint([path], full='sha256' in expected)[path] != expected:
                raise ValueError(f'Effective model configuration or input changed: {path}')


def record_configuration_attempt(work, stage, record, **details):
    """Retain the supplied configuration even if the model process never returns."""
    json_write(work/'configuration_attempt.json', dict(schema_version=1, stage=stage,
               attempt_directory=str(work), configuration=record, **details))


def configuration_receipt(run, stages):
    """Publish only producer-registered evidence; old runs with no such record stay unchanged."""
    if not stages:
        return {}
    path = run / 'configuration_evidence.json'
    receipt = {'schema_version': 1, 'simulation_run': str(run), 'stages': stages}
    data = (json.dumps(receipt, indent=2, ensure_ascii=False) + '\n').encode()
    if not path.is_file() or path.read_bytes() != data:
        json_write(path, receipt)
    return {'configuration_evidence': str(path), 'configuration_evidence_sha256': hashlib.sha256(data).hexdigest()}


def run_command(cmd, log, env=None):
    with open(log, 'w') as f:
        f.write(shlex.join(list(map(str, cmd))) + '\n')
        f.flush()
        subprocess.run(list(map(str, cmd)), cwd=ROOT, stdout=f, stderr=subprocess.STDOUT,
                       check=True, env=env)


def runtime_env(c):
    env = os.environ.copy()
    env['PATH'] = str(Path(c['runtime']['python']).parent) + os.pathsep + env.get('PATH', '')
    for name in list(env):
        if name in ('VIC_PLOT_FONT', 'VIC_RUN_DEADLINE_EPOCH'):
            continue
        if name.startswith('VIC_'):
            env.pop(name)
    env.update(OMP_NUM_THREADS=c['runtime']['threads'], OPENBLAS_NUM_THREADS='1',
               MKL_NUM_THREADS='1', NUMEXPR_NUM_THREADS='1', PYTHONUNBUFFERED='1',
               VIC_LAUNCH_MODE=c['runtime']['launch_mode'])
    return env


def check_environment(c):
    env = runtime_env(c)
    subprocess.run([c['runtime']['python'], '-B', '-c',
                    'import numpy, pandas, xarray, netCDF4, matplotlib, rvic, pathlib, sys; '
                    'assert pathlib.Path(rvic.__file__).resolve().parent == pathlib.Path(sys.argv[1]).resolve(), '
                    '"RVIC import points to a different checkout; install this checkout or fix PYTHONPATH"; '
                    'from rvic.core.convolution_wrapper import rvic_convolve; '
                    'from rvic.parameters import parameters; from rvic.convolution import convolution; '
                    'from rvic.core.plot_style import setup_plot_style; setup_plot_style()', str(ROOT/'src/rvic')],
                   check=True, cwd=ROOT, env=env, capture_output=True, text=True)
    if not os.access(c['vic']['binary'], os.X_OK):
        raise ValueError('VIC binary missing or not executable: ' + c['vic']['binary'])
    if c['forcing']['mode'] != 'reuse':
        executable = c['runtime']['metsim_python'] or c['runtime']['python']
        modules = ('import xarray, netCDF4, pandas, numpy; import sys; sys.path.insert(0, sys.argv[1]); '
                   'from metsim_runtime import load_metsim; load_metsim()')
        subprocess.run([executable, '-B', '-c', modules, str(ROOT/'scripts/metsim')], check=True, env=env,
                       capture_output=True, text=True)


def preflight(c, environment=True):
    scope = c['rvic'].get('domain_scope', 'full')
    grid, rg = checks.routing_domain(c['vic']['domain'], c['rvic']['domain'], scope)
    if scope == 'subset' and not c['rvic']['parameter_file']:
        raise ValueError('RVIC subset requires explicit, validated station parameter_file')
    from vic_soil_state import check_initial_water, image_soil_options
    gp = Path(c['vic']['global_template']).read_text()
    soil_options = image_soil_options(gp, c['vic']['binary'])
    with Dataset(c['vic']['parameters']) as ds:
        checks.coordinates(ds, grid)
        initial_water = check_initial_water(ds, grid, soil_options)
    with Dataset(c['rvic']['routing']) as ds:
        coords = checks.coordinates(ds)
        indices = []
        for actual, expected in zip(coords, grid[:2]):
            if actual.shape != expected.shape or not np.allclose(np.sort(actual), np.sort(expected), rtol=0, atol=1e-5):
                raise ValueError('Routing grid does not cover VIC coordinates')
            indices.append(np.array([np.argmin(abs(actual-v)) for v in expected]))
        template = read_ini(c['rvic']['parameters_template'])
        for key in ('FLOW_DISTANCE_VAR', 'FLOW_DIRECTION_VAR', 'BASIN_ID_VAR', 'SOURCE_AREA_VAR'):
            values = ds.variables[template['ROUTING'][key]][:][np.ix_(*indices)]
            checks.finite(values[grid[2]], key)
    station_names = checks.stations(c['rvic']['stations'])
    for key in ('MODEL_STEPS_PER_DAY', 'SNOW_STEPS_PER_DAY', 'RUNOFF_STEPS_PER_DAY'):
        if not re.search(r'^'+key+r'\s+4(?:\s|$)', gp, re.M):
            raise ValueError(f'{key} must equal 4 for the 6-hour workflow')
    from analyze_results import FIELDS
    for name in FIELDS:
        if not re.search(r'^OUTVAR\s+'+name+r'(?:\s|$)', gp, re.M):
            raise ValueError(f'Fixed result analysis requires VIC OUTVAR {name}')
    files = [c['source_config']]
    if soil_options.get('CONSTANTS'):
        files.append(str((ROOT/soil_options['CONSTANTS']).resolve()))
    if c.get('analysis'):
        from analyze_results import evaluation_config
        from flow_evaluation import input_paths, code_paths, read_observations
        evaluation = evaluation_config(c, station_names)
        read_observations(evaluation)
        files.extend(map(str, input_paths(evaluation) + code_paths(evaluation)))
    for section in ('vic', 'rvic'):
        files.extend(v for k, v in c[section].items() if k in PATH_KEYS[section] and v)
    mode, selected = c['forcing']['mode'], years(c)
    if mode == 'reuse':
        forcing = annual(c['forcing']['prefix'], selected)
        checks.series(forcing, grid, checks.FORCING_UNITS, f'{selected[0]}-01-01',
                      f'{selected[-1]}-12-31', hours=6)
        files += forcing
    else:
        files.append(c['forcing']['config'])
        if not c['forcing']['daily_dir'] or not c['forcing']['elevation']:
            raise ValueError('run requires forcing.daily_dir and forcing.elevation')
        met = read_ini(c['forcing']['config'])
        if 'vp_multiplier_to_kpa' in met['units']:
            raise ValueError('Remove units.vp_multiplier_to_kpa: MetSim now writes VIC kPa directly')
        if met['metsim'].getint('time_step_minutes', 360) != 360:
            raise ValueError('MetSim time_step_minutes must equal 360 for the VIC 6-hour workflow')
        sources = {v: set() for v in met['source_vars'].values()}
        daily_years = selected[:]
        previous = Path(c['forcing']['daily_dir']) / c['forcing']['daily_template'].format(year=selected[0]-1)
        if previous.exists():
            daily_years.insert(0, selected[0]-1)
        elif c['forcing']['initial_state']:
            files.append(c['forcing']['initial_state'])
            with Dataset(c['forcing']['initial_state']) as ds:
                checks.coordinates(ds, grid)
                validate_daily_units({name: getattr(ds.variables[name], 'units', None)
                                      for name in ('prec', 't_min', 't_max')}, 1, c['forcing']['initial_state'])
                for var in ('prec', 't_min', 't_max'):
                    checks.finite(ds.variables[var][:][:, grid[2]], var)
        else:
            raise ValueError(f'MetSim needs previous-year daily input {previous} or forcing.initial_state')
        for year in daily_years:
            p = str(Path(c['forcing']['daily_dir']) / c['forcing']['daily_template'].format(year=year))
            with Dataset(p) as ds:
                validate_daily_units(
                    {role: getattr(ds.variables[name], 'units', None) for role, name in met['source_vars'].items()},
                    met['units'].getfloat('prec_multiplier_to_mm_day'), p,
                )
            checks.series([p], grid, sources, f'{year}-01-01', f'{year}-12-31', date_only=True)
            files.append(p)
        with Dataset(c['forcing']['elevation']) as ds:
            checks.coordinates(ds, grid)
            checks.finite(ds.variables[met['paths'].get('elev_var', 'elev')][:][grid[2]], 'elevation')
        files.append(c['forcing']['elevation'])
    if c['rvic']['parameter_file']:
        checks.parameters(c['rvic']['parameter_file'], rg, station_names,
                          c['rvic']['stations'], c['rvic']['domain'], require_active_sources=scope == 'subset')
    # Source code changes also invalidate resume; retain a reproducible code record.
    files += [str(p) for base in ('scripts/workflow', 'scripts/metsim', 'src/rvic', 'src/metsim')
              for p in (ROOT/base).rglob('*.py')]
    files += [str(ROOT / 'scripts/orchestration' / name) for name in ('storage_registration.py', 'engine_json.py')]
    records = fingerprint(files)
    if environment:
        check_environment(c)
    return {'inputs': records, 'stations': station_names, 'initial_water': initial_water, 'forcing_years': selected,
            'grid_shape': list(grid[2].shape)}


def set_gp(source, dest, updates):
    text = Path(source).read_text()
    for key, value in updates.items():
        line = f'{key} {value}'
        pattern = r'^'+re.escape(key)+r'\s+.*$'
        if re.search(pattern, text, re.M):
            text = re.sub(pattern, lambda m: line, text, flags=re.M)
        else:
            text += '\n'+line+'\n'
    Path(dest).write_text(text)
    return str(dest)


def output(state, stage, key):
    return state['stages'][stage]['outputs'][key]


def stage_forcing(c, state, work):
    prefix = c['forcing']['prefix']
    selected = years(c)
    stage_owned = c['forcing'].get('publication', 'shared') == 'stage'
    full_checks = c.get('execution', {}).get('checks') != 'inputs_once'
    if c['forcing']['mode'] == 'reuse':
        files = annual(prefix, selected)
        outputs = {'prefix': prefix, 'files': files}
        outputs['diagnostic_files'] = [str(x) for x in sorted(work.glob('metsim_*.ini'))] + [str(work/'forcing.json')]
        # The model and the standalone forcing adapter both preflight reused inputs.
        # A caller merely resolving annual filenames has no producer receipt.
        if 'preflight' in state:
            outputs['configuration'] = configuration('reused', accepted_inputs=state['preflight']['inputs'], forcing_files=files)
        return outputs

    records = {}
    for entry in state.get('stages', {}).get('forcing', {}).get('history', []):
        checkpoint = Path(entry['directory'])/'forcing.json'
        if checkpoint.is_file():
            records.update(json.loads(checkpoint.read_text()))
    grid = checks.domain(c['vic']['domain']) if full_checks else None
    for year, record in records.items():
        if fingerprint([record['path']]) != record['fingerprint']:
            raise ValueError(f'Accepted forcing changed: {record["path"]}')
        if 'configuration' in record:
            verify_configuration(record['configuration'])
        if full_checks:
            checks.series([record['path']], grid, checks.FORCING_UNITS,
                          f'{year}-01-01', f'{year}-12-31', hours=6)

    def check_targets():
        if stage_owned:
            return
        for year in selected:
            target = Path(f'{prefix}{year}.nc')
            record = records.get(str(year))
            if target.is_symlink() and record and target.resolve() == Path(record['path']).resolve():
                continue
            if record and owns_target(target, record):
                continue
            require_unused_forcing_targets(prefix, [year])

    check_targets()
    json_write(work/'forcing.json', records)
    prefix_path = work/'forcing'/Path(prefix).name
    gp = None
    for year in selected:
        if str(year) in records:
            continue
        cp = read_ini(c['forcing']['config'])
        cp['paths'].update(domain_path=c['vic']['domain'], work_dir=str(work/'metsim'),
                           final_forcing_dir=str(prefix_path.parent), final_prefix=prefix_path.name,
                           initial_state_path=c['forcing']['initial_state'])
        if c['forcing']['daily_dir']:
            cp['paths']['daily_forcing_dir'] = c['forcing']['daily_dir']
            cp['paths']['daily_file_template'] = c['forcing']['daily_template']
        if c['forcing']['elevation']:
            cp['paths']['elev_source'] = c['forcing']['elevation']
        if c['forcing'].get('source_name'):
            if not cp.has_section('source'):
                cp.add_section('source')
            cp['source']['name'] = c['forcing']['source_name']
        cp['time'].update(start_year=str(year), end_year=str(year))
        if gp is None:
            gp = set_gp(c['vic']['global_template'], work/'global.txt', {'FORCING1': str(prefix_path)})
        cp['vic']['global_param'] = gp
        cfg = write_ini(cp, work/f'metsim_{year}.ini')
        metsim_configuration = configuration('generated', metsim_configuration=[cfg], metsim_global=[gp])
        cmd = [c['runtime']['metsim_python'] or c['runtime']['python'],
               str(ROOT/'scripts/metsim/run_metsim.py'), '--config', cfg]
        record_configuration_attempt(work, 'forcing', metsim_configuration, year=year)
        run_command(cmd, work/f'metsim_{year}.log', runtime_env(c))
        path = f'{prefix_path}{year}.nc'
        if full_checks:
            checks.series([path], grid, checks.FORCING_UNITS,
                          f'{year}-01-01', f'{year}-12-31', hours=6)
        verify_configuration(metsim_configuration)
        records[str(year)] = {'path': path, 'fingerprint': fingerprint([path]), 'configuration': metsim_configuration}
        json_write(work/'forcing.json', records)
    if stage_owned:
        # Deliver this attempt's validated files directly. A resumed attempt may
        # need accepted years from older attempts under the same annual prefix.
        prefix_path.parent.mkdir(parents=True, exist_ok=True)
        for year in selected:
            source = Path(records[str(year)]['path'])
            target = Path(f'{prefix_path}{year}.nc')
            if source.resolve() == target.resolve():
                continue
            with source.open('rb') as src, target.open('xb') as dest:
                shutil.copyfileobj(src, dest)
            if full_checks:
                checks.series([str(target)], grid, checks.FORCING_UNITS,
                              f'{year}-01-01', f'{year}-12-31', hours=6)
            records[str(year)].update(path=str(target), fingerprint=fingerprint([target]))
            json_write(work/'forcing.json', records)
        prefix = str(prefix_path)
    else:
        # Copy publication records ownership before the atomic no-clobber step.
        Path(prefix).parent.mkdir(parents=True, exist_ok=True)
        check_targets()
        for year in selected:
            target = Path(f'{prefix}{year}.nc')
            record = records[str(year)]
            publish_forcing(record['path'], target, record,
                            lambda: json_write(work/'forcing.json', records))
    files = annual(prefix, selected)
    evidence = configuration('generated', forcing_checkpoint=[work/'forcing.json'], forcing_files=files)
    for year in selected:
        producer = records[str(year)].get('configuration')
        if producer is None:
            evidence.setdefault('unrecorded_years', []).append(year)
        else:
            for role, entries in producer['files'].items():
                evidence['files'].setdefault(role, []).extend(dict(item, year=year) for item in entries)
    return {'prefix': prefix, 'files': files, 'configuration': evidence,
            'diagnostic_files': [str(x) for x in sorted(work.glob('metsim_*.ini'))] + [str(work/'forcing.json')]}


def stage_vic(c, state, work):
    start, end = date.fromisoformat(c['case']['start']), date.fromisoformat(c['case']['end'])
    updates = {'DOMAIN': c['vic']['domain'], 'PARAMETERS': c['vic']['parameters'],
               'FORCING1': output(state, 'forcing', 'prefix'), 'LOG_DIR': str(work),
               'RESULT_DIR': str(work), 'CALENDAR': 'standard', 'OUTFILE': 'fluxes',
               'AGGFREQ': 'NDAYS 1', 'OUT_FORMAT': 'NETCDF4'}
    for prefix, d in [('START', start), ('END', end)]:
        updates.update({prefix+'YEAR': d.year, prefix+'MONTH': d.month, prefix+'DAY': d.day})
    gp = set_gp(c['vic']['global_template'], work/'global.txt', updates)
    evidence = configuration('executed', accepted_inputs=state.get('preflight', {}).get('inputs'),
                             vic_global=[gp], vic_domain=[c['vic']['domain']], vic_parameters=[c['vic']['parameters']])
    sys.path.insert(0, str(ROOT/'scripts/workflow'))
    from vic_launcher import run_vic_command
    env = runtime_env(c)
    saved = os.environ.copy()
    record_configuration_attempt(work, 'vic', evidence)
    started_utc = datetime.now(timezone.utc).isoformat()
    started = time.perf_counter()
    try:
        os.environ.clear()
        os.environ.update(env)
        run_vic_command(str(ROOT), c['vic']['binary'], gp,
                        log_prefix=c['case']['id'], failure_log_dir=str(work))
    finally:
        os.environ.clear()
        os.environ.update(saved)
    elapsed = time.perf_counter() - started
    timing = work/'vic_timing.json'
    json_write(timing, {'status': 'complete', 'started_utc': started_utc,
                       'completed_utc': datetime.now(timezone.utc).isoformat(),
                       'wall_seconds': elapsed, 'threads': int(env['OMP_NUM_THREADS']),
                       'launch_mode': c['runtime']['launch_mode'], 'binary': c['vic']['binary'],
                       'measurement': 'Local VIC process wall time'})
    print(f"VIC completed: {elapsed:.3f} seconds; OMP_NUM_THREADS={env['OMP_NUM_THREADS']}", flush=True)
    evidence['files'].update(configuration('executed', vic_timing=[timing])['files'])
    return {'files': [str(p) for p in sorted(work.glob('fluxes.*.nc'))], 'timing': str(timing),
            'configuration': evidence, 'diagnostic_files': [str(work/'global.txt'),str(timing)]}


def routing_config(c):
    cp = read_ini(c['rvic']['parameters_template'])
    cp['DOMAIN']['FILE_NAME'] = c['rvic']['domain']
    cp['ROUTING']['FILE_NAME'] = c['rvic']['routing']
    cp['POUR_POINTS']['FILE_NAME'] = c['rvic']['stations']
    cp['UH_BOX']['FILE_NAME'] = c['rvic']['uh_box']
    return cp


def stage_parameters(c, state, work):
    if c['rvic']['parameter_file']:
        evidence = configuration('reused', accepted_inputs=state.get('preflight', {}).get('inputs'),
                                 rvic_parameter_source=[c['rvic']['parameter_file']])
        path = str(work/'parameters.nc')
        record_configuration_attempt(work, 'parameters', evidence)
        shutil.copyfile(c['rvic']['parameter_file'], path)
        return {'parameter': path, 'files': [path], 'configuration': evidence}
    cp = routing_config(c)
    cp['OPTIONS'].update(CASEID=c['case']['id'], GRIDID=c['case']['id'],
                         CASE_DIR=str(work/'rvic'), TEMP_DIR=str(work/'temp'), CLEAN='False')
    cp['ROUTING']['OUTPUT_INTERVAL'] = '86400'
    cfg = write_ini(cp, work/'parameters.cfg')
    evidence = configuration('generated', rvic_parameters_configuration=[cfg])
    from rvic.parameters import parameters
    record_configuration_attempt(work, 'parameters', evidence)
    parameters(cfg)
    files = list((work/'rvic'/'params').glob('*.nc'))
    if len(files) != 1:
        raise ValueError(f'Expected one generated RVIC parameter file, got {files}')
    return {'parameter': str(files[0]), 'files': [str(files[0])], 'configuration': evidence,
            'diagnostic_files': [str(work/'parameters.cfg')]}


def stage_convolution(c, state, work):
    cp = read_ini(c['rvic']['convolution_template'])
    cp['OPTIONS'].update(CASE_DIR=str(work/'rvic'), CASEID=c['case']['id'],
                         CASESTR=c['case']['id'], CALENDAR='standard', RUN_TYPE='drystart',
                         RUN_STARTDATE=c['case']['start']+'-00', STOP_OPTION='end',
                         STOP_N='0', STOP_DATE='-999', REST_OPTION='end', REST_N='0', REST_DATE='-999')
    cp['DOMAIN']['FILE_NAME'] = c['rvic']['domain']
    cp['INITIAL_STATE']['FILE_NAME'] = 'None'
    cp['PARAM_FILE']['FILE_NAME'] = output(state, 'parameters', 'parameter')
    file_list = work/'vic_files.json'
    json_write(file_list, output(state, 'vic', 'files'))
    for key in ('DATL_PATH', 'DATL_FILE', 'START', 'END'):
        cp['INPUT_FORCINGS'].pop(key, None)
    cp['INPUT_FORCINGS'].update(DATL_FILE_LIST=str(file_list),
                               DATL_START_DATE=c['case']['start'], DATL_END_DATE=c['case']['end'],
                               TIME_VAR='time', LATITUDE_VAR='lat', LONGITUDE_VAR='lon',
                               DATL_LIQ_FLDS='OUT_RUNOFF, OUT_BASEFLOW')
    cp['HISTORY'].update(RVICHIST_NTAPES='1', RVICHIST_MFILT='365', RVICHIST_NHTFRQ='1',
                         RVICHIST_AVGFLAG='A', RVICHIST_OUTTYPE='array', RVICHIST_UNITS='m3/s')
    cfg = write_ini(cp, work/'convolution.cfg')
    evidence = configuration('executed', rvic_convolution_configuration=[cfg], vic_file_list=[file_list])
    from rvic.convolution import convolution
    record_configuration_attempt(work, 'convolution', evidence)
    convolution(cfg)
    return {'files': [str(p) for p in sorted((work/'rvic'/'hist').glob('*.nc'))], 'configuration': evidence,
            'diagnostic_files': [str(work/'convolution.cfg'),str(file_list)]}


def stage_analysis(c, state, work):
    from analyze_results import generate
    return generate(c, state, work)


def validate_stage(stage, c, state, outputs):
    files = outputs['files']
    if not files or not all(Path(p).is_file() for p in files):
        raise ValueError(f'{stage}: missing output files')
    if 'configuration' in outputs:
        verify_configuration(outputs['configuration'])
    # Forcing was checked at its producer/reuse boundary. Analysis checks Q
    # while loading it for export; another scan here would read the same data.
    if c.get('execution', {}).get('checks') == 'inputs_once' or stage not in ('vic', 'parameters'):
        return
    grid = checks.domain(c['vic']['domain'])
    start, end = c['case']['start'], c['case']['end']
    if stage == 'vic':
        checks.series(files, grid, checks.RUNOFF_UNITS, start, end)
    elif stage == 'parameters':
        checks.parameters(outputs['parameter'], checks.domain(c['rvic']['domain']), state['preflight']['stations'],
                          c['rvic']['stations'], c['rvic']['domain'],
                          require_active_sources=c['rvic'].get('domain_scope', 'full') == 'subset')


def initialize(c, report):
    run = Path(c['case']['output_root'])/c['case']['id']/(datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+uuid.uuid4().hex[:8])
    ensure_writable_output(run)
    (run/'logs').mkdir(parents=True)
    (run/'snapshots').mkdir()
    # Store both exact source templates and resolved case settings.
    for section, key in [('vic', 'global_template'), ('rvic', 'parameters_template'),
                          ('rvic', 'convolution_template'), ('forcing', 'config')]:
        src = c[section].get(key)
        if src and Path(src).is_file():
            shutil.copyfile(src, run/'snapshots'/f'{section}_{Path(src).name}')
    shutil.copyfile(c['source_config'], run/'snapshots'/'case.ini')
    json_write(run/'case.json', c)
    json_write(run/'manifest.json', {'version': 1, 'preflight': report, 'stages': {}})
    return run


def finish_stage_timing(timing, execution_start):
    finished = time.perf_counter() - execution_start
    timing.update(finished_utc=datetime.now(timezone.utc).isoformat(),
                  finished_offset_s=finished, wall_seconds=finished - timing['started_offset_s'])


def execute(run, initial_report=None):
    c = json.loads((run/'case.json').read_text())
    with open(run/'.lock', 'w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        state = json.loads((run/'manifest.json').read_text())
        report = initial_report if initial_report is not None else preflight(c)
        if initial_report is not None and fingerprint(report['inputs']) != report['inputs']:
            raise ValueError('Inputs/configuration/code changed after input preflight')
        if report['inputs'] != state['preflight']['inputs']:
            raise ValueError('Inputs/configuration/code changed since run creation; create a new run')
        if load_case(c['source_config'], output_root_default=c['case']['output_root']) != c:
            raise ValueError('Case configuration changed; create a new run')
        execution_id = uuid.uuid4().hex
        execution_start = time.perf_counter()
        state['timing_execution_id'] = execution_id
        json_write(run/'manifest.json', state)
        invalid = False
        stages = STAGES
        for stage in stages:
            previous = state['stages'].get(stage)
            dependencies = {name: state['stages'][name]['directory']
                            for name in stages[:stages.index(stage)]}
            if not invalid and previous and previous.get('status') == 'complete':
                try:
                    if previous.get('dependencies') != dependencies:
                        raise ValueError('Upstream stage attempt changed')
                    if fingerprint(previous['outputs']['files']) != previous['fingerprints']:
                        raise ValueError('Product file changed')
                    validate_stage(stage, c, state, previous['outputs'])
                    print(f'[reuse] {stage}', flush=True)
                    continue
                except (ValueError, OSError, KeyError) as exc:
                    print(f'[invalidate] {stage}: {exc}', flush=True)
            invalid = True
            attempt = run/'stages'/stage/uuid.uuid4().hex[:8]
            attempt.mkdir(parents=True)
            history = list(previous.get('history', [])) if previous else []
            if previous:
                history.append({k: v for k, v in previous.items() if k != 'history'})
            timing = {'execution_id': execution_id, 'started_utc': datetime.now(timezone.utc).isoformat(),
                      'started_offset_s': time.perf_counter() - execution_start}
            entry = {'status': 'running', 'directory': str(attempt),
                     'history': history, 'dependencies': dependencies, 'timing': timing}
            state['stages'][stage] = entry
            json_write(run/'manifest.json', state)
            json_write(run/'status.json', {'status': 'running', 'stage': stage})
            print(f'[run] {stage}: {attempt}', flush=True)
            try:
                run_command([c['runtime']['python'], '-B', str(Path(__file__).with_name('_simulation_worker.py')),
                             'stage', str(attempt)], attempt/'stage.log', runtime_env(c))
                outputs = json.loads((attempt/'outputs.json').read_text())
                validate_stage(stage, c, state, outputs)
                entry.update(status='complete', outputs=outputs, fingerprints=fingerprint(outputs['files']))
                finish_stage_timing(timing, execution_start)
                json_write(run/'manifest.json', state)
            except (Exception, KeyboardInterrupt) as exc:
                attempt_config = attempt/'configuration_attempt.json'
                details = {'attempted_configuration': str(attempt_config)} if attempt_config.is_file() else {}
                status = 'interrupted' if isinstance(exc, KeyboardInterrupt) else 'failed'
                entry.update(status=status, error=str(exc), **details)
                finish_stage_timing(timing, execution_start)
                json_write(run/'manifest.json', state)
                json_write(run/'status.json', {'status': status, 'stage': stage, 'log': str(attempt/'stage.log'), **details})
                raise
        report_path = str(Path(state['stages']['analysis']['directory'])/'report.json')
        evidence = configuration_receipt(run, {name: entry['outputs']['configuration']
            for name, entry in state['stages'].items() if 'configuration' in entry['outputs']})
        json_write(run/'status.json', {'status': 'complete', 'report': report_path,
                                       'analysis': str(Path(state['stages']['analysis']['directory'])), **evidence})
        print(json.dumps({'status': 'complete', 'report': report_path}, ensure_ascii=False, indent=2))
