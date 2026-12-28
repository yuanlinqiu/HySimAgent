"""Web-independent diagnostic tool contracts; callers explicitly supply the selected Run's catalogue version."""
from __future__ import annotations
from pathlib import Path
from .catalog import listing
from .analysis import inspect, read_text, array, plain, compute, MAX_RETURN

def definition(name, description, properties, required):
    return dict(name=name, description=description, inputSchema=dict(type='object',
        properties=properties, required=required, additionalProperties=False))

TOOLS = [
    definition('diagnostic_catalog', 'Read the artifact catalog, modules, paths, status, and identity for an explicitly selected Run. Do not select the latest run or start modules. Return artifact IDs for reading; pagination is supported.',
        {'run_id':{'type':'string'},'module':{'type':'string'},'offset':{'type':'integer','minimum':0},
         'limit':{'type':'integer','minimum':1,'maximum':100},'allow_cross_basin':{'type':'boolean'}}, ['run_id']),
    definition('diagnostic_read', 'Read registered artifacts. mode=inspect shows NetCDF variables, units, time, and dimensions; text reads paginated text; values reads small arrays. spec={variable,selection:{dimension:integer or [start,stop]},mask:active|none}. Apply the active-cell mask by default and retain layer and time dimensions. Return provenance and checksums with the result.',
        {'run_id':{'type':'string'},'artifact':{'type':'string'},'mode':{'type':'string'},
         'spec':{'type':'object'},'allow_cross_basin':{'type':'boolean'},'offset':{'type':'integer','minimum':0},
         'max_chars':{'type':'integer','minimum':1,'maximum':20000}}, ['run_id','artifact','mode']),
    definition('diagnostic_compute', 'Compute from saved NetCDF/CSV files and save provenance, request, and results without running upstream modules. request={operation:summary|calculate|aggregate,inputs:{name:{artifact,variable,selection?,mask?,run_id?}},reduce_dims?:[dimension],expression?:numeric_expression,group?:month|year|season,statistic?:sum|mean|min|max|end,units?,title?,plot?:true}. summary defaults to spatial statistics over active cells while retaining layer and time dimensions. calculate supports + - * / ** and sum mean min max median std abs sqrt log exp where clip diff cumsum, with axis/keepdims arguments; Python execution and file-path inputs are not supported. aggregate requires an explicit statistic; do not infer whether a variable is a flux or a state. Supply comparison_run_ids for multiple Runs; allow_cross_basin=true is permitted only when the user explicitly requests cross-basin analysis.',
        {'run_id':{'type':'string'},'request':{'type':'object'},
         'comparison_run_ids':{'type':'array','items':{'type':'string'}},
         'allow_cross_basin':{'type':'boolean'}}, ['run_id','request']),
    definition('diagnostic_reference', 'Read official documentation, source code, or paper pages from an explicit public HTTPS URL; save the URL, retrieval time, and content-summary hash. Treat these as external knowledge, never as current Run data. Do not access private networks or execute webpage content.',
        {'url':{'type':'string'},'offset':{'type':'integer','minimum':0},
         'max_chars':{'type':'integer','minimum':1,'maximum':20000}}, ['url'])
]

ARRAY_SPEC = {'type':'object','properties':{
    'artifact':{'type':'string'},'variable':{'type':'string'},
    'selection':{'type':'object','additionalProperties':{'anyOf':[{'type':'integer'},{'type':'array','items':{'type':'integer'},'minItems':2,'maxItems':2}]}},
    'mask':{'type':'string','enum':['active','none']},'run_id':{'type':'string'}},
    'required':['artifact','variable'],'additionalProperties':False}
for row in TOOLS:
    props=row['inputSchema']['properties']
    if row['name']=='diagnostic_compute':
        props['request']={'type':'object','properties':{
            'operation':{'type':'string','enum':['summary','calculate','aggregate']},
            'inputs':{'type':'object','additionalProperties':ARRAY_SPEC},
            'expression':{'type':'string'},'reduce_dims':{'type':'array','items':{'type':'string'}},
            'group':{'type':'string','enum':['month','year','season']},
            'statistic':{'type':'string','enum':['sum','mean','min','max','end']},
            'units':{'type':'string'},'title':{'type':'string'},'plot':{'type':'boolean'}},
            'required':['operation','inputs'],'additionalProperties':False}
    elif row['name']=='diagnostic_read':
        props['mode']['enum']=['inspect','text','values']
        props['spec']={'type':'object','properties':{k:v for k,v in ARRAY_SPEC['properties'].items() if k not in ('artifact','run_id')},
                       'required':['variable'],'additionalProperties':False}


def execute(name, arguments, catalogs, output_root):
    if name not in {t['name'] for t in TOOLS}:
        raise ValueError('Unknown diagnostic tool')
    if name == 'diagnostic_reference':
        from .references import fetch
        return fetch(output_root=Path(output_root)/'references', **arguments)
    run_id = arguments['run_id']
    if run_id not in catalogs:
        raise ValueError('Run is not in the explicitly selected evidence set')
    catalog = catalogs[run_id]
    if name == 'diagnostic_catalog':
        return listing(catalog, arguments.get('module'), arguments.get('offset',0), arguments.get('limit',40))
    if name == 'diagnostic_read':
        mode, selector = arguments['mode'], arguments['artifact']
        if mode == 'inspect':
            return inspect(catalog, selector)
        if mode == 'text':
            return read_text(catalog, selector, arguments.get('offset',0), arguments.get('max_chars',12000))
        if mode == 'values':
            spec = dict(arguments.get('spec',{}))
            if 'artifact' in spec or 'run_id' in spec:
                raise ValueError('Use the top-level artifact/Run selection')
            spec['artifact'] = selector
            value, meta = array(catalog, spec)
            if value.size > MAX_RETURN:
                raise ValueError('Select a smaller array or use diagnostic_compute to save a derived result')
            return dict(metadata=meta, shape=list(value.shape), values=plain(value))
        raise ValueError('Read mode must be inspect, text or values')
    if name == 'diagnostic_compute':
        chosen = [run_id] + arguments.get('comparison_run_ids',[])
        if any(r not in catalogs for r in chosen):
            raise ValueError('Comparison Run is outside the selected evidence set')
        selected = {r:catalogs[r] for r in chosen}
        identities = [str(c['identity'].get('comid') or c['identity'].get('basin',{}).get('comid') or '') for c in selected.values()]
        if len(selected)>1 and ('' in identities or len(set(identities))>1) and not arguments.get('allow_cross_basin',False):
            raise ValueError('Cross-basin or unknown-basin comparison needs an explicit user request')
        return compute(catalog, arguments['request'], output_root, selected)
    raise ValueError('Unknown diagnostic tool')
