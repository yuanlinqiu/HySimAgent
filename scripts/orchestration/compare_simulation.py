#!/usr/bin/env python3
"""Read-only numeric comparison of two exact completed normal-workflow runs."""
import argparse
import csv
import json
from pathlib import Path

import netCDF4
import numpy as np

STAGES=('forcing','vic','parameters','convolution','analysis')

def inventory(run):
    run=Path(run)
    if json.loads((run/'status.json').read_text())['status']!='complete':
        raise ValueError('Run must be complete: '+str(run))
    manifest=json.loads((run/'manifest.json').read_text())
    files={}
    for stage in STAGES:
        record=manifest['stages'][stage]
        if record['status']!='complete':raise ValueError('Incomplete stage: '+stage)
        ordinals={}
        for raw in record['outputs']['files']:
            p=Path(raw)
            if p.suffix.lower() not in ('.nc','.csv'):continue
            if not p.is_file():raise ValueError('Missing product: '+str(p))
            # Exact manifests define scientific product order; case labels/prefixes may differ.
            suffix=p.suffix.lower()
            ordinal=ordinals.get(suffix,0);ordinals[suffix]=ordinal+1
            key=stage+'/'+suffix+'/'+str(ordinal)
            files[key]=p
    if not files:raise ValueError('No scientific products to compare')
    return files

def netcdf(left,right):
    errors=[];maximum=0.;count=0
    with netCDF4.Dataset(left) as a,netCDF4.Dataset(right) as b:
        if {k:len(v) for k,v in a.dimensions.items()}!={k:len(v) for k,v in b.dimensions.items()}:
            errors.append('dimensions differ')
        if set(a.variables)!=set(b.variables):errors.append('variable names differ')
        for name in sorted(set(a.variables)&set(b.variables)):
            x,y=a[name],b[name];count+=1
            if x.dimensions!=y.dimensions or x.shape!=y.shape:
                errors.append(name+': shape or dimensions differ');continue
            if getattr(x,'units',None)!=getattr(y,'units',None):errors.append(name+': units differ')
            ax,by=np.ma.asarray(x[:]),np.ma.asarray(y[:])
            if not np.array_equal(np.ma.getmaskarray(ax),np.ma.getmaskarray(by)):
                errors.append(name+': masks differ');continue
            xx,yy=ax.compressed(),by.compressed()
            if xx.dtype.kind in 'biufc' and yy.dtype.kind in 'biufc':
                same=np.array_equal(xx,yy,equal_nan=True)
                finite=np.isfinite(xx)&np.isfinite(yy)
                if finite.any():maximum=max(maximum,float(np.max(np.abs(xx[finite].astype(float)-yy[finite].astype(float)))))
            else:same=np.array_equal(xx,yy)
            if not same:errors.append(name+': values differ')
    return dict(status='passed' if not errors else 'failed', variables=count,max_absolute_difference=maximum,errors=errors)

def compare(left,right):
    a,b=inventory(left),inventory(right)
    errors=[];results={}
    if set(a)!=set(b):errors.append('Scientific product sets differ: '+str(sorted(set(a)^set(b))))
    for key in sorted(set(a)&set(b)):
        if a[key].suffix.lower()=='.nc':results[key]=netcdf(a[key],b[key])
        else:
            with a[key].open(newline='') as x,b[key].open(newline='') as y:
                same=list(csv.reader(x))==list(csv.reader(y))
            results[key]=dict(status='passed' if same else 'failed',comparison='exact CSV rows')
        results[key].update(left=str(a[key]),right=str(b[key]))
        if results[key]['status']!='passed':errors.append(key)
    return dict(status='passed' if not errors else 'failed',left=str(Path(left).resolve()),right=str(Path(right).resolve()),
        scope='pair products by exact producer-manifest order within each stage/file type; exact scientific NetCDF dimensions, variables, masks, units and values; exact CSV rows; volatile global provenance attributes excluded',
        files=results,errors=errors,hydrological_accuracy_assessed=False)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--left',type=Path,required=True);p.add_argument('--right',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    result=compare(args.left,args.right)
    with args.output.open('x') as f:json.dump(result,f,indent=2)
    print(json.dumps({'status':result['status'],'files':len(result['files']),'errors':result['errors']},indent=2))
    raise SystemExit(0 if result['status']=='passed' else 2)
