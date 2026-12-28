"""Thin adapter from the web interface to shared project diagnostic tools; never start or repair numerical stages."""
from pathlib import Path
import sys
import re
PROJECT=Path(__file__).resolve().parents[1]
if str(PROJECT) not in sys.path: sys.path.insert(0,str(PROJECT))
from scripts.diagnostics.catalog import load, publish, settings
from scripts.diagnostics.tools import execute

from scripts.diagnostics.tools import definition
from scripts.diagnostics.tools import TOOLS as SCIENCE_TOOLS

RUN = {'type':'string'}
STRINGS = {'type':'array','items':RUN}
SCOPE = {'run_id':RUN, 'comparison_run_ids':STRINGS, 'allow_cross_basin':{'type':'boolean'}}
TOOLS = [*SCIENCE_TOOLS,
    definition('diagnostic_find', 'Find registered scientific Runs by station ID, station name, or COMID. Web access is limited to the current record by default; use allow_cross_basin=true only when the user explicitly requests other stations. For multiple matches, verify the period, purpose, and current task.', {
        'station':RUN,'comid':{'type':'integer'},'offset':{'type':'integer','minimum':0},
        'allow_cross_basin':{'type':'boolean'}}, []),
    definition('diagnostic_script', 'Analyze registered files with isolated scientific Python. inputs maps short filenames to artifact and optional run_id; the script reads /inputs/<short_filename>. Choose exactly one of code, project_script (a .py file under scripts/diagnostics or scripts/plotting), or previous_script (an existing analysis ID for the same input group); argv is optional. Write the files listed in outputs directly to the current directory; printing values with empty outputs is allowed. Return the script, status, stdout, and deliverable files.', {
        **SCOPE,'inputs':{'type':'object','minProperties':1,'additionalProperties':{'type':'object',
            'properties':{'artifact':RUN,'run_id':RUN},'required':['artifact'],'additionalProperties':False}},
        'outputs':STRINGS,'code':RUN,'project_script':RUN,'previous_script':RUN,'argv':STRINGS}, ['run_id','inputs','outputs']),
    definition('diagnostic_analyses','List existing analyses for the selected Run or the same comparison-Run group. Supply analysis_id to inspect provenance and deliverables; combine it with file to read paginated delivered CSV, JSON, or script content.', {
        **SCOPE,'analysis_id':RUN,'file':RUN,'max_chars':{'type':'integer','minimum':1,'maximum':20000},
        'offset':{'type':'integer','minimum':0}}, ['run_id']),
]



def archived_scientific_record(workflow, run_id, project):
    """Read a registered Run created by another entrypoint from the shared task archive without changing this entrypoint's ownership."""
    from .task_archive import validated_id
    from .workflow import managed_output_directory, read
    archive=workflow.archive
    catalog=load(Path(settings(project)['catalog']),validated_id(run_id))
    paths=[Path(value) for value in catalog['source_roots']]
    tasks={path.relative_to(archive.root).parts[0] for path in paths
           if path.is_relative_to(archive.root) and path!=archive.root}
    if len(tasks)!=1:
        raise ValueError('The scientific index is not bound to a unique task archive.')
    task=validated_id(tasks.pop())
    path=archive.control_directory(task,run_id)/'record.json'
    if path.resolve()!=path or not path.is_file():
        raise ValueError('The selected Run has no formal archive record.')
    record=read(path)
    if (record.get('id')!=run_id or record.get('logical_task_id')!=task
            or record.get('archive_root')!=str(archive.root) or managed_output_directory(path,record) not in paths):
        raise ValueError('The scientific catalog and formal archive disagree on the Run, task or artifacts.')
    return dict(record,record_path=str(path))

def selected_record(workflow, run_id, context, allow_cross_basin=False, *, project=PROJECT):
    if hasattr(workflow, 'get'):
        record = workflow.get(run_id)
    elif (allow_cross_basin and getattr(workflow,'archive',None) is not None
          and isinstance(run_id,str) and re.fullmatch('[0-9a-f]{32}',run_id)
          and not (workflow.root/run_id).exists() and not (workflow.root/run_id).is_symlink()):
        record=archived_scientific_record(workflow,run_id,project)
    else:
        from .run_evidence import managed_record
        record, _ = managed_record(workflow, run_id)
        record = dict(record, record_path=str(workflow.record_path(run_id)))
    if record.get('status') in ('clearing','cleared','cleanup_failed'):
        raise ValueError("This Run's artifacts have been cleared, or cleanup is incomplete.")
    owned = context.get('registered_run_ids', [])
    target = context.get('basin',{}).get('comid')
    actual = record.get('contract',{}).get('comid')
    if not allow_cross_basin:
        if (target is None and run_id not in owned) or (target is not None and str(actual)!=str(target)):
            raise ValueError('Other basins or unbound evidence require an explicit user request and allow_cross_basin.')
        if 'registered_run_ids' in context and run_id not in owned:
            raise ValueError('The Run does not belong to the currently bound record.')
    return record

def run_call(workflow, name, arguments, context, *, project=PROJECT):

    if name == 'diagnostic_find':
        import json
        station = str(arguments.get('station','')).strip().casefold()
        comid = arguments.get('comid')
        if not station and comid is None:
            raise ValueError('Provide a station ID, station name or COMID.')
        index_path=Path(settings(project)['catalog'])
        rows=[]
        for rid, row in sorted((json.loads(index_path.read_text()) if index_path.is_file() else {}).get('runs',{}).items()):
            identity=row.get('identity') or {}
            site=identity.get('station') or {}
            if not isinstance(site,dict): site={'name':site}
            cal=identity.get('calibration') or {}
            if comid is not None and str(comid)!=str(identity.get('comid')): continue
            if station and station not in {str(x).casefold() for x in (site.get('id'),site.get('name'),site.get('grdc_station_id'),cal.get('grdc_station_id')) if x}: continue
            if not context.get('_native_scientific_access') and not arguments.get('allow_cross_basin') and rid not in context.get('registered_run_ids',[]): continue
            rows.append(dict(run_id=rid,station=site.get('name'),station_id=site.get('grdc_station_id') or cal.get('grdc_station_id'),
                             comid=identity.get('comid'),purpose=identity.get('purpose'),period=identity.get('period'),
                             calibration=cal,status=row.get('status')))
        offset = arguments.get('offset',0)
        if type(offset) is not int or offset<0: raise ValueError('offset must be a nonnegative integer.')
        return dict(runs=rows[offset:offset+30],total=len(rows),next_offset=offset+30 if offset+30<len(rows) else None)

    catalogs = {}
    output = Path(settings(project)['catalog']).parent/'analyses'
    if name != 'diagnostic_reference':
        primary = arguments['run_id']
        ids = [primary, *arguments.get('comparison_run_ids', [])]
        for run_id in dict.fromkeys(ids):
            record = selected_record(workflow, run_id, context, context.get('_native_scientific_access') or arguments.get('allow_cross_basin', False), project=project)
            if run_id==context.get('_bound_run') and context.get('_bound_attempt') and record.get('attempt')!=context['_bound_attempt']:
                raise ValueError("The selected Run's current attempt differs from the attempt bound to this session. Verify the historical attempt.")
            if name in ('diagnostic_compute','diagnostic_script','diagnostic_analyses') and len(set(ids)) == 1:
                from .expert_diagnostics import bound_task_archive
                from .task_archive import TaskArchive, validated_id
                bound = bound_task_archive(record)
                if bound:
                    task = TaskArchive(bound['root']).directory(bound['logical_task_id'])
                    output = task/'diagnostics/analyses'
                    target = output/validated_id(run_id)
                    if target.resolve() != target:
                        raise ValueError('The postprocessing output directory points to another location.')
            catalog, _ = publish(record, project=project)
            catalogs[run_id] = catalog
            # Only the in-process meter supplies this list; the bridge accepts verified records after the whole tool succeeds.
            if isinstance(context.get('_selected_scientific_records'), list):
                context['_selected_scientific_records'].append(record)
    if len(catalogs)>1 and not arguments.get('allow_cross_basin'):
        basins = {str(c['identity'].get('comid') or '') for c in catalogs.values()}
        if '' in basins or len(basins)>1: raise ValueError('Cross-basin analysis requires an explicit user request.')
    if name=='diagnostic_script':
        from scripts.diagnostics.script_runner import run_script
        return run_script(arguments,catalogs,output,Path(project).resolve(),settings(project))
    if name=='diagnostic_analyses':
        return saved_analyses(arguments,catalogs,output)
    return execute(name, arguments, catalogs, output)

def saved_analyses(arguments, catalogs, output):
    import json,re
    from scripts.diagnostics.script_runner import analysis_group
    group = analysis_group(output,catalogs)
    aid = arguments.get('analysis_id')
    if aid and not re.fullmatch('[0-9a-f]{24}|[0-9a-f]{32}',aid):
        raise ValueError('The analysis ID is invalid.')
    if arguments.get('file') and not aid: raise ValueError('Specify analysis_id when reading a file.')
    records = []
    for path in ([group/aid/'analysis.json'] if aid else sorted(group.glob('*/analysis.json'))):
        if path.resolve()!=path or not path.is_file(): continue
        row=json.loads(path.read_text())
        owners=set(row.get('runs',{})) or {row.get('run_id')}
        if owners!=set(catalogs): continue
        if aid:
            if arguments.get('file'):
                return analysis_excerpt(row,path.parent,arguments['file'],arguments.get('offset',0),arguments.get('max_chars',12000))
            return row
        records.append(dict(analysis_id=row['analysis_id'],status=row.get('status','completed'),report_path=str(path)))
    if aid: raise ValueError('This analysis is not in the selected Run or comparison group.')
    offset=arguments.get('offset',0)
    if type(offset) is not int or offset<0: raise ValueError('offset must be a nonnegative integer.')
    return dict(analyses=records[offset:offset+30],total=len(records),next_offset=offset+30 if offset+30<len(records) else None)



def analysis_excerpt(report, folder, name, offset, limit):
    from scripts.diagnostics.catalog import sha256
    from scripts.diagnostics.script_runner import NAME
    if (not isinstance(name,str) or not NAME.fullmatch(name) or Path(name).suffix.lower()
            not in {'.csv','.tsv','.txt','.json','.py'}):
        raise ValueError('Provide the name of a text, CSV, JSON or script file registered in the analysis.')
    if type(offset) is not int or not 0<=offset<=32*1024*1024 or type(limit) is not int or not 1<=limit<=20000:
        raise ValueError('The analysis-file pagination range is invalid.')
    target=folder/name
    if target.resolve()!=target or not target.is_file():
        raise ValueError('The selected analysis file is missing or points to another location.')
    if name!='analysis.json':
        expected=report.get('script_sha256') if name=='analysis.py' else report.get('outputs',{}).get(name,{}).get('sha256')
        if not expected or sha256(target)!=expected: raise ValueError('The analysis file does not match the delivery manifest.')
    with target.open(encoding='utf-8-sig') as handle:
        handle.read(offset)
        excerpt=handle.read(limit+1)
    return dict(analysis_id=report['analysis_id'],file=name,offset=offset,text=excerpt[:limit],
                next_offset=offset+limit if len(excerpt)>limit else None)

def publish_saved(record, *, project=PROJECT):
    """Record failed terminal producer registration as a metadata issue without rewriting numerical task status."""
    try:
        catalog,path=publish(record,project=project)
        return dict(run_id=catalog['run_id'],version=catalog['version'],path=path)
    except (OSError,ValueError,KeyError,TypeError) as error:
        return dict(status='unavailable',reason=str(error))

def relocated_catalog_path(run_id, output_dir, *, project=PROJECT):
    """A migrated result may only link a catalog rebuilt from its new sources."""
    try:
        index = Path(settings(project)['catalog'])
        catalog = load(index, run_id)
        if str(output_dir) in catalog['source_roots']:
            path = index.parent / 'runs' / run_id / (catalog['version'] + '.json')
            if path.resolve() == path and path.is_file():
                return str(path)
    except (OSError, ValueError, KeyError, TypeError, RuntimeError):
        return None
    return None


from .tool_contracts import tool
EXPERT_TOOLS = [
    tool('expert_diagnosis_start', 'Start a separate read-only diagnosis for an explicit interpretation request or physical concern; ordinary conceptual questions do not require a separate task.',
         {'question':{'type':'string'},'run_id':{'type':'string'},
          'comparison_run_ids':{'type':'array','items':{'type':'string'}},
          'allow_cross_basin':{'type':'boolean'}},['question']),
    tool('expert_diagnosis_status','Read the expert-diagnosis status for this session without restarting it.',
         {'diagnosis_id':{'type':'string'}},['diagnosis_id']),
    tool('expert_diagnosis_cancel',"Stop this session's diagnosis and retain its evidence; do not stop numerical tasks.",
         {'diagnosis_id':{'type':'string'}},['diagnosis_id']),
]

def expert_call(workflow, name, arguments, context, *, project=PROJECT, kind='workflow'):
    from .expert_diagnostics import ExpertDiagnostics, settings_for
    bound, context_id = context.get('_expert_binding'), context.get('_expert_context_id')
    if not bound or not context_id:
        raise ValueError('No Harness/LLM is bound to the current session.')
    manager = ExpertDiagnostics(project, settings_for(project,bound))
    if name in ('expert_diagnosis_status','expert_diagnosis_cancel') and set(arguments)=={'diagnosis_id'}:
        if name.endswith('_cancel'):
            return manager.cancel(arguments['diagnosis_id'],context_id)
        return manager.status(arguments['diagnosis_id'],context_id,include_report=True)
    if (name!='expert_diagnosis_start' or 'question' not in arguments or
            set(arguments)-{'question','run_id','comparison_run_ids','allow_cross_basin'}):
        raise ValueError('Invalid expert request')
    cross=arguments.get('allow_cross_basin',False)
    if type(cross) is not bool:
        raise ValueError('allow_cross_basin must be boolean')
    if arguments.get('run_id'):
        record=selected_record(workflow,arguments['run_id'],context,cross)
        bound=record.get('expert_binding') or bound
    else:
        record=dict(id=context_id,status='question',description=arguments['question'],
                    contract={'basin':context.get('basin',{})},not_evaluated=['No numerical run supplied'])
        kind='question'
    comparisons=[]
    if arguments.get('comparison_run_ids'):
        if not arguments.get('run_id'):
            raise ValueError('Comparison requires an explicit primary run_id')
        comparisons=[selected_record(workflow,r,context,cross) for r in arguments['comparison_run_ids']]
    manager=ExpertDiagnostics(project,settings_for(project,bound))
    return manager.start(record,kind,arguments['question'],bound,context_id,
                         context.get('_expert_request_id',''),comparison_records=comparisons,
                         allow_cross_basin=cross)
