"""Execute a scientific script with only the selected evidence and declared outputs mounted."""
from __future__ import annotations

from importlib import metadata
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import tempfile
import time
import uuid

from .catalog import artifact, sha256, write_json


NAME = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,95}')
OUTPUT_SUFFIXES = {'.csv', '.tsv', '.json', '.txt', '.png', '.pdf', '.npz', '.nc'}
PACKAGES = {'numpy', 'pandas', 'matplotlib', 'scipy', 'netcdf4', 'xarray'}


def analysis_group(output_root, catalogs):
    root = Path(output_root)
    directory = root / ('comparisons' if len(catalogs) > 1 else next(iter(catalogs)))
    if directory.resolve() != directory:
        raise ValueError('The diagnostic archive directory points to another location.')
    return directory


def scripts_for_analysis(project, previous, arguments):
    choices = [key for key in ('code', 'project_script', 'previous_script') if arguments.get(key)]
    if len(choices) != 1:
        raise ValueError('Choose one: new Python code, a project diagnostic/plotting script, or a script ID from an earlier analysis.')
    key = choices[0]
    project_script = None
    if key == 'code':
        source = arguments[key]
    elif key == 'previous_script':
        aid = arguments[key]
        if not re.fullmatch('[0-9a-f]{32}', aid):
            raise ValueError('The analysis ID is invalid.')
        path = previous / aid / 'analysis.py'
        if path.resolve() != path or not path.is_file():
            raise ValueError('The analysis script is not available within this input scope.')
        report = json.loads((path.parent / 'analysis.json').read_text())
        if set(report['runs']) != set(arguments['selected_runs']):
            raise ValueError("Reusing a script requires selecting the original analysis's input Runs.")
        if report.get('script_sha256') != sha256(path):
            raise ValueError("The saved script's contents have changed.")
        project_script = report.get('project_script')
        source = path.read_text()
    else:
        relative = Path(arguments[key])
        path = project / relative
        if (len(relative.parts)<3 or relative.parts[:2] not in (('scripts','diagnostics'),('scripts','plotting'))
                or path.suffix != '.py' or path.resolve() != path or not path.is_file()):
            raise ValueError("Select a Python script from the project's scripts/diagnostics or scripts/plotting directory.")
        project_script = str(relative)
        source = path.read_text()
    if not isinstance(source,str) or not 1 <= len(source.encode()) <= 131072:
        raise ValueError('The Python script must contain 1-131072 bytes.')
    return source, project_script


def run_script(arguments, catalogs, output_root, project, config):
    inputs, outputs = arguments['inputs'], arguments['outputs']
    if not isinstance(inputs,dict) or not 1 <= len(inputs) <= 32 or not all(NAME.fullmatch(k) for k in inputs):
        raise ValueError('Assign short filenames to 1-32 registered inputs.')
    if (not isinstance(outputs,list) or len(outputs)>12 or len(set(outputs))!=len(outputs)
            or any(not NAME.fullmatch(name) or name == 'analysis.json' or Path(name).suffix.lower() not in OUTPUT_SUFFIXES for name in outputs)):
        raise ValueError('Declare at most 12 distinct output filenames for tables, plots or arrays.')
    argv = arguments.get('argv', [])
    if not isinstance(argv,list) or len(argv)>64 or any(not isinstance(s,str) or len(s)>4096 or '\0' in s for s in argv):
        raise ValueError('The script command-line arguments are invalid.')
    bwrap, limits = shutil.which('bwrap'), shutil.which('prlimit')
    configured = Path(config.get('script_python','.venv/calibration/bin/python'))
    python = (project / configured).resolve(strict=True)
    prefix = python.parent.parent
    if not bwrap or not limits or not (prefix/'conda-meta').is_dir():
        raise ValueError('Diagnostic scripts require working bwrap, prlimit and a registered scientific Conda environment.')

    group = analysis_group(output_root, catalogs)
    code, project_script = scripts_for_analysis(project, group, dict(arguments, selected_runs=list(catalogs)))
    sources = {}
    for filename, spec in inputs.items():
        if not isinstance(spec,dict) or not isinstance(spec.get('artifact'),str) or set(spec)-{'artifact','run_id'}:
            raise ValueError('Each script input must specify a registered artifact and optionally run_id.')
        rid = spec.get('run_id', arguments['run_id'])
        if rid not in catalogs:
            raise ValueError('Script inputs must come from the Runs selected for this analysis.')
        path, item = artifact(catalogs[rid], spec['artifact'])
        sources[filename] = dict(item, mount='/inputs/'+filename)
    if set(catalogs) != {v['run_id'] for v in sources.values()}:
        raise ValueError('Each Run in the comparison must provide at least one script input.')

    analysis_id = uuid.uuid4().hex
    directory = group / analysis_id
    directory.mkdir(parents=True, mode=0o700)
    script = directory/'analysis.py'
    script.write_text(code, encoding='utf-8')
    packages = {dist.metadata['Name']: dist.version for lib in prefix.glob('lib/python*/site-packages')
                for dist in metadata.distributions(path=[str(lib)]) if (dist.metadata['Name'] or '').lower() in PACKAGES}
    report = dict(analysis_id=analysis_id, status='running', request={k:v for k,v in arguments.items() if k!='code'},
                  runs={rid:dict(attempt=c.get('attempt'),catalog_version=c['version']) for rid,c in catalogs.items()},
                  inputs=sources, script_path=str(script), script_sha256=sha256(script), report_path=str(directory/'analysis.json'),
                  environment=dict(python=str(python),python_sha256=sha256(python),packages=packages), outputs={})
    if project_script: report['project_script']=project_script
    write_json(directory/'analysis.json', report)
    started = time.monotonic()
    try:
        with tempfile.TemporaryDirectory(prefix='vic-analysis-') as tmp:
            scratch = Path(tmp)
            # User scripts may write only declared output files; mount source files and scientific environments read-only.
            cmd = [limits,'--as=4294967296','--cpu=90','--fsize=33554432','--nofile=256','--core=0','--',bwrap,
                   '--unshare-all','--die-with-parent','--new-session','--cap-drop','ALL','--clearenv',
                   '--ro-bind','/usr','/usr','--ro-bind-try','/etc/fonts','/etc/fonts', '--symlink','usr/lib','/lib','--symlink','usr/lib64','/lib64',
                   '--symlink','usr/bin','/bin','--proc','/proc','--dev','/dev','--tmpfs','/tmp',
                   '--dir','/work','--dir','/inputs','--ro-bind',str(prefix),'/env',
                   '--ro-bind',str(script),'/analysis.py','--chdir','/work']
            for name,value in {'HOME':'/tmp','TMPDIR':'/tmp','MPLCONFIGDIR':'/tmp/mpl','MPLBACKEND':'Agg',
                               'FONTCONFIG_FILE':'/etc/fonts/fonts.conf','OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1','PATH':'/env/bin:/usr/bin','LANG':'C.UTF-8'}.items():
                cmd += ['--setenv',name,value]
            for filename, source in sources.items():
                cmd += ['--ro-bind',source['path'],source['mount']]
            for name in outputs:
                (scratch/name).touch()
                cmd += ['--bind',str(scratch/name),'/work/'+name]
            if project_script:
                # Relative package imports require only published Python sources; exclude configuration and historical data from the sandbox.
                for package in ('diagnostics','plotting'):
                    for source in sorted((project/'scripts'/package).glob('*.py')):
                        if source.resolve()==source:
                            relative = source.relative_to(project).as_posix()
                            cmd += ['--ro-bind',str(script if relative==project_script else source),'/package/'+relative]
                            report.setdefault('module_sha256',{})[relative]=sha256(script if relative==project_script else source)
                module='.'.join(Path(project_script).with_suffix('').parts)
                launch="import runpy,sys; sys.path.insert(0,'/package'); runpy.run_module("+repr(module)+",run_name='__main__',alter_sys=True)"
                cmd += ['--','/env/bin/'+python.name,'-I','-B','-c',launch,*argv]
            else:
                cmd += ['--','/env/bin/'+python.name,'-I','-B','/analysis.py',*argv]
            with (scratch/'.stdout').open('w+b') as out, (scratch/'.stderr').open('w+b') as err:
                with subprocess.Popen(cmd,stdin=subprocess.DEVNULL, stdout=out, stderr=err,
                                      env={'PATH':'/usr/bin:/bin','LANG':'C.UTF-8'},start_new_session=True) as proc:
                    try:
                        report['returncode'] = proc.wait(timeout=120)
                    except subprocess.TimeoutExpired:
                        os.killpg(proc.pid,signal.SIGKILL)
                        proc.wait()
                        report['error']='The script exceeded the 120-second runtime limit.'
                    for field, stream in [('stdout',out),('stderr',err)]:
                        size = stream.tell()
                        stream.seek(max(0,size-8192))
                        report[field] = stream.read().decode('utf8',errors='replace')
                        if size>8192: report[field+'_truncated']=True
            missing = [name for name in outputs if not (scratch/name).stat().st_size]
            if report.get('returncode') == 0 and not missing:
                for name in outputs:
                    target = directory/name
                    shutil.copyfile(scratch/name, target)
                    report['outputs'][name] = dict(path=str(target),size=target.stat().st_size,sha256=sha256(target))
                report['status']='completed'
            else:
                report['status']='failed'
                if missing: report['missing_outputs']=missing
    except (OSError, ValueError) as error:
        report.update(status='failed', error=str(error))
    finally:
        report['duration_seconds']=round(time.monotonic()-started,3)
        write_json(directory/'analysis.json',report)
    return report
