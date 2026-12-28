"""Verify, stage and switch an exact terminal workbench Run archive."""
from __future__ import annotations

import argparse
from datetime import datetime, timedelta
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import stat
import sys
import tempfile
from uuid import uuid4

PROJECT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT))

from backend.codex_bridge import write_private
from backend.run_evidence import accepted_analysis, daily_flows, historical_output
from backend.task_archive import validated_id
from backend.workflow import RECOVERABLE, BasinWorkflow, executor_alive, managed_output_directory, read


TERMINAL = {'completed', *RECOVERABLE}
CONTROL_FILES = {'record.json', 'input-prep.json', 'attempts'}
SUBJECT_FILES = {'agent', 'attempts', 'billing', 'telemetry', 'manifest.json',
                 'prompt.md', 'subject_configuration.json', 'subject_input', 'outcome.json',
                 'budget.json', 'acceptance', 'inputs', 'preflight', 'REPORT.md', 'SUPERVISION.md',
                 'execution_protocol.md'}
TRANSIENT = {'.lock', 'execution.lock', 'worker.lock', 'protection.lock'}
PRIVATE = {'native_home', '.codex', '.ssh', '.aws', '.env', 'auth.json',
           'credentials.json', 'config.toml', '.git', '.agents', '.netrc'}


def digest(path):
    with path.open('rb') as f:
        return sha256_file(f)


def sha256_file(file):
    h = sha256()
    for chunk in iter(lambda: file.read(1024**2), b''):
        h.update(chunk)
    return h.hexdigest()


def logical_task_id(workflow, record):
    seen = {record['id']}
    while record.get('retry_of'):
        previous = record['retry_of']
        if previous in seen:
            raise ValueError('The historical retry record points to itself.')
        original = read(workflow.record_path(previous))
        if original.get('id') != previous:
            raise ValueError('The Run ID in the historical retry record does not match the registration.')
        seen.add(previous)
        record = original
    return validated_id(record.get('logical_task_id') or record['id'])


def inspect_run(workflow, run_id):
    path = workflow.record_path(run_id)
    record = read(path)
    if record.get('id') != run_id:
        raise ValueError('The historical Run ID registration is inconsistent.')
    status = workflow.status(run_id)
    if status.get('active_executor') or status.get('can_resume'):
        return path, record, status, 'active_or_resumable'
    if record['status'] not in TERMINAL or status['status'] not in TERMINAL:
        return path, record, status, 'not_terminal'
    if not record.get('attempt'):
        return path, record, status, 'attempt_not_recorded'
    marker = path.parent/'legacy-archive.json'
    if marker.exists() or marker.is_symlink():
        historical_output(workflow, path, record)
        return path, record, status, 'switched'
    if Path(record['output_dir']).is_relative_to(workflow.archive_root):
        return path, record, status, 'already_archived'
    return path, record, status, 'eligible'


def inventory(workflow, run_ids=()):
    for run_id in run_ids or sorted(p.parent.name for p in workflow.root.glob('*/record.json')):
        try:
            path, record, status, decision = inspect_run(workflow, run_id)
            yield dict(run_id=run_id, status=status['status'], decision=decision,
                       can_resume=status.get('can_resume', False), attempt=record.get('attempt'),
                       record=str(path), source_output=record.get('output_dir'),
                       logical_task_id=logical_task_id(workflow, record))
        except (OSError, ValueError, KeyError) as error:
            yield dict(run_id=run_id, decision='unavailable', error=str(error))


def snapshot(root, target=None, *, names=None, links=False):
    """Create a comparable inventory and optionally copy each source file once."""
    if not root.is_dir() or root.absolute() != root.resolve():
        raise ValueError(f'The historical output directory is missing or contains symbolic links: {root}')
    entries = {}

    def visit(folder):
        for path in sorted(folder.iterdir()):
            relative = path.relative_to(root)
            if (len(relative.parts) == 1 and names is not None and path.name not in names
                    or path.name in TRANSIENT):
                continue
            if names is SUBJECT_FILES and (path.name in PRIVATE or path.name.startswith(('.env.', '.key'))
                    or path.name.endswith(('.local.json', '.pem', '.key', '.lock'))):
                continue
            output = target / relative if target is not None else None
            info = path.lstat()
            if stat.S_ISLNK(info.st_mode):
                if not links:
                    raise ValueError(f'Historical attachments must not contain symbolic links: {path}')
                link = path.resolve(strict=True)
                if not link.is_relative_to(root):
                    raise ValueError(f'Historical numerical results reference another directory: {path}')
                entries[str(relative)] = {'link': str(link.relative_to(root))}
                if output is not None:
                    output.symlink_to(os.path.relpath(target/link.relative_to(root), output.parent))
            elif stat.S_ISDIR(info.st_mode):
                entries[str(relative)] = {'directory': True}
                if output is not None:
                    output.mkdir()
                visit(path)
            elif stat.S_ISREG(info.st_mode):
                entries[str(relative)] = dict(size=info.st_size, mtime_ns=info.st_mtime_ns, sha256=digest(path))
                if output is not None:
                    shutil.copy2(path, output)
            else:
                raise ValueError(f'Historical evidence contains a file that cannot be archived: {path}')
    visit(root)
    return entries


def _task_paths(workflow, run_id, *, require_eligible=False):
    path, record, _, decision = inspect_run(workflow, run_id)
    if decision not in ('eligible', 'switched') or (require_eligible and decision != 'eligible'):
        raise ValueError(f'This archive operation is unavailable for the current historical Run: {decision}')
    source = managed_output_directory(path, record)
    logical = logical_task_id(workflow, record)
    task = workflow.archive_root / logical
    if task.resolve() != task:
        raise ValueError('The historical task directory must not be a symbolic link.')
    return path, record, source, task


def _subject(workflow, source, run_id, record_path):
    if source is None:
        return None
    source = source.absolute()
    top = workflow.archive_root.parent / 'experiments'
    if source.resolve() != source or not source.is_relative_to(top) or not source.is_dir():
        raise ValueError('Experiment attachments must be a real experiment directory within the same project.')
    receipt = source/'outcome.json'
    if receipt.is_file() and not receipt.is_symlink():
        outcome = read(receipt)
    else:
        receipt = source/'telemetry'/f'{run_id}.result.json'
        if receipt.resolve() != receipt:
            raise ValueError('The experiment receipt must not be a symbolic link.')
        outcome = read(receipt).get('response', {})
    if outcome.get('id') != run_id or outcome.get('evidence', {}).get('record') != str(record_path):
        raise ValueError('The experiment results do not match the actual binding to this numerical Run.')
    return source


def delivery_inventory(control):
    """Read only receipt files and their fingerprints for the short cutover lock."""
    attempts = control/'attempts'
    if attempts.resolve() != attempts or (attempts.exists() and not attempts.is_dir()):
        raise ValueError('The P5 receipt directory must not be a symbolic link.')
    receipts = {}
    for path in sorted(attempts.glob('*/delivery.json')):
        if path.resolve() != path:
            raise ValueError('The P5 receipt must not be a symbolic link.')
        info = path.stat()
        if not stat.S_ISREG(info.st_mode) or info.st_size > 64*1024:
            raise ValueError('The P5 receipt file is invalid.')
        content = path.read_bytes()
        receipts[str(path.relative_to(control))] = (
            dict(size=info.st_size, mtime_ns=info.st_mtime_ns, sha256=sha256(content).hexdigest()), content)
    return receipts


def receipt_specs(inventory):
    return {path: value[0] for path, value in inventory.items()}


def _delivery_key(path):
    parts = Path(path).parts
    return len(parts) == 3 and parts[0] == 'attempts' and parts[2] == 'delivery.json'


def reconcile_deliveries(source, target, record, *, allow_target_only=False):
    """Add valid receipts using the same lock as delivery; never overwrite bytes."""
    incoming, existing = delivery_inventory(source), delivery_inventory(target)
    if (not allow_target_only and set(existing) - set(incoming)
            or any(existing[key][1] != incoming[key][1] for key in existing.keys() & incoming.keys())):
        raise ValueError('The old and new P5 receipts conflict. Verify the originals.')
    pending = []
    for key in incoming.keys() - existing.keys():
        path = target/key
        receipt = json.loads(incoming[key][1])
        summary = receipt.get('summary') if isinstance(receipt, dict) else None
        delivered_at = receipt.get('delivered_utc') if isinstance(receipt, dict) else None
        try:
            utc_receipt = isinstance(delivered_at, str) and (
                datetime.fromisoformat(delivered_at.replace('Z', '+00:00')).utcoffset() == timedelta(0))
        except ValueError:
            utc_receipt = False
        if (not isinstance(receipt, dict) or receipt.get('run_id') != record['id']
                or receipt.get('attempt') != path.parent.name
                or receipt.get('numerical_run_status') not in TERMINAL
                or not isinstance(summary, str) or not summary.strip() or len(summary) > 2048
                or not utc_receipt
                or path.parent.resolve() != path.parent or not path.parent.is_dir()):
            raise ValueError('The new P5 receipt does not match this Run and attempt.')
        pending.append((key, path))
    # Check all receipts on both sides before synchronizing original bytes record by record; hard-link publication refuses to overwrite targets.
    for key, path in pending:
        handle, name = tempfile.mkstemp(prefix='.delivery-', dir=path.parent)
        os.close(handle)
        temporary = Path(name)
        try:
            shutil.copy2(source/key, temporary)
            if digest(temporary) != incoming[key][0]['sha256']:
                raise ValueError('The P5 receipt changed during synchronization.')
            os.link(temporary, path)
        finally:
            temporary.unlink()
    return receipt_specs(delivery_inventory(target))


def staged_manifest(attachments, path, record, source, task):
    report = attachments/'migration.json'
    if report.resolve() != report:
        raise ValueError('The historical migration manifest must not be a symbolic link.')
    data = read(report)
    match = dict(schema_version=1, source_record=str(path), source_output=str(source),
                 logical_task_id=task.name, run_id=record['id'], attempt=record['attempt'],
                 config_hash=record['config_hash'])
    if any(data.get(key) != value for key, value in match.items()):
        raise ValueError('The historical migration manifest does not match this Run.')
    return data


def restage(path, record, source, task, attachments, subject):
    """Recover a published numeric tree and absorb late old-side receipts."""
    if not attachments.exists():
        candidates = []
        for candidate in task.glob('.migration-*/control'):
            try:
                data = staged_manifest(candidate, path, record, source, task)
            except (OSError, ValueError):
                continue
            if snapshot(task/source.name, links=True) == data['numeric_files']:
                candidates.append(candidate)
        if len(candidates) != 1:
            raise ValueError('The numerical copy remains, but there is no unique control staging tree. Retain the old path, the numerical copy, and all .migration-* entries; verify the manifest before recovery.')
        control = candidates[0]
    else:
        control = attachments

    data = staged_manifest(control, path, record, source, task)
    if subject is not None and data.get('source_subject') != str(subject):
        raise ValueError('Registered historical experiment attachments cannot be replaced.')
    expected = {key: item for key, item in data['control_files'].items() if not _delivery_key(key)}
    for folder in (path.parent, control):
        actual = {key: item for key, item in snapshot(folder, names=CONTROL_FILES).items()
                  if not _delivery_key(key)}
        if actual != expected:
            raise ValueError('Historical control evidence in the migration manifest has changed. Verify the originals and copies.')
    known_deliveries = {key: item for key, item in data['control_files'].items() if _delivery_key(key)}
    for folder in (path.parent, control):
        actual = receipt_specs(delivery_inventory(folder))
        if any(actual.get(key) != item for key, item in known_deliveries.items()):
            raise ValueError('An existing P5 receipt in the migration manifest has changed.')
    deliveries = reconcile_deliveries(path.parent, control, record)
    data['control_files'] = {**expected, **deliveries}
    write_private(control/'migration.json', data)
    if control != attachments:
        control.rename(attachments)
    return dict(logical_task_id=task.name, run_id=record['id'], decision='restaged',
                archive=str(task), numeric_files=len(data['numeric_files']),
                control_files=len(data['control_files']), experiment_files=len(data.get('experiment_files', {})))


def stage(workflow, run_id, subject=None):
    path, record, source, task = _task_paths(workflow, run_id, require_eligible=True)
    subject = _subject(workflow, subject, run_id, path)
    workflow.archive.reserve(logical_task_id=task.name)
    attachments = workflow.archive.control_directory(task.name, run_id)
    numeric = task/source.name
    if numeric.resolve() != numeric or (attachments.exists() and not numeric.is_dir()):
        raise ValueError("This Run's archive directory is incomplete. Check the archive.")
    if numeric.is_dir():
        with workflow.transaction():
            current, latest, _, decision = inspect_run(workflow, run_id)
            if current != path or latest != record or decision != 'eligible':
                raise ValueError('The historical Run changed before restaging.')
            return restage(path, record, source, task, attachments, subject)
    attachments.parent.mkdir(exist_ok=True, mode=0o700)
    with tempfile.TemporaryDirectory(prefix='.migration-', dir=task) as temporary:
        temporary = Path(temporary)
        copied_control = temporary/'control'
        copied_control.mkdir()
        copied_numeric = temporary/source.name
        copied_numeric.mkdir()
        controls = snapshot(path.parent, copied_control, names=CONTROL_FILES)
        products = snapshot(source, copied_numeric, links=True) if source.exists() else {}
        data = dict(schema_version=1, logical_task_id=task.name, run_id=run_id,
                    source_record=str(path), source_output=str(source), attempt=record['attempt'],
                    config_hash=record['config_hash'], control_files=controls, numeric_files=products)
        if subject is not None:
            copied_subject = copied_control/'experiment'
            copied_subject.mkdir()
            data['source_subject'] = str(subject)
            data['experiment_files'] = snapshot(subject, copied_subject, names=SUBJECT_FILES)
            if snapshot(copied_subject, names=SUBJECT_FILES) != data['experiment_files']:
                raise ValueError('The experiment attachment copy does not match the original.')
        if snapshot(copied_control, names=CONTROL_FILES) != controls or snapshot(copied_numeric, links=True) != products:
            raise ValueError('The historical Run copy does not match the original.')
        write_private(copied_control/'migration.json', data)
        with workflow.transaction():
            check_path, check, _, decision = inspect_run(workflow, run_id)
            if (check_path != path or check != record or decision != 'eligible'
                    or attachments.exists() or numeric.exists()):
                raise ValueError('The historical Run registration changed during archiving.')
            copied_numeric.rename(numeric)
            try:
                copied_control.rename(attachments)
            except OSError:
                # The two directories form one publication; if the second step fails, withdraw this attempt's still-staged copy.
                numeric.rename(copied_numeric)
                raise
    return dict(logical_task_id=task.name, run_id=run_id, decision='staged',
                archive=str(task), numeric_files=len(products), control_files=len(controls),
                experiment_files=len(data.get('experiment_files', {})))


def result_evidence(workflow, run_id):
    result = workflow.result(run_id)
    status = {key: result.get(key) for key in ('status', 'task_status', 'attempt', 'acceptance_status',
                                              'acceptance_error', 'stages', 'agent_delivery_status')}
    if status['acceptance_status'] != 'accepted':
        return status, {}
    _, _, report, files, _ = accepted_analysis(workflow, run_id)
    return status, dict(artifacts={key: digest(path) for key, path in files.items()},
                        daily=daily_flows(report, files))


def verify(workflow, run_id, *, verified_deliveries=None):
    path, record, source, task = _task_paths(workflow, run_id, require_eligible=True)
    attachments = workflow.archive.control_directory(task.name, run_id)
    data = staged_manifest(attachments, path, record, source, task)
    marker = {key: data[key] for key in ('schema_version', 'logical_task_id', 'run_id',
                                       'source_output', 'attempt', 'config_hash')}
    if (snapshot(path.parent, names=CONTROL_FILES) != data['control_files']
            or snapshot(attachments, names=CONTROL_FILES) != data['control_files']
            or (snapshot(source, links=True) if source.exists() else {}) != data['numeric_files']
            or snapshot(task/source.name, links=True) != data['numeric_files']):
        raise ValueError('The original evidence or archived copy does not match the migration manifest.')
    if 'experiment_files' in data:
        original_subject = _subject(workflow, Path(data['source_subject']), run_id, path)
        if (snapshot(original_subject, names=SUBJECT_FILES) != data['experiment_files']
                or snapshot(attachments/'experiment', names=SUBJECT_FILES) != data['experiment_files']):
            raise ValueError('The original experiment attachments or their copy do not match the migration manifest.')
    original = result_evidence(workflow, run_id)
    workflow._migration_preview = marker
    try:
        relocated = result_evidence(workflow, run_id)
    finally:
        del workflow._migration_preview
    if original != relocated:
        raise ValueError('The task state or official retrieval result differs before and after archiving.')
    if verified_deliveries is not None:
        verified_deliveries.update(
            (key, value) for key, value in data['control_files'].items() if _delivery_key(key))
    return path, record, marker, original[0]['acceptance_status']


def cutover(workflow, run_id):
    verified = {}
    path, record, marker, accepted = verify(workflow, run_id, verified_deliveries=verified)
    with workflow.transaction():
        current, latest, _, decision = inspect_run(workflow, run_id)
        if current != path or latest != record or decision != 'eligible':
            raise ValueError('The historical Run changed before the switch.')
        attachments = workflow.archive.control_directory(marker['logical_task_id'], run_id)
        if (receipt_specs(delivery_inventory(path.parent)) != verified
                or receipt_specs(delivery_inventory(attachments)) != verified):
            raise ValueError('The P5 receipt changed after verification. Run stage and verify again.')
        write_private(path.parent/'legacy-archive.json', marker)
    return dict(run_id=run_id, logical_task_id=marker['logical_task_id'], decision='switched',
                acceptance_status=accepted)


def rollback(workflow, run_id):
    with workflow.transaction():
        path = workflow.record_path(run_id)
        record = read(path)
        marker = path.parent/'legacy-archive.json'
        if (record.get('id') != run_id or record.get('status') not in TERMINAL
                or executor_alive(record, path) or marker.is_symlink() or not marker.is_file()):
            raise ValueError('There is no historical archive switch to roll back.')
        old = managed_output_directory(path, record)
        # Rollback depends only on unchanged original registrations and the switch receipt, so it remains possible if the copy is unavailable.
        receipt = read(marker)
        if (receipt.get('run_id') != run_id or receipt.get('source_output') != str(old)
                or receipt.get('config_hash') != record['config_hash']
                or receipt.get('attempt') != record.get('attempt')):
            raise ValueError('The historical switch receipt does not match the original Run registration.')
        canonical = workflow.archive.control_directory(receipt['logical_task_id'], run_id)
        if not canonical.is_dir():
            raise ValueError('The archived P5 receipt cannot be verified. Restore the archive control directory first.')
        reconcile_deliveries(canonical, path.parent, record, allow_target_only=True)
        save = marker.with_name(f'legacy-archive.rollback-{uuid4().hex}.json')
        marker.rename(save)
    return dict(run_id=run_id, decision='rolled_back', preserved_marker=str(save))


def main():
    command = argparse.ArgumentParser(description=__doc__)
    command.add_argument('--runtime', type=Path, required=True)
    command.add_argument('--archive-root', type=Path, required=True)
    command.add_argument('--workflow-config', type=Path)
    sub = command.add_subparsers(dest='action', required=True)
    scan = sub.add_parser('inventory')
    scan.add_argument('run_ids', nargs='*')
    copy = sub.add_parser('stage')
    copy.add_argument('run_id')
    copy.add_argument('--subject-run', type=Path)
    for action in ('verify', 'cutover', 'rollback'):
        sub.add_parser(action).add_argument('run_id')
    args = command.parse_args()
    if not (args.runtime/'workflows').is_dir():
        command.error('Specify a registered control root directory.')
    workflow = BasinWorkflow(None, args.runtime, args.workflow_config, archive_root=args.archive_root)
    if args.action == 'inventory':
        result = list(inventory(workflow, args.run_ids))
    elif args.action == 'stage':
        result = stage(workflow, args.run_id, args.subject_run)
    elif args.action == 'verify':
        _, _, marker, acceptance = verify(workflow, args.run_id)
        result = dict(marker, decision='verified', acceptance_status=acceptance)
    elif args.action == 'cutover':
        result = cutover(workflow, args.run_id)
    else:
        result = rollback(workflow, args.run_id)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
