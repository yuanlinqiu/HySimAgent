"""Test shared product analysis artifacts without running VIC."""
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

from backend.diagnostic_tools import run_call
from scripts.diagnostics.catalog import build, write_json
from scripts.diagnostics.script_runner import run_script


class ProductAnalysisTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.output=self.root/'results'/'diagnostics'/'analyses'
        self.project=Path(__file__).resolve().parents[2]
        self.catalogs={}
        self.inputs={}
        for rid,value in [('a'*32,2),('b'*32,3)]:
            source=self.root/rid
            source.mkdir()
            flow=source/'flow.csv'
            flow.write_text(f'flow\n{value}\n')
            write_json(source/'state.json',{'stages':{'flow':{'outputs':{'file':str(flow)}}}})
            catalog=build(dict(id=rid,attempt='attempt-1',task_dir=str(source),contract={'comid':value}),project=self.root)
            aid=next(k for k,v in catalog['artifacts'].items() if v['path']==str(flow))
            self.catalogs[rid]=catalog
            self.inputs[f'{value}.csv']=dict(run_id=rid,artifact=aid)
        self.runs=list(self.catalogs)

    @unittest.skipUnless(shutil.which('bwrap') and (Path(sys.prefix)/'conda-meta').is_dir(),'requires a Linux scientific Conda environment and bubblewrap')
    def test_scoped_script_runs_and_compared_analysis_is_recoverable(self):
        marker=self.root/'private.txt'
        marker.write_text('private')
        source=('from pathlib import Path\nimport csv\n'
                'inputs=sorted(Path("/inputs").glob("*.csv"))\n'
                'assert len(inputs)==2\n'
                f'assert not Path({str(marker)!r}).exists()\n'
                'total=sum(int(next(csv.DictReader(p.open()))["flow"]) for p in inputs)\n'
                'Path("sum.csv").write_text(f"sum\\n{total}\\n")\nprint(total)')
        args=dict(run_id=self.runs[0],comparison_run_ids=self.runs[1:],allow_cross_basin=True,
                  inputs=self.inputs,outputs=['sum.csv'],code=source)
        config=dict(script_python=sys.executable,catalog=str(self.output.parent/'index.json'))
        a=run_script(args,self.catalogs,self.output,self.project,config)
        self.assertEqual(a['status'],'completed',a.get('stderr'))
        self.assertEqual(a['stdout'].strip(),'5')
        self.assertEqual(Path(a['outputs']['sum.csv']['path']).read_text(),'sum\n5\n')
        self.assertEqual(Path(a['report_path']).parent.parent,self.output/'comparisons')
        self.assertEqual(a['runs'][self.runs[1]]['attempt'],'attempt-1')
        with patch('backend.diagnostic_tools.settings',return_value=config), patch(
                'backend.diagnostic_tools.selected_record',side_effect=lambda w,r,c,x,**options: {'id':r}), patch(
                'backend.diagnostic_tools.publish',side_effect=lambda r,project:(self.catalogs[r['id']],None)):
            result=run_call(None,'diagnostic_analyses',dict(run_id=self.runs[0],comparison_run_ids=self.runs[1:],
                            allow_cross_basin=True,analysis_id=a['analysis_id']),{})
            text=run_call(None,'diagnostic_analyses',dict(run_id=self.runs[0],comparison_run_ids=self.runs[1:],
                          allow_cross_basin=True,analysis_id=a['analysis_id'],file='sum.csv'),{})
        self.assertEqual(text['text'],'sum\n5\n')
        self.assertEqual(result['script_sha256'],a['script_sha256'])
        with self.assertRaisesRegex(ValueError,'output filenames'):
            run_script(dict(args,outputs=['analysis.json']),self.catalogs,self.output,self.project,config)

    def test_find_uses_station_identity_and_does_not_adopt_unrelated_web_runs(self):
        config=dict(catalog=str(self.output.parent/'index.json'))
        rows={r:dict(identity=dict(comid=i,station={'name':'OLAMA','grdc_station_id':'1339017'}),status='completed') for i,r in enumerate(self.runs)}
        write_json(Path(config['catalog']),{'runs':rows})
        with patch('backend.diagnostic_tools.settings',return_value=config):
            owned=run_call(None,'diagnostic_find',{'station':'1339017'},{'registered_run_ids':[self.runs[0]]})
            full=run_call(None,'diagnostic_find',{'station':'olama'},{'_native_scientific_access':True})
        self.assertEqual([r['run_id'] for r in owned['runs']],self.runs[:1])
        self.assertEqual([r['run_id'] for r in full['runs']],self.runs)

    def test_experiment_answer_is_excluded_from_new_scientific_catalog(self):
        config=self.root/'config'
        config.mkdir()
        write_json(config/'diagnostics.local.json',dict(catalog=str(self.output.parent/'index.json'),
                   evidence_roots=[str(self.root/'results')]))
        review=self.root/'results/experiments/batch/score.json'
        write_json(review,{'answer':'sealed'})
        source=self.root/self.runs[0]
        (source/'linked.json').symlink_to(review)
        write_json(source/'state.json',dict(files=[str(review),str(source/'linked.json')]))
        c=build(dict(id=self.runs[0],task_dir=str(source)),project=self.root)
        self.assertFalse(any(v.get('resolved_path')==str(review) for v in c['artifacts'].values()))
        task=self.root/'results'/'runs'/self.runs[0]
        answers=[task/'agent/web/turns/answer.json',task/'legacy-experiment/review/answer.json',
                 task/'delivery/P5.json',task/'control'/self.runs[0]/'attempts/a/delivery.json']
        for path in answers: write_json(path,{'answer':'sealed'})
        write_json(source/'state.json',dict(files=[str(x) for x in answers]))
        c=build(dict(id=self.runs[0],task_dir=str(source)),project=self.root)
        self.assertFalse({str(p) for p in answers}&{v['path'] for v in c['artifacts'].values()})




    def _registered_archive(self, rid):
        from backend.task_archive import TaskArchive
        from backend.workflow import fingerprint
        from scripts.diagnostics.catalog import publish
        archive=TaskArchive(self.root/'tasks')
        task=archive.reserve()
        control=archive.control_directory(task.name,rid)
        control.mkdir(parents=True)
        name='wb_2_'+rid[:12]
        output=task/name
        data=output/'tasks'/name
        data.mkdir(parents=True)
        config=dict(output_dir=str(output/'inputs'),request=dict(task_id=name,basin={'comid':2},output_root=str(output/'tasks')))
        write_json(control/'input-prep.json',config)
        record=dict(id=rid,attempt='saved',logical_task_id=task.name,archive_root=str(archive.root),
                    control_root=str(self.root/'native'),output_dir=str(output),task_dir=str(data),
                    contract={'comid':2},status='completed',config=str(control/'input-prep.json'),config_hash=fingerprint(config))
        write_json(control/'record.json',record)
        publish(record,project=self.root)
        return archive, task, control, record

    def test_other_control_root_reads_only_registered_scientific_archive(self):
        from types import SimpleNamespace
        from backend.diagnostic_tools import selected_record
        rid=self.runs[0]
        archive, task, control, record = self._registered_archive(rid)
        web=SimpleNamespace(root=self.root/'web',archive=archive)
        actual=selected_record(web,rid,{},True,project=self.root)
        self.assertEqual(actual['attempt'],'saved')
        record['status']='cleared'
        write_json(control/'record.json',record)
        with self.assertRaisesRegex(ValueError,'cleanup'): selected_record(web,rid,{},True,project=self.root)

    def test_scientific_telemetry_binds_only_successful_verified_runs(self):
        from types import SimpleNamespace
        from backend.turn_telemetry import TurnMeter
        first, second = self.runs
        archive, task1, _, _ = self._registered_archive(first)
        _, task2, _, _ = self._registered_archive(second)
        web = SimpleNamespace(root=self.root/'web', archive=archive)
        web.call = lambda n, a, c: run_call(web, n, a, c, project=self.root)
        meter = TurnMeter(self.root/'meters', 'web', '1'*32, 'claude', 'test', None, self.root)
        failed = TurnMeter(self.root/'meters', 'native', '2'*32, 'codex', 'test', None, self.root)
        args = dict(run_id=first, comparison_run_ids=[second], allow_cross_basin=True)
        # Catalogue searches, failed reads and scripts that exit unsuccessfully must not bind the listed Runs.
        failed.call_workflow(web, 'diagnostic_find', dict(comid=2, allow_cross_basin=True), {})
        with self.assertRaises(ValueError):
            failed.call_workflow(web, 'diagnostic_read', dict(run_id=first, allow_cross_basin=True,
                                  artifact='not-registered', mode='text'), {})
        with patch('scripts.diagnostics.script_runner.run_script', return_value={'status':'failed'}):
            failed.call_workflow(web, 'diagnostic_script', args, {})
        failed.finish('completed', 'native-turn', [])
        self.assertEqual(failed.record['bindings'], [])
        # The web control root reads two natively registered Runs; repeated reads of one Run still produce one reference.
        meter.call_workflow(web, 'diagnostic_catalog', dict(run_id=first,allow_cross_basin=True), {})
        inputs = dict(flow=dict(artifact='test-flow', run_id=first))
        with patch('backend.diagnostic_tools.execute', return_value={'request':{'inputs':inputs}}):
            meter.call_workflow(web, 'diagnostic_compute', dict(args, request={'inputs':inputs}), {})
        self.assertEqual(set(meter.scientific_runs), {task1})
        meter.call_workflow(web, 'diagnostic_analyses', args, {})
        meter.finish('completed', 'web-turn', [(task1,[dict(run_id=first,attempt='saved')])])
        targets = {t['logical_task_id']:t['runs'] for t in meter.record['bindings']}
        self.assertEqual(targets, {task1.name:[dict(run_id=first,attempt='saved')],
                                   task2.name:[dict(run_id=second,attempt='saved')]})
        for task in (task1,task2):
            self.assertEqual((task/'diagnostics/telemetry'/meter.filename).read_bytes(), meter.path.read_bytes())
            self.assertFalse((task/'diagnostics/telemetry'/failed.filename).exists())
