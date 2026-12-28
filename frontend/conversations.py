"""One saved configuration and conversation per extracted basin record."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
import threading

from backend.codex_bridge import CodexBridge, BridgeError, write_private
from backend.tool_contracts import TOOLS, tool
from parameter_summary import PARAMETERS
from backend.workflow import ACTIVE, context_runs, is_d8_model_domain, read, require_workbench_domain
from backend.workbench_config import check_configuration_inputs, normalize_configuration, verify_configuration_inputs
from backend.context_tools import CONTEXT_TOOL
from backend.experiment_review import REVIEW_TOOL, read_review
from backend.turn_telemetry import QUERY as TELEMETRY_TOOL, query as query_telemetry
from backend.diagnostic_tools import TOOLS as DIAGNOSTIC_TOOLS, EXPERT_TOOLS

_CURRENT_PROFILE = object()


class RecordWorkflow:
    tools = [*TOOLS, TELEMETRY_TOOL, CONTEXT_TOOL, REVIEW_TOOL, *[dict(type='function',**x) for x in DIAGNOSTIC_TOOLS], *EXPERT_TOOLS, tool('basin_parameter_summary',
        'Query one prepared VIC parameter for the selected Run in this extraction record. Return active-cell and soil-layer statistics, units, and artifact evidence.',
        {'run_id': {'type': 'string'}, 'parameter': {'type': 'string', 'enum': list(PARAMETERS)}},
        ['run_id', 'parameter']), tool('basin_run_summary',
        'Read the accepted fixed-analysis or calibration-verification report for the selected Run in this extraction record. Return recorded statistics and evidence.',
        {'run_id': {'type': 'string'}}, ['run_id']), tool('basin_run_configuration',
        'Read the actual configuration manifest for the selected Run in this extraction record. Use a manifest file_id to inspect verified model options or VIC output filenames.',
        {'run_id': {'type': 'string'}, 'component': {'type': 'string', 'enum': ['forcing', 'vic', 'parameters', 'convolution']},
         'file_id': {'type': 'string'}}, ['run_id', 'component'])]

    def __init__(self, owner, job_id):
        self.owner, self.job_id = owner, job_id
        self.archive_lock = threading.Lock()
        self.archive_tasks = {}
        control = getattr(self.owner.app.workflow, 'root', None)
        runtime = control.parent if control is not None else getattr(owner, 'runtime', None)
        if runtime is not None:
            self.telemetry_root = runtime / 'session-telemetry'

    def telemetry_bindings(self, request_id, context):
        workflow = self.owner.app.workflow
        if getattr(workflow, 'archive_root', None) is None:
            return []
        with self.archive_lock:
            tasks = {key: set(runs) for key, runs in self.archive_tasks.get(request_id, {}).items()}
        matched = (context.get('run_context') or {}).get('matched_run_id')
        if matched and matched in self.owner.runs(self.job_id):
            summary = read(workflow.record_path(matched))
            if task := summary.get('logical_task_id'):
                tasks.setdefault(task, set()).add(matched)
        return [(workflow.task_directory(task), [dict(run_id=rid, attempt=read(workflow.record_path(rid)).get('attempt'))
                                                for rid in sorted(runs)]) for task, runs in tasks.items()]

    def _bind_archive(self, run_id, context, *, creating=False):
        trigger = context.get('_task_archive_request')
        if not isinstance(trigger, dict) or not re.fullmatch(r'[0-9a-f]{32}', trigger.get('id', '')):
            return
        workflow = self.owner.app.workflow
        if getattr(workflow, 'archive_root', None) is None:
            return
        record = read(workflow.record_path(run_id))
        task_id = record.get('logical_task_id')
        if task_id is None:
            task_id = workflow.status(run_id).get('logical_task_id')
        if task_id is None:
            return
        task = workflow.task_directory(task_id)
        if creating:
            write_private(task/'agent'/'web'/'requests'/f"{trigger['id']}.json",
                          dict(request=trigger, run_id=run_id, job_id=self.job_id,
                               configuration_revision=context.get('configuration_revision')))
        # Only server-verified tool associations establish archive ownership.
        with self.archive_lock:
            bindings = self.archive_tasks.setdefault(trigger['id'], {})
            bindings.setdefault(task_id, set()).add(run_id)

    def archive_turn(self, trigger, replies, record, events=None):
        with self.archive_lock:
            bindings = self.archive_tasks.pop(trigger['id'], {})
        if len(bindings) != 1:
            return
        task_id, run_ids = next(iter(bindings.items()))
        output = self.owner.app.workflow.task_directory(task_id)/'agent'/'web'/'turns'
        payload = dict(record, request=trigger, replies=replies, job_id=self.job_id, run_ids=sorted(run_ids))
        if events is not None and events.is_file():
            from backend.codex_bridge import answer_text
            with events.open(encoding='utf-8') as source:
                payload['events'] = [json.loads(line) for line in source]
            for event in payload['events']:
                if event.get('kind') == 'text':
                    event['text'] = answer_text(event['text'])
        write_private(output/f"{trigger['id']}.json", payload)

    def call(self, name, arguments, context):
        with self.owner.lock:
            self.owner.job(self.job_id)
            if context.get('job_id') != self.job_id:
                raise BridgeError('This task belongs to a different extraction record.')
            self.owner.workflow_calls[self.job_id] = self.owner.workflow_calls.get(self.job_id, 0) + 1
        try:
            if name == 'experiment_review':
                return read_review(arguments, context, Path(__file__).resolve().parents[1])
            if name == 'session_telemetry':
                return query_telemetry(self.telemetry_root, self.job_id, **arguments)
            if name in ('basin_parameter_summary', 'basin_run_summary', 'basin_run_configuration',
                        'basin_simulation_start', 'basin_simulation_status'):
                if not isinstance(arguments, dict) or arguments.get('run_id') not in self.owner.runs(self.job_id):
                    raise BridgeError('This run belongs to a different extraction record.')
                self._bind_archive(arguments['run_id'], context)
            if name == 'basin_run_summary' and set(arguments) == {'run_id'}:
                from run_details import report_summary
                return report_summary(self.owner.app, arguments['run_id'])
            if name == 'basin_run_configuration':
                from run_configuration import configuration_view
                if 'component' not in arguments or set(arguments) - {'run_id', 'component', 'file_id'}:
                    raise BridgeError('Specify the run ID, model stage and optional configuration file ID.')
                return configuration_view(self.owner.app, **arguments)
            if name == 'basin_simulation_status' and set(arguments) == {'run_id'}:
                return self.owner.app.workflow.status(arguments['run_id'])
            if name == 'basin_parameter_summary':
                from run_details import parameter_summary
                if (not isinstance(arguments, dict) or set(arguments) != {'run_id', 'parameter'}
                        or not isinstance(arguments['run_id'], str) or arguments['parameter'] not in PARAMETERS):
                    raise BridgeError('Specify the run ID and a supported VIC parameter name.')
                return parameter_summary(self.owner.app, arguments['run_id'], arguments['parameter'])
            if name == 'basin_simulation_plan' and arguments == {}:
                require_workbench_domain(context['basin'])
            binding = None
            if name in ('basin_simulation_plan', 'basin_simulation_start'):
                binding = self.owner.configuration_binding(self.job_id, context.get('configuration_revision'))
                if binding is not None:
                    purpose = context['draft']['purpose']
                    verify_configuration_inputs(purpose, binding)
            if name == 'basin_simulation_start':
                self._verify_run_binding(arguments['run_id'], binding)
                record = read(self.owner.app.workflow.record_path(arguments['run_id']))
                if 'readiness_report' not in record:
                    from run_details import readiness
                    available = readiness(self.owner.app, self.job_id)
                    if available['status'] == 'blocked':
                        raise BridgeError('Cannot run yet: ' + '; '.join(
                            item['detail'] for item in available['items'] if item['status'] == 'blocked'))
            workflow_context = {key: value for key, value in context.items() if key != '_task_archive_request'}
            logical_task_id = (self.owner.archive_task_for_plan(self.job_id, context)
                               if name == 'basin_simulation_plan' and arguments == {} else None)
            if logical_task_id is None:
                value = self.owner.app.workflow.call(name, arguments, workflow_context)
            else:
                trigger = context.get('_task_archive_request')
                if isinstance(trigger, dict) and re.fullmatch(r'[0-9a-f]{32}', trigger.get('id', '')):
                    with self.archive_lock:
                        self.archive_tasks.setdefault(trigger['id'], {}).setdefault(logical_task_id, set())
                value = self.owner.app.workflow.call(name, arguments, workflow_context,
                                                     logical_task_id=logical_task_id)
            if (name in ('diagnostic_catalog','diagnostic_read','diagnostic_compute','diagnostic_script','diagnostic_analyses')
                    and arguments.get('allow_cross_basin') and isinstance(value, dict) and 'error' not in value):
                self.owner.remember_science_runs(self.job_id, arguments)
            if name in ('diagnostic_compute','diagnostic_script','diagnostic_analyses') and value.get('analysis_id'):
                value=dict(value,download_links=self.owner.analysis_links(self.job_id,value))
            if name == 'basin_simulation_plan' and value.get('id'):
                self._verify_run_binding(value['id'], binding)
            with self.owner.lock:
                if name.startswith('basin_simulation_') and value.get('id'):
                    self.owner.attach_run(self.job_id, value['id'])
            if name == 'basin_simulation_plan' and value.get('id'):
                self._bind_archive(value['id'], context, creating=True)
            return value
        finally:
            with self.owner.lock:
                pending = self.owner.workflow_calls[self.job_id] - 1
                if pending:
                    self.owner.workflow_calls[self.job_id] = pending
                else:
                    del self.owner.workflow_calls[self.job_id]

    def _verify_run_binding(self, run_id, binding):
        if binding is None:
            return
        record = read(self.owner.app.workflow.record_path(run_id))
        if record.get('observation', record.get('evaluation')) != binding:
            raise BridgeError('The planned observation or evaluation data differ from the confirmed configuration. Save it again and generate a new plan.')


class Conversations:
    def __init__(self, app, project, config_path, runtime, harness_config=None):
        self.app, self.project, self.config_path = app, project, config_path
        self.runtime = Path(runtime)
        self.harness_config = harness_config
        self.lock = threading.RLock()
        self.bridges = {}
        self.workflow_calls = {}
        self.unrelated_runs = set()
        self._check_run_ownership()


    def analysis_links(self, key, report):
        from scripts.diagnostics.catalog import sha256
        from scripts.diagnostics.script_runner import NAME
        aid=report.get('analysis_id','')
        if not re.fullmatch('[0-9a-f]{24}|[0-9a-f]{32}',aid) or not report.get('report_path'):
            return {}
        folder=Path(report['report_path']).parent
        if folder.name!=aid or folder.resolve()!=folder: raise BridgeError('The analysis directory does not match its record.')
        paths=[folder/'analysis.json', *(Path(report[k]) for k in ('script_path','plot_path','array_path') if report.get(k)),
               *(Path(item['path']) for item in report.get('outputs',{}).values())]
        files={}
        for path in paths:
            if path.parent!=folder or not NAME.fullmatch(path.name) or path.resolve()!=path or not path.is_file():
                raise BridgeError('The analysis file does not belong to this delivery.')
            files[path.name]={'size':path.stat().st_size,'sha256':sha256(path)}
        write_private(self.directory(key)/'analysis-links'/f'{aid}.json',dict(folder=str(folder),files=files))
        return {name:f'/api/analysis-files/{key}/{aid}/{name}' for name in files}

    def remember_science_runs(self, key, arguments):
        ids = [arguments.get('run_id'), *arguments.get('comparison_run_ids', [])]
        ids = {run for run in ids if isinstance(run, str) and re.fullmatch('[0-9a-f]{32}', run)}
        if ids:
            with self.lock:
                file = self.directory(key)/'science-reads.json'
                existing = set(read(file)) if file.is_file() else set()
                if ids - existing:
                    write_private(file, sorted(existing | ids))

    def display_messages(self, key, messages, *, history=None):
        """Add display text to server-generated assistant messages while preserving stored original messages verbatim."""
        from scripts.diagnostics.catalog import artifact, load, settings
        from scripts.diagnostics.script_runner import NAME
        root = getattr(self.app.workflow, 'archive_root', None)
        links_dir = self.directory(key)/'analysis-links'
        seen = {}
        rendered = []
        candidates = None
        for msg in messages:
            text = msg.get('text') or ''
            if msg.get('role') != 'assistant' or msg.get('status') != 'completed' or '/' not in text:
                rendered.append(msg)
                continue
            # Match the exact issued filename; never open server paths directly from conversation text.
            links = {}
            if '/analyses/' in text:
                for ticket in links_dir.glob('*.json'):
                    try:
                        if ticket.is_symlink() or not re.fullmatch('[0-9a-f]{24}|[0-9a-f]{32}', ticket.stem):
                            continue
                        row = read(ticket)
                        if row.get('kind') == 'science':
                            continue
                        for name in row['files']:
                            literal = str(Path(row['folder'])/name)
                            if literal in text:
                                self.analysis_download(key, ticket.stem, name)
                                links[literal] = f'/api/analysis-files/{key}/{ticket.stem}/{name}'
                    except (OSError, ValueError, KeyError, TypeError):
                        continue
            if root and str(root) + '/' in text:
                if candidates is None:
                    grants = self.directory(key)/'science-reads.json'
                    candidates = set(self.runs(key))
                    if grants.is_file():
                        candidates.update(read(grants))
                    # Support earlier conversations; a Run explicitly supplied by the user may also originate from the native entrypoint.
                    for item in history if history is not None else messages:
                        if item.get('role') == 'user':
                            candidates.update(re.findall(r'(?<![0-9a-f])[0-9a-f]{32}(?![0-9a-f])', item.get('text') or ''))
                for run in candidates:
                    try:
                        if run not in seen:
                            seen[run] = load(Path(settings(self.project)['catalog']), run)
                        catalog = seen[run]
                    except (OSError, KeyError, ValueError, TypeError):
                        continue
                    for ident, item in catalog['artifacts'].items():
                        path = Path(item.get('resolved_path') or '')
                        names = {str(path), item.get('path')}
                        matches = [literal for literal in names if literal and literal in text]
                        if not matches or not self.science_output(root, path, item) or not NAME.fullmatch(path.name):
                            continue
                        try:
                            aid = hashlib.sha256(f"science/{run}/{catalog['version']}/{ident}".encode()).hexdigest()[:32]
                            ticket = links_dir/f'{aid}.json'
                            if not ticket.exists():
                                _, proof = artifact(catalog, ident)
                                write_private(ticket, dict(kind='science', run=run, version=catalog['version'], artifact=ident,
                                                           filename=path.name, sha256=proof['sha256']))
                            else:
                                stamp = path.stat()
                                if ticket.is_symlink() or item['stat'] != dict(size=stamp.st_size, mtime_ns=stamp.st_mtime_ns):
                                    continue
                            for literal in matches:
                                links[literal] = f'/api/analysis-files/{key}/{aid}/{path.name}'
                        except (OSError, ValueError, KeyError, TypeError):
                            continue
            if links:
                # Do not mistake a shared path prefix for another file or directory.
                pattern = r'(?<![A-Za-z0-9_./-])(?:' + '|'.join(re.escape(p) for p in sorted(links, key=len, reverse=True)) + r')(?![A-Za-z0-9_./-])'
                display = re.sub(pattern, lambda found: links[found[0]], text)
                rendered.append(dict(msg, display_text=display) if display != text else msg)
            else:
                rendered.append(msg)
        return rendered

    @staticmethod
    def science_output(root, path, item):
        if root is None or not path.is_relative_to(root) or not re.fullmatch('[0-9a-f]{32}', path.relative_to(root).parts[0] if path != root else ''):
            return False
        parts = path.relative_to(root).parts
        if len(parts) < 4 or parts[2] not in ('archive', 'tasks') or path.resolve() != path:
            return False
        suffix = path.suffix.lower()
        if suffix == '.json' and path.name not in ('parameters.json','metrics.json','report.json'):
            return False
        roles = item.get('roles', [])
        return (suffix in ('.png', '.pdf', '.svg', '.csv', '.json', '.nc', '.geojson') and
                item.get('status') in ('available', 'archived') and any(
                    r in ('calibration.artifact', 'analysis.artifact', 'analysis.files', 'analysis.report') or
                    r.startswith('calibration.analysis.') for r in roles))

    def analysis_download(self,key,aid,name):
        from scripts.diagnostics.catalog import sha256
        from scripts.diagnostics.script_runner import NAME
        self.job(key)
        if not re.fullmatch('[0-9a-f]{24}|[0-9a-f]{32}',aid) or not NAME.fullmatch(name):
            raise ValueError('The analysis file ID is invalid.')
        ticket=self.directory(key)/'analysis-links'/f'{aid}.json'
        if ticket.resolve()!=ticket or not ticket.is_file(): raise ValueError('This analysis has not been delivered in the current conversation.')
        row=read(ticket)
        if row.get('kind') == 'science':
            from scripts.diagnostics.catalog import artifact, load, settings
            catalog = load(Path(settings(self.project)['catalog']), row['run'], row['version'])
            item = catalog['artifacts'][row['artifact']]
            path = Path(item['resolved_path'])
            if (name != row['filename'] or path.name != name or
                    not self.science_output(self.app.workflow.archive_root, path, item)):
                raise ValueError('The scientific file does not belong to this delivery.')
            _, proof = artifact(catalog, row['artifact'])
            if proof['sha256'] != row['sha256']:
                raise ValueError('The scientific file has changed since delivery.')
            return path
        source=Path(row['folder'])/name
        expected=row['files'].get(name)
        if (not expected or source.resolve()!=source or source.parent.name!=aid or not source.is_file()
                or source.stat().st_size!=expected['size'] or sha256(source)!=expected['sha256']):
            raise ValueError('The delivered file is missing or has changed. Read the analysis record again.')
        return source

    def _check_run_ownership(self):
        # Check existing explicit associations only; do not claim global history or create ownership from a COMID.
        root = getattr(self.app.workflow, 'root', None)
        if root is None:
            return
        for index in (self.runtime/'records').glob('*/runs.json'):
            owner = index.parent.name
            job = self.app.jobs.get(owner)
            if not job:
                continue
            for run_id in read(index):
                if not isinstance(run_id, str) or not re.fullmatch(r'[a-f0-9]{32}', run_id):
                    self.unrelated_runs.add((owner, run_id))
                    continue
                try:
                    path = (self.app.workflow.record_path(run_id) if hasattr(self.app.workflow, 'record_path')
                            else Path(root)/run_id/'record.json')
                    record = read(path)
                    station = record['contract'].get('station') or record.get('station')
                    if (job['comid'] != record['contract']['comid'] or
                            job['result']['report'].get('station') != station):
                        self.unrelated_runs.add((owner, run_id))
                except (OSError, ValueError, KeyError, TypeError):
                    continue

    def directory(self, key):
        if not isinstance(key, str) or not re.fullmatch(r'[a-f0-9]{32}', key):
            raise BridgeError('The extraction record ID is invalid.')
        return self.runtime / 'records' / key

    def job(self, key, *, archived=False):
        self.directory(key)
        job = self.app.jobs.get(key)
        if not job or job['status'] != 'completed' or (job.get('archived') and not archived):
            raise BridgeError('Select a completed extraction record first.')
        return job

    def get(self, key):
        with self.lock:
            self.job(key)
            if key not in self.bridges:
                if self.harness_config is not None:
                    from backend.chat_bridge import HarnessSession
                    self.bridges[key] = HarnessSession(self.project, self.config_path, self.runtime,
                        self.harness_config, workflow=RecordWorkflow(self, key), job_id=key)
                else:
                    from backend.harness_config import shared_config_path
                    self.bridges[key] = CodexBridge(self.project, shared_config_path(self.project, self.config_path), self.runtime,
                        workflow=RecordWorkflow(self, key), job_id=key)
            return self.bridges[key]

    def connect(self, key, *, profile=_CURRENT_PROFILE):
        with self.lock:
            bridge = self.get(key)
            if profile is _CURRENT_PROFILE:
                return bridge.connect()
            if self.harness_config is None:
                raise BridgeError('Harness profile selection is disabled for this service.')
            return bridge.connect(profile=profile)

    def configuration(self, key):
        self.job(key)
        path = self.directory(key) / 'configuration.json'
        if not path.is_file():
            return {'revision': 0, 'configuration': None}
        saved = read(path)
        configuration = saved['configuration']
        if configuration and configuration.get('purpose') == 'calibration':
            # Previously saved configurations used SCE-UA without recording its name.
            configuration['calibration'].setdefault('algorithm', 'sceua')
        return saved

    def configuration_binding(self, key, revision):
        if type(revision) is not int or revision < 1:
            return None
        path = self.directory(key)/'configuration_versions'/f'{revision}.json'
        return read(path)['source_binding'] if path.is_file() else None

    def save_configuration(self, key, value, revision):
        with self.lock:
            job = self.job(key)
            if is_d8_model_domain(job['result']['report']):
                raise BridgeError('Historical D8 configurations can be viewed and exported. Create a new configuration by delineating again with MERIT.')
            if self.workflow_calls.get(key):
                raise BridgeError('Wait for the model task to finish before changing the settings.')
            current = self.configuration(key)
            if type(revision) is not int or revision != current['revision']:
                raise BridgeError('The settings were updated in another window. Reopen the configuration.')
            bridge = self.bridges.get(key)
            if bridge and bridge.status in ('running', 'connecting'):
                raise BridgeError('Wait for the current response to finish before changing the settings.')
            if not isinstance(value, dict):
                raise BridgeError('The simulation configuration is invalid.')
            basin = value.get('basin', {})
            if not isinstance(basin, dict):
                raise BridgeError('The basin information in the simulation configuration is invalid.')
            if basin.get('selection_job_id') != key:
                raise BridgeError('The simulation configuration does not match the extraction record.')
            station = job['result']['report'].get('station')
            configuration = normalize_configuration(value, dict(comid=job['comid'], station=station))
            configuration.update(type='vic-ui-draft', schema_version=1, status='draft', submitted=False)
            configuration['basin']['selection_job_id'] = key
            settings = {}
            if configuration['purpose'] == 'calibration':
                from calibration_api import settings_for
                settings = settings_for(self.app)
            binding = check_configuration_inputs(configuration, settings)
            saved = dict(revision=current['revision'] + 1, configuration=configuration)
            archive = self.directory(key)/'configuration_versions'/f"{saved['revision']}.json"
            write_private(archive, dict(saved, source_binding=binding))
            write_private(self.directory(key) / 'configuration.json', saved)
            return saved

    def archive_task_for_plan(self, key, context):
        workflow = self.app.workflow
        if getattr(workflow, 'archive_root', None) is None:
            return None
        with self.lock:
            saved = self.configuration(key)
            revision = context.get('configuration_revision')
            if type(revision) is not int or revision != saved['revision'] or not saved['configuration']:
                raise BridgeError("Task registration requires the current extraction record's saved configuration.")
            # The extraction record and confirmed configuration version jointly identify task ownership; never merge different conversations.
            path = self.directory(key)/'archive_tasks'/f'{revision}.json'
            if path.is_file():
                task_id = read(path)['logical_task_id']
                workflow.task_directory(task_id)
                return task_id
            trigger = context.get('_task_archive_request')
            request = dict(source='web', job_id=key, configuration_revision=revision,
                           configuration=saved['configuration'])
            if trigger is not None:
                request['message'] = trigger
            task_id = workflow.register_task(request)
            write_private(path, dict(job_id=key, configuration_revision=revision, logical_task_id=task_id))
            return task_id

    def context(self, key, revision):
        saved = self.configuration(key)
        if type(revision) is not int or revision != saved['revision']:
            raise BridgeError('The settings have changed. Reload this extraction record.')
        context = self.app.chat_context({'job_id': key, 'draft': saved['configuration']})
        runs = self.runs(key)
        return dict(context, job_id=key, configuration_revision=revision, registered_run_ids=runs,
                    run_context=context_runs(self.app.workflow, runs, context))

    def send(self, key, text, revision, ui_language='zh-CN'):
        with self.lock:
            bridge = self.get(key)
            return bridge.send(text, dict(self.context(key, revision), ui_language=ui_language))

    def runs(self, key):
        path = self.directory(key) / 'runs.json'
        if not path.is_file():
            return []
        return [rid for rid in read(path) if (key, rid) not in self.unrelated_runs]

    def attach_run(self, key, run_id):
        with self.lock:
            self.job(key)
            self.app.workflow.record_path(run_id)
            runs = self.runs(key)
            if run_id not in runs:
                write_private(self.directory(key) / 'runs.json', runs + [run_id])

    def deletion_preview(self, key):
        with self.lock:
            job = self.job(key)
            if self.workflow_calls.get(key):
                raise BridgeError('Wait for the model task to finish before deleting this record.')
            bridge = self.bridges.get(key)
            if bridge and bridge.status in ('running', 'connecting'):
                raise BridgeError('Wait for the current response to finish.')
            rows = []
            for run_id in self.runs(key):
                status = self.app.workflow.status(run_id)
                if status['status'] in ACTIVE or status.get('active_executor'):
                    raise BridgeError('Wait for the model run to finish before deleting this record.')
                if status['status'] == 'cleared':
                    continue
                references = []
                for path in (self.runtime / 'records').glob('*/runs.json'):
                    if path.parent.name != key and run_id in read(path):
                        other = self.app.jobs.get(path.parent.name, {})
                        if not other.get('archived'):
                            references.append(path.parent.name)
                rows.append(dict(id=run_id, output_dir=status['output_dir'], shared=bool(references)))
            token = hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest()
            return dict(job_id=key, comid=job['comid'], runs=rows, token=token,
                        can_clear=bool(rows) and not any(row['shared'] for row in rows))

    def archive(self, key, clear_results=False, token=None):
        with self.lock:
            # A pending plan can reuse another record's run. Do not clear it
            # between the workflow lookup and attachment to the requesting job.
            if clear_results and self.workflow_calls:
                raise BridgeError('Wait for task preparation or submission to finish before clearing results.')
            preview = self.deletion_preview(key)
            if clear_results:
                if token != preview['token']:
                    raise BridgeError('The run results have changed. Reopen the deletion dialog.')
                if not preview['can_clear']:
                    raise BridgeError('No results can be cleared, or other extraction records still use these results.')
                self.app.workflow.clear_results([row['id'] for row in preview['runs']])
            job = self.job(key)
            job['archived'] = True
            self.app.save_job(key)
            bridge = self.bridges.pop(key, None)
            if bridge:
                bridge.close()
            return dict(deleted=True, results_cleared=clear_results)

    def restore(self, key):
        with self.lock:
            job = self.job(key, archived=True)
            job.pop('archived', None)
            self.app.save_job(key)
            return {'restored': True}

    def connected(self):
        return any(bridge.snapshot()['connected'] for bridge in list(self.bridges.values()))

    def close(self):
        for bridge in list(self.bridges.values()):
            bridge.close()
