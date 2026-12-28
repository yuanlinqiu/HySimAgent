#!/usr/bin/env python3
"""Local map service, private chat bridge, and shared model catalogue."""
from __future__ import annotations

import argparse
import fcntl
import gzip
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import math
import os
import signal
import shutil
from pathlib import Path
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit, quote
import uuid

ROOT = Path(__file__).resolve().parent
PROJECT = ROOT.parent
sys.path.insert(0, str(PROJECT))
# The interpreter is selected by the launch script, using the project's runtime profile.
os.environ['PROJ_DATA'] = str(Path(sys.prefix) / 'share/proj')
os.environ['GDAL_DATA'] = str(Path(sys.prefix) / 'share/gdal')
os.environ.pop('PROJ_LIB', None)
sys.path.insert(0, str(PROJECT / 'preprocessing/rvic_route_prep/src'))
from backend.merit import MeritStore, QueryError, REACH_SEARCH_RADIUS_M
from backend.spatial import SpatialService, report_proof
from backend.vicglobal import model_report
from backend.harness_config import Settings
from backend.workbench_connections import WorkbenchConnections, ConnectionSettingsError
from backend.workbench_guide import guide_index, read_guide
from backend.codex_bridge import BridgeError, write_private
from conversations import Conversations
from backend.task_archive import TaskArchive
from backend.workflow import BasinWorkflow, read
from backend.stations import DEFAULTS, extraction_modes, grdc_area_report
from backend.workbench_registration import (load_archive_root, load_registration, load_spatial_settings,
                                            workbench_data_cache_default)
import run_details


MAX_PENDING_EXTRACTIONS = 5


def registered_profile(name, *, registration=None):
    _, spatial, workflow = load_registration(PROJECT, registration=registration)
    return {'spatial': spatial, 'workflow': workflow}[name]


def chat_runtime(cache):
    current = Path(cache).resolve() / 'chat'
    if current.is_symlink():
        raise BridgeError('The shared chat directory cannot be a symbolic link.')
    return current


def web_runtime(cache, archive_root):
    """Keep Web jobs, conversations and Run pointers with their registered archive."""
    key = sha256(os.fsencode(archive_root) if archive_root else b'').hexdigest()
    separate = cache/'archives'/key
    if separate.resolve() != separate:
        raise ValueError('The Web archive cache cannot be a symbolic link.')
    owner = cache/'web-archive.json'
    with (cache/'web-archive.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if owner.exists():
            return cache if read(owner)['archive_key'] == key else separate
        # Existing Run records contain absolute control paths. Leave them in place
        # even if the first launch after an upgrade selects a different archive.
        pointers = list((cache/'workflows').glob('*/archive.json'))
        if pointers:
            archive = TaskArchive(archive_root) if archive_root else None
            if not archive or not any(
                    archive.directory(read(p)['logical_task_id'], registered=False).is_dir() for p in pointers):
                print('The previous Web task index does not match this archive. '
                      'Use the original archive to access its history.', file=sys.stderr)
                return separate
        write_private(owner, {'archive_key': key})
        return cache


class App:
    def __init__(self, config, cache=None, shared_config=None, harness_config=None, workflow_config=None, *,
                 data_cache_default=None, registration=None, spatial_config_path=None):
        self.config = config
        self.store = MeritStore(config, cache or ROOT / '.cache', data_cache_default=data_cache_default,
                                config_path=spatial_config_path)
        archive_root = load_archive_root(PROJECT, registration=registration)
        runtime = web_runtime(self.store.cache, archive_root)
        self.workflow = BasinWorkflow(self.store, runtime,
                                      config_path=workflow_config or registered_profile('workflow', registration=registration),
                                      archive_root=archive_root)
        self.spatial = SpatialService(self.store, self.workflow.config_path, evidence_root=runtime/'spatial-evidence')
        self.stations = self.spatial.stations
        self.grdc = self.spatial.grdc
        self.executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix='merit-extract')
        self.jobs = {}
        self.jobs_lock = threading.Lock()
        self.map_lock = threading.Lock()
        self.map_cache = {}
        self.job_root = runtime / 'jobs'
        self.job_root.mkdir(exist_ok=True)
        for path in sorted(self.job_root.glob('*.json.gz'), key=lambda p: p.stat().st_mtime):
            with gzip.open(path, 'rt', encoding='utf-8') as handle:
                job = json.load(handle)
            if job.get('id') != path.name.removesuffix('.json.gz'):
                raise ValueError('Invalid saved extraction job')
            if job['status'] == 'needs_review':
                # Retain incomplete legacy manual D8 outlet reviews as original records for inspection.
                job.update(status='failed', error='Select a MERIT reach and delineate the basin again to replace this outlet review.')
            self.jobs[job['id']] = job
        for key, job in self.jobs.items():
            if not job.get('archived') and job['status'] in ('queued', 'running'):
                job['status'] = 'queued'
                self.executor.submit(self.run_job, key, job['comid'])
        launcher_config = harness_config or PROJECT/'config/harness/launcher.local.json'
        self.harness = Settings(PROJECT, launcher_config, shared_config)
        self.model_connections = WorkbenchConnections(self.harness)
        self.chat = Conversations(self, PROJECT, self.harness.shared_override,
                                  chat_runtime(runtime), harness_config=launcher_config)

    def save_job(self, key):
        target = self.job_root / f'{key}.json.gz'
        pending = target.with_suffix(f'.{uuid.uuid4().hex}.pending')
        try:
            with gzip.open(pending, 'wt', encoding='utf-8', compresslevel=3) as handle:
                json.dump(self.jobs[key], handle, ensure_ascii=False, allow_nan=False)
            pending.replace(target)
        finally:
            pending.unlink(missing_ok=True)

    def require_extraction_slot(self):
        # Use the existing single extraction worker; allow multiple stations to register beforehand with separate review records.
        pending = sum(job['status'] in ('queued', 'running') and not job.get('archived')
                      for job in self.jobs.values())
        if pending >= MAX_PENDING_EXTRACTIONS:
            raise QueryError(f'There are already {MAX_PENDING_EXTRACTIONS} basin extraction tasks running or queued.')

    def submit(self, comid, point=None, extraction_mode='merit', outlet_mode=None):
        point, extraction_mode, outlet_mode = self.spatial.validate_selection(point, extraction_mode, outlet_mode)
        with self.jobs_lock:
            self.require_extraction_slot()
            key = uuid.uuid4().hex
            self.jobs[key] = {'id': key, 'comid': comid, 'status': 'queued', 'created': time.time(),
                              'extraction_mode': extraction_mode, 'outlet_mode': outlet_mode}
            if point is not None:
                self.jobs[key]['point'] = point
            self.save_job(key)
        self.executor.submit(self.run_job, key, comid)
        return key

    def run_job(self, key, comid):
        job = self.jobs[key]
        job.update(status='running', started=time.time())
        def progress(stage, **details):
            job['progress'] = {'stage': stage, **details}
        try:
            point = job.get('point')
            # Before mode selection was introduced, every point request used D8.
            # New submissions persist their explicit mode, including the MERIT default.
            legacy_mode = 'd8' if point is not None else 'merit'
            extraction_mode, outlet_mode = extraction_modes(point, job.get('extraction_mode', legacy_mode),
                                                            job.get('outlet_mode'))
            job.update(extraction_mode=extraction_mode, outlet_mode=outlet_mode)
            self.save_job(key)
            if job.get('outlet_review_selection'):
                raise QueryError('Select a MERIT reach and delineate the basin again to replace this outlet review.')
            result = self.spatial.extract(key, comid, point, progress, extraction_mode, outlet_mode)
            if result.get('status') == 'outlet_review_required':
                changes = dict(status='failed', error=result.get('detail') or
                               'The outlet on this reach could not be verified. Check the reference data or select another MERIT reach.',
                               spatial_review_id=result.get('review_id'))
            else:
                changes = dict(status='completed', result=result,
                               spatial_evidence_id=result['report'].get('spatial_evidence_id'))
        except Exception as error:
            print(f'Extraction {key}: {error}', file=sys.stderr, flush=True)
            changes = dict(status='failed', error=str(error))
        with self.jobs_lock:
            job.update(changes, finished=time.time())
            self.save_job(key)

    def chat_context(self, value):
        if not isinstance(value, dict) or set(value) - {'job_id', 'comid', 'draft'}:
            raise QueryError('Invalid basin context')
        result = {}
        key = value.get('job_id')
        if key:
            job = self.jobs.get(key)
            if not job or job.get('archived') or job['status'] != 'completed':
                raise QueryError('This basin extraction record is unavailable.')
            report = model_report(job['result'])
            if proof := report_proof(report):
                result['_spatial_proof'] = proof
            result['basin'] = {field: report[field] for field in
                ('comid', 'polygon_area_km2', 'merged_unit_catchments', 'geographic_bounds', 'scope')}
            result['basin']['validation'] = report.get('validation', 'passed')
            for field in ('extraction_mode', 'outlet_mode', 'model_interior_point'):
                if field in report:
                    result['basin'][field] = report[field]
            if report.get('station'):
                result['basin']['station'] = report['station']
                result['basin']['native_cell_count'] = report['native_cell_count']
                for field in ('station_area_km2', 'station_geographic_bounds', 'reference_area_comparison',
                              'spatial_release'):
                    if field in report:
                        result['basin'][field] = report[field]
        elif value.get('comid') is not None:
            if type(value['comid']) is not int or not 0 < value['comid'] < 100000000:
                raise QueryError('Invalid COMID')
            result['selected_comid'] = value['comid']
        draft = value.get('draft')
        if draft is not None:
            if not isinstance(draft, dict) or len(json.dumps(draft)) > 4096:
                raise QueryError('Invalid simulation draft')
            result['draft'] = {key: draft[key] for key in ('basin', 'period', 'purpose', 'calibration') if key in draft}
            result['draft']['submitted'] = False
        return result

    def report_view(self, report):
        station_id = (report.get('station') or {}).get('grdc_station_id')
        if station_id:
            return grdc_area_report(report, self.grdc.registered_area(station_id))
        return report


class Handler(BaseHTTPRequestHandler):
    server_version = 'VICMap/0.1'

    def allowed(self):
        host = self.headers.get('Host', '')
        if host not in (f'localhost:{self.server.server_port}', f'127.0.0.1:{self.server.server_port}'):
            self.reply(403, {'error': 'Localhost only'})
            return False
        origin = self.headers.get('Origin')
        if origin and origin not in (f'http://localhost:{self.server.server_port}', f'http://127.0.0.1:{self.server.server_port}'):
            self.reply(403, {'error': 'Origin rejected'})
            return False
        return True

    def reply(self, status, value, content_type='application/json; charset=utf-8', download=None):
        data = json.dumps(value, ensure_ascii=False, allow_nan=False).encode() if not isinstance(value, (bytes, Path)) else value
        compress = isinstance(data, bytes) and len(data) > 2048 and 'gzip' in self.headers.get('Accept-Encoding', '')
        if compress:
            data = gzip.compress(data, compresslevel=3)
        self.send_response(status)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(data.stat().st_size if isinstance(data, Path) else len(data)))
        self.send_header('Vary', 'Accept-Encoding')
        if compress:
            self.send_header('Content-Encoding', 'gzip')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Cache-Control', 'no-store' if content_type.startswith('application/json') else 'no-cache')
        self.send_header('Content-Security-Policy', "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: https://*.arcgisonline.com https://tile.openstreetmap.org; connect-src 'self'; object-src 'none'; frame-ancestors 'none'")
        if download:
            self.send_header('Content-Disposition', "attachment; filename*=UTF-8''" + quote(download, safe=''))
        self.end_headers()
        try:
            if isinstance(data, Path):
                with data.open("rb") as stream:
                    shutil.copyfileobj(stream, self.wfile, 1024 * 1024)
            else:
                self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def do_GET(self):
        if not self.allowed():
            return
        try:
            self.get()
        except (ValueError, KeyError) as error:
            self.reply(400, {'error': str(error)})
        except Exception as error:
            print(f'Query failed: {error}', file=sys.stderr, flush=True)
            self.reply(500, {'error': 'The data query failed. Check the service log.'})

    def get(self):
        parsed = urlsplit(self.path)
        query = parse_qs(parsed.query)
        app = self.server.app
        if parsed.path.startswith('/api/settings/'):
            if parsed.query:
                self.reply(400, {'error': 'Settings do not accept query parameters.'})
            elif parsed.path == '/api/settings/connection':
                try:
                    self.reply(200, app.model_connections.view())
                except Exception:
                    self.reply(500, {'error': 'Unable to read model connection settings.'})
            elif parsed.path == '/api/settings/guides':
                self.reply(200, guide_index())
            elif parsed.path.startswith('/api/settings/guides/'):
                try:
                    guide = read_guide(PROJECT, parsed.path.removeprefix('/api/settings/guides/'))
                except (KeyError, FileNotFoundError):
                    self.reply(404, {'error': 'Guide not available.'})
                    return
                self.reply(200, guide)
            else:
                self.reply(404, {'error': 'Unknown endpoint'})
        elif parsed.path == '/api/harnesses':
            if parsed.query:
                self.reply(400, {'error': 'Model list does not accept query parameters'})
                return
            try:
                self.reply(200, app.harness.profiles())
            except (ValueError, KeyError, TypeError):
                self.reply(400, {'error': 'The model configuration is invalid. Check the local configuration.'})
            except Exception:
                self.reply(500, {'error': 'Failed to read the model list. Check the service log.'})
        elif parsed.path == '/api/health':
            from backend.calibration_support import calibration_capabilities
            calibration = calibration_capabilities()
            connected = app.chat.connected()
            self.reply(200, {'service': 'vic-merit-map', 'platform': sys.platform,
                'runtime': 'WSL' if 'microsoft' in os.uname().release.lower() else 'Linux',
                'partitions': len(app.store.pairs), 'data_status': app.store.status,
                'grdc_layer_available': bool(app.grdc.path and app.grdc.path.is_file()),
                'example_simulation_period': app.config.get('example_simulation_period'),
                'example_single_axis_grids': app.config.get('example_single_axis_grids', {}),
                'chat_connected': connected, 'model_execution': app.workflow.enabled, 'code_editing': False,
                'point_defaults': DEFAULTS, 'reach_search_radius_m': REACH_SEARCH_RADIUS_M,
                'initial_view': app.config['initial_view'], 'calibration_settings': {
                    key: calibration[key] for key in ('algorithm', 'algorithms', 'max_evaluations', 'max_evaluations_limit',
                                                     'candidate_parallelism', 'minimum_valid_fraction')}})
        elif parsed.path == '/api/chat/status':
            key = query.get('job_id', [''])[0]
            snapshot = app.chat.get(key).snapshot()
            self.reply(200, dict(snapshot, messages=app.chat.display_messages(key, snapshot.get('messages', []))))
        elif parsed.path.startswith('/api/analysis-files/'):
            parts = parsed.path.strip('/').split('/')
            if len(parts)!=5: raise QueryError('Invalid analysis-file link.')
            path=app.chat.analysis_download(*parts[2:])
            mime='image/png' if path.suffix=='.png' else 'application/octet-stream'
            self.reply(200,path,mime,download=None if mime=='image/png' else path.name)
        elif parsed.path.startswith('/api/simulations/'):
            parts = parsed.path.strip('/').split('/')
            run_id = parts[2]
            self.require_run(query.get('job_id', [''])[0], run_id)
            if len(parts) == 3:
                self.reply(200, app.workflow.status(run_id))
            elif len(parts) == 4 and parts[3] == 'results':
                self.reply(200, run_details.results(app, run_id))
            elif len(parts) == 5 and parts[3] == 'files':
                path, mime, name = run_details.artifact(app, run_id, parts[4])
                self.reply(200, path.read_bytes(), mime,
                           download=None if mime.startswith('image/') else name)
            else:
                raise QueryError('Unknown endpoint')
        elif parsed.path == '/api/chat/events':
            self.chat_events(query.get('job_id', [''])[0])
        elif parsed.path.startswith('/api/grdc/'):
            parts = parsed.path.strip('/').split('/')
            if len(parts) != 4 or parts[3] != 'observations':
                raise QueryError('Unknown endpoint')
            self.reply(200, app.grdc.observations(parts[2]))
        elif parsed.path in ('/api/map', '/api/grdc'):
            bounds = [float(x) for x in query.get('bbox', [''])[0].split(',')]
            if (len(bounds) != 4 or not all(math.isfinite(x) for x in bounds)
                or not -180 <= bounds[0] < bounds[2] <= 180 or not -85 <= bounds[1] < bounds[3] <= 85):
                raise QueryError('The map bounds are invalid.')
            zoom = float(query.get('zoom', ['7'])[0])
            if not math.isfinite(zoom) or not 0 <= zoom <= 20:
                raise QueryError('The map zoom level is invalid.')
            if parsed.path == '/api/grdc':
                self.reply(200, app.grdc.viewport(bounds, zoom))
                return
            units = query.get('units', ['0'])[0] == '1'
            key = (tuple(bounds), zoom, units, app.store.display_manifest().get('finished'))
            if key in app.map_cache:
                self.reply(200, app.map_cache[key])
                return
            if not app.map_lock.acquire(blocking=False):
                self.reply(503, {'error': 'Preparing map data', 'retry': True})
                return
            try:
                data = app.store.map_data(bounds, zoom, units)
                if len(app.map_cache) >= 12:
                    app.map_cache.pop(next(iter(app.map_cache)))
                app.map_cache[key] = data
            finally:
                app.map_lock.release()
            self.reply(200, data)
        elif parsed.path == '/api/locate':
            lon, lat = float(query['lon'][0]), float(query['lat'][0])
            station_id = query.get('grdc_station_id', [None])[0]
            point = None
            if station_id is None and ('name' in query or 'reference_area_km2' in query):
                point = dict(DEFAULTS, name=query.get('name', [''])[0], longitude=lon, latitude=lat)
                if 'reference_area_km2' in query:
                    point['reference_area_km2'] = float(query['reference_area_km2'][0])
            self.reply(200, app.spatial.locate(lon, lat, grdc_station_id=station_id, point=point))
        elif parsed.path == '/api/jobs':
            jobs = []
            for job in list(app.jobs.values()):
                if job.get('archived'):
                    continue
                entry = {k: v for k, v in job.items() if k != 'result'}
                if job['status'] == 'completed':
                    entry['result'] = {'report': app.report_view(job['result']['report'])}
                jobs.append(entry)
            self.reply(200, jobs)
        elif parsed.path.startswith('/api/jobs/'):
            parts = parsed.path.strip('/').split('/')
            job = app.jobs.get(parts[2]) if len(parts) > 2 else None
            if not job or job.get('archived'):
                self.reply(404, {'error': 'The requested task could not be found.'})
                return
            if len(parts) == 4 and parts[3] == 'configuration':
                self.reply(200, app.chat.configuration(parts[2]))
            elif len(parts) == 4 and parts[3] == 'runs':
                self.reply(200, {'runs': [app.workflow.status(run_id)
                    for run_id in reversed(app.chat.runs(parts[2]))]})
            elif len(parts) == 4 and parts[3] == 'readiness':
                period = None
                if 'start' in query or 'end' in query:
                    period = {field: query.get(field, [''])[0] for field in ('start', 'end')}
                options = {'period': period}
                if 'purpose' in query:
                    options['purpose'] = query['purpose'][0]
                self.reply(200, run_details.readiness(app, parts[2], **options))
            elif len(parts) == 4 and parts[3] == 'observation-files':
                from calibration_api import observation_files
                self.reply(200, observation_files(app, parts[2], query.get('path', [''])[0]))
            elif len(parts) == 4 and parts[3] == 'deletion':
                self.reply(200, app.chat.deletion_preview(parts[2]))
            elif len(parts) == 4 and parts[3] == 'spatial-review.png':
                evidence_id = job.get('spatial_evidence_id')
                review_id = job.get('spatial_review_id')
                if evidence_id:
                    record = app.spatial.evidence(evidence_id)
                    path = app.spatial.root / evidence_id / 'spatial-review.png'
                elif review_id:
                    record = app.spatial._record(review_id, 'review.json')
                    path = app.spatial.root / review_id / 'native-candidates.png'
                else:
                    self.reply(404, {'error': 'The spatial review map is unavailable.'})
                    return
                figure = record.get('figure') or {}
                if str(path) != figure.get('path') or path.resolve() != path or not path.is_file():
                    raise QueryError('The spatial review map is unavailable.')
                content = path.read_bytes()
                if sha256(content).hexdigest() != figure.get('sha256'):
                    raise QueryError('The spatial review map changed. Delineate the basin again.')
                self.reply(200, content, 'image/png')
            elif len(parts) == 4 and parts[3] in ('boundary.geojson', 'report.json'):
                if job['status'] != 'completed':
                    raise QueryError('Basin delineation is still in progress.')
                field = 'exact' if parts[3] == 'boundary.geojson' else 'report'
                value = app.report_view(job['result'][field]) if field == 'report' else job['result'][field]
                self.reply(200, value, download=f'MERIT_{job["comid"]}_{parts[3]}')
            elif len(parts) == 3:
                result = {k: v for k, v in job.items() if k != 'result'}
                if job['status'] == 'completed':
                    result['result'] = {k: v for k, v in job['result'].items() if k != 'exact'}
                    result['result']['report'] = app.report_view(job['result']['report'])
                self.reply(200, result)
            else:
                self.reply(404, {'error': 'Unknown endpoint'})
        elif parsed.path.startswith('/api/'):
            self.reply(404, {'error': 'Unknown endpoint'})
        else:
            # Only public assets, never repository files, local profiles or derived cache.
            public = (ROOT / 'public').resolve()
            path = (public / (parsed.path.lstrip('/') or 'index.html')).resolve()
            if public not in path.parents or not path.is_file():
                self.reply(404, b'Not found', 'text/plain')
                return
            types = {'.html': 'text/html', '.css': 'text/css', '.js': 'text/javascript',
                     '.png': 'image/png', '.svg': 'image/svg+xml', '.txt': 'text/plain'}
            self.reply(200, path.read_bytes(), types.get(path.suffix, 'application/octet-stream'))

    def do_POST(self):
        if not self.allowed():
            return
        route = self.path
        if route in ('/api/settings/connection/test', '/api/settings/connection/save',
                     '/api/settings/connection/disable'):
            self.connection_post(route.rsplit('/', 1)[1])
            return
        if (route not in ('/api/delineate', '/api/chat/connect',
                             '/api/chat/message', '/api/chat/interrupt')
                and not self.path.startswith(('/api/jobs/', '/api/simulations/'))):
            self.reply(404, {'error': 'Unknown endpoint'})
            return
        try:
            if not self.headers.get('Content-Type', '').startswith('application/json'):
                raise QueryError('Expected application/json')
            size = int(self.headers.get('Content-Length', '0'))
            if not 1 <= size <= (98304 if route.startswith('/api/chat/') else 4096):
                raise QueryError('Invalid request size')
            value = json.loads(self.rfile.read(size))
            if not isinstance(value, dict):
                raise QueryError('Expected a JSON object')
            if route.startswith('/api/chat/'):
                self.chat_post(route, value)
                return
            if self.path.startswith('/api/simulations/'):
                parts = urlsplit(self.path).path.strip('/').split('/')
                if (len(parts) != 4 or set(value) not in ({'job_id'}, {'job_id', 'start'})
                        or ('start' in value and (parts[3] != 'retry' or type(value['start']) is not bool))):
                    raise QueryError('Expected run action and extraction record ID')
                run_id, action = parts[2:]
                action_query = parse_qs(urlsplit(self.path).query)
                if action_query and action_query != {'job_id': [value['job_id']]}:
                    raise QueryError('The URL and request refer to different extraction records.')
                with self.server.app.chat.lock:
                    self.require_run(value['job_id'], run_id)
                    if action not in ('cancel', 'resume', 'retry'):
                        raise QueryError('Unknown run action')
                    if (action == 'retry' and value.get('start') and 'readiness_report' not in
                            read(self.server.app.workflow.record_path(run_id))):
                        original = self.server.app.workflow.status(run_id)
                        target = original['contract']
                        configuration = dict(target, basin=dict(comid=target['comid'],
                            selection_job_id=value['job_id'],
                            **({'station': target['station']} if target.get('station') else {})))
                        available = run_details.readiness(self.server.app, value['job_id'],
                            configuration=configuration)
                        if available['status'] == 'blocked':
                            raise QueryError('Cannot run yet: ' + '; '.join(item['detail']
                                for item in available['items'] if item['status'] == 'blocked'))
                    result = getattr(self.server.app.workflow, action)(run_id)
                    if action == 'retry':
                        self.server.app.chat.attach_run(value['job_id'], result['id'])
                        if value.get('start'):
                            result = self.server.app.workflow.start(result['id'])
                self.reply(200, result)
                return
            if self.path.startswith('/api/jobs/'):
                parts = self.path.strip('/').split('/')
                if len(parts) != 4:
                    raise QueryError('Unknown endpoint')
                key, action = parts[2:]
                if action == 'configuration' and set(value) == {'configuration', 'revision'}:
                    result = self.server.app.chat.save_configuration(key, value['configuration'], value['revision'])
                elif action == 'calibration-check' and set(value) == {'configuration'}:
                    from calibration_api import check_configuration
                    result = check_configuration(self.server.app, key, value['configuration'])
                elif action == 'delete' and set(value) <= {'clear_results', 'token'}:
                    if type(value.get('clear_results', False)) is not bool:
                        raise QueryError('Invalid cleanup option')
                    result = self.server.app.chat.archive(key, value.get('clear_results', False), value.get('token'))
                elif action == 'restore' and not value:
                    result = self.server.app.chat.restore(key)
                else:
                    raise QueryError('Unknown action or invalid fields')
                self.reply(200, result)
                return
            if ('comid' not in value or set(value)-{'comid', 'point', 'extraction_mode', 'outlet_mode'}
                    or type(value['comid']) is not int or not 0 < value['comid'] < 100000000):
                raise QueryError('Expected a positive integer COMID')
            key = self.server.app.submit(value['comid'], value.get('point'), value.get('extraction_mode', 'merit'),
                                         value.get('outlet_mode'))
            self.reply(202, {'job_id': key})
        except (ValueError, KeyError, TypeError) as error:
            self.reply(400, {'error': str(error)})

    def connection_post(self, action):
        if self.headers.get_content_type() != 'application/json':
            self.reply(415, {'error': 'Expected application/json.'})
            return
        try:
            size = int(self.headers.get('Content-Length', '0'))
            if not 1 <= size <= 65536:
                raise ValueError
            value = json.loads(self.rfile.read(size))
            if not isinstance(value, dict):
                raise ValueError
        except (ValueError, RecursionError):
            self.reply(400, {'error': 'Invalid model connection request.'})
            return
        connections = self.server.app.model_connections
        try:
            if action == 'test':
                result = connections.test(value)
            elif action == 'save':
                result = connections.save(value)
            else:
                if value:
                    self.reply(400, {'error': 'Expected an empty object.'})
                    return
                result = connections.disable()
        except ConnectionSettingsError as error:
            self.reply(400, {'error': str(error)})
            return
        except Exception:
            self.reply(500, {'error': 'Unable to update model connection settings.'})
            return
        self.reply(200, result)

    def require_run(self, job_id, run_id):
        sessions = self.server.app.chat
        sessions.job(job_id)
        if run_id not in sessions.runs(job_id):
            raise QueryError('This simulation belongs to a different extraction record.')

    def chat_post(self, route, value):
        sessions = self.server.app.chat
        key = value.get('job_id')
        if route == '/api/chat/message':
            if set(value) - {'ui_language'} != {'job_id', 'text', 'configuration_revision'}:
                raise QueryError('Expected record, message and configuration revision')
            language = value.get('ui_language', 'zh-CN')
            if language not in ('zh-CN', 'en'):
                raise QueryError('Select a supported interface language.')
            self.reply(202, sessions.send(key, value['text'], value['configuration_revision'], language))
        elif route == '/api/chat/connect':
            if set(value) not in ({'job_id'}, {'job_id', 'profile'}):
                raise QueryError('Expected extraction record ID and optional profile')
            if 'profile' in value and value['profile'] is not None and (
                    not isinstance(value['profile'], str) or not value['profile']):
                raise QueryError('profile must name a configured profile or be null')
            selected = {'profile': value['profile']} if 'profile' in value else {}
            self.reply(200, sessions.connect(key, **selected))
        else:
            if set(value) != {'job_id'}:
                raise QueryError('Expected extraction record ID')
            bridge = sessions.get(key)
            self.reply(200, bridge.interrupt())

    def chat_events(self, key):
        bridge = self.server.app.chat.get(key)
        self.send_response(200)
        self.send_header('Content-Type', 'text/event-stream; charset=utf-8')
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Accel-Buffering', 'no')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.end_headers()
        def send(event):
            sessions = self.server.app.chat
            if event['type'] == 'snapshot':
                snap = event['snapshot']
                event = dict(event, snapshot=dict(snap, messages=sessions.display_messages(key, snap.get('messages', []))))
            elif event['type'] == 'message':
                msg = event['message']
                if msg.get('role') == 'assistant' and msg.get('status') == 'completed' and '/' in (msg.get('text') or ''):
                    event = dict(event, message=sessions.display_messages(key, [msg], history=bridge.snapshot().get('messages', []))[0])
            payload = json.dumps(event, ensure_ascii=False)
            self.wfile.write(f'id: {event["id"]}\ndata: {payload}\n\n'.encode())
            self.wfile.flush()
        try:
            snapshot = bridge.snapshot()
            cursor = snapshot['cursor']
            send(dict(id=cursor, type='snapshot', snapshot=snapshot))
            while not bridge.closed:
                events = bridge.wait_events(cursor)
                if not events:
                    self.wfile.write(b': heartbeat\n\n')
                    self.wfile.flush()
                for event in events:
                    send(event)
                    cursor = event['id']
        except (BrokenPipeError, ConnectionResetError, OSError):
            pass

    def log_message(self, fmt, *args):
        if not any(path in (args[0] if args else '') for path in
                   ('/api/health', '/api/chat/events', '/api/harnesses', '/api/settings/', '/api/agent-runs')):
            super().log_message(fmt, *args)


def main():
    def stop(signum, frame):
        raise KeyboardInterrupt
    signal.signal(signal.SIGTERM, stop)
    parser = argparse.ArgumentParser()
    parser.add_argument('--registration', type=Path)
    parser.add_argument('--config', type=Path)
    parser.add_argument('--workflow-config', type=Path)
    parser.add_argument('--port', type=int, default=8876)
    parser.add_argument('--shared-config', type=Path)
    parser.add_argument('--harness-config', type=Path, default=PROJECT/'config/harness/launcher.local.json')
    parser.add_argument('--prepare-cache', action='store_true', help='Prepare all local display partitions and exit')
    args = parser.parse_args()
    if sys.platform != 'linux':
        parser.error('Run this service in Linux / WSL with the project Conda interpreter.')
    _, spatial_config, workflow_config = load_registration(PROJECT, registration=args.registration,
                                                            spatial_config=args.config, workflow_config=args.workflow_config)
    config = load_spatial_settings(spatial_config)
    data_cache_default = workbench_data_cache_default(config, PROJECT)
    if args.prepare_cache:
        from prepare_cache import prepare
        prepare(config, ROOT/'.cache', data_cache_default=data_cache_default)
        return
    app = App(config, shared_config=args.shared_config, harness_config=args.harness_config,
              workflow_config=workflow_config, data_cache_default=data_cache_default, registration=args.registration,
              spatial_config_path=spatial_config)
    server = ThreadingHTTPServer(('127.0.0.1', args.port), Handler)
    server.app = app
    print(f'VIC MERIT map: http://localhost:{args.port} | {len(app.store.pairs)} partitions', flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        app.chat.close()
        server.server_close()
        app.executor.shutdown(wait=True, cancel_futures=True)


if __name__ == '__main__':
    main()
