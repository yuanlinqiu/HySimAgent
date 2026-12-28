"""Aggregate GRDC snapping evidence at the operator control entrypoint and register user confirmation per station."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import uuid

from scripts.orchestration.engine_json import ensure_writable_output, read_config_json, write_new_json

from .codex_bridge import write_private
from .modeling_requests import ModelingRequests
from .run_cli import PROJECT, _settings, _spatial
from .workbench_registration import load_archive_root, load_workflow_settings, read_object
from .workflow import BasinWorkflow, fingerprint, require_workbench_domain


def _private_directory(directory, requests):
    directory = Path(directory).absolute()
    runtime = requests.root.parent
    if (directory.resolve() != directory or directory.is_relative_to(runtime)
            or runtime.is_relative_to(directory)):
        raise ValueError('The operator directory must be a real path separate from the execution registry directory.')
    ensure_writable_output(directory)
    details = directory.stat()
    if not directory.is_dir() or details.st_uid != os.getuid() or details.st_mode & 0o077:
        raise ValueError('Provide a dedicated directory owned by the actual operator with permissions 0700.')
    return directory


def _station_id(value):
    return isinstance(value, str) and re.fullmatch(r'[0-9]{1,12}', value)


def _record_dir(root, review_id):
    if not isinstance(review_id, str) or not re.fullmatch(r'[0-9a-f]{32}', review_id):
        raise ValueError('Invalid batch review ID.')
    directory = root / review_id
    if directory.resolve() != directory:
        raise ValueError('The batch review directory must not be accessed through a symbolic link.')
    return directory


def _bytes(path, digest):
    if path.resolve() != path or not path.is_file():
        raise ValueError(f'Review artifact cannot be read: {path.name}')
    content = path.read_bytes()
    if sha256(content).hexdigest() != digest:
        raise ValueError(f'Review artifact content has changed: {path.name}')
    return content


def _draft_binding(state, station_id):
    values = state['values']
    if values.get('space', {}).get('grdc_station_id') != station_id:
        raise ValueError(f"The draft's GRDC station ID does not match {station_id}.")
    return {key: state[key] for key in ('draft_id', 'revision', 'draft_digest')}


def _row(requests, spatial, entry):
    station = entry['station_id']
    row = dict(station_id=station, status='awaiting_evidence')
    draft_id = entry.get('draft_id')
    evidence_id = entry.get('evidence_id')
    review_id = entry.get('review_id')
    if draft_id is None:
        if evidence_id is not None or review_id is not None:
            raise ValueError(f'{station}: the draft ID associated with the spatial evidence is missing.')
        return dict(row, status='awaiting_draft'), None
    if evidence_id is not None and review_id is not None:
        raise ValueError(f'{station}: choose either final spatial evidence or a pending candidate record.')
    state = requests.get(draft_id)
    row.update(_draft_binding(state, station), values=state['values'], missing=state['missing'])
    if evidence_id is not None:
        requests._same_space(state, 'space_reviews', evidence_id)
        evidence = spatial.evidence(evidence_id)
        report = evidence['report']
        outlet = report.get('station', {})
        if (evidence['status'] != 'prepared' or evidence['selection']['grdc_station_id'] != station
                or outlet.get('grdc_station_id') != station):
            raise ValueError(f'{station}: the final evidence does not match the GRDC station.')
        row.update(status='incomplete_draft' if state['missing'] else 'ready',
                   evidence_id=evidence_id, evidence_digest=evidence['evidence_digest'], comid=report['comid'],
                   requested=outlet['requested'], outlet=outlet['outlet'], snap_distance_m=outlet['snap_distance_m'],
                   reference_area_km2=evidence['reference_area']['value_km2'],
                   delineated_area_km2=report.get('station_area_km2'),
                   merit_parent_area_km2=report.get('merit_parent_area_km2'),
                   validation=report.get('validation'),
                   area_comparison=report.get('reference_area_comparison'),
                   spatial_release=report.get('spatial_release'))
        try:
            require_workbench_domain(report)
        except ValueError as error:
            row.update(status='needs_new_extraction', reason=str(error))
        figure = evidence['figure']
    elif review_id is not None:
        requests._same_space(state, 'space_reviews', review_id)
        review = spatial._record(review_id, 'review.json')
        candidates = spatial._record(review['candidate_set_id'], 'candidates.json')
        if review['status'] in ('needs_merit_review', 'outlet_review_required'):
            if (review.get('extraction_job_id') is not None
                    or not spatial.registration_matches(review)
                    or candidates['digest'] != review['candidate_set_digest']
                    or candidates['selection']['grdc_station_id'] != station):
                raise ValueError(f'{station}: the pending review record does not match this draft.')
            is_merit = review['status'] == 'needs_merit_review'
            row.update(status='needs_review' if is_merit else 'needs_new_extraction',
                       reason=review.get('detail'), spatial_review_id=review_id,
                       spatial_review_digest=review['digest'],
                       requested=candidates['selection']['requested'],
                       reference_area_km2=candidates['reference_area']['value_km2'],
                       merit_shortlist=candidates['merit_shortlist'], candidates=[])
            figure = review.get('figure')
            if not figure:
                return row, None
            filename = 'merit-candidates.png' if is_merit else 'native-candidates.png'
            if Path(figure['path']) != spatial.root / review_id / filename:
                raise ValueError(f'{station}: the candidate review figure path does not match.')
            row['figure'] = dict(file=f'{station}.png', sha256=figure['sha256'])
            return row, _bytes(Path(figure['path']), figure['sha256'])
        reach = next((item for item in candidates['candidates'] if item['candidate_id'] == review['candidate_id']), None)
        if (review['status'] != 'needs_review' or review['extraction_job_id'] is not None or reach is None
                or not spatial.registration_matches(review)
                or candidates['digest'] != review['candidate_set_digest']
                or candidates['selection']['grdc_station_id'] != station):
            raise ValueError(f'{station}: the pending candidate record does not match this draft.')
        row.update(status='needs_review', spatial_review_id=review_id, spatial_review_digest=review['digest'],
                   comid=reach['comid'], requested=candidates['selection']['requested'],
                   candidates=review['candidates'],
                   reference_area_km2=candidates['reference_area']['value_km2'])
        figure = review['figure']
        if Path(figure['path']) != spatial.root / review_id / 'native-candidates.png':
            raise ValueError(f'{station}: the candidate review figure path does not match.')
    else:
        return row, None
    row['figure'] = dict(file=f'{station}.png', sha256=figure['sha256'])
    return row, _bytes(Path(figure['path']), figure['sha256'])


def _markdown(snapshot):
    def number(value, precision=2):
        return f'{value:.{precision}f}' if value is not None else '—'

    def coords(pair):
        return ', '.join(number(value, 6) for value in pair) if pair else '—'

    labels = dict(ready='Ready for confirmation', needs_review='Candidate selection required', needs_new_extraction='New extraction required',
                  awaiting_evidence='Awaiting spatial evidence',
                  awaiting_draft='Awaiting draft', incomplete_draft='Configuration incomplete')
    rows = [
        '# Batch station snapping review',
        '',
        f"Review ID `{snapshot['review_id']}`. Coordinate order is longitude, latitude.",
        '',
        '| GRDC station ID | Draft revision | Status | COMID | Original station coordinates | D8 outlet | Snapping distance m | GRDC area km² | D8 station basin area km² | Area difference | Figure |',
        '| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |',
    ]
    for entry in snapshot['stations']:
        outlet, area = entry.get('outlet', {}), entry.get('area_comparison') or {}
        figure = entry.get('figure')
        distance, difference = entry.get('snap_distance_m'), area.get('relative_difference')
        cells = [entry['station_id'], str(entry.get('revision', '—')), labels[entry['status']],
                 str(entry.get('comid', '—')), coords(entry.get('requested')),
                 coords([outlet['longitude'], outlet['latitude']] if outlet else None), number(distance),
                 number(entry.get('reference_area_km2')), number(entry.get('delineated_area_km2')),
                 f'{difference:.2%} (area warning)' if difference is not None and area.get('status') == 'warning'
                 else f'{difference:.2%}' if difference is not None else '—',
                 f"[Review figure]({figure['file']})" if figure else '—']
        rows.append('| ' + ' | '.join(cells) + ' |')
    rows.extend(['', 'Explicitly confirm the acceptable GRDC station IDs and the displayed configuration revision for each. For stations awaiting selection, regenerate the review figures before confirmation.',
                 'The computation budget requires separate authorization.'])
    for entry in snapshot['stations']:
        if entry.get('reason'):
            rows.extend(['', f"**{entry['station_id']}** {entry['reason']}"])
        if entry['status'] == 'ready':
            rows.extend(['', f"**{entry['station_id']} configuration at the reviewed revision**", ''])
            rows.extend('    ' + line for line in json.dumps(entry['values'], ensure_ascii=False, indent=2).splitlines())
        if entry['status'] == 'needs_review':
            rows.append(f"\n**{entry['station_id']} candidates**")
            rows.append('')
            for group in (entry.get('merit_shortlist') or {}).get('groups', []):
                rows.append(f"- `{group['representative_candidate_id']}`")
            for candidate in entry['candidates']:
                location = coords([candidate['longitude'], candidate['latitude']])
                rows.append(f"- {candidate['candidate_id']} · {location} · {number(candidate['distance_m'])} m · Snapping candidate upstream area {number(candidate['upstream_area_km2'])} km²")
    return '\n'.join(rows) + '\n'


def create_review(requests, spatial, settings, operator_dir, entries):
    root = _private_directory(operator_dir, requests)
    if not isinstance(entries, list) or not 1 <= len(entries) <= 5:
        raise ValueError('The shared review list must contain 1 to 5 distinct GRDC stations.')
    seen, rows, images = set(), [], {}
    for entry in entries:
        if (not isinstance(entry, dict) or set(entry) - {'station_id', 'draft_id', 'evidence_id', 'review_id'}
                or not _station_id(entry.get('station_id')) or entry['station_id'] in seen):
            raise ValueError('Each station must provide a unique GRDC station ID and may provide the current draft and spatial record IDs.')
        seen.add(entry['station_id'])
        row, image = _row(requests, spatial, entry)
        rows.append(row)
        if image is not None:
            images[row['figure']['file']] = image
    snapshot = dict(schema_version=1, review_id=uuid.uuid4().hex, control_root=str(requests.root.parent),
                    settings_hash=fingerprint(settings), spatial_settings_hash=fingerprint(spatial.store.config),
                    created_utc=datetime.now(timezone.utc).isoformat(), stations=rows)
    markdown = _markdown(snapshot).encode('utf-8')
    snapshot['markdown_sha256'] = sha256(markdown).hexdigest()
    snapshot['review_digest'] = fingerprint(snapshot)
    directory = _record_dir(root, snapshot['review_id'])
    # Write figures and reports before publishing the complete review directory.
    with TemporaryDirectory(prefix='.review-', dir=root) as pending:
        pending = Path(pending)
        for name, image in images.items():
            (pending / name).write_bytes(image)
        (pending / 'review.md').write_bytes(markdown)
        write_private(pending / 'review.json', snapshot)
        pending.rename(directory)
    return dict(snapshot, review_path=str(directory / 'review.md'))


def _approval_packet(snapshot, approval):
    if (not isinstance(approval, dict)
            or set(approval) != {'review_id', 'review_digest', 'source', 'message_id', 'message', 'station_ids'}
            or approval['review_id'] != snapshot['review_id'] or approval['review_digest'] != snapshot['review_digest']):
        raise ValueError('User confirmation must be bound to the displayed batch review ID and digest.')
    for key, limit in (('source', 200), ('message_id', 200), ('message', 1000)):
        if not isinstance(approval[key], str) or not approval[key].strip() or len(approval[key]) > limit:
            raise ValueError('Preserve the source, message ID, and original text of the actual user confirmation.')
    stations = approval['station_ids']
    ready = {row['station_id'] for row in snapshot['stations'] if row['status'] == 'ready'}
    if (not isinstance(stations, list) or not stations or not all(_station_id(s) for s in stations)
            or len(set(stations)) != len(stations) or not set(stations) <= ready):
        raise ValueError('Only distinct GRDC station IDs that are ready for confirmation in this review revision may be confirmed.')
    return dict(approval, station_ids=sorted(stations))


def confirm_review(requests, spatial, settings, operator_dir, approval):
    root = _private_directory(operator_dir, requests)
    directory = _record_dir(root, approval.get('review_id') if isinstance(approval, dict) else None)
    path = directory / 'review.json'
    if path.resolve() != path:
        raise ValueError('The batch review file must not be accessed through a symbolic link.')
    snapshot = read_object(path)
    digest = snapshot.pop('review_digest', None)
    if (digest != fingerprint(snapshot) or snapshot.get('schema_version') != 1
            or snapshot.get('review_id') != directory.name or snapshot['control_root'] != str(requests.root.parent)
            or snapshot['settings_hash'] != fingerprint(settings)
            or snapshot['spatial_settings_hash'] != fingerprint(spatial.store.config)):
        raise ValueError('The batch review content, control directory, or current registration does not match. Present the review again.')
    snapshot['review_digest'] = digest
    approval = _approval_packet(snapshot, approval)
    _bytes(directory / 'review.md', snapshot['markdown_sha256'])
    ledger = root / 'approvals'
    if ledger.resolve() != ledger:
        raise ValueError('The user confirmation ledger must not be accessed through a symbolic link.')
    ledger.mkdir(exist_ok=True, mode=0o700)
    message_key = fingerprint([approval['source'].strip(), approval['message_id'].strip()])
    receipt_path = ledger / f'{message_key}.json'
    if receipt_path.resolve() != receipt_path:
        raise ValueError('The user confirmation receipt must not be accessed through a symbolic link.')

    def previous_receipt():
        previous = read_object(receipt_path) if receipt_path.is_file() else None
        if previous is not None and previous['approval'] != approval:
            raise ValueError('This user message has already been used for another review scope. Record a separate user confirmation.')
        return previous

    previous = previous_receipt()
    if previous is not None and previous['status'] == 'confirmed':
        return dict(previous, receipt_path=str(receipt_path))
    prepared = []
    for row in snapshot['stations']:
        station = row['station_id']
        if station not in approval['station_ids']:
            continue
        _bytes(directory / row['figure']['file'], row['figure']['sha256'])
        state = requests.get(row['draft_id'], row['revision'])
        binding = _draft_binding(state, station)
        confirmed = requests._confirmation(state, spatial, draft_digest=row['draft_digest'],
                                           evidence_id=row['evidence_id'], evidence_digest=row['evidence_digest'],
                                           authorization=approval['message'], settings=settings,
                                           spatial_authorization=approval['message'])
        prepared.append((station, binding, state, confirmed))

    # Register only after every selected station passes; use the same draft lock as single-station confirmation.
    with requests._lock():
        previous = previous_receipt()
        if previous is not None and previous['status'] == 'confirmed':
            return dict(previous, receipt_path=str(receipt_path))
        checked = []
        for station, binding, state, confirmed in prepared:
            current = requests.get(binding['draft_id'], binding['revision'])
            if _draft_binding(current, station) != binding:
                raise ValueError(f'{station}: the draft has changed. Present the review again.')
            existing = requests._existing_confirmation(state, confirmed)
            if existing is not None:
                requests.confirmed(state, existing['configuration_digest'])
            checked.append((station, binding, state, confirmed, existing))
        receipt = dict(schema_version=1, status='applying', approval=approval, confirmations=[],
                       remaining_stations=approval['station_ids'])
        if previous is None:
            write_new_json(receipt_path, receipt)
        try:
            for station, binding, state, confirmed, existing in checked:
                saved = existing or requests._save_confirmation(state, confirmed)
                receipt['confirmations'].append(dict(binding, station_id=station, evidence_id=saved['evidence_id'],
                                                     evidence_digest=saved['evidence_digest'],
                                                     configuration_digest=saved['configuration_digest'],
                                                     configuration_path=str(requests.confirmed_path(state)),
                                                     preexisting=existing is not None))
            receipt['status'] = 'confirmed'
        except OSError as error:
            receipt.update(status='incomplete', detail=str(error))
        completed = {item['station_id'] for item in receipt['confirmations']}
        receipt['remaining_stations'] = sorted(set(approval['station_ids']) - completed)
        try:
            write_private(receipt_path, receipt)
        except OSError as error:
            receipt.update(status='incomplete', receipt_write_error=str(error))
    return dict(receipt, receipt_path=str(receipt_path))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--registration', type=Path)
    parser.add_argument('--runtime', type=Path)
    parser.add_argument('--spatial-config', type=Path)
    parser.add_argument('--workflow-config', type=Path)
    parser.add_argument('--operator-dir', type=Path, required=True, help='Private directory dedicated to the operator')
    parser.add_argument('action', choices=('create', 'confirm'))
    parser.add_argument('--input', type=Path, required=True,
                        help='List of stations to review, or an operator confirmation record containing the original message')
    args = parser.parse_args(argv)
    try:
        runtime, spatial_config, workflow_config = _settings(args)
        archive_root = load_archive_root(PROJECT, registration=args.registration)
        archive = BasinWorkflow(None, runtime, workflow_config, archive_root=archive_root) if archive_root else None
        requests = ModelingRequests(runtime, archive=archive)
        operator = _private_directory(args.operator_dir, requests)
        source = args.input.absolute()
        if args.action == 'confirm' and (not source.is_relative_to(operator) or source.resolve() != source):
            raise ValueError('The operator must save the human confirmation input in the dedicated directory.')
        spatial = _spatial(runtime, spatial_config, workflow_config)
        value = read_config_json(source)
        settings = load_workflow_settings(workflow_config)
        task = create_review if args.action == 'create' else confirm_review
        result = task(requests, spatial, settings, args.operator_dir, value)
    except (ValueError, OSError, RuntimeError, KeyError, TypeError, ImportError) as error:
        result = dict(status='blocked', detail=str(error)[:3000])
    print(json.dumps(result, ensure_ascii=False, allow_nan=False))
    return 2 if result.get('status') in ('blocked', 'incomplete') else 0


if __name__ == '__main__':
    raise SystemExit(main())
