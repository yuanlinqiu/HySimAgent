#!/usr/bin/env python3
"""Draft, validate, plan, execute, diagnose or summarize a registered local task."""
import argparse
import json
from pathlib import Path
import signal
import subprocess
import sys

from contracts import empty_draft, draft_issues
from config_inspection import inspect_request, SECTIONS
from engine import execute, task_lock, guard_process_groups
from engine_json import write_json, emit_result, result_destination, read_config_json
from lifecycle import diagnose, launch
from reporting import write_report
from request import calibration_parallelism, normalize, plan, read_json, require, digest, TaskBlocked


def validate(path):
    raw = read_config_json(path)
    issues = draft_issues(raw)
    if not issues:
        try:
            normalized = normalize(path)
            result = plan(normalized)
            issues = [{'field': b['stage'], 'reason': b['reason']} for b in result['blockers']]
            if not issues:
                return dict(status='valid', request_digest=digest(normalized), plan=result, issues=[])
        except (ValueError, OSError, KeyError, TypeError) as exc:
            issues = [{'field': '$', 'reason': str(exc)}]
    return dict(status='blocked', issues=issues, execution_authorized=False)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--request', type=Path)
    action = parser.add_mutually_exclusive_group()
    action.add_argument('--draft', choices=('simulate', 'calibrate'), help='Emit an incomplete structured draft; no interpretation of arbitrary natural language')
    action.add_argument('--validate', action='store_true')
    action.add_argument('--inspect', action='store_true', help='Read-only resolved configuration summary; no source inventory or execution')
    action.add_argument('--execute', action='store_true')
    action.add_argument('--resume', type=Path)
    action.add_argument('--status', type=Path, help='Read-only stored/effective status including dead executors')
    action.add_argument('--report', type=Path, help='Refresh REPORT.md and evidence.json for an idle task; no model execution')
    parser.add_argument('--background', action='store_true', help='Launch a new confirmed task independently of this terminal')
    parser.add_argument('--strict-resume', action='store_true', help='Require the saved request, inputs and accepted products to match')
    parser.add_argument('--confirm', help='Exact request_digest returned by validate/plan; required for new execution and revised resumes')
    parser.add_argument('--plan-out', type=Path)
    parser.add_argument('--result-out', type=Path, help='Write the structured result to a new JSON file, separately from progress output')
    parser.add_argument('--section', choices=SECTIONS, help='Return one --inspect section plus its scope and issues')
    args = parser.parse_args(argv)
    if args.background and not args.execute:
        parser.error('--background requires --execute; an existing task must use --resume')
    if args.strict_resume and not args.resume:
        parser.error('--strict-resume requires --resume')
    if args.plan_out and (args.execute or args.resume or args.status or args.validate or args.report or args.inspect):
        parser.error('--plan-out is for planning/draft only')
    if args.section and not args.inspect:
        parser.error('--section requires --inspect')
    if args.inspect and (not args.request or args.confirm is not None):
        parser.error('--inspect requires --request and does not take --confirm')
    try:
        result_destination(args.result_out)
        if args.inspect:
            result = inspect_request(args.request, args.section)
            emit_result(result, args.result_out)
            return 0 if result['status'] == 'inspected' else 2
        if args.report:
            require(not args.request and args.confirm is None, '--report uses saved evidence, not --request or --confirm')
            require((args.report / 'state.json').is_file(), '--report requires an existing task state.json')
            diagnostic = diagnose(args.report)
            require(not diagnostic['active_executor'], 'Task is active; automatic reports refresh during execution')
            with task_lock(args.report):
                guard_process_groups(args.report)
                result = write_report(args.report, diagnostic)
            emit_result(result, args.result_out); return 0
        if args.draft:
            require(not args.request, '--draft does not read a request')
            result = empty_draft(args.draft)
            if args.plan_out:
                require(not args.plan_out.exists(), 'Refusing to overwrite draft')
                write_json(args.plan_out, result)
            emit_result(result, args.result_out); return 0
        if args.status:
            require(not args.request, '--status is read-only and does not take --request')
            emit_result(diagnose(args.status), args.result_out); return 0
        if args.validate:
            require(args.request, '--validate requires --request')
            result = validate(args.request)
            emit_result(result, args.result_out); return 0 if result['status'] == 'valid' else 2
        require(args.request or args.resume, '--request or --resume is required')
        if args.request:
            request = normalize(args.request, default_output_root=args.resume.resolve().parent if args.resume else None)
        else:
            require((args.resume / 'state.json').is_file(), 'Initialization interrupted: resume with --request <original-request.json>')
            saved = read_json(read_json(args.resume / 'state.json')['request'])
            is_calibration = saved['task'] == 'calibrate'
            require(not is_calibration or {'algorithm', 'candidate_workers'} <= saved['calibration'].keys(),
                    'Saved calibration predates recorded optimizer resource settings. Use its original checkout and '
                    'environment for exact resume or start a new calibration task')
            request = normalize(saved['provenance']['request'], default_output_root=saved['output_root'])
            if is_calibration:
                require(request['calibration'].get('algorithm') == saved['calibration']['algorithm'],
                        'Calibration algorithm changed; validate the revised request and resume with --request and --confirm')
                require(calibration_parallelism(request) == calibration_parallelism(saved),
                        'Calibration resource settings changed; validate the revised request and resume with --request and --confirm')
        if args.execute or args.resume:
            if args.execute or args.request or args.confirm is not None:
                require(args.confirm == digest(request), 'Confirmation digest missing or changed; run --validate/plan and supply --confirm <request_digest>')
            task = args.resume or Path(request['output_root']) / request['task_id']
            require(task.resolve() == (Path(request['output_root']) / request['task_id']).resolve(), 'Request output_root/task_id differs from resume directory')
            if args.background:
                require(plan(request)['status'] == 'planned', 'Task plan blocked; background execution refused')
                result = launch(request, task)
            else:
                state = execute(request, task, resume=bool(args.resume), strict_resume=args.strict_resume)
                result = dict(status=state['status'], task_dir=str(task), effective_task=state['effective_task'],
                              outputs={k:state['stages'][k].get('outputs') for k in state['active_stages']}, not_evaluated=state['not_evaluated'])
            emit_result(result, args.result_out); return 0
        result = plan(request)
        if args.plan_out:
            require(not args.plan_out.exists(), 'Refusing to overwrite plan')
            write_json(args.plan_out, result)
        emit_result(result, args.result_out)
        return 2 if result['blockers'] else 0
    except (ValueError, OSError, KeyError, TypeError, subprocess.SubprocessError) as exc:
        print(json.dumps({'status': 'blocked' if isinstance(exc, TaskBlocked) or not (args.execute or args.resume) else 'failed', 'error': str(exc)}), file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print('Task interrupted; attempts and logs retained', file=sys.stderr)
        return 130


if __name__ == '__main__':
    def stop(signum, frame):
        raise KeyboardInterrupt('Signal ' + str(signum))
    signal.signal(signal.SIGTERM, stop)
    raise SystemExit(main())
