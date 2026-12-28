"""Configuration rules shared by the web workbench and native Harnesses."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path

from .calibration_support import require_observations, verify_observation, workbench_candidate_parallelism
from .workflow import contract, require_workbench_purpose


def normalize_configuration(value, basin):
    """Bind editable model settings to spatial evidence owned by the backend."""
    if not isinstance(value, dict) or len(json.dumps(value, allow_nan=False)) > 4096:
        raise ValueError('The simulation configuration is invalid.')
    if not isinstance(value.get('basin'), dict):
        raise ValueError('The basin information in the simulation configuration is invalid.')
    bound_basin = {'comid': basin['comid']}
    if basin.get('station'):
        bound_basin['station'] = deepcopy(basin['station'])
    target = contract({'basin': bound_basin, 'draft': value})
    name = value.get('task_name', '')
    if not isinstance(name, str):
        raise ValueError('The task name is invalid.')
    name = name.strip()
    if not name or len(name) > 80:
        raise ValueError('Enter a task name of no more than 80 characters.')
    result = dict(task_name=name, basin=bound_basin, period=target['period'], purpose=target['purpose'],
                  grid_degrees=.1)
    if 'calibration' in target:
        result['calibration'] = target['calibration']
    return result


def check_configuration_inputs(configuration, settings):
    """Check observation inputs before accepting a formal configuration."""
    basin = configuration['basin']
    target = contract({'basin': basin, 'draft': configuration})
    if target['purpose'] == 'calibration':
        workbench_candidate_parallelism(target['calibration'], settings)
        return require_observations(target, settings)
    return None


def _model_fingerprints(paths):
    return {str(path): hashlib.sha256(Path(path).read_bytes()).hexdigest() for path in sorted(set(paths))}


def verify_model_fingerprints(expected):
    """Reject changes to the small configuration files recorded by the plan."""
    try:
        changed = _model_fingerprints(expected) != expected
    except OSError as error:
        raise ValueError('The model template or preprocessing configuration registered in the plan is unreadable.') from error
    if changed:
        raise ValueError('The model template or preprocessing configuration changed. Regenerate and review the plan.')


def model_settings(preparation, base, *, point, purpose):
    """Describe and fingerprint the same templates the execution adapter will load."""
    from prepare_inputs import MODEL_FILES, ROOT, profile_files
    from request import ini, resolve

    templates = {key: resolve(preparation.get('model_templates', {}).get(key, str(path)), base)
                 for key, path in MODEL_FILES.items()}
    profiles = profile_files(preparation)
    paths = [*templates.values(), *map(str, profiles.values()),
             str(ROOT/'preprocessing/rvic_route_prep/unit_hydrographs/UH_all.txt')]
    if purpose == 'calibration':
        paths.extend(str(ROOT/path) for path in ('config/calibration/managed-point.defaults.ini',
            'config/calibration/spotpy.example.ini', 'preprocessing/rvic_route_prep/configs/grdc_spatial.ini'))
    fingerprints = _model_fingerprints(paths)
    routing = profiles['routing']
    keys = {'velocity_m_s', 'diffusion_m2_s', 'output_interval_s', 'basin_flowdays', 'cell_flowdays', 'subset_days'}
    options = dict(ini(routing)['rvic'], **preparation.get('profile_overrides', {}).get('routing', {}).get('rvic', {}))
    metsim = ini(templates['metsim'])['metsim']
    vic = dict(line.split(maxsplit=1) for raw in Path(templates['vic_global']).read_text().splitlines()
               if (line := raw.partition('#')[0].strip()) and len(line.split(maxsplit=1)) == 2)
    rvic = ini(templates['convolution'])
    settings = dict(grid_degrees=.1, metsim_step_minutes=int(metsim['time_step_minutes']),
                    vic_steps_per_day=int(vic['MODEL_STEPS_PER_DAY']), vic_calendar=vic['CALENDAR'],
                    rvic_calendar=rvic['OPTIONS']['CALENDAR'], rvic_history_units=rvic['HISTORY']['RVICHIST_UNITS'],
                    merit_routing_options={key: options[key] for key in sorted(keys)},
                    outlet='accepted_point' if point else 'merit_reach')
    verify_model_fingerprints(fingerprints)
    return settings, fingerprints, templates


def verify_configuration_inputs(purpose, binding):
    require_workbench_purpose(purpose)
    if purpose == 'calibration':
        verify_observation(binding)
