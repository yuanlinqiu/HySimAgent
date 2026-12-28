"""Versioned modeling requirements for the native Harness and the workbench."""
from __future__ import annotations

from contextlib import contextmanager
from datetime import date
import fcntl
from pathlib import Path
import re
import uuid

from scripts.orchestration.engine_json import ensure_writable_output, read_config_json

from .modeling_request_schema import DRAFT_VALUES_SCHEMA, EMPTY_DRAFT_MESSAGE
from .codex_bridge import write_private
from .workflow import (fingerprint, require_workbench_domain, require_workbench_purpose,
                       validate_simulation_period)

DRAFT_FIELDS = DRAFT_VALUES_SCHEMA['properties']
SPATIAL_FIELDS = frozenset(DRAFT_FIELDS['space']['properties'])
CALIBRATION_FIELDS = frozenset(DRAFT_FIELDS['calibration']['properties'])
SCHEMA_VERSION = 1


class EmptyDraftError(ValueError):
    """A draft save without any configuration leaves prior revisions untouched."""


def _object(value, fields, label):
    if not isinstance(value, dict):
        raise ValueError(f'{label} must be a JSON object.')
    unknown = value.keys() - fields
    if unknown:
        raise ValueError(f'{label} contains unsupported fields: ' + ', '.join(sorted(unknown))
                         + '. Available fields: ' + ', '.join(sorted(fields)))
    return value


def _date(value, label):
    if not isinstance(value, str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}', value):
        raise ValueError(f'{label} must use YYYY-MM-DD.')
    date.fromisoformat(value)


def check_draft(values):
    """Validate the configuration and report missing fields."""
    if isinstance(values, dict) and 'purpose' in values:
        require_workbench_purpose(values['purpose'])
    _object(values, DRAFT_FIELDS, 'Request')
    space = _object(values.get('space', {}), SPATIAL_FIELDS, 'space')
    missing_space = [f'space.{key}' for key in ('extraction_mode', 'outlet_mode') if key not in space]
    outlet = space.get('outlet_mode')
    if 'extraction_mode' in space and space['extraction_mode'] != 'merit':
        raise ValueError('New tasks must use merit extraction (the complete MERIT upstream basin).')
    if 'outlet_mode' in space and outlet not in ('reach', 'point'):
        raise ValueError('Select a reach outlet (reach) or a selected point (point).')
    if outlet == 'reach':
        if set(space) & (SPATIAL_FIELDS - {'comid', 'longitude', 'latitude', 'extraction_mode', 'outlet_mode'}):
            raise ValueError('Reach outlets use MERIT extraction; specify a COMID or search for a reach by coordinates.')
        if 'longitude' in space or 'latitude' in space:
            missing_space.extend(f'space.{key}' for key in ('longitude', 'latitude') if key not in space)
        elif 'comid' not in space:
            missing_space.append('space.comid or space.longitude + space.latitude')
    if outlet == 'point':
        grdc = 'grdc_station_id' in space
        if grdc and (not isinstance(space['grdc_station_id'], str)
                     or not re.fullmatch(r'[0-9]{1,12}', space['grdc_station_id'])):
            raise ValueError('The GRDC station ID must be an explicit numeric string.')
        if grdc and set(space) & {'longitude', 'latitude', 'reference_area_km2'}:
            raise ValueError('GRDC coordinates and reference area are resolved from the registered catalogue.')
        required = ['name', 'snap_radius_m', 'minimum_channel_area_km2']
        if not grdc:
            required += ['longitude', 'latitude', 'reference_area_km2']
        missing_space.extend(f'space.{key}' for key in required if key not in space)
    if 'comid' in space and (type(space['comid']) is not int or not 0 < space['comid'] < 100000000):
        raise ValueError('COMID must be a valid integer MERIT reach identifier.')

    missing = missing_space + [key for key in ('task_name', 'purpose') if key not in values]
    if 'task_name' in values:
        name = values['task_name']
        if not isinstance(name, str) or not 0 < len(name.strip()) <= 80:
            raise ValueError('The task name must contain 1 to 80 characters.')
    purpose = values.get('purpose')
    period = _object(values.get('period', {}), DRAFT_FIELDS['period']['properties'], 'period')
    for key in ('start', 'end'):
        if key in period:
            _date(period[key], f'period.{key}')
        else:
            missing.append(f'period.{key}')
    if len(period) == 2:
        validate_simulation_period(period, purpose)

    if purpose == 'engineering' and 'calibration' in values:
        raise ValueError('Calibration settings require the calibration purpose.')
    if purpose == 'calibration' or 'calibration' in values:
        calibration = _object(values.get('calibration', {}), CALIBRATION_FIELDS, 'calibration')
        required = ['observation_source', 'calibration_start', 'calibration_end',
                    'validation_start', 'validation_end', 'minimum_valid_fraction', 'max_evaluations']
        source = calibration.get('observation_source')
        if 'observation_source' in calibration and source not in ('grdc', 'custom'):
            raise ValueError('The calibration observation source must be grdc or custom.')
        if source in ('custom', 'grdc'):
            required.append('observation_path' if source == 'custom' else 'grdc_station_id')
        missing += [f'calibration.{key}' for key in required if key not in calibration]
        for key in ('calibration_start', 'calibration_end', 'validation_start', 'validation_end'):
            if key in calibration and (not key.startswith('validation_') or calibration[key] not in ('', None)):
                _date(calibration[key], f'calibration.{key}')
        if all(key in calibration for key in ('validation_start', 'validation_end')) and (
            bool(calibration['validation_start']) != bool(calibration['validation_end'])
        ):
            raise ValueError('Provide both validation start and end dates, or leave both empty.')
        if set(required) <= calibration.keys() and len(period) == 2:
            from .calibration_support import normalize_calibration
            normalize_calibration(calibration, period)
    return missing, missing_space


class ModelingRequests:
    def __init__(self, runtime, *, archive=None):
        ensure_writable_output(runtime)
        self.archive = archive
        self.root = Path(runtime).resolve() / 'requirements'
        self.root.mkdir(parents=True, exist_ok=True, mode=0o700)

    @contextmanager
    def _lock(self):
        with (self.root / '.lock').open('a') as stream:
            fcntl.flock(stream, fcntl.LOCK_EX)
            yield

    def _path(self, section, identity):
        if not isinstance(identity, str) or not re.fullmatch(r'[0-9a-f]{32}', identity):
            raise ValueError(f'{section} identifier is invalid.')
        return self.root / section / f'{identity}.json'

    def _read(self, section, identity):
        path = self._path(section, identity)
        if not path.is_file():
            raise ValueError(f'Cannot find {section} record {identity}.')
        return read_config_json(path)

    def register_task(self, request):
        if self.archive is None:
            raise ValueError('No task directory is configured in the current execution registry.')
        if not isinstance(request, str) or not 1 <= len(request.strip()) <= 16000:
            raise ValueError('The original task description must contain 1–16000 characters.')
        with self._lock():
            identity = self.archive.register_task(dict(source='batch', text=request))
            write_private(self._path('registered_tasks', identity), dict(logical_task_id=identity))
        return dict(logical_task_id=identity, task_dir=str(self.archive.task_directory(identity)))

    def _archive_record(self, identity, relative, value):
        if identity is not None and self.archive is not None:
            write_private(self.archive.task_directory(identity)/'requirements'/relative, value)

    def draft(self, values, *, draft_id=None, previous_revision=None, logical_task_id=None):
        requested = values
        space = values.get('space') if isinstance(values, dict) else None
        if isinstance(space, dict) and space.get('outlet_mode') == 'point' and 'grdc_station_id' in space:
            from .stations import DEFAULTS
            values = dict(values, space={**DEFAULTS, **space})
        missing, missing_space = check_draft(values)
        # Empty groups contain no configuration to save; return before allocating task identity or revision.
        if not any(value != {} for value in values.values()):
            raise EmptyDraftError(EMPTY_DRAFT_MESSAGE)
        with self._lock():
            previous = None
            if draft_id is None:
                if previous_revision is not None:
                    raise ValueError('Specify the draft ID when revising an existing draft.')
                if logical_task_id is not None:
                    if self.archive is None:
                        raise ValueError('No task directory is configured in the current execution registry.')
                    ticket = self._read('registered_tasks', logical_task_id)
                    if ticket != {'logical_task_id': logical_task_id}:
                        raise ValueError('Task registrations from another control directory cannot be used.')
                    self.archive.task_directory(logical_task_id)
                elif self.archive is not None:
                    logical_task_id = self.archive.register_task(dict(source='cli', requirements=requested))
                draft_id = logical_task_id or uuid.uuid4().hex
                if self._path('drafts', draft_id).exists():
                    raise ValueError('This task already has a draft. Specify the existing draft and revision number.')
                revision = 1
            else:
                if logical_task_id is not None:
                    raise ValueError('The task directory of an existing draft cannot be rebound.')
                if type(previous_revision) is not int or previous_revision < 1:
                    raise ValueError('Specify the current revision number when revising an existing draft.')
                previous = self.get(draft_id, previous_revision)
                logical_task_id = previous.get('logical_task_id')
                revision = previous['revision'] + 1
            change = {key: {'from': previous['values'].get(key), 'to': values.get(key)}
                      for key in sorted(previous['values'].keys() | values.keys())
                      if (key in previous['values']) != (key in values)
                      or previous['values'].get(key) != values.get(key)} if previous else {}
            snapshot = dict(schema_version=SCHEMA_VERSION, draft_id=draft_id, revision=revision,
                            values=values, missing=missing, missing_space=missing_space, changes=change)
            if logical_task_id is not None:
                snapshot['logical_task_id'] = logical_task_id
            snapshot['draft_digest'] = fingerprint(snapshot)
            self._archive_record(logical_task_id, Path('drafts')/f'{revision}.json', snapshot)
            write_private(self.root/'history'/draft_id/f'{revision}.json', snapshot)
            write_private(self._path('drafts', draft_id), snapshot)
            return snapshot

    def get(self, draft_id, revision=None):
        state = self._read('drafts', draft_id)
        fields = {key: value for key, value in state.items() if key != 'draft_digest'}
        if state.get('draft_id') != draft_id or state.get('draft_digest') != fingerprint(fields):
            raise ValueError('The draft record has changed. Save revisions through draft.')
        if revision is not None and state['revision'] != revision:
            raise ValueError('The draft has changed. Read the latest revision.')
        return state

    def candidates(self, state, spatial):
        if state['missing_space']:
            raise ValueError('Missing spatial selections: ' + ', '.join(state['missing_space']))
        space = state['values']['space']
        result = spatial.candidates(space)
        link = dict(draft_id=state['draft_id'], space_digest=fingerprint(space))
        with self._lock():
            self.get(state['draft_id'], state['revision'])
            write_private(self._path('candidate_sets', result['candidate_set_id']), link)
        return result

    def _same_space(self, state, section, identity):
        link = self._read(section, identity)
        if link['draft_id'] != state['draft_id'] or link['space_digest'] != fingerprint(state['values']['space']):
            raise ValueError('The spatial evidence belongs to another request or to spatial settings that have changed.')

    def candidate_evidence(self, state, spatial, candidate_set_id):
        self._same_space(state, 'candidate_sets', candidate_set_id)
        return spatial.candidate_evidence(candidate_set_id)

    def prepare(self, state, spatial, candidate_set_id, candidate_id=None):
        self._same_space(state, 'candidate_sets', candidate_set_id)
        return self._save_review(state, spatial.prepare(candidate_set_id, candidate_id))

    def _save_review(self, state, result):
        identity = result.get('evidence_id') or result.get('review_id')
        if not identity:
            return result
        link = dict(draft_id=state['draft_id'], space_digest=fingerprint(state['values']['space']))
        with self._lock():
            self.get(state['draft_id'], state['revision'])
            path = self._path('space_reviews', identity)
            self._archive_record(state.get('logical_task_id'), Path('space_reviews')/path.name, dict(link, evidence=result))
            write_private(path, link)
        return result

    def confirm(self, state, spatial, *, draft_digest, evidence_id, evidence_digest, authorization,
                settings, spatial_authorization=None):
        confirmed = self._confirmation(state, spatial, draft_digest=draft_digest,
                                       evidence_id=evidence_id, evidence_digest=evidence_digest,
                                       authorization=authorization, settings=settings,
                                       spatial_authorization=spatial_authorization)
        with self._lock():
            self.get(state['draft_id'], state['revision'])
            return self._existing_confirmation(state, confirmed) or self._save_confirmation(state, confirmed)

    def _confirmation(self, state, spatial, *, draft_digest, evidence_id, evidence_digest,
                      authorization, settings, spatial_authorization=None):
        from .workbench_config import check_configuration_inputs, normalize_configuration

        if draft_digest != state['draft_digest'] or state['missing']:
            raise ValueError('First resolve the missing configuration fields and display the current draft summary: ' + ', '.join(state['missing']))
        if not isinstance(authorization, str) or not authorization.strip() or len(authorization) > 1000:
            raise ValueError('Record evidence that the user explicitly confirmed this configuration; include point-selection confirmation when spatial review is required (up to 1000 characters).')
        self._same_space(state, 'space_reviews', evidence_id)
        evidence = spatial.evidence(evidence_id)
        if evidence['evidence_digest'] != evidence_digest:
            raise ValueError('The spatial evidence digest has changed. Show the basin map and outlet again.')
        report = evidence['report']
        require_workbench_domain(report)
        manual_review = (report.get('spatial_release') or {}).get('status') == 'needs_confirmation'
        if manual_review and (not isinstance(spatial_authorization, str)
                              or not spatial_authorization.strip() or len(spatial_authorization) > 1000):
            raise ValueError('Provide separate evidence that the user confirmed this reach and outlet (up to 1000 characters).')
        basin = {key: report[key] for key in ('comid', 'station') if key in report}
        values = {key: value for key, value in state['values'].items() if key != 'space'}
        configuration = normalize_configuration(dict(values, basin=basin), basin)
        source_settings = dict(settings)
        if spatial.store.config.get('grdc_stations'):
            source_settings['grdc_stations'] = spatial.store.config['grdc_stations']
        source_binding = check_configuration_inputs(configuration, source_settings)
        confirmed = dict(schema_version=SCHEMA_VERSION, draft_id=state['draft_id'], revision=state['revision'],
                         draft_digest=draft_digest, evidence_id=evidence_id, evidence_digest=evidence_digest,
                         authorization=authorization.strip(), configuration=configuration,
                         source_binding=source_binding,
                         settings_hash=fingerprint(settings), spatial_settings_hash=fingerprint(spatial.store.config))
        if manual_review:
            confirmed['spatial_authorization'] = spatial_authorization.strip()
        return confirmed

    def _existing_confirmation(self, state, confirmed):
        path = self.confirmed_path(state)
        if not path.is_file():
            return None
        existing = read_config_json(path)
        comparable = {key: value for key, value in confirmed.items() if key not in ('authorization', 'spatial_authorization')}
        # Legacy confirmation digests include the fixed glacier display item; retain the original digest when reusing them.
        saved_configuration = existing.get('configuration')
        if isinstance(saved_configuration, dict) and saved_configuration.get('glaciers') is False:
            comparable['configuration'] = dict(confirmed['configuration'], glaciers=False)
        if any(existing.get(key) != value for key, value in comparable.items()):
            raise ValueError('This revision is already confirmed. Create a new revision if the configuration, spatial settings, or data change.')
        return existing

    def _save_confirmation(self, state, confirmed):
        confirmed['configuration_digest'] = fingerprint(confirmed)
        self._archive_record(state.get('logical_task_id'), Path('confirmed')/f"{state['revision']}.json", confirmed)
        write_private(self.confirmed_path(state), confirmed)
        return confirmed

    def confirmed_path(self, state):
        return self.root/'confirmed'/state['draft_id']/f"{state['revision']}.json"

    def confirmed(self, state, digest):
        path = self.confirmed_path(state)
        if not path.is_file():
            raise ValueError('The current draft has not been confirmed.')
        result = read_config_json(path)
        value = {key: data for key, data in result.items() if key != 'configuration_digest'}
        if result['configuration_digest'] != fingerprint(value) or result['configuration_digest'] != digest:
            raise ValueError('The official configuration digest does not match.')
        return result

    def save_plan(self, run_id, plan_digest, confirmed, *, model_fingerprints=None, retry=None,
                  logical_task_id=None):
        link = {key: confirmed[key] for key in ('draft_id', 'revision', 'configuration_digest')}
        link.update(run_id=run_id, plan_digest=plan_digest)
        if model_fingerprints is not None:
            link['model_fingerprints'] = model_fingerprints
        if retry is not None:
            link['retry'] = retry
        identity = uuid.uuid4().hex
        receipt = dict(draft_id=link['draft_id'], revision=link['revision'], run_id=run_id, plan_digest=plan_digest,
                       configuration_digest=link['configuration_digest'], receipt_id=identity)
        if logical_task_id is not None:
            link['logical_task_id'] = receipt['logical_task_id'] = logical_task_id
        with self._lock():
            self._archive_record(logical_task_id, Path('plans')/f'{identity}.json', dict(link, receipt_id=identity))
            write_private(self._path('plans', identity), link)
        return receipt

    def submission(self, receipt_id, plan_digest):
        link = self._read('plans', receipt_id)
        if link['plan_digest'] != plan_digest:
            raise ValueError('The submission token does not match the plan digest.')
        state = self.get(link['draft_id'], link['revision'])
        return link, self.confirmed(state, link['configuration_digest'])
