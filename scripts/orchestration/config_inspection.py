"""Small, read-only views of the registered task's actual configuration parser."""
from datetime import datetime, timezone
from pathlib import Path

from contracts import draft_issues
from engine_json import read_config_json
from request import (MODULES, PROFILE_MANAGED_FIELDS, PROFILE_PATHS, execution_batches,
                     analysis_input_paths, calibration_parallelism, meteorology_source_patterns, normalize,
                     routing_target, stage_graph)
from storage_registration import STORAGE_CONFIG

ROOT = Path(__file__).resolve().parents[2]
SECTIONS = ('overview', 'references', 'paths', 'defaults', 'workflow')


def document_kind(raw):
    """Distinguish generated records from editable requests by content, not filename."""
    if not isinstance(raw, dict):
        return 'unknown'
    if 'provenance' in raw and 'profiles' in raw and 'comid' in raw:
        return 'normalized_request'
    if 'stages' in raw and 'status' in raw:
        return 'run_state'
    if 'basins' in raw and 'runtime' in raw:
        return 'registry'
    if 'request' in raw and 'sources' in raw:
        return 'station_preparation' if 'station_config' in raw else 'input_preparation'
    if 'task' in raw or 'basin' in raw or 'registry' in raw:
        return 'task_request'
    return 'unknown'


def inspect_request(path, section=None):
    """Normalize configuration only: no plan, source inventory, writes or model launch.

    Normalization keeps the owner's existing environment/profile checks and, for
    custom stations, its accepted selection/observation checks. It is not a data
    readiness test and intentionally emits no execution confirmation digest.
    """
    path = Path(path).resolve()
    result = dict(schema_version=1, record_type='task_configuration_summary',
                  generated_utc=datetime.now(timezone.utc).isoformat(),
                  source=str(path), status='blocked', document_kind='unknown',
                  catalog=str(ROOT / 'config/tasks/catalog.json'),
                  validation_scope='request normalization only; custom station checks retained',
                  not_evaluated=['source inventory and coverage', 'model execution',
                                 'hydrological accuracy', 'spin-up adequacy', 'optimizer convergence'],
                  issues=[], next_action=None)
    try:
        raw = read_config_json(path)
        result['document_kind'] = document_kind(raw)
        if result['document_kind'] != 'task_request':
            issue = 'Expected an editable task request; select its owner from catalog.json'
            if result['document_kind'] == 'normalized_request':
                issue = 'Generated snapshot; inspect provenance.request and use the original editable request'
                provenance = raw.get('provenance')
                result['original_request_ref'] = provenance.get('request') if isinstance(provenance, dict) else None
            result['issues'] = [{'field': '$', 'reason': issue}]
            return result
        result['issues'] = draft_issues(raw)
        if result['issues']:
            return result
        request = normalize(path)
        references = dict(request=request['provenance']['request'],
                          registry=request['provenance']['registry'],
                          profiles=request['provenance']['profiles'],
                          schema=str(ROOT / 'config/tasks/request.schema.json'))
        inputs = []
        for stage, sections in PROFILE_PATHS.items():
            for name, keys in sections.items():
                for key in keys:
                    inputs.append(dict(profile=stage, field=f'{name}.{key}',
                                       source=references['profiles'][stage],
                                       path=request['profiles'][stage][name][key]))
        weather = request['profiles']['meteorology']['source']
        if weather.get('mswx_root'):
            inputs.append(dict(profile='meteorology', field='source.mswx_root',
                               source=references['profiles']['meteorology'], path=weather['mswx_root']))
        paths = dict(output_root=request['output_root'],
                     task_dir=str(Path(request['output_root']) / request['task_id']),
                     runtime=request['runtime'], templates=request['templates'], inputs=inputs)
        if request['forcing']['mode'] == 'reuse':
            paths['forcing_prefix'] = request['forcing']['prefix']
        if request.get('analysis'):
            references['evaluation_config'] = request['analysis']['evaluation_config']
            paths['analysis_inputs'] = analysis_input_paths(request['analysis'])
        if 'grdc' in request['profiles']:
            inputs.append(dict(profile='grdc', field='grdc.stations', source=references['profiles']['grdc'],
                               path=request['profiles']['grdc']['grdc']['stations']))
        if request['source_verification'].get('checksums'):
            paths['source_checksums'] = request['source_verification']['checksums']
        overview = {key: request[key] for key in ('task', 'task_id', 'comid', 'period', 'time_policy',
                    'forcing', 'execution_policy', 'meteorology_period', 'data_versions', 'source_verification')}
        overview['routing_dataset'] = request['profiles']['routing']['source']['dataset']
        overview['routing_target'] = routing_target(request)
        overview['meteorology_source'] = dict(dataset=weather['dataset'],
            temporal_mode=weather.get('temporal_mode', 'hourly'),
            precipitation_mode=weather['precipitation_mode'],
            file_patterns=meteorology_source_patterns(weather))
        if weather.get('file_layout') == 'yearly':
            overview['meteorology_source'].update(file_layout='yearly', mswep_root=weather['root'],
                mswx_root=weather['mswx_root'], time_reference_source=weather['time_reference_source'])
        if request.get('analysis'):
            overview['analysis'] = request['analysis']
        if request['task'] == 'calibrate':
            overview['calibration'] = request['calibration']
            overview['candidate_parallelism'] = calibration_parallelism(request)
        defaults = dict(resources={key: dict(value=value, source=request['provenance']['defaults'][key])
                                   for key, value in request['resources'].items()},
                        output_root=dict(value=request['output_root'],
                            source='user' if 'output_root' in raw else str(STORAGE_CONFIG)),
                        execution_policy=dict(value=request['execution_policy'],
                            source='user' if 'execution_policy' in raw else 'task_default'),
                        profile_fields_managed_by_task=dict(profiles=list(MODULES), fields=PROFILE_MANAGED_FIELDS),
                        metsim_history_days=int(request['profiles']['meteorology']['build']['state_days']),
                        meteorology_padding=request['provenance']['meteorology_padding'])
        workflow = dict(depends_on=stage_graph(request), execution_batches=execution_batches(request))
        views = dict(overview=overview, references=references, paths=paths, defaults=defaults, workflow=workflow)
        if section is not None and section not in SECTIONS:
            raise ValueError('Unknown inspection section: ' + section)
        result.update(status='inspected', available_sections=list(SECTIONS),
                      next_action=dict(action='validate', argv=[request['runtime']['python'], '-B',
                          str(ROOT / 'scripts/orchestration/run_task.py'), '--request', str(path), '--validate']))
        result.update({name: views[name] for name in (('overview', 'references') if section is None else (section,))})
    except (ValueError, OSError, KeyError, TypeError, AttributeError) as exc:
        result['issues'] = [{'field': '$', 'reason': str(exc)}]
    return result
