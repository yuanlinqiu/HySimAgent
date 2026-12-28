"""Shared evidence entrypoint for standalone Harnesses: python -m scripts.diagnostics.cli ...; independent of the web service."""
import argparse
import json
from pathlib import Path
from .catalog import PROJECT, publish, load, read_json, settings
from .tools import execute, TOOLS

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project',type=Path,default=PROJECT)
    parser.add_argument('--catalog',type=Path)
    sub=parser.add_subparsers(dest='action',required=True)
    sub.add_parser('tools',help='List shared tool names, argument schemas, and instructions')
    register=sub.add_parser('register',help='Register an explicitly selected existing Run without changing its original record')
    source=register.add_mutually_exclusive_group(required=True)
    source.add_argument('--record',type=Path)
    source.add_argument('--task-dir',type=Path)
    register.add_argument('--run-id')
    call=sub.add_parser('call',help='Use exactly the same JSON arguments as the web tools')
    call.add_argument('tool',choices=['diagnostic_catalog','diagnostic_read','diagnostic_compute','diagnostic_reference'])
    call.add_argument('--arguments',type=Path,required=True,help='Tool-argument JSON file, avoiding shell escaping')
    call.add_argument('--version',help='Fixed catalog version of the primary Run; defaults to the registered version of that explicitly selected Run')
    args=parser.parse_args(argv)
    index=args.catalog or Path(settings(args.project)['catalog'])
    if args.action=='tools':
        print(json.dumps(TOOLS,ensure_ascii=False,indent=2))
        return TOOLS
    if args.action=='register':
        if args.record:
            record=read_json(args.record)
            record['record_path']=str(args.record.resolve())
        else:
            task=args.task_dir.resolve()
            record=dict(id=args.run_id or task.name,task_dir=str(task))
        if args.run_id: record['id']=args.run_id
        catalog,path=publish(record,project=args.project,index_path=index)
        result=dict(run_id=catalog['run_id'],version=catalog['version'],catalog=path,artifacts=len(catalog['artifacts']))
    else:
        arguments=read_json(args.arguments)
        ids=([arguments['run_id']]+arguments.get('comparison_run_ids',[])) if arguments.get('run_id') else []
        catalogs={r:load(index,r,args.version if r==arguments.get('run_id') else None) for r in ids}
        result=execute(args.tool,arguments,catalogs,index.parent/'analyses')
    print(json.dumps(result,ensure_ascii=False,allow_nan=False,indent=2))
    return result

if __name__=='__main__':
    main()
