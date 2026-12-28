"""Shared modeling requirements, spatial review and independent run control."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys

from scripts.orchestration.engine_json import ensure_writable_output

from .modeling_requests import CALIBRATION_FIELDS, SPATIAL_FIELDS, EmptyDraftError, ModelingRequests, check_draft
from .workbench_registration import (load_archive_root, load_registration, load_spatial_settings, load_workflow_settings,
                                     read_object as _object, workbench_data_cache_default, workbench_output_root)
from .workflow import BasinWorkflow, WORKBENCH_PURPOSES, fingerprint, read, require_workbench_domain, require_workbench_purpose

PROJECT = Path(__file__).resolve().parents[1]


def _settings(args):
    return load_registration(PROJECT, registration=args.registration, runtime=args.runtime,
                             spatial_config=args.spatial_config, workflow_config=args.workflow_config)


def _configure_gis():
    # Same Conda-specific projection data and routing package as the web server.
    os.environ['PROJ_DATA'] = str(Path(sys.prefix)/'share/proj')
    os.environ['GDAL_DATA'] = str(Path(sys.prefix)/'share/gdal')
    os.environ.pop('PROJ_LIB', None)
    routing = str(PROJECT/'preprocessing/rvic_route_prep/src')
    if routing not in sys.path:
        sys.path.insert(0, routing)


def _spatial(runtime, spatial_config, workflow_config):
    settings = load_spatial_settings(spatial_config)
    if not settings.get('merit_root'):
        raise ValueError('The spatial registration is missing merit_root.')
    _configure_gis()
    from .merit import MeritStore
    from .spatial import SpatialService
    return SpatialService(
        MeritStore(settings, runtime, data_cache_default=workbench_data_cache_default(settings, PROJECT),
                   config_path=spatial_config),
        workflow_config,
    )


def _capabilities(runtime, spatial, workflow, *, registration=None):
    from .calibration_support import MAX_EVALUATIONS, calibration_capabilities
    _configure_gis()
    from .merit import REACH_SEARCH_RADIUS_M, cache_root
    from .stations import DEFAULTS

    calibration = calibration_capabilities()
    path_errors = {}

    def report_path(field, resolve, *args, **kwargs):
        try:
            return resolve(*args, **kwargs)
        except (OSError, ValueError, RuntimeError) as error:
            path_errors[field] = str(error)
            return None

    spatial_config = {}
    if spatial.is_file():
        spatial_config = report_path('spatial_config', load_spatial_settings, spatial) or {}
    settings = {}
    if workflow.is_file():
        settings = _object(workflow)
        resolved = report_path('workflow_sources', load_workflow_settings, workflow, settings=settings)
        if resolved is not None:
            settings = resolved

    def registered_object(config, key):
        value = config.get(key)
        return value if isinstance(value, dict) else {}

    preparation = registered_object(settings, 'input_preparation')
    runtime_settings = registered_object(preparation, 'runtime')

    archive_root = report_path('task_archive_root', load_archive_root, PROJECT, registration=registration)
    output_root = archive_root
    if archive_root is None and 'task_archive_root' not in path_errors:
        output_root = report_path('output_root', workbench_output_root, settings, PROJECT)

    def resolve_data_cache():
        default = workbench_data_cache_default(spatial_config, PROJECT)
        return cache_root(spatial_config, 'data_cache_root', default or runtime.resolve())

    data_cache = report_path('data_cache_root', resolve_data_cache)
    display_cache = report_path('display_cache_root', cache_root, spatial_config, 'display_cache_root', data_cache)
    if display_cache is None:
        path_errors.setdefault('display_cache_root', 'display_cache_root requires a valid data_cache_root.')
    interpreters = {key: os.access(path, os.X_OK) if isinstance(path, str) and path else False
                    for key, path in runtime_settings.items() if key.endswith('_python') or key in ('python', 'vic_binary')}
    interpreters['calibration_python'] = bool(settings.get('calibration_python') and
                                              os.access(settings['calibration_python'], os.X_OK))
    return dict(
        schema_version=1, purposes=WORKBENCH_PURPOSES, extraction_modes=('merit',), grid_degrees=.1,
        registration=dict(control_root=str(runtime), spatial_config=str(spatial), workflow_config=str(workflow),
                          output_root=str(output_root) if output_root is not None else None,
                          data_cache_root=str(data_cache) if data_cache is not None else None,
                          display_cache_root=str(display_cache) if display_cache is not None else None,
                          path_errors=path_errors,
                          spatial_registered=bool(spatial_config), workflow_enabled=settings.get('enabled') is True,
                          merit_root_readable=bool(spatial_config.get('merit_root') and
                                                  Path(spatial_config['merit_root']).is_dir()),
                          grdc_catalog_readable=bool(spatial_config.get('grdc_stations') and
                                                     Path(spatial_config['grdc_stations']).is_file()),
                          sources=sorted(registered_object(preparation, 'sources')),
                          vicglobal_regions=sorted(registered_object(settings, 'vicglobal_regions')),
                          vicglobal_sources=([] if 'workflow_sources' in path_errors
                                             else sorted(registered_object(settings, 'vicglobal_sources'))),
                          executables=interpreters),
        reach_search_radius_m=REACH_SEARCH_RADIUS_M,
        suggestions=dict(point=dict(DEFAULTS, name='', reference_area_km2=None), calibration=calibration),
        fields=dict(space=sorted(SPATIAL_FIELDS), calibration=sorted(CALIBRATION_FIELDS),
                    common=['task_name', 'purpose', 'period.start', 'period.end']),
        confirmation=dict(required_field_example=check_draft({})[0],
                          numeric_evaluation_bounds=[calibration['minimum_evaluations'], MAX_EVALUATIONS],
                          merit_route_confirmation=True),
    )


def _state_args(parser, *, revision=True):
    parser.add_argument('--draft-id', required=True)
    if revision:
        parser.add_argument('--revision', type=int, required=True)


def parser():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--registration', type=Path, help='Local execution registry')
    cli.add_argument('--spatial-config', type=Path, help='Override the registered spatial configuration')
    cli.add_argument('--workflow-config', type=Path, help='Override the registered workflow configuration')
    cli.add_argument('--runtime', type=Path, help='Override the registered control directory')
    commands = cli.add_subparsers(dest='action', required=True)
    commands.add_parser('capabilities', help='List supported settings and readiness of local registration')
    register = commands.add_parser('register-task', help='Register a trusted batch task before the first agent turn')
    register.add_argument('--request', required=True, help='Original task description')
    draft = commands.add_parser('draft', help='Save a complete or partial requirements JSON as a new revision')
    draft.add_argument('--input', type=Path, required=True)
    draft.add_argument('--draft-id')
    draft.add_argument('--logical-task-id', help='Attach the first draft to a task registered on this control root')
    draft.add_argument('--revision', type=int, help='Current revision required when replacing a draft')
    _state_args(commands.add_parser('show-draft', help='Read the current requirements and missing fields'), revision=False)
    _state_args(commands.add_parser('candidates', help='List spatial candidates from the registered local sources'))
    show_candidates = commands.add_parser('show-candidates', help='Read all persisted MERIT candidate evidence')
    _state_args(show_candidates)
    show_candidates.add_argument('--candidate-set-id', required=True)
    prepare = commands.add_parser('prepare', help='Verify the recommended or explicitly selected MERIT reach')
    _state_args(prepare)
    prepare.add_argument('--candidate-set-id', required=True)
    prepare.add_argument('--candidate-id', help='Explicit MERIT reach candidate when user selection is needed')
    commands.add_parser('show-space', help='Read persisted spatial evidence').add_argument('--evidence-id', required=True)
    confirm = commands.add_parser('confirm', help='Record user confirmation of the requirements and spatial evidence')
    _state_args(confirm)
    confirm.add_argument('--draft-digest', required=True)
    confirm.add_argument('--evidence-id', required=True)
    confirm.add_argument('--evidence-digest', required=True)
    confirm.add_argument('--authorization', required=True, help='User confirmation of this exact configuration')
    confirm.add_argument('--spatial-authorization', help='User confirmation of the reach and outlet when spatial review is required')
    plan = commands.add_parser('plan', help='Assemble a run plan from a confirmed version')
    _state_args(plan)
    plan.add_argument('--configuration-digest', required=True)
    submit = commands.add_parser('submit', help='Queue the confirmed plan on an independent execution host')
    submit.add_argument('--receipt-id', required=True)
    submit.add_argument('--plan-digest', required=True)
    submit.add_argument('--idempotency-key', required=True)
    submit.add_argument('--budget', type=Path, help='Optional wall-clock budget JSON')
    retry = commands.add_parser('retry', help='Create a fresh plan after a failed run without expanding its budget')
    retry.add_argument('--receipt-id', required=True)
    retry.add_argument('--plan-digest', required=True)
    retry.add_argument('--authorization', required=True, help='User authorization to create a fresh attempt')
    for action, help_text in (
        ('status', 'Read effective numerical status and progress'),
        ('result', 'Read exact result and evidence references'),
        ('cancel', 'Cancel the selected numerical run'),
        ('resume', 'Resume an unchanged run on the execution host'),
    ):
        commands.add_parser(action, help=help_text).add_argument('--run-id', required=True)
    delivery = commands.add_parser('delivery', help='Record a result summary that the assistant has already delivered')
    delivery.add_argument('--run-id', required=True)
    delivery.add_argument('--summary', required=True)
    diagnose = commands.add_parser('diagnose', help='Read diagnostic evidence with a registered diagnostic tool')
    diagnose.add_argument('--input', type=Path, required=True, help='JSON with tool and arguments; arguments contain the exact Run IDs')
    commands.add_parser('serve', help='Run the execution host in the foreground outside the Harness')
    return cli


def _diagnose(workflow, path):
    from .diagnostic_tools import TOOLS, run_call
    request = _object(path)
    name, arguments = request.get('tool'), request.get('arguments')
    if request.keys() != {'tool', 'arguments'} or name not in {entry['name'] for entry in TOOLS} or not isinstance(arguments, dict):
        raise ValueError('Select a registered diagnostic tool and provide JSON arguments.')
    if 'run_id' not in arguments:
        return run_call(workflow, name, arguments, {'_native_scientific_access':True})
    primary = arguments['run_id']
    comid = read(workflow.record_path(primary))['contract']['comid']
    run_ids = [primary, *arguments.get('comparison_run_ids', [])]
    return run_call(workflow, name, arguments, {'basin': {'comid': comid}, 'registered_run_ids': run_ids})


def _reviewed_evidence(spatial, settings, confirmed):
    evidence = spatial.evidence(confirmed['evidence_id'])
    if evidence['evidence_digest'] != confirmed['evidence_digest']:
        raise ValueError('The spatial evidence has changed. Review and confirm it again.')
    if fingerprint(settings) != confirmed['settings_hash'] or fingerprint(spatial.store.config) != confirmed['spatial_settings_hash']:
        raise ValueError('The local workflow or spatial registration has changed. Create and confirm a new revision.')
    require_workbench_domain(evidence['report'])
    return evidence


def dispatch(args):
    runtime, spatial_config, workflow_config = _settings(args)
    action = args.action
    if action == 'capabilities':
        return _capabilities(runtime, spatial_config, workflow_config, registration=args.registration)
    ensure_writable_output(runtime)
    archive_root = load_archive_root(PROJECT, registration=args.registration)
    if action == 'show-space':
        return _spatial(runtime, spatial_config, workflow_config).summary(args.evidence_id)
    if action in ('serve', 'status', 'result', 'cancel', 'resume', 'diagnose', 'delivery'):
        workflow = BasinWorkflow(None, runtime, workflow_config, archive_root=archive_root)
        if action == 'serve':
            return workflow.serve()
        if action == 'resume':
            receipt = workflow.resume(args.run_id, via_host=True)
            return dict(workflow.summary(args.run_id), submitted=receipt.get('submitted', False))
        if action == 'cancel':
            workflow.cancel(args.run_id)
            return workflow.summary(args.run_id)
        if action == 'diagnose':
            return _diagnose(workflow, args.input)
        if action == 'status':
            return workflow.summary(args.run_id)
        if action == 'delivery':
            return workflow.mark_delivered(args.run_id, args.summary)
        return getattr(workflow, action)(args.run_id)

    archive = BasinWorkflow(None, runtime, workflow_config, archive_root=archive_root) if archive_root else None
    requests = ModelingRequests(runtime, archive=archive)
    if action == 'register-task':
        return requests.register_task(args.request)
    if action == 'draft':
        return requests.draft(_object(args.input), draft_id=args.draft_id, previous_revision=args.revision,
                              logical_task_id=args.logical_task_id)
    if action in ('submit', 'retry'):
        link, confirmed = requests.submission(args.receipt_id, args.plan_digest)
        workflow = BasinWorkflow(None, runtime, workflow_config, archive_root=archive_root)
        run = read(workflow.record_path(link['run_id']))
        if action == 'retry' or run['status'] == 'planned':
            require_workbench_purpose(run['contract'].get('purpose'))
            spatial = _spatial(runtime, spatial_config, workflow_config)
            _reviewed_evidence(spatial, load_workflow_settings(workflow_config), confirmed)
            if 'model_fingerprints' in link and 'model_fingerprints' not in run:
                from .workbench_config import verify_model_fingerprints
                verify_model_fingerprints(link['model_fingerprints'])
            workflow.store = spatial.store
        if action == 'retry':
            if not args.authorization.strip() or len(args.authorization) > 1000:
                raise ValueError('Record evidence that the user authorized a new attempt (up to 1000 characters).')
            new = workflow.retry(link['run_id'])
            receipt = requests.save_plan(new['id'], new['plan_digest'], confirmed,
                                         model_fingerprints=link.get('model_fingerprints'),
                                         logical_task_id=new.get('logical_task_id', run.get('logical_task_id')),
                                         retry=dict(previous_run_id=link['run_id'],
                                                    authorization=args.authorization.strip()))
            return dict(receipt, status=new['status'])
        budget = _object(args.budget) if args.budget else None
        if run['status'] == 'planned' and budget is not None:
            budget_ack = budget.get('authorization')
            approvals = (confirmed.get('authorization'), confirmed.get('spatial_authorization'))
            if isinstance(budget_ack, str) and any(
                    isinstance(approval, str) and budget_ack.split() == approval.split() for approval in approvals):
                raise ValueError('Spatial confirmation and total time-limit authorization used the same evidence. Display this draft and the spatial review map, then save a new revision after explicit user confirmation.')
        inherited = link.get('retry', {}).get('budget') if 'inherited_budget' not in run else None
        if inherited:
            if budget is not None:
                raise ValueError('The new attempt retains the original total wall-clock deadline; omit --budget.')
            budget = inherited
        receipt = workflow.start(link['run_id'], idempotency_key=args.idempotency_key, budget=budget,
                                 via_host=True, expected_plan_digest=args.plan_digest)
        original = receipt.get('submitted_attempt') if receipt.get('idempotent') else receipt.get('attempt')
        return dict(workflow.summary(link['run_id']), submitted=receipt.get('submitted', False),
                    idempotent=receipt.get('idempotent', False), submitted_attempt=original)
    state = requests.get(args.draft_id, getattr(args, 'revision', None))
    if action == 'show-draft':
        return state
    spatial = _spatial(runtime, spatial_config, workflow_config)
    if action == 'candidates':
        return requests.candidates(state, spatial)
    if action == 'show-candidates':
        return requests.candidate_evidence(state, spatial, args.candidate_set_id)
    if action == 'prepare':
        return requests.prepare(state, spatial, args.candidate_set_id, args.candidate_id)
    settings = load_workflow_settings(workflow_config)
    if action == 'confirm':
        configuration = requests.confirm(state, spatial, draft_digest=args.draft_digest, evidence_id=args.evidence_id,
                                         evidence_digest=args.evidence_digest, authorization=args.authorization,
                                         settings=settings, spatial_authorization=args.spatial_authorization)
        return dict(configuration, configuration_path=str(requests.confirmed_path(state)))
    confirmed = requests.confirmed(state, args.configuration_digest)
    evidence = _reviewed_evidence(spatial, settings, confirmed)
    configuration = confirmed['configuration']
    purpose = configuration['purpose']
    if purpose == 'calibration':
        # A previously confirmed choice is implicit SCE-UA in historical files.
        configuration = dict(configuration, calibration={'algorithm': 'sceua', **configuration['calibration']})
    workflow = BasinWorkflow(spatial.store, runtime, workflow_config, archive_root=archive_root)
    context = dict(basin=evidence['report'], draft=configuration)
    result = workflow.plan(context, logical_task_id=state.get('logical_task_id'))
    run = read(workflow.record_path(result['id']))
    if run.get('observation') != confirmed['source_binding'] or run['settings_hash'] != confirmed['settings_hash']:
        raise ValueError('The data or observations used by the plan have changed. Create and confirm a new revision.')
    receipt = requests.save_plan(result['id'], result['plan_digest'], confirmed,
                                 logical_task_id=run.get('logical_task_id'))
    fixed_settings = run['model_settings'].copy()
    fixed_settings.pop('glaciers', None)  # Older plans include this retired display field.
    response = dict(receipt, status=result['status'], contract=result['contract'], readiness=result['readiness'],
                    output_dir=result['output_dir'], fixed_settings=fixed_settings,
                    data_versions=settings['input_preparation'].get('data_versions', {}))
    if purpose == 'calibration':
        from .calibration_support import calibration_resource_overrides, calibration_scheme
        calibration = result['contract']['calibration']
        response['calibration_scheme'] = dict(
            calibration_scheme(calibration.get('parameter_overrides'), algorithm=calibration['algorithm']),
            max_evaluations=calibration['max_evaluations'], **calibration_resource_overrides(calibration),
            candidate_parallelism=run['model_settings']['candidate_parallelism'])
    return response


def main(argv=None):
    from .workbench_readiness import ReadinessBlocked

    args = parser().parse_args(argv)
    try:
        result = dispatch(args)
        if result is not None:
            print(json.dumps(result, ensure_ascii=False, allow_nan=False), flush=True)
        return 2 if isinstance(result, dict) and (result.get('status') == 'blocked'
                                                or result.get('acceptance_status') == 'blocked') else 0
    except EmptyDraftError as error:
        print(json.dumps(dict(status='blocked', command=args.action, code='empty_draft', saved=False,
                              detail=str(error)), ensure_ascii=False), flush=True)
        return 2
    except ReadinessBlocked as error:
        print(json.dumps(dict(status='blocked', command=args.action, readiness=error.readiness),
                         ensure_ascii=False), flush=True)
        return 2
    except (OSError, ValueError, RuntimeError, KeyError, TypeError, ImportError) as error:
        print(json.dumps(dict(status='blocked', command=args.action, detail=str(error)[:3000]),
                         ensure_ascii=False), flush=True)
        return 2
    except KeyboardInterrupt:
        return 130


if __name__ == '__main__':
    raise SystemExit(main())
