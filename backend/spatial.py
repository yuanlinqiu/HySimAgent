"""Shared basin discovery, extraction and offline spatial review."""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
import re
import uuid

from .codex_bridge import write_private
from .grdc import GrdcLayer
from .vicglobal import model_report
from .merit import QueryError, signature
from .station_reference import station_reference
from .stations import (
    AREA_REVIEW_MESSAGE, DEFAULTS, PointBasins, NativeOutletReviewRequired, extraction_modes, manifest_identity,
    reference_area_comparison, selection,
)
from .workbench_registration import load_routing_settings, load_spatial_settings


def _digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                    allow_nan=False).encode()).hexdigest()


def _spatial_sources(settings):
    fields = ('merit_root', 'grdc_stations', 'station_reference_areas', 'crs_if_missing', 'missing_crs_reason')
    return {field: settings.get(field) for field in fields}


def current_spatial_settings(store):
    """Require a long-lived store to match the spatial sources currently registered."""
    path = getattr(store, 'config_path', None)
    if path is not None:
        try:
            settings = load_spatial_settings(path)
        except (OSError, ValueError, RuntimeError) as error:
            raise QueryError('The spatial data registration could not be read. Check the local configuration.') from error
        if _spatial_sources(settings) != _spatial_sources(store.config):
            raise QueryError('The spatial data registration changed. Restart the workbench and review the extraction.')
    return store.config


def _source_settings_identity(spatial_settings, preparation):
    overrides = preparation.get('profile_overrides', {})
    if not isinstance(overrides, dict):
        raise QueryError('The workflow profile_overrides must be a JSON object.')
    return _digest(dict(spatial=_spatial_sources(spatial_settings), hydro=preparation.get('sources', {}).get('hydro'),
                        routing_version=preparation.get('data_versions', {}).get('routing'),
                        preparation=preparation.get('preparation'),
                        routing_overrides=overrides.get('routing')))


def _coordinates(longitude, latitude):
    for value, maximum in ((longitude, 180), (latitude, 85)):
        if (isinstance(value, bool) or not isinstance(value, (int, float))
                or not -maximum <= value <= maximum):
            raise QueryError('Enter valid WGS84 longitude and latitude.')
    return [float(longitude), float(latitude)]


def _comid(value):
    if type(value) is not int or not 0 < value < 100000000:
        raise QueryError('Enter a valid MERIT COMID.')
    return value


def _candidate(row):
    area = row.get('uparea_km2')
    return dict(candidate_id=f'reach-{row["comid"]}', comid=row['comid'],
                vector_snapped=row['snapped'], distance_m=row['distance_m'],
                vector_upstream_area_km2=area if area is not None and math.isfinite(area) else None,
                reach_digest=_digest(row['reach']))


def _area_summary(reference):
    area = reference['area_km2']
    source = ('grdc' if reference['kind'] == 'grdc' else
              'registered' if reference['verified'] else 'user' if area is not None else None)
    return dict(value_km2=area, source=source, status='provided' if area is not None else 'not_provided')


def _reach_id(row):
    return f'reach-{row["comid"]}'


def _shortlist_rows(shortlist):
    return [*(group['representative'] for group in shortlist['groups']), *shortlist['shared'],
            *(row for group in shortlist['groups'] for row in group['backups']), *shortlist['excluded']]


def _public_shortlist(shortlist):
    return dict(
        groups=[dict(representative_candidate_id=_reach_id(group['representative']),
                     backup_candidate_ids=[_reach_id(row) for row in group['backups']])
                for group in shortlist['groups']],
        shared_candidate_ids=[_reach_id(row) for row in shortlist['shared']],
        excluded=[dict(candidate_id=_reach_id(row), reason=row['area_filter'],
                       vector_area_relative_error=row.get('vector_area_relative_error'))
                  for row in shortlist['excluded']],
        topology_complete=shortlist['topology_complete'],
        topology_problems=shortlist['topology_problems'],
        topology_sources=shortlist['topology_sources'],
        downstream_candidates={str(comid): link for comid, link in shortlist['downstream_candidates'].items()},
        distance_tie=shortlist['distance_tie'], rank_tie=shortlist['rank_tie'])


def _selection_reason(shortlist, reference, pinned):
    if pinned is not None:
        return 'explicit_comid'
    if not shortlist['groups']:
        return 'no_vector_area_match'
    if not shortlist['topology_complete']:
        return 'incomplete_merit_topology'
    if len(shortlist['groups']) != 1:
        return 'independent_merit_paths'
    if shortlist['rank_tie']:
        return 'equal_vector_distance_and_area'
    if not reference['verified']:
        return 'reference_unverified'
    return 'unique_merit_path'


def _visible_candidates(rows, preferred):
    selected = next((row for row in rows if row['candidate_id'] == preferred), None)
    return [selected, *(row for row in rows if row is not selected)][:3] if selected else rows[:3]


def _spatial_release(saved, candidate, report, *, explicit):
    reference = saved['station_reference']
    area = reference['area_km2']
    native_area = report.get('native_upstream_area_km2')
    final_area = report.get('station_area_km2')
    compared = report.get('reference_area_comparison') or {}
    shortlist = saved['merit_shortlist']
    groups = shortlist['groups']
    automatic = (
        reference['verified'] and shortlist['topology_complete'] and not shortlist['rank_tie']
        and len(groups) == 1 and
        (candidate['candidate_id'] == groups[0]['representative_candidate_id']
         or (not explicit and candidate['candidate_id'] in groups[0]['backup_candidate_ids'])))
    if (report.get('selected_reach_check') or {}).get('status') != 'passed':
        status, reason = 'needs_recheck', 'native_outlet_not_verified'
    elif area is not None and (
            compared.get('reference_area_km2') != area or compared.get('status') != 'consistent'
            or not isinstance(final_area, (int, float)) or not math.isfinite(final_area) or final_area <= 0
            or not isinstance(native_area, (int, float)) or not math.isfinite(native_area) or native_area <= 0
            or reference_area_comparison(area, native_area)['status'] != 'consistent'
            or reference_area_comparison(area, final_area)['status'] != 'consistent'):
        status, reason = 'needs_recheck', 'final_area_unverified_or_mismatched'
    elif automatic:
        status, reason = 'auto_pass', 'unique_consistent_verified_reference'
    else:
        status, reason = 'needs_confirmation', _selection_reason(shortlist, reference, None)
        if reason == 'unique_merit_path':
            reason = 'different_explicit_reach'
    return dict(status=status, reason=reason, explicit_candidate=explicit,
                selected_comid=candidate['comid'], station_reference=reference)


def _check_vector_sources(store, **groups):
    try:
        unchanged = all(signature(store.source_files(code)) == stamp
                        for group in groups.values() for code, stamp in group.items())
    except (OSError, KeyError):
        unchanged = False
    if not unchanged:
        raise QueryError('The MERIT reach or topology source changed. Search for candidates again.')


def _check_native_sources(stamps):
    try:
        unchanged = all(signature([Path(path)]) == stamp for path, stamp in stamps.items())
    except OSError:
        unchanged = False
    if not unchanged:
        raise QueryError('The native flow direction or drainage area source changed. Prepare the spatial evidence again.')


def report_proof(report):
    """Keep the source evidence needed to recheck a saved spatial selection."""
    proof = {}
    if report.get('source_fingerprint'):
        units = report.get('upstream_comids', report.get('reference_upstream_comids', []))
        proof.update(source_fingerprint=report['source_fingerprint'],
                     merit_partitions=sorted({str(comid)[:2] for comid in units}))
    if 'grdc_registered_area_km2' in report:
        proof['grdc_registered_area_km2'] = report['grdc_registered_area_km2']
    for key in ('reference_area_comparison', 'spatial_release', 'station_reference',
                'station_reference_point', 'vector_sources', 'topology_sources', 'native_source_signatures',
                'merit_selection', 'spatial_settings_sha256', 'source_settings_sha256'):
        if key in report:
            proof[key] = report[key]
    return proof


def verify_report_proof(store, workflow_config, proof, station=None, *, require_area_match=False):
    """Recheck the original vector partitions and the confirmed point evidence."""
    spatial_settings = current_spatial_settings(store)
    expected_spatial = proof.get('spatial_settings_sha256')
    if expected_spatial and _digest(_spatial_sources(spatial_settings)) != expected_spatial:
        raise QueryError('The spatial data registration changed. Prepare the spatial evidence again.')
    expected_sources = proof.get('source_settings_sha256')
    if expected_sources and _source_settings_identity(spatial_settings, load_routing_settings(workflow_config)) != expected_sources:
        raise QueryError('The spatial data registration changed. Prepare the spatial evidence again.')
    if proof.get('source_fingerprint'):
        try:
            paths = [path for code in proof['merit_partitions'] for path in store.source_files(code, both=True)]
            current = signature(paths)
        except (OSError, KeyError) as error:
            raise QueryError('The MERIT-Basins source partition is unavailable. Prepare the spatial evidence again.') from error
        if current != proof['source_fingerprint']:
            raise QueryError('The MERIT-Basins source partition changed. Prepare the spatial evidence again.')
    if 'station_reference' in proof:
        if station_reference(proof['station_reference_point'], store.config) != proof['station_reference']:
            raise QueryError('The reference area or its source changed. Prepare the spatial evidence again.')
        _check_vector_sources(store, vector=proof['vector_sources'], topology=proof['topology_sources'])
        _check_native_sources(proof['native_source_signatures'])
    if station:
        manifest = PointBasins(store, workflow_config).accepted(station)
        reference = station.get('reference_area_km2')
        grdc_id = station.get('grdc_station_id')
        if grdc_id and (require_area_match or 'grdc_registered_area_km2' in proof):
            reference = GrdcLayer(store.config.get('grdc_stations')).registered_area(grdc_id)
            if 'grdc_registered_area_km2' in proof and reference != proof['grdc_registered_area_km2']:
                raise QueryError('The GRDC reference drainage area changed. Prepare the spatial evidence again.')
        if require_area_match and reference is not None:
            area = json.loads(manifest.read_text())['delineation']['area_comparison']['native_basin_area_km2']
            if reference_area_comparison(reference, area)['status'] == 'warning':
                raise QueryError(AREA_REVIEW_MESSAGE)


class SpatialService:
    def __init__(self, store, workflow_config, evidence_root=None):
        self.store = store
        self.workflow_config = Path(workflow_config)
        self.root = Path(evidence_root or store.cache/'spatial-evidence').resolve()
        self.stations = PointBasins(store, self.workflow_config)
        self.grdc = GrdcLayer(store.config.get('grdc_stations'))

    def validate_selection(self, point, extraction_mode='merit', outlet_mode=None):
        current_spatial_settings(self.store)
        extraction_mode, outlet_mode = extraction_modes(point, extraction_mode, outlet_mode)
        if extraction_mode != 'merit':
            raise QueryError('New tasks support MERIT basin delineation only. Native D8 data verify the selected routing outlet.')
        if point is not None:
            point = selection(point)
            if point.get('grdc_station_id'):
                self.grdc.binding(point['grdc_station_id'], point['longitude'], point['latitude'])
        return point, extraction_mode, outlet_mode

    def _scan(self, requested, comid, reference):
        """Build the exact vector shortlist without reading native rasters."""
        if requested is None:
            row = dict(candidate_id=f'reach-{_comid(comid)}', comid=comid,
                       vector_snapped=None, distance_m=None, vector_upstream_area_km2=None)
            return dict(candidates=[row], recommended_candidate_id=row['candidate_id'],
                        automatic_candidate_id=row['candidate_id'], selection_reason='explicit_comid',
                        vector_sources={}, merit_shortlist=None), {}
        located = self.store.locate(*requested, all_candidates=True, preferred_comid=comid)
        raw = located['candidates']
        reaches = {_reach_id(row): row for row in raw}
        pin = f'reach-{comid}' if comid is not None else None
        if pin is not None and pin not in reaches:
            raise QueryError('The specified COMID is not a candidate at the original location. Check the location.')
        shortlist = self.store.reach_shortlist(raw, reference_area_km2=reference['area_km2'])
        reason = _selection_reason(shortlist, reference, comid)
        ordered = _shortlist_rows(shortlist)
        # Without a reference area, show the vector snap point nearest the original station.
        proposed = pin or _reach_id((raw if reference['area_km2'] is None else ordered)[0])
        automatic = proposed if reason in ('explicit_comid', 'unique_merit_path') else None
        rows = [_candidate(row) for row in ordered]
        return dict(candidates=rows, recommended_candidate_id=proposed, automatic_candidate_id=automatic,
                    selection_reason=reason, merit_shortlist=_public_shortlist(shortlist),
                    vector_sources=located.get('vector_sources', {})), reaches

    def locate(self, longitude, latitude, *, grdc_station_id=None, point=None):
        """Return up to three display candidates using the common MERIT strategy."""
        settings = current_spatial_settings(self.store)
        requested = _coordinates(longitude, latitude)
        if point is not None:
            point, _, _ = self.validate_selection(point, outlet_mode='point')
            if requested != [point['longitude'], point['latitude']]:
                raise QueryError('The candidate coordinates do not match the station settings.')
        elif grdc_station_id is not None:
            self.grdc.binding(grdc_station_id, *requested)
            point = dict(longitude=requested[0], latitude=requested[1], grdc_station_id=grdc_station_id)
        reference = station_reference(point, settings)
        scan, reaches = self._scan(requested, None, reference)
        recommended = scan['recommended_candidate_id']
        rows = _visible_candidates(scan['candidates'], recommended)
        return dict(requested=requested, candidates=[reaches[row['candidate_id']] for row in rows],
                    recommended_comid=reaches[recommended]['comid'], merit_shortlist=scan['merit_shortlist'],
                    selection_reason=scan['selection_reason'], reference_area=_area_summary(reference),
                    candidate_count=len(reaches))

    def extract(self, key, comid, point, progress, extraction_mode='merit', outlet_mode=None):
        """Execute the shared policy for a reach explicitly selected on the web map."""
        _comid(comid)
        point, extraction_mode, outlet_mode = self.validate_selection(point, extraction_mode, outlet_mode)
        if point is None:
            result = self.store.upstream(comid, progress)
            settings = current_spatial_settings(self.store)
            return dict(result, report=dict(model_report(result), extraction_mode=extraction_mode,
                                            outlet_mode=outlet_mode,
                                            spatial_settings_sha256=_digest(_spatial_sources(settings))))
        values = dict(point, comid=comid, extraction_mode=extraction_mode, outlet_mode=outlet_mode)
        if not point.get('grdc_station_id'):
            values.setdefault('reference_area_km2', None)
        saved, reaches = self._save_candidates(values)
        return self._prepare(saved, reaches, f'reach-{comid}', job_id=key, progress=progress)

    def candidates(self, value):
        """Record the vector candidates, ranking, reference and exact source versions."""
        saved, _ = self._save_candidates(value)
        return self._candidate_summary(saved)

    def _save_candidates(self, value):
        allowed = {'longitude', 'latitude', 'grdc_station_id', 'comid', 'name',
                   'reference_area_km2', 'extraction_mode', 'outlet_mode', *DEFAULTS}
        if not isinstance(value, dict) or set(value) - allowed:
            raise QueryError('The spatial settings contain an unrecognised field.')
        if not {'extraction_mode', 'outlet_mode'} <= set(value):
            raise QueryError('Select a basin delineation method and routing outlet.')
        station_id = value.get('grdc_station_id')
        requested = None
        if 'longitude' in value or 'latitude' in value:
            requested = _coordinates(value.get('longitude'), value.get('latitude'))
        if 'grdc_station_id' in value:
            station = self.grdc.station(station_id)
            if requested is not None:
                self.grdc.binding(station_id, *requested)
            requested = station['geometry']['coordinates']
        comid = _comid(value['comid']) if 'comid' in value else None
        point = None
        if value['outlet_mode'] == 'point':
            if requested is None or not {'name', *DEFAULTS} <= set(value):
                raise QueryError('Enter the station location, name, snap radius and minimum channel area. Leave the name blank to use the default.')
            if station_id is None and 'reference_area_km2' not in value:
                raise QueryError('Specify the reference drainage area or enter null if unavailable.')
            point = {key: value[key] for key in ('name', *DEFAULTS)}
            point.update(longitude=requested[0], latitude=requested[1])
            if station_id is not None:
                if value.get('reference_area_km2') is not None:
                    raise QueryError('Remove the custom reference area. The GRDC station catalogue supplies the registered area.')
                point['grdc_station_id'] = station_id
            elif value['reference_area_km2'] is not None:
                point['reference_area_km2'] = value['reference_area_km2']
        elif set(value) & {'name', 'reference_area_km2', *DEFAULTS}:
            raise QueryError('Station name, reference area and snap settings apply only to a selected point.')
        point, extraction_mode, outlet_mode = self.validate_selection(
            point, value['extraction_mode'], value['outlet_mode'])
        reference_point = (dict(longitude=requested[0], latitude=requested[1], grdc_station_id=station_id)
                           if station_id and point is None else point)
        settings = current_spatial_settings(self.store)
        reference = station_reference(reference_point, settings)
        settings_sha256 = manifest_identity(self.workflow_config)
        source_settings_sha256 = _source_settings_identity(settings, load_routing_settings(self.workflow_config))
        scan, reaches = self._scan(requested, comid, reference)
        resolved = dict(requested=requested, comid=comid, extraction_mode=extraction_mode,
                        outlet_mode=outlet_mode, point=point, grdc_station_id=station_id)
        directory = self.root / uuid.uuid4().hex
        directory.mkdir(parents=True)
        saved = self._save(directory, 'candidates.json', dict(
            scan, selection=resolved, reference_area=_area_summary(reference),
            station_reference=reference, station_reference_point=reference_point,
            settings_sha256=settings_sha256, source_settings_sha256=source_settings_sha256))
        return saved, reaches

    @staticmethod
    def _candidate_summary(saved, *, full=False):
        rows = saved['candidates']
        visible = rows if full else _visible_candidates(rows, saved['recommended_candidate_id'])
        return dict(candidate_set_id=saved['id'], candidate_set_digest=saved['digest'],
                    candidates=visible, candidate_count=len(rows), candidates_truncated=len(visible) != len(rows),
                    **{key: saved[key] for key in ('selection', 'reference_area', 'station_reference', 'vector_sources',
                       'merit_shortlist', 'recommended_candidate_id', 'automatic_candidate_id', 'selection_reason')})

    def candidate_evidence(self, candidate_set_id):
        """Read all recorded alternatives, including excluded reaches and backups."""
        saved = self._record(candidate_set_id, 'candidates.json')
        if 'automatic_candidate_id' not in saved:
            raise QueryError('The candidate record was not prepared under the current MERIT policy. Search again.')
        return self._candidate_summary(saved, full=True)

    def registration_matches(self, saved):
        settings = current_spatial_settings(self.store)
        sources = saved.get('source_settings_sha256')
        return (manifest_identity(self.workflow_config) == saved['settings_sha256']
                and (sources is None
                     or _source_settings_identity(settings, load_routing_settings(self.workflow_config)) == sources))

    def _verify_candidates(self, saved):
        if not self.registration_matches(saved):
            raise QueryError('The modelling registration changed. Search for candidates again.')
        if station_reference(saved['station_reference_point'], self.store.config) != saved['station_reference']:
            raise QueryError('The reference area or its source changed. Search for candidates again.')
        _check_vector_sources(self.store, vector=saved['vector_sources'],
                              topology=(saved['merit_shortlist'] or {}).get('topology_sources', {}))

    def prepare(self, candidate_set_id, candidate_id=None):
        """Prepare the uniquely eligible path or a specifically chosen MERIT reach."""
        saved = self._record(candidate_set_id, 'candidates.json')
        if 'automatic_candidate_id' not in saved:
            raise QueryError('The candidate record was not prepared under the current MERIT policy. Search again.')
        self._verify_candidates(saved)
        value = saved['selection']
        current, reaches = self._scan(value['requested'], value['comid'], saved['station_reference'])
        if any(current[key] != saved[key] for key in current):
            raise QueryError('The reach candidates have changed. Search again and select a reach.')
        return self._prepare(saved, reaches, candidate_id)

    def _prepare(self, saved, reaches, candidate_id, *, job_id=None, progress=None):
        value = saved['selection']
        explicit = candidate_id is not None or value['comid'] is not None
        initial_id = candidate_id if candidate_id is not None else saved['automatic_candidate_id']
        rows = {row['candidate_id']: row for row in saved['candidates']}
        if initial_id is not None and initial_id not in rows:
            raise QueryError('Explicitly select a reach from the recorded spatial candidates.')
        if value['comid'] is not None and initial_id != f"reach-{value['comid']}":
            raise QueryError('The candidate reach differs from the specified COMID. Update the spatial settings.')
        directory = self.root / uuid.uuid4().hex
        directory.mkdir()
        if initial_id is None:
            candidate = rows[saved['recommended_candidate_id']]
            return self._publish_review(directory, saved, candidate, reaches, [], job_id=job_id)
        candidate = rows[initial_id]
        notify = progress or (lambda *a, **k: None)
        if value['point'] is None:
            result = self.extract(job_id or directory.name, candidate['comid'], None, notify,
                                  value['extraction_mode'], value['outlet_mode'])
            return self._publish(directory, saved, candidate, reaches, result, [],
                                 initial_id=initial_id, explicit=explicit)
        settings = current_spatial_settings(self.store)
        routing_settings = load_routing_settings(self.workflow_config)
        sources = saved.get('source_settings_sha256')
        if sources is not None and _source_settings_identity(settings, routing_settings) != sources:
            raise QueryError('The spatial data registration changed. Prepare the spatial evidence again.')
        ids = [initial_id]
        if not explicit:
            # Automatic fallback is limited to reaches that passed the area screen and are topologically on the same path.
            ids.extend(saved['merit_shortlist']['groups'][0]['backup_candidate_ids'])
        attempts = []
        last_review = None
        for identity in ids:
            candidate = rows[identity]
            try:
                result = self.stations.extract(
                    job_id or directory.name, candidate['comid'], value['point'], notify,
                    value['extraction_mode'], value['outlet_mode'], include_parent=True,
                    candidate=reaches[identity], reference_area_km2=saved['station_reference']['area_km2'],
                    routing_settings=routing_settings)
            except NativeOutletReviewRequired as review:
                last_review = review
                attempts.append(self._attempt(candidate, review=review))
                continue
            attempts.append(self._attempt(candidate, result=result))
            summary = self._publish(directory, saved, candidate, reaches, result, attempts,
                                    initial_id=initial_id, explicit=explicit)
            if job_id is not None:
                report = self._record(summary['evidence_id'], 'evidence.json')['report']
                return dict({key: value for key, value in result.items() if key not in ('parent_boundary', 'parent_area_km2')},
                            report=dict(report, spatial_evidence_id=summary['evidence_id']))
            return summary
        return self._publish_review(directory, saved, candidate, reaches, attempts, review=last_review, job_id=job_id)

    def _record(self, record_id, filename):
        if not isinstance(record_id, str) or not re.fullmatch(r'[a-f0-9]{32}', record_id):
            raise QueryError('The spatial record ID is invalid.')
        path = self.root / record_id / filename
        if path.resolve() != path or not path.is_file():
            raise QueryError('The spatial record could not be read. Check its ID.')
        record = json.loads(path.read_text(encoding='utf-8'))
        if record.get('schema_version') != 1 or record.get('id') != record_id:
            raise QueryError('The spatial record identifier or version does not match.')
        if _digest({k: v for k, v in record.items() if k != 'digest'}) != record.get('digest'):
            raise QueryError('The spatial record has changed. Delineate the basin again.')
        return record

    def _save(self, directory, filename, record):
        path = directory / filename
        record.update(schema_version=1, id=directory.name)
        record['digest'] = _digest(record)
        write_private(path, record)
        return record

    def _plot_review(self, path, saved, candidate, reaches, **layers):
        from .spatial_map import plot_review

        selection = saved['selection']
        station_id = selection['grdc_station_id']
        station = self.grdc.station(station_id) if station_id else None
        visible = _visible_candidates(saved['candidates'], candidate['candidate_id'])
        plot_review(path, selection=selection, candidates=visible, candidate_id=candidate['candidate_id'],
                    reaches={key: row['reach'] for key, row in reaches.items()},
                    river_loader=self.store.review_rivers, grdc_station=station,
                    reference_area_km2=saved['station_reference']['area_km2'], **layers)

    @staticmethod
    def _attempt(candidate, *, result=None, review=None):
        if review is None:
            report = model_report(result)
            manifest = Path(report['station']['manifest'])
            attempt = dict(status='verified', reason='selected_reach_validated',
                           selected_reach_check=report.get('selected_reach_check'),
                           native_outlet=report['station']['outlet'])
        else:
            report = review.report or {}
            manifest = review.manifest
            checked = (review.checked or {}).get('snapping', {})
            attempt = dict(status='needs_recheck', reason=review.reason, detail=str(review),
                           selected_reach_check=report.get('selected_reach_check') or checked.get('selected_reach_check'),
                           native_outlet=(report.get('station') or {}).get('outlet'))
        attempt.update(candidate_id=candidate['candidate_id'], comid=candidate['comid'],
                       vector_upstream_area_km2=candidate['vector_upstream_area_km2'],
                       native_upstream_area_km2=report.get('native_upstream_area_km2'),
                       station_area_km2=report.get('station_area_km2'),
                       reference_area_comparison=report.get('reference_area_comparison'))
        if manifest and Path(manifest).is_file():
            manifest = Path(manifest)
            attempt['manifest'] = dict(path=str(manifest), sha256=manifest_identity(manifest))
            window = manifest.parent.parent/'source_window.json'
            if window.is_file():
                layers = json.loads(window.read_text()).get('layers', {})
                native_signatures = {}
                for tile in (tile for tiles in layers.values() for tile in tiles):
                    path = Path(tile['path'])
                    stat = path.stat()
                    if stat.st_size != tile['size_bytes'] or stat.st_mtime_ns != tile['mtime_ns']:
                        raise QueryError('The native flow direction or drainage area source changed during verification. Prepare the spatial evidence again.')
                    native_signatures[str(path)] = signature([path])
                attempt['native_source_signatures'] = native_signatures
        return attempt

    def _publish_review(self, directory, saved, candidate, reaches, attempts, *, review=None, job_id=None):
        if review is None:
            status, name = 'needs_merit_review', 'merit-candidates.png'
            parent = {}
            detail = 'Select a MERIT reach, or check the station coordinates and reference area before searching again.'
            native = []
        else:
            status, name = 'outlet_review_required', 'native-candidates.png'
            parent = review.parent or {}
            detail = str(review)
            raw = (review.checked or {}).get('snapping', {}).get('candidates', [])
            native = [dict(row, candidate_id=f'D{index + 1}') for index, row in enumerate(raw[:3])]
        path = directory / name
        raw_reach = reaches[candidate['candidate_id']]['reach']
        self._plot_review(path, saved, candidate, reaches, parent_boundary=parent.get('boundary'),
                          station_boundary=None, selected_reach=dict(type='FeatureCollection', features=[raw_reach]),
                          native_candidates=native, proposed=review is None)
        self._verify_candidates(saved)
        summary = self._candidate_summary(saved)
        release = dict(status='needs_recheck' if review else 'needs_confirmation',
                       reason=attempts[-1]['reason'] if review else saved['selection_reason'],
                       selected_comid=candidate['comid'] if review else None,
                       station_reference=saved['station_reference'])
        record = self._save(directory, 'review.json', dict(summary, status=status, candidate=candidate,
            detail=detail, native_attempts=attempts, spatial_release=release, extraction_job_id=job_id,
            settings_sha256=saved['settings_sha256'], source_settings_sha256=saved.get('source_settings_sha256'),
            figure=dict(path=str(path), sha256=manifest_identity(path))))
        return dict(summary, status=status, review_id=record['id'], candidate=candidate,
                    native_attempts=attempts, spatial_release=release, detail=detail, figure=str(path))

    def _publish(self, directory, saved, candidate, reaches, result, attempts, *, initial_id, explicit):
        value, report = saved['selection'], model_report(result)
        shortlist = saved['merit_shortlist']
        station = report.get('station')
        report = dict(report, merit_parent_area_km2=result.get('parent_area_km2', report.get('polygon_area_km2')))
        release = _spatial_release(saved, candidate, report, explicit=explicit) if station else None
        native_sources = {}
        for attempt in attempts:
            for path, stamp in attempt.get('native_source_signatures', {}).items():
                if native_sources.setdefault(path, stamp) != stamp:
                    raise QueryError('The native data sources changed during reach fallback. Prepare the spatial evidence again.')
        merit_selection = dict(candidate_set_id=saved['id'], candidate_set_digest=saved['digest'],
                               selection_reason=saved['selection_reason'],
                               initial_candidate_id=initial_id, selected_candidate_id=candidate['candidate_id'],
                               used_same_path_fallback=initial_id != candidate['candidate_id'],
                               merit_shortlist=shortlist)
        report.update(merit_selection=merit_selection, station_reference=saved['station_reference'],
                      station_reference_point=saved['station_reference_point'],
                      vector_sources=saved['vector_sources'], topology_sources=(shortlist or {}).get('topology_sources', {}),
                      native_source_signatures=native_sources)
        if release is not None:
            report['spatial_release'] = release
        if 'source_settings_sha256' in saved:
            report['source_settings_sha256'] = saved['source_settings_sha256']
        figure = directory / 'spatial-review.png'
        self._plot_review(figure, saved, candidate, reaches,
                          parent_boundary=result.get('parent_boundary', result['boundary']),
                          station_boundary=result.get('station_boundary'), selected_reach=result['reach'],
                          native_outlet=station['outlet'] if station else None)
        self._verify_candidates(saved)
        _check_native_sources(native_sources)
        record = self._save(directory, 'evidence.json', dict(status='prepared', selection=value,
            candidate=candidate, candidate_set_id=saved['id'], candidate_set_digest=saved['digest'],
            reference_area=saved['reference_area'], report=report, spatial_release=release,
            station_reference=saved['station_reference'], merit_selection=merit_selection,
            native_attempts=attempts, settings_sha256=saved['settings_sha256'],
            source_settings_sha256=saved.get('source_settings_sha256'),
            figure=dict(path=str(figure), sha256=manifest_identity(figure))))
        return self._summary(record)


    def evidence(self, evidence_id):
        record = self._record(evidence_id, 'evidence.json')
        figure = self.root / evidence_id / 'spatial-review.png'
        if (str(figure) != record.get('figure', {}).get('path') or figure.resolve() != figure
                or manifest_identity(figure) != record['figure']['sha256']):
            raise QueryError('The spatial review map changed. Prepare the spatial evidence again.')
        if not self.registration_matches(record):
            raise QueryError('The model registration changed. Prepare the spatial evidence again.')
        if record.get('merit_selection'):
            saved = self._record(record['candidate_set_id'], 'candidates.json')
            if saved['digest'] != record['candidate_set_digest']:
                raise QueryError('The MERIT candidate record changed. Prepare the spatial evidence again.')
        selection = record['selection']
        report = record['report']
        proof = report_proof(report)
        station = report.get('station')
        if selection['grdc_station_id']:
            registered_area = record['reference_area']['value_km2']
            if station:
                if proof.setdefault('grdc_registered_area_km2', registered_area) != registered_area:
                    raise QueryError('The GRDC drainage area differs from the candidate record. Prepare the spatial evidence again.')
            else:
                self.grdc.binding(selection['grdc_station_id'], *selection['requested'])
                if self.grdc.registered_area(selection['grdc_station_id']) != registered_area:
                    raise QueryError('The GRDC reference drainage area changed. Prepare the spatial evidence again.')
        verify_report_proof(self.store, self.workflow_config, proof, station)
        return dict(record, evidence_id=record['id'], evidence_digest=record['digest'])

    def summary(self, evidence_id):
        return self._summary(self.evidence(evidence_id))

    @staticmethod
    def _summary(record):
        report = record['report']
        station = report.get('station')
        keys = ('comid', 'scope', 'extraction_mode', 'outlet_mode', 'polygon_area_km2',
                'merit_parent_area_km2', 'station_area_km2', 'native_upstream_area_km2',
                'geographic_bounds', 'validation', 'reference_area_comparison', 'selected_reach_check')
        selected = {key: report[key] for key in keys if key in report}
        if station:
            selected['station'] = {key: station[key] for key in
                                   ('name', 'requested', 'vector_snapped', 'outlet', 'snap_distance_m')
                                   if key in station}
        return dict(status=record['status'], evidence_id=record['id'], evidence_digest=record['digest'],
                    candidate_set_id=record['candidate_set_id'], candidate=record['candidate'],
                    selection=record['selection'], reference_area=record['reference_area'],
                    report=selected, figure=record['figure']['path'],
                    **{key: record[key] for key in ('spatial_release', 'station_reference',
                       'native_attempts', 'merit_selection') if key in record})
