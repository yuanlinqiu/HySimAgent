import json
from shutil import copyfile
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from backend.workbench_registration import (load_archive_root, load_registration, workbench_data_cache_default,
                                            workbench_output_root)


class WorkbenchArchiveRegistrationTests(unittest.TestCase):
    def test_storage_defaults_preserve_explicit_workbench_paths_and_opt_in_archive(self):
        with TemporaryDirectory() as folder:
            project = Path(folder).resolve()
            registry = project/'config/tasks/storage.local.json'
            registry.parent.mkdir(parents=True)
            storage = project/'data'
            storage.mkdir()
            registry.write_text(json.dumps(dict(schema_version=1, storage_root=str(storage),
                results_dir='results', cache_dir='caches', archives_dir='../outside')),
                encoding='utf-8')

            self.assertEqual(workbench_output_root({}, project), storage/'results/workbench')
            self.assertEqual(workbench_data_cache_default({}, project), storage/'caches/frontend/merit')
            self.assertEqual(workbench_output_root({'output_root': str(storage/'custom')}, project), storage/'custom')
            self.assertEqual(workbench_output_root({'output_root': 'custom'}, project), Path('custom').resolve())
            for value in ('', '   ', False, 7):
                with self.subTest(value=value), self.assertRaisesRegex(ValueError, 'output_root'):
                    workbench_output_root({'output_root': value}, project)
            self.assertIsNone(workbench_data_cache_default({'data_cache_root': str(storage/'cache')}, project))
            with self.assertRaisesRegex(ValueError, 'use_registered_data_cache'):
                workbench_data_cache_default({'use_registered_data_cache': 'false'}, project)
            self.assertIsNone(load_archive_root(project))

            (storage/'results').mkdir()
            (storage/'results/workbench').symlink_to(project, target_is_directory=True)
            with self.assertRaisesRegex(ValueError, 'outside registered directory'):
                workbench_output_root({}, project)

    def test_archive_is_opt_in_and_independent_of_control_root(self):
        with TemporaryDirectory() as folder:
            project = Path(folder).resolve()
            registry = project/'config/tasks/workbench-execution.local.json'
            registry.parent.mkdir(parents=True)
            self.assertIsNone(load_archive_root(project))
            registry.write_text(json.dumps(dict(
                schema_version=1, control_root='control', task_archive_root='archives/runs'
            )), encoding='utf-8')
            self.assertEqual(load_registration(project)[0], registry.parent/'control')
            self.assertEqual(load_archive_root(project), registry.parent/'archives/runs')
            override = project/'batch.json'
            override.write_text(json.dumps(dict(schema_version=1, task_archive_root='batch/runs')), encoding='utf-8')
            self.assertEqual(load_archive_root(project, registration=override), project/'batch/runs')

    def test_sample_places_archive_in_research_project_outside_source_checkout(self):
        with TemporaryDirectory() as folder:
            research_project = Path(folder).resolve()
            project = research_project/'code/VIC5-rvic-main'
            registry = project/'config/tasks/workbench-execution.local.json'
            registry.parent.mkdir(parents=True)
            source = Path(__file__).resolve().parents[2]/'config/tasks/workbench-execution.example.json'
            copyfile(source, registry)
            self.assertEqual(load_archive_root(project), research_project/'data/results/runs')

    def test_invalid_archive_root_rejected(self):
        with TemporaryDirectory() as folder:
            project = Path(folder).resolve()
            registry = project/'registration.json'
            registry.write_text(json.dumps(dict(schema_version=1, task_archive_root=123)), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'task_archive_root'):
                load_archive_root(project, registration=registry)
