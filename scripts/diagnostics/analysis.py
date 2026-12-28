"""Read-only array analysis: reject scripts, imports, file paths and workflow execution commands."""
from __future__ import annotations

import ast
import csv
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import threading
import uuid
import numpy as np

from .catalog import artifact, clean, fingerprint, write_json, sha256, TEXT

LOCK = threading.RLock()
MAX_VALUES = 4_000_000
MAX_RETURN = 12000


def plain(value):
    if isinstance(value, (np.ndarray, np.ma.MaskedArray)):
        return plain(np.ma.asarray(value).tolist())
    if isinstance(value, np.generic):
        return plain(value.item())
    if isinstance(value, dict):
        return {str(k): plain(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [plain(v) for v in value]
    if isinstance(value, float) and not np.isfinite(value):
        return None
    return value


def _time(ds):
    if 'time' not in ds.variables:
        return {}
    from netCDF4 import num2date
    var = ds['time']
    units, calendar = getattr(var, 'units', None), getattr(var, 'calendar', 'standard')
    result = dict(units=units, calendar=calendar, bounds_variable=getattr(var, 'bounds', None))
    if len(var) and units:
        for label, i in [('first', 0), ('last', len(var)-1)]:
            result[label] = str(num2date(var[i], units, calendar))
        bounds = result['bounds_variable'] or ('time_bnds' if 'time_bnds' in ds.variables else None)
        if bounds in ds.variables:
            result['bounds_variable'] = bounds
            result['first_bounds'] = [str(x) for x in num2date(ds[bounds][0], units, calendar)]
            result['last_bounds'] = [str(x) for x in num2date(ds[bounds][-1], units, calendar)]
    return result


def inspect(catalog, selector):
    path, source = artifact(catalog, selector)
    if path.suffix.lower() == '.nc':
        from netCDF4 import Dataset
        with LOCK, Dataset(path, 'r') as ds:
            variables = {}
            for name, var in ds.variables.items():
                variables[name] = dict(dimensions=list(var.dimensions), shape=list(var.shape),
                    dtype=str(var.dtype), units=getattr(var, 'units', None),
                    cell_methods=getattr(var, 'cell_methods', None),
                    long_name=getattr(var, 'long_name', None),
                    missing_value=plain(getattr(var, 'missing_value', getattr(var, '_FillValue', None))))
            return plain(dict(source=source, format='netcdf', dimensions={k: len(v) for k,v in ds.dimensions.items()},
                              variables=variables, time=_time(ds)))
    if path.suffix.lower() == '.csv':
        with path.open(encoding='utf-8-sig', newline='') as stream:
            reader = csv.DictReader(stream)
            return dict(source=source, format='csv', columns=reader.fieldnames, units=None,
                        note='CSV units/time support require the producer metadata; not inferred from column names')
    return dict(source=source, format=path.suffix.lower().lstrip('.'), size=path.stat().st_size,
                text_readable=path.suffix.lower() in TEXT)


def read_text(catalog, selector, offset=0, max_chars=12000):
    path, source = artifact(catalog, selector)
    if type(offset) is not int or offset < 0 or type(max_chars) is not int or not 1 <= max_chars <= 20000:
        raise ValueError('Invalid text page')
    if path.suffix.lower() not in TEXT or path.stat().st_size > 8*1024*1024:
        raise ValueError('Use metadata/array tools for non-text or large products')
    text = path.read_text(encoding='utf-8-sig')
    if '\0' in text:
        raise ValueError('Binary data cannot be read as text')
    if path.suffix.lower() == '.json':
        text = json.dumps(clean(json.loads(text)), ensure_ascii=False, indent=2)
    else:
        import re
        text = re.sub(r'(?im)^.*(?:api_key|password|secret|authorization|access_token)\s*[=:].*$', '[REDACTED FIELD]', text)
    return dict(source=source, offset=offset, text=text[offset:offset+max_chars],
                total_chars=len(text), truncated=offset+max_chars < len(text))


def _slice(dimensions, shape, selection):
    selection = selection or {}
    if not isinstance(selection, dict) or set(selection)-set(dimensions):
        raise ValueError('Selection keys must be variable dimensions')
    result, kept = [], []
    for dim, size in zip(dimensions, shape):
        chosen = selection.get(dim, [0, size])
        if type(chosen) is int and 0 <= chosen < size:
            result.append(chosen)
        elif (isinstance(chosen, list) and len(chosen) == 2 and
              all(type(v) is int for v in chosen) and 0 <= chosen[0] < chosen[1] <= size):
            result.append(slice(*chosen)); kept.append(dim)
        else:
            raise ValueError('Selection must contain valid zero-based indices or [start, stop] slices')
    count = np.prod([s.stop-s.start for s in result if isinstance(s, slice)], dtype=np.int64)
    if count > MAX_VALUES:
        raise ValueError('Select a smaller window; read exceeds the diagnostic array budget')
    return tuple(result), kept


def _active(catalog, ds, dims, selection, mode, original_dims):
    spatial = [x for x in ('lat', 'lon') if x in original_dims]
    if mode == 'none' or len(spatial) != 2:
        return None, None
    from netCDF4 import Dataset
    if mode != 'active':
        raise ValueError('mask must be active or none')
    mask_source = None
    if 'run_cell' in ds.variables:
        active = np.ma.filled(ds['run_cell'][:] > 0, False)
        mdims = tuple(ds['run_cell'].dimensions)
        domains = [v for v in catalog['artifacts'].values() if 'parameters.domain' in v['roles']]
        if len(domains) == 1:
            domain_path, mask_source = artifact(catalog, domains[0]['id'])
            with Dataset(domain_path, 'r') as grid:
                if any(d not in ds.variables or not np.array_equal(ds[d][:], grid[d][:]) for d in mdims):
                    raise ValueError('Parameter and domain coordinates differ')
                if not np.array_equal(active, np.ma.filled(grid['mask'][:] > 0, False)):
                    raise ValueError('Parameter run_cell and domain mask differ')
    elif 'mask' in ds.variables:
        active = np.ma.filled(ds['mask'][:] > 0, False)
        mdims = tuple(ds['mask'].dimensions)
    else:
        path, mask_source = artifact(catalog, 'parameters.domain')
        with Dataset(path, 'r') as grid:
            mdims = tuple(grid['mask'].dimensions)
            active = np.ma.filled(grid['mask'][:] > 0, False)
            for dim in mdims:
                if dim not in ds.variables or not np.array_equal(ds[dim][:], grid[dim][:]):
                    raise ValueError('Mask coordinates differ; provide a matching product or explicitly use mask=none')
    if mdims != ('lat', 'lon'):
        raise ValueError('Unsupported spatial mask dimension order')
    slices, kept = _slice(mdims, active.shape, {k:v for k,v in (selection or {}).items() if k in mdims})
    active = active[slices]
    shape = [active.shape[kept.index(d)] if d in kept else 1 for d in dims]
    order = [kept.index(d) for d in dims if d in kept]
    return np.transpose(active, order).reshape(shape), mask_source


def _daily_bounds(ds, time, selection, labels):
    """A daily RVIC coordinate may be the midpoint of a midnight-to-midnight interval."""
    from netCDF4 import num2date
    bounds = ds.variables.get(time['bounds_variable'])
    if bounds is None or bounds.shape[1:] != (2,) or bounds.dimensions[0] != 'time':
        return False
    intervals = num2date(bounds[selection], getattr(bounds, 'units', time['units']),
                         getattr(bounds, 'calendar', time['calendar']))
    return all(not (start.hour or start.minute or start.second or start.microsecond)
               and end - start == timedelta(days=1) and start <= label < end
               for label, (start, end) in zip(labels, intervals))


def array(catalog, spec, *, check_bounds=False):
    if not isinstance(spec, dict) or set(spec)-{'artifact','variable','selection','mask'}:
        raise ValueError('Array input accepts only artifact, variable, selection and mask')
    path, source = artifact(catalog, spec['artifact'])
    name = spec['variable']
    if path.suffix.lower() == '.nc':
        from netCDF4 import Dataset, num2date
        with LOCK, Dataset(path, 'r') as ds:
            if name not in ds.variables:
                raise ValueError('Variable not saved in this product: '+name)
            var = ds[name]
            if var.dtype.kind not in 'iuf':
                raise ValueError('Array calculations require a numeric variable')
            slices, dims = _slice(var.dimensions, var.shape, spec.get('selection'))
            values = np.ma.masked_invalid(np.ma.asarray(var[slices], dtype=float))
            active, mask_source = _active(catalog, ds, dims, spec.get('selection'), spec.get('mask','active'), var.dimensions)
            if active is not None:
                values = np.ma.masked_where(np.broadcast_to(~active, values.shape), values)
            coords = {}
            for dim in dims:
                if dim in ds.variables and ds[dim].dimensions == (dim,):
                    coords[dim] = plain(ds[dim][slices[var.dimensions.index(dim)]])
            metadata = dict(source=source, variable=name, units=getattr(var,'units',None),
                            units_source='netcdf_attribute' if getattr(var,'units',None) else 'missing',
                            cell_methods=getattr(var,'cell_methods',None), dimensions=dims, coordinates=coords,
                            mask=spec.get('mask','active'), mask_source=mask_source, mask_applied=active is not None)
            if 'time' in dims:
                metadata['time'] = _time(ds)
                time = ds['time']
                selection = slices[var.dimensions.index('time')]
                subset = time[selection]
                if getattr(time,'units',None):
                    labels = num2date(subset, time.units, getattr(time,'calendar','standard'))
                    metadata['time_labels'] = [str(x) for x in labels]
                    if check_bounds and metadata['time']['bounds_variable']:
                        metadata['time']['daily_bounds'] = _daily_bounds(ds, metadata['time'], selection, labels)
            if sha256(path)!=source['sha256']:
                raise ValueError('Artifact changed while reading the array')
            return values, metadata
    if path.suffix.lower() == '.csv':
        with path.open(encoding='utf-8-sig',newline='') as stream:
            reader = csv.DictReader(stream)
            if name not in (reader.fieldnames or []):
                raise ValueError('CSV column not found')
            values, dates = [], []
            for row in reader:
                if len(values) >= MAX_VALUES:
                    raise ValueError('CSV exceeds diagnostic row budget')
                raw = row[name]
                values.append(float(raw) if raw not in ('','NA','NaN','nan','null') else np.nan)
                dates.append(row.get('date') or row.get('time'))
        slices, dims = _slice(('row',), (len(values),), spec.get('selection'))
        selected_dates = np.array(dates,dtype=object)[slices]
        meta = dict(source=source, variable=name, units=None, units_source='missing', cell_methods=None,
                    dimensions=dims, coordinates={'row': plain(selected_dates)} if dims else {},
                    time_labels=list(selected_dates) if dims and all(selected_dates) else None,
                    mask='encoded_missing_only')
        if sha256(path)!=source['sha256']:
            raise ValueError('Artifact changed while reading the CSV')
        return np.ma.masked_invalid(np.array(values)[slices]), meta
    raise ValueError('Array input must be a registered NetCDF or CSV product')


# Interpret numerical expression nodes only; do not use eval/exec or expose attributes, imports, files or process operations.
FUNCTIONS = {'sum':np.ma.sum,'mean':np.ma.mean,'min':np.ma.min,'max':np.ma.max,
             'median':np.ma.median,'std':np.ma.std,'abs':np.ma.abs,'sqrt':np.ma.sqrt,
             'log':np.ma.log,'exp':np.ma.exp,'where':np.ma.where,'clip':np.ma.clip,
             'diff':np.ma.diff,'cumsum':np.ma.cumsum}
BINARY = {ast.Add:np.ma.add,ast.Sub:np.ma.subtract,ast.Mult:np.ma.multiply,
          ast.Div:np.ma.divide,ast.Pow:np.ma.power}
COMPARE = {ast.Lt:np.ma.less,ast.LtE:np.ma.less_equal,ast.Gt:np.ma.greater,
           ast.GtE:np.ma.greater_equal,ast.Eq:np.ma.equal,ast.NotEq:np.ma.not_equal}


def expression(text, values):
    if not isinstance(text,str) or len(text)>4000:
        raise ValueError('Invalid diagnostic expression')
    tree=ast.parse(text,mode='eval')
    if sum(1 for _ in ast.walk(tree))>400:
        raise ValueError('Expression too complex')
    def bounded(function, *args, **kwargs):
        if function in (*BINARY.values(), *COMPARE.values(), np.ma.where):
            if np.prod(np.broadcast_shapes(*(np.shape(a) for a in args))) > MAX_VALUES:
                raise ValueError('Broadcast result exceeds diagnostic array budget')
        result = function(*args, **kwargs)
        if np.size(result) > MAX_VALUES:
            raise ValueError('Expression exceeds diagnostic array budget')
        return result
    def visit(node):
        if isinstance(node,ast.Expression): return visit(node.body)
        if isinstance(node,ast.Name) and node.id in values: return values[node.id]
        if isinstance(node,ast.Constant) and (type(node.value) in (int,float,bool) or node.value is None):
            if isinstance(node.value,(int,float)) and abs(node.value)>1e100: raise ValueError('Constant too large')
            return node.value
        if isinstance(node,(ast.Tuple,ast.List)):
            return tuple(visit(x) for x in node.elts)
        if isinstance(node,ast.UnaryOp) and isinstance(node.op,(ast.USub,ast.UAdd)):
            return -visit(node.operand) if isinstance(node.op,ast.USub) else visit(node.operand)
        if isinstance(node,ast.BinOp) and type(node.op) in BINARY:
            return bounded(BINARY[type(node.op)], visit(node.left),visit(node.right))
        if isinstance(node,ast.Compare) and len(node.ops)==1 and type(node.ops[0]) in COMPARE:
            return bounded(COMPARE[type(node.ops[0])], visit(node.left),visit(node.comparators[0]))
        if isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and node.func.id in FUNCTIONS:
            if any(k.arg not in ('axis','keepdims') for k in node.keywords):
                raise ValueError('Only axis and keepdims keywords are supported')
            if node.func.id=='diff' and len(node.args)>1:
                n=visit(node.args[1])
                if type(n) is not int or not 0<=n<=100:
                    raise ValueError('diff order must be an integer between 0 and 100')
            return bounded(FUNCTIONS[node.func.id], *[visit(x) for x in node.args],
                                         **{k.arg:visit(k.value) for k in node.keywords})
        raise ValueError('Only bounded numeric expressions and documented array functions are allowed')
    with np.errstate(all='ignore'):
        result=np.ma.masked_invalid(np.ma.asarray(visit(tree),dtype=float))
    if result.size>MAX_VALUES:
        raise ValueError('Expression result exceeds diagnostic array budget')
    return result


def compute(catalog, request, output_root, catalogs=None):
    if not isinstance(request,dict) or set(request)-{'operation','inputs','expression','reduce_dims','group','statistic','units','title','plot'}:
        raise ValueError('Unknown analysis request field')
    operation=request.get('operation','summary')
    if operation not in ('summary','calculate','aggregate'):
        raise ValueError('Supported operations: summary, calculate, aggregate; no workflow execution')
    specs=request.get('inputs')
    if not isinstance(specs,dict) or not 1<=len(specs)<=12 or any(not k.isidentifier() or k.startswith('_') for k in specs):
        raise ValueError('Provide 1–12 named array inputs')
    values,metadata={},{}
    catalogs = catalogs or {catalog['run_id']: catalog}
    for name,spec in specs.items():
        spec = dict(spec)
        selected = spec.pop('run_id', catalog['run_id'])
        if selected not in catalogs:
            raise ValueError('Input run was not explicitly selected for this analysis')
        values[name],metadata[name]=array(catalogs[selected],spec,check_bounds=operation=='calculate' and len(specs)>1)
    # Variables with matching dimensions must also have matching coordinates before addition; never silently resample, shift days or scale areas.
    coordinates={}
    for meta in (metadata.values() if operation == 'calculate' else []):
        for dim,coord in meta['coordinates'].items():
            if dim in coordinates and coordinates[dim]!=coord:
                raise ValueError('Input coordinates differ; align explicitly before combining evidence')
            coordinates[dim]=coord
    if operation == 'calculate':
        timed = [m for m in metadata.values() if 'time' in m['dimensions']]
        if timed and any((m.get('time'), m.get('time_labels')) != (timed[0].get('time'), timed[0].get('time_labels')) for m in timed):
            raise ValueError('Input time units/calendar/bounds differ; explicit alignment is required')
        rows = [m for m in metadata.values() if m['dimensions'] == ['row']]
        if len({m['source']['path'] for m in rows}) > 1 and any(not m.get('time_labels') for m in rows):
            raise ValueError('Separate CSV files require complete dates for row alignment')
        if timed and rows:
            time, labels = timed[0]['time'], timed[0].get('time_labels')
            dates = rows[0].get('time_labels')
            if any(m['dimensions'] != ['time'] for m in timed):
                raise ValueError('Select a single outlet or cell before comparing a NetCDF time series with CSV rows')
            if not dates or not labels or len(dates) != len(labels) or time['calendar'] not in ('standard', 'gregorian', 'proleptic_gregorian'):
                raise ValueError('CSV and NetCDF calculations require matching record counts, complete dates and a compatible calendar')
            if time.get('daily_bounds') is False:
                raise ValueError('NetCDF bounds do not establish daily intervals matching CSV dates')
            for date, label in zip(dates, labels):
                stamp = datetime.fromisoformat(label)
                if len(date) == 10 and time.get('daily_bounds'):
                    stamp = stamp.replace(hour=0, minute=0, second=0, microsecond=0)
                if datetime.fromisoformat(date) != stamp:
                    raise ValueError('CSV and NetCDF dates differ; align the selected records explicitly')
        shapes = [m['dimensions'] for m in metadata.values() if len(m['dimensions']) > 1]
        if shapes and any(d != shapes[0] for d in shapes):
            raise ValueError('Input dimension order differs; implicit broadcasting is not evidence alignment')
    result=dict(operation=operation, inputs=metadata, request=request,
                run_id=catalog['run_id'], catalog_version=catalog['version'])
    data=None
    if operation=='summary':
        result['statistics']={}
        for name,value in values.items():
            dims=metadata[name]['dimensions']
            reduce=request.get('reduce_dims',[d for d in dims if d in ('lat','lon')])
            if not isinstance(reduce,list) or set(reduce)-set(dims): raise ValueError('Unknown reduction dimension')
            axes=tuple(dims.index(d) for d in reduce)
            median=np.ma.median(value,axis=axes) if axes else value
            result['statistics'][name]=plain(dict(min=value.min(axis=axes),median=median,
                max=value.max(axis=axes),mean=value.mean(axis=axes),valid_count=np.ma.count(value,axis=axes),
                remaining_dimensions=[d for d in dims if d not in reduce],weighting='unweighted; encoded missing and selected mask excluded'))
    else:
        if operation=='calculate':
            data=expression(request['expression'],values)
            result.update(units=request.get('units'),units_source='request_not_inferred')
        else:
            if len(values)!=1: raise ValueError('Aggregate one input at a time')
            name=next(iter(values)); meta=metadata[name]; value=values[name]
            dims=meta['dimensions']; time_dim='time' if 'time' in dims else 'row'
            labels=meta.get('time_labels')
            if not labels or time_dim not in dims: raise ValueError('No usable time coordinate for aggregation')
            group=request.get('group','month')
            if group not in ('month','year','season'): raise ValueError('Group must be month, year or season')
            statistic=request.get('statistic')
            if statistic not in ('sum','mean','min','max','end'): raise ValueError('Choose an explicit aggregation statistic')
            parsed=[datetime.fromisoformat(x[:19]) for x in labels]
            def label(d):
                if group=='year': return str(d.year)
                if group=='month': return f'{d.year:04d}-{d.month:02d}'
                season=('DJF','MAM','JJA','SON')[(d.month%12)//3]
                return f'{d.year+int(d.month==12):04d}-{season}'
            groups={}
            for i,date in enumerate(parsed): groups.setdefault(label(date),[]).append(i)
            axis=dims.index(time_dim); ordered=np.moveaxis(value,axis,0)
            reduced=[]
            for indices in groups.values():
                subset=ordered[indices]
                reduced.append(subset[-1] if statistic=='end' else FUNCTIONS[statistic](subset,axis=0))
            data=np.ma.stack(reduced)
            result.update(groups=list(groups),statistic=statistic,units=meta['units'],
                          group_record_counts={k:len(v) for k,v in groups.items()},
                          coverage='Groups may be partial; complete month/year coverage has not been inferred',
                          time_basis='record labels; intervals and state end semantics remain in input metadata')
        result['shape']=list(data.shape)
        if data.size<=MAX_RETURN: result['values']=plain(data)
        else: result['values_omitted']='Full array saved separately; select a smaller window for inline values'
    key_fields=dict(versions={k:v['version'] for k,v in catalogs.items()},request=request)
    if len(catalogs)>1: key_fields['primary']=catalog['run_id']
    key=fingerprint(key_fields)[:24]
    from .script_runner import analysis_group
    directory=analysis_group(Path(output_root).absolute(),catalogs)/key
    result['runs']={rid:dict(attempt=c.get('attempt'),catalog_version=c['version']) for rid,c in catalogs.items()}
    roots=[Path(p) for c in catalogs.values() for p in c.get('source_roots', c['roots'])]
    if any(directory==r or r in directory.parents for r in roots):
        raise ValueError('Derived analysis output must be outside source data roots')
    directory.mkdir(parents=True,exist_ok=True)
    if data is not None:
        path=directory/'values.npz'
        temporary=directory/(uuid.uuid4().hex+'.npz')
        np.savez_compressed(temporary,values=data.filled(np.nan),mask=np.ma.getmaskarray(data))
        temporary.replace(path)
        result['array_path']=str(path)
    if request.get('plot'):
        if data is None or data.ndim not in (1,2): raise ValueError('Plot requires a calculated vector or matrix')
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        fig,ax=plt.subplots(figsize=(8,4.5),layout='constrained')
        if data.ndim==1:
            ax.plot(np.arange(data.size),data)
            ax.set_xlabel('Record index')
            ax.set_ylabel(str(result.get('units') or 'Units unspecified'))
        else:
            fig.colorbar(ax.imshow(data,origin='lower',aspect='auto'),ax=ax,label=str(result.get('units') or 'Units unspecified'))
            ax.set(xlabel='Column index',ylabel='Row index')
        ax.set_title(str(request.get('title','Diagnostic calculation')))
        temporary=directory/(uuid.uuid4().hex+'.png')
        fig.savefig(temporary,dpi=150); plt.close(fig)
        temporary.replace(directory/'plot.png')
        result['plot_path']=str(directory/'plot.png')
    result['analysis_id']=key
    result['report_path']=str(directory/'analysis.json')
    write_json(directory/'analysis.json',plain(result))
    # Do not silently truncate data when a summary remains too large after spatial reduction.
    response=plain(result)
    if len(json.dumps(response,ensure_ascii=False))>180000:
        response={k:v for k,v in response.items() if k not in ('values','statistics')}
        response['inputs']={k:{n:v for n,v in m.items() if n not in ('coordinates','time_labels')} for k,m in response['inputs'].items()}
        response['detail']='Full result and coordinates saved; narrow the selection or reduce dimensions'
    return response
