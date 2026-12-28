import json
from pathlib import Path
import tempfile
import unittest

from backend.experiment_review import requested_batch, read_review

class ExperimentReviewTests(unittest.TestCase):
    def test_explicit_request_opens_only_the_named_archive(self):
        with tempfile.TemporaryDirectory() as tmp:
            project=Path(tmp)
            cfg=project/'config/tasks/workbench-execution.local.json'
            cfg.parent.mkdir(parents=True)
            cfg.write_text(json.dumps({'schema_version':1,'task_archive_root':str(project/'data/results/runs')}))
            batch=project/'data/results/experiments/calibration/development/round_01/trial_a'
            (batch/'evidence').mkdir(parents=True)
            (batch/'evidence/metrics.json').write_text('{"KGE":0.5}')
            manifest={'files':[{'path':'evidence/metrics.json'},{'path':'../../secret'}]}
            (batch/'release_manifest.json').write_text(json.dumps(manifest))
            args={'path':'evidence/metrics.json'}
            for prompt in ('查看模型结果', '不要复核批次 trial_a'):
                with self.assertRaises(ValueError):
                    read_review(args,{'_requested_review_batch':requested_batch(prompt)},project)
            context={'_requested_review_batch':requested_batch('复核批次 trial_a，请核对 KGE')}
            self.assertIn('evidence/metrics.json',read_review({},context,project)['files'])
            self.assertEqual(json.loads(read_review(args,context,project)['text']),{'KGE':0.5})
            with self.assertRaises(ValueError):
                read_review({'path':'../../secret'},context,project)
