"""Synthetic regression tests; run with python -m pytest tests/workflow/test_forcing_publication.py."""
import copy
from concurrent.futures import ThreadPoolExecutor
import errno
import json
import importlib.util
import os
from pathlib import Path
import sys
import tempfile
import threading
import unittest
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'scripts/workflow'))
import forcing_publication as publication


class Interrupted(Exception):
    pass


class PublicationTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.source = self.root / 'accepted.nc'
        self.source.write_bytes(b'synthetic forcing\n')
        self.target = self.root / 'forcing_2000.nc'
        self.record = {'path': str(self.source)}
        self.saved = None

    def checkpoint(self):
        # A process restart receives persisted JSON, not the mutated live object.
        self.saved = json.loads(json.dumps(self.record))

    def publish(self):
        publication.publish(self.source, self.target, self.record, self.checkpoint)

    def no_symlinks(self):
        return patch.object(Path, 'symlink_to', side_effect=OSError(errno.EPERM, 'disabled'))

    def test_symlink_happy_path_and_retry(self):
        self.publish()
        self.assertTrue(self.target.is_symlink())
        self.publish()
        self.assertEqual(self.target.read_bytes(), self.source.read_bytes())

    def test_copy_happy_path_and_retry(self):
        with self.no_symlinks():
            self.publish()
            self.publish()
        self.assertFalse(self.target.is_symlink())
        self.assertTrue(publication.owns_target(self.target, self.record))
        self.assertEqual(self.saved['publication']['state'], 'published')

    def test_crash_after_publication_before_checkpoint_recovers(self):
        actual_publish = publication._publish_copy

        def interrupt_after_publish(partial, target):
            actual_publish(partial, target)
            raise Interrupted()

        with self.no_symlinks(), patch.object(publication, '_publish_copy', interrupt_after_publish):
            with self.assertRaises(Interrupted):
                self.publish()
        self.assertEqual(self.saved['publication']['state'], 'pending')
        self.record = copy.deepcopy(self.saved)
        with self.no_symlinks():
            self.publish()
        self.assertEqual(self.saved['publication']['state'], 'published')

    def test_crash_before_publication_reuses_pending_copy(self):
        with self.no_symlinks(), patch.object(publication, '_publish_copy', side_effect=Interrupted):
            with self.assertRaises(Interrupted):
                self.publish()
        partial = self.saved['publication']['partial']
        self.record = copy.deepcopy(self.saved)
        with self.no_symlinks():
            self.publish()
        self.assertEqual(self.record['publication']['partial'], partial)
        self.assertEqual(self.target.read_bytes(), self.source.read_bytes())

    def test_checkpoint_failure_does_not_publish(self):
        with self.no_symlinks(), patch.object(self, 'checkpoint', side_effect=Interrupted):
            with self.assertRaises(Interrupted):
                self.publish()
        self.assertFalse(os.path.lexists(self.target))

    def test_unrelated_identical_file_is_not_adopted(self):
        self.target.write_bytes(self.source.read_bytes())
        with self.assertRaises(ValueError):
            self.publish()
        self.assertEqual(self.target.read_bytes(), self.source.read_bytes())

    def test_dangling_symlink_is_never_replaced(self):
        self.target.symlink_to(self.root / 'missing')
        with self.assertRaises(ValueError):
            self.publish()
        self.assertEqual(os.readlink(self.target), str(self.root / 'missing'))

    def test_directory_is_never_replaced(self):
        self.target.mkdir()
        with self.assertRaises(ValueError):
            self.publish()
        self.assertTrue(self.target.is_dir())

    def test_competing_publication_between_checkpoint_and_link_survives(self):
        original = publication._publish_copy

        def race(partial, target):
            target.write_bytes(b'another run')
            original(partial, target)

        with self.no_symlinks(), patch.object(publication, '_publish_copy', race):
            with self.assertRaises(ValueError):
                self.publish()
        self.assertEqual(self.target.read_bytes(), b'another run')

    def test_simultaneous_publishers_never_clobber_the_winner(self):
        other = self.root / 'other.nc'
        other.write_bytes(b'other validated forcing')
        barrier = threading.Barrier(2)

        def contender(source):
            record = {'path': str(source)}
            def checkpoint():
                if record['publication']['state'] == 'pending':
                    barrier.wait(timeout=5)
            try:
                publication.publish(source, self.target, record, checkpoint)
                return source, True
            except ValueError:
                return source, False

        with self.no_symlinks(), ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(contender, [self.source, other]))
        winners = [source for source, won in results if won]
        self.assertEqual(len(winners), 1)
        self.assertEqual(self.target.read_bytes(), winners[0].read_bytes())

    def test_dangling_symlink_race_survives(self):
        original = publication._publish_copy

        # Disable symlinks only for the initial requested publication.
        symlink = Path.symlink_to
        with patch.object(Path, 'symlink_to', side_effect=OSError(errno.EPERM, 'disabled')):
            with patch.object(publication, '_publish_copy') as publish_copy:
                def concurrent_symlink(partial, target):
                    symlink(target, self.root / 'missing')
                    original(partial, target)
                publish_copy.side_effect = concurrent_symlink
                with self.assertRaises(ValueError):
                    self.publish()
        self.assertTrue(self.target.is_symlink())

    @unittest.skipUnless(sys.platform == 'linux', 'renameat2 fallback is Linux-only')
    def test_no_hardlinks_uses_atomic_rename_and_recovers(self):
        original = publication._publish_copy

        def interrupt_after_publish(partial, target):
            original(partial, target)
            raise Interrupted()

        with self.no_symlinks(), patch.object(os, 'link', side_effect=OSError(errno.EPERM, 'disabled')):
            with patch.object(publication, '_publish_copy', interrupt_after_publish):
                with self.assertRaises(Interrupted):
                    self.publish()
            self.assertFalse(Path(self.saved['publication']['partial']).exists())
            self.record = copy.deepcopy(self.saved)
            self.publish()
        self.assertEqual(self.target.read_bytes(), self.source.read_bytes())

    @unittest.skipUnless(sys.platform == 'linux', 'renameat2 fallback is Linux-only')
    def test_rename_noreplace_rejects_existing_file(self):
        self.target.write_bytes(b'another run')
        with self.assertRaises(FileExistsError):
            publication._rename_noreplace(self.source, self.target)
        self.assertEqual(self.target.read_bytes(), b'another run')
        self.assertTrue(self.source.exists())

    @unittest.skipUnless(sys.platform == 'linux', 'renameat2 fallback is Linux-only')
    def test_rename_noreplace_rejects_dangling_symlink(self):
        self.target.symlink_to(self.root / 'missing')
        with self.assertRaises(FileExistsError):
            publication._rename_noreplace(self.source, self.target)
        self.assertTrue(self.target.is_symlink())
        self.assertTrue(self.source.exists())

    def test_unsupported_atomic_publication_fails_closed(self):
        with self.no_symlinks(), patch.object(os, 'link', side_effect=OSError(errno.EPERM, 'disabled')):
            with patch.object(publication, '_rename_noreplace', side_effect=OSError(errno.ENOTSUP, 'unsupported')):
                with self.assertRaises(OSError):
                    self.publish()
        self.assertFalse(self.target.exists())
        self.assertTrue(Path(self.saved['publication']['partial']).is_file())

    def test_large_copy_changed_with_same_metadata_is_rejected(self):
        self.source.write_bytes(b'x' * (4 * 1024 * 1024 + 1))
        with self.no_symlinks():
            self.publish()
        previous = self.target.stat()
        with self.target.open('r+b') as stream:
            stream.write(b'y')
        os.utime(self.target, ns=(previous.st_atime_ns, previous.st_mtime_ns))
        self.assertFalse(publication.owns_target(self.target, self.record))
        with self.assertRaises(ValueError):
            self.publish()

    def test_identical_replacement_inode_is_rejected(self):
        with self.no_symlinks():
            self.publish()
        previous = self.target.stat()
        replacement = self.root / 'unowned.nc'
        replacement.write_bytes(self.target.read_bytes())
        os.utime(replacement, ns=(previous.st_atime_ns, previous.st_mtime_ns))
        replacement.replace(self.target)
        self.assertFalse(publication.owns_target(self.target, self.record))
        with self.assertRaises(ValueError):
            self.publish()

    def test_pending_copy_tampering_is_rejected(self):
        with self.no_symlinks(), patch.object(publication, '_publish_copy', side_effect=Interrupted):
            with self.assertRaises(Interrupted):
                self.publish()
        Path(self.saved['publication']['partial']).write_bytes(b'tampered')
        self.record = copy.deepcopy(self.saved)
        with self.no_symlinks(), self.assertRaises(ValueError):
            self.publish()
        self.assertFalse(self.target.exists())

    def test_changed_source_does_not_publish_pending_copy(self):
        with self.no_symlinks(), patch.object(publication, '_publish_copy', side_effect=Interrupted):
            with self.assertRaises(Interrupted):
                self.publish()
        self.source.write_bytes(b'changed source')
        self.record = copy.deepcopy(self.saved)
        with self.no_symlinks(), self.assertRaises(ValueError):
            self.publish()
        self.assertFalse(self.target.exists())

    def test_changed_source_on_owned_target_recovery_is_rejected(self):
        self.source.write_bytes(b'x' * (4 * 1024 * 1024 + 1))
        original = publication._publish_copy

        def interrupt_after_publish(partial, target):
            original(partial, target)
            raise Interrupted()

        with self.no_symlinks(), patch.object(publication, '_publish_copy', interrupt_after_publish):
            with self.assertRaises(Interrupted):
                self.publish()
        previous = self.source.stat()
        with self.source.open('r+b') as stream:
            stream.write(b'y')
        os.utime(self.source, ns=(previous.st_atime_ns, previous.st_mtime_ns))
        self.record = copy.deepcopy(self.saved)
        with self.no_symlinks(), self.assertRaises(ValueError):
            self.publish()
        self.assertEqual(self.target.read_bytes()[:1], b'x')

    def test_unexpected_symlink_error_is_not_hidden(self):
        with patch.object(Path, 'symlink_to', side_effect=OSError(errno.EIO, 'I/O error')):
            with self.assertRaises(OSError):
                self.publish()
        self.assertFalse(self.target.exists())
        self.assertIsNone(self.saved)


class StageForcingTests(unittest.TestCase):
    """Exercise the real stage with only scientific I/O and model calls mocked."""

    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.source = self.root / 'accepted.nc'
        self.source.write_bytes(b'validated synthetic forcing')
        self.prefix = str(self.root / 'published' / 'forcing_')
        Path(self.prefix).parent.mkdir()
        self.target = Path(self.prefix + '2000.nc')
        spec = importlib.util.spec_from_file_location(
            'simulation_publication_contract',
            Path(__file__).resolve().parents[2] / 'scripts/workflow/run_simulation.py')
        self.workflow = importlib.util.module_from_spec(spec)
        fake_checks = SimpleNamespace(domain=lambda path: None, series=lambda *a, **k: None,
                                      FORCING_UNITS={})
        # These unit tests never execute NumPy/NetCDF operations. Keep imports
        # isolated so the portable recovery suite needs only the standard library.
        with patch.dict(sys.modules, {'checks': fake_checks, 'numpy': SimpleNamespace(),
                                      'netCDF4': SimpleNamespace(Dataset=None)}):
            spec.loader.exec_module(self.workflow)
        self.case = {'forcing': {'mode': 'run', 'prefix': self.prefix},
                     'case': {'start': '2000-01-01', 'end': '2000-12-31'},
                     'vic': {'domain': 'mock-domain'}}
        self.prior = self.root / 'attempt-1'
        self.prior.mkdir()
        self.records = {'2000': {'path': str(self.source),
                                'fingerprint': self.workflow.fingerprint([self.source])}}
        self.workflow.json_write(self.prior / 'forcing.json', self.records)

    def state(self, *directories):
        return {'stages': {'forcing': {'history': [{'directory': str(path)}
                                                  for path in directories]}}}

    def attempt(self, name):
        work = self.root / name
        work.mkdir()
        return work

    def test_stage_recovers_published_pending_copy_across_attempts(self):
        original = publication._publish_copy

        def interrupt_after_publish(partial, target):
            original(partial, target)
            raise Interrupted()

        failed = self.attempt('attempt-2')
        with patch.object(Path, 'symlink_to', side_effect=OSError(errno.EPERM, 'disabled')):
            with patch.object(publication, '_publish_copy', interrupt_after_publish):
                with self.assertRaises(Interrupted):
                    self.workflow.stage_forcing(self.case, self.state(self.prior), failed)
            saved = json.loads((failed / 'forcing.json').read_text())
            self.assertEqual(saved['2000']['publication']['state'], 'pending')
            recovered = self.attempt('attempt-3')
            result = self.workflow.stage_forcing(self.case, self.state(self.prior, failed), recovered)
        self.assertEqual(result['files'], [str(self.target)])
        self.assertEqual(self.target.read_bytes(), self.source.read_bytes())
        saved = json.loads((recovered / 'forcing.json').read_text())
        self.assertEqual(saved['2000']['publication']['state'], 'published')

    def test_stage_refuses_unrecorded_matching_target(self):
        self.target.write_bytes(self.source.read_bytes())
        with self.assertRaisesRegex(ValueError, 'refusing to overwrite'):
            self.workflow.stage_forcing(self.case, self.state(self.prior), self.attempt('attempt-2'))
        self.assertEqual(self.target.read_bytes(), self.source.read_bytes())

    def test_stage_still_reuses_symlinks_from_prior_attempt(self):
        self.target.symlink_to(self.source)
        result = self.workflow.stage_forcing(self.case, self.state(self.prior), self.attempt('attempt-2'))
        self.assertEqual(result['files'], [str(self.target)])
        self.assertTrue(self.target.is_symlink())
        self.assertEqual(result['configuration']['unrecorded_years'], [2000])
        self.assertNotIn('metsim_configuration', result['configuration']['files'])


if __name__ == '__main__':
    unittest.main()
