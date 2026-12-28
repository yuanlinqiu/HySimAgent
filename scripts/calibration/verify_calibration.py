#!/usr/bin/env python3
"""Independently recompute final metrics and verify retained normal-workflow outputs."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from netCDF4 import Dataset

from model import workflow, checks, flow_table
from observations import sha256, load_observations, select_station
from custom_observations import load_custom_observations
from settings import load_settings
from constraints import ParameterConstraints
from storage import archived_fingerprints_match, verify_archive


def verify_parameter_fields(candidate, source, specs, selected, active):
    """Independently rebuild expected fields, including derived initial water."""
    with Dataset(candidate) as ds, Dataset(source) as original:
        expected = {name: np.ma.asarray(v[:]).copy() for name, v in original.variables.items()}
        changed_depths = []
        for spec in specs:
            name = spec.variable
            data = expected[name]
            selection = np.zeros(data.shape, bool)
            if spec.layer is not None:
                selection[spec.layer] = active
            elif spec.root_zone is not None:
                selection[:, spec.root_zone] = active
            else:
                selection[...] = active
            if spec.mode == 'scale':
                present = np.asarray(np.ma.asarray(original['Cv'][:]).filled(0) > 0)
                present[-1] = False
                selection &= present if data.ndim == 3 else present[:, None, :, :]
                data[selection] = np.asarray(data[selection]*selected[spec.name], dtype=original[name].dtype)
            else:
                data[selection] = np.asarray(selected[spec.name], dtype=original[name].dtype)
            if name == 'depth':
                changed_depths.append(spec.layer)
        for layer in changed_depths:
            old_depth = np.asarray(original['depth'][layer][active], dtype=float)
            water = np.asarray(original['init_moist'][layer][active], dtype=float)
            new_depth = np.asarray(expected['depth'][layer][active], dtype=float)
            expected['init_moist'][layer][active] = np.asarray(water*(new_depth/old_depth), dtype=original['init_moist'].dtype)
        for name, old in expected.items():
            new = np.ma.asarray(ds[name][:])
            if not np.array_equal(np.ma.getmaskarray(old), np.ma.getmaskarray(new)) or not np.ma.allequal(old, new):
                raise ValueError(f'Final parameter field or unchanged values differ: {name}')


def independent_metrics(obs, sim):
    """No calls to SPOTPY or the calibration scoring implementation."""
    obs, sim = np.asarray(obs, float), np.asarray(sim, float)
    if not np.isfinite(obs).all() or not np.isfinite(sim).all():
        raise ValueError('Nonfinite paired flow during independent verification')
    result = dict(kge=None, correlation=None, alpha=None, beta=None,
                  nse=None, log_nse=None, volume_bias_percent=None, volume_error_m3=None)
    if not len(obs):
        return result
    error = sim-obs
    result['volume_error_m3'] = float(error.sum()*86400.)
    if obs.sum() > 0:
        result['volume_bias_percent'] = float(100.*error.sum()/obs.sum())
    denominator = np.dot(obs-obs.mean(), obs-obs.mean())
    if len(obs) > 1 and denominator > 0:
        result['nse'] = float(1-np.dot(error, error)/denominator)
        if obs.mean() > 0 and np.std(sim) > 0:
            components = np.array([np.corrcoef(obs, sim)[0, 1], np.std(sim)/np.std(obs), sim.mean()/obs.mean()])
            result['kge'] = float(1-np.linalg.norm(components-1))
            result.update(zip(('correlation', 'alpha', 'beta'), map(float, components)))
        if obs.mean() > 0:
            epsilon = .01*obs.mean()
            a, b = np.log(obs+epsilon), np.log(sim+epsilon)
            result['log_nse'] = float(1-np.dot(b-a, b-a)/np.dot(a-a.mean(), a-a.mean()))
    return result


def verify(root):
    root = Path(root).resolve()
    preflight = json.loads((root/'preflight.json').read_text())
    summary = json.loads((root/'manifest.json').read_text())
    if summary['preflight'] != preflight:
        raise ValueError('Preflight snapshot and calibration manifest differ')
    settings = load_settings(summary['configuration'])
    if getattr(settings, 'observation_source', 'grdc') == 'custom_d8':
        _, _, observations, _ = load_custom_observations(settings)
    else:
        _, station, _ = select_station(settings.grdc_check, settings.station_id)
        observations = load_observations(settings.grdc_check, station)
    if workflow.fingerprint(preflight['inputs']) != preflight['inputs']:
        raise ValueError('Accepted input/code/environment fingerprints changed')
    best = json.loads((root/'best/manifest.json').read_text())
    trial = Path(best['source_trial'])
    full = Path(best['full_trial'])
    if (trial.parent != root/'trials' or full.parent != root/'best'):
        raise ValueError('Best artifacts are outside this calibration attempt')
    for folder in (trial, full):
        if folder.is_symlink():
            if settings.archive_dir is None:
                raise ValueError('Archived trial lacks a configured destination')
            verify_archive(folder, settings.archive_dir/folder.relative_to(root))
        receipt = json.loads((folder/'persistence.json').read_text())
        if receipt['status'] != 'verified' or set(receipt['artifacts']) != {'Q.csv', 'parameters.json', 'metrics.json', 'vic_parameters.nc'}:
            raise ValueError('Incomplete final persistence receipt')
        for name, checksum in receipt['artifacts'].items():
            if sha256(folder/name) != checksum:
                raise ValueError(f'Changed persisted artifact: {folder/name}')
    for name, checksum in best['artifacts'].items():
        if sha256(root/'best'/name) != checksum:
            raise ValueError(f'Changed best export: {name}')
    selected = json.loads((trial/'parameters.json').read_text())
    if selected != json.loads((full/'parameters.json').read_text()):
        raise ValueError('Best full rerun parameters differ from the selected candidate')
    original = pd.read_csv(trial/'Q.csv', parse_dates=['date']).set_index('date')
    repeated = pd.read_csv(full/'Q.csv', parse_dates=['date']).set_index('date')
    expected = pd.date_range(preflight['simulation_start'], preflight['simulation_end'], name='date')
    if not repeated.index.equals(expected) or not original.index.equals(expected):
        raise ValueError('Full rerun calendar mismatch')
    if not np.allclose(original.to_numpy(float), repeated.to_numpy(float), rtol=1e-10, atol=1e-10, equal_nan=True):
        raise ValueError('Best rerun Q, observations or masks differ from the selected candidate')
    aligned = observations.reindex(expected)
    if not np.allclose(repeated['Q_obs_m3_s'], aligned['discharge_m3_s'], equal_nan=True, rtol=1e-13, atol=1e-13):
        raise ValueError('Final Q contains observations different from the accepted source')
    for period in ('calibration', 'validation'):
        if not np.array_equal(repeated[period+'_mask'], aligned[period+'_mask'].fillna(0)):
            raise ValueError('Final evaluation mask differs from the accepted fixed dates')
    run = Path(json.loads((full/'trial.json').read_text())['simulation_run'])
    state = json.loads((run/'status.json').read_text())
    manifest = json.loads((run/'manifest.json').read_text())
    if state['status'] != 'complete':
        raise ValueError('Best normal-workflow rerun did not complete')
    flow = flow_table(manifest['stages']['convolution']['outputs']['files'], [preflight['outlet']],
                      preflight['simulation_start'], preflight['simulation_end'])
    if not np.allclose(flow[preflight['outlet']], repeated['Q_sim_m3_s'], rtol=1e-13, atol=1e-13):
        raise ValueError('Final Q differs from retained native RVIC flow')
    artifacts = {}
    for stage in ('vic', 'convert', 'convolution', 'validate', 'analysis'):
        if stage in ('convert', 'validate') and stage not in manifest['stages']:
            continue  # Verify retained old trials as well as direct VIC-input runs.
        record = manifest['stages'][stage]
        matches = (archived_fingerprints_match(full, record['fingerprints']) if full.is_symlink()
                   else workflow.fingerprint(record['outputs']['files']) == record['fingerprints'])
        if record['status'] != 'complete' or not matches:
            raise ValueError(f'Missing or changed final full-grid products: {stage}')
        artifacts[stage] = {str(p):sha256(p) for p in record['outputs']['files']}
    saved = json.loads((full/'metrics.json').read_text())
    periods = {}
    for period in ('calibration', 'validation'):
        pairs = repeated.loc[repeated[period+'_mask'] == 1]
        recomputed = independent_metrics(pairs['Q_obs_m3_s'], pairs['Q_sim_m3_s'])
        for name, value in recomputed.items():
            recorded = (saved[period].get(name) if name in ('kge', 'correlation', 'alpha', 'beta')
                        else saved[period]['auxiliary'][name]['value'])
            if (value is None) != (recorded is None) or (value is not None and not np.isclose(value, recorded, rtol=1e-10, atol=1e-10)):
                raise ValueError(f'Independent metric differs: {period}.{name}')
        periods[period] = dict(pairs=len(pairs), metrics=recomputed)
    ledger = json.loads((root/'trials.json').read_text())['trials']
    chosen = next(r for r in ledger if r['trial'] == str(trial))
    if chosen['kge'] != max(r['kge'] for r in ledger):
        raise ValueError('Best candidate was not selected by calibration KGE alone')
    cfg = workflow.load_case(full/'simulation.ini')
    mask = checks.domain(cfg['vic']['domain'])[2]
    source_cfg = workflow.load_case(json.loads((root/'manifest.json').read_text())['simulation_configuration'])
    constraints = ParameterConstraints.from_case(source_cfg, settings.parameters, settings.constraints)
    constraints.validate(selected)
    verify_parameter_fields(full/'vic_parameters.nc', source_cfg['vic']['parameters'], settings.parameters, selected, mask)
    result = dict(status='passed', scope='execution_reproducibility_and_independent_metric_recomputation',
        full_simulation_days=len(repeated), warmup=preflight['warmup'], periods=periods,
        source_trial=str(trial), full_trial=str(full), simulation_run=str(run),
        maximum_absolute_Q_difference=float(np.max(np.abs(original['Q_sim_m3_s']-repeated['Q_sim_m3_s']))),
        full_products=artifacts, preparation=preflight.get('preparation'), validation_used_for_selection=False,
        parameter_constraints='passed', native_warnings=constraints.native_warnings,
        initial_water_warning=constraints.initial_water_warning(selected),
        hydrological_accuracy_acceptance='no_skill_threshold_requested', optimizer_convergence_assessed=False)
    workflow.json_write(root/'independent_acceptance.json', result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', type=Path, required=True)
    args = parser.parse_args()
    result = verify(args.run)
    print(json.dumps({k:v for k,v in result.items() if k != 'full_products'}, indent=2))


if __name__ == '__main__':
    main()
