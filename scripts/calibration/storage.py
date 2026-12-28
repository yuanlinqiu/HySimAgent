"""Bound active writes and archive each finished trial before starting another."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime
import errno
import json
import math
import os
from pathlib import Path
import shutil
import stat
import time

from observations import sha256
from recovery import atomic_json
from settings import StorageLimits


class StorageLimitError(RuntimeError):
    """A fatal execution limit, never an optimizer penalty."""


def local_files(root, *, excluded=()):
    """Count local data only, without following archived directory aliases."""
    excluded = set(excluded)
    pending = [Path(root)]
    while pending:
        folder = pending.pop()
        try:
            entries = os.scandir(folder)
        except FileNotFoundError:
            continue
        with entries:
            for entry in entries:
                path = Path(entry.path)
                if path in excluded or entry.is_symlink():
                    continue
                try:
                    if entry.is_dir(follow_symlinks=False):
                        pending.append(path)
                    else:
                        yield path, entry.stat(follow_symlinks=False)
                except FileNotFoundError:
                    continue


@dataclass
class StorageUsage:
    total_bytes: int = 0
    largest_file: tuple[int, Path] | None = None
    largest_log: tuple[int, Path] | None = None

    def add(self, path, stat):
        self.total_bytes += stat.st_size
        if self.largest_file is None or stat.st_size > self.largest_file[0]:
            self.largest_file = (stat.st_size, path)
        if path.name.endswith('.log') or '.log.' in path.name:
            if self.largest_log is None or stat.st_size > self.largest_log[0]:
                self.largest_log = (stat.st_size, path)

    def include(self, other):
        self.total_bytes += other.total_bytes
        for name in ('largest_file', 'largest_log'):
            value, previous = getattr(other, name), getattr(self, name)
            if value is not None and (previous is None or value[0] > previous[0]):
                setattr(self, name, value)


class TrialStorageInventory:
    """In-process totals for trial trees the owner has finished writing.

    The runner seals only after cleanup and optional verified archival. Mutable
    trials and control files remain live-scanned. Nothing is persisted: recovery
    rebuilds the inventory after checking the historical trial states. This is
    capacity accounting, not a replacement for product integrity verification.
    """

    def __init__(self, root):
        self.root = Path(os.path.abspath(root))
        self.sealed = {}
        # Standalone calibration restores the original start from the same manifest, shared by all candidates and the final rerun.
        manifest = self.root/'manifest.json'
        record = json.loads(manifest.read_text()) if manifest.is_file() else {}
        started = record.get('started_utc')
        self.started_epoch = datetime.fromisoformat(started).timestamp() if started else time.time()
        self.deadline_epoch = record.get('deadline_epoch')

    def seal(self, trial):
        trial = Path(os.path.abspath(trial))
        relative = trial.relative_to(self.root)
        if len(relative.parts) != 2 or relative.parts[0] not in ('trials', 'best'):
            raise ValueError('Only individual calibration trials may be sealed')
        if trial.is_symlink():
            # The caller has already verified the archive and released local data.
            self.sealed.pop(trial, None)
            return
        if trial in self.sealed:
            return
        status = json.loads((trial/'trial.json').read_text()).get('status')
        if status not in ('complete', 'failed', 'interrupted'):
            raise ValueError('Cannot seal an unfinished trial')
        usage = StorageUsage()
        for path, stat in local_files(trial):
            usage.add(path, stat)
        self.sealed[trial] = usage

    def snapshot(self):
        usage = StorageUsage()
        for previous in self.sealed.values():
            usage.include(previous)
        for path, stat in local_files(self.root, excluded=self.sealed):
            usage.add(path, stat)
        return usage


class StorageGuard:
    def __init__(self, root, limits=None, *, inventory=None):
        self.root = Path(os.path.abspath(root))
        if inventory is not None and inventory.root != self.root:
            raise ValueError('Storage inventory belongs to a different output root')
        self.inventory = inventory
        self.limits = limits or StorageLimits()
        deadlines = [float(value) for value in (os.environ.get('VIC_RUN_DEADLINE_EPOCH'),
                     inventory.deadline_epoch if inventory else None) if value is not None]
        if not all(math.isfinite(value) and value > 0 for value in deadlines):
            raise StorageLimitError('Invalid task wall-clock deadline')
        started = inventory.started_epoch if inventory else time.time()
        self.deadline_epoch = min(deadlines) if deadlines else started + self.limits.max_task_seconds
        self.peak_bytes = 0

    def check_wall_time(self):
        remaining = self.deadline_epoch - time.time()
        if remaining <= 0:
            raise StorageLimitError('Task wall-clock deadline reached')
        return remaining

    def check(self):
        self.check_wall_time()
        limits = self.limits
        parent = self.root
        while not parent.exists():
            parent = parent.parent
        checks = [(parent, limits.minimum_free_mb)]
        extra_minimum = (limits.space_check_minimum_free_mb if limits.space_check_minimum_free_mb is not None
                         else limits.minimum_free_mb)
        checks += [(p, extra_minimum) for p in limits.space_check_paths]
        for path, minimum in checks:
            free = shutil.disk_usage(path).free
            if free < minimum*1024**2:
                raise StorageLimitError(f'Free-space reserve reached at {path}: {free} bytes free')
        usage = self.inventory.snapshot() if self.inventory is not None else StorageUsage()
        if self.inventory is None:
            for path, st in local_files(self.root):
                usage.add(path, st)
        for record, maximum, kind in ((usage.largest_file, limits.max_file_mb, 'File'),
                                      (usage.largest_log, limits.max_log_mb, 'Log')):
            if record is not None and record[0] >= maximum*1024**2:
                size, path = record
                raise StorageLimitError(f'{kind} size limit reached: {path} ({size} bytes)')
        total = usage.total_bytes
        self.peak_bytes = max(total, self.peak_bytes)
        if total >= limits.max_local_mb*1024**2:
            raise StorageLimitError(f'Local output limit reached at {self.root}: {total} bytes')
        self.check_wall_time()
        return total

    def report(self):
        return dict(peak_local_bytes=self.peak_bytes,
                    limits={k: [str(p) for p in v] if k == 'space_check_paths' else v
                            for k, v in asdict(self.limits).items()})


def verify_published_files(folder, files):
    """DrvFs can briefly hide children just after publishing a renamed directory."""
    deadline = time.monotonic()+5
    while True:
        try:
            for relative, record in files.items():
                if Path(relative).is_absolute() or '..' in Path(relative).parts:
                    raise ValueError('Unsafe archive entry')
                path = folder/relative
                if path.stat().st_size != record['size'] or sha256(path) != record['sha256']:
                    raise ValueError(f'Archive content changed: {path}')
            return
        except FileNotFoundError:
            # Retry visibility only. A different checksum is never retried or accepted.
            if time.monotonic() >= deadline:
                raise
            time.sleep(.1)


def verify_archive(alias, destination=None):
    alias = Path(alias).absolute()
    folder = alias.resolve()
    receipt = json.loads((folder/'archive_receipt.json').read_text())
    if receipt['status'] != 'verified' or receipt['source'] != str(alias):
        raise ValueError(f'Archive ownership mismatch: {alias}')
    if folder != Path(receipt['destination']) or (destination is not None and folder != Path(destination)):
        raise ValueError(f'Archive destination mismatch: {alias}')
    verify_published_files(folder, receipt['files'])
    return receipt


def publish_archive(partial, destination):
    """Retry a transient directory-publication refusal for at most five seconds.

    The task's single owner and unique attempt own these paths. State checks
    refuse an observed competing destination, but Path.rename is not an atomic
    no-replace operation against arbitrary external filesystem mutations.
    """
    partial, destination = Path(partial), Path(destination)
    deadline = time.monotonic()+5

    def identity():
        info = partial.lstat()
        if not stat.S_ISDIR(info.st_mode):
            raise ValueError('Archive publication source is not a real directory')
        return (info.st_dev, info.st_ino, info.st_mode, info.st_mtime_ns, info.st_ctime_ns)

    original = identity()
    receipt = partial/'archive_receipt.json'
    expected_receipt = receipt.read_bytes()

    def unchanged():
        if identity() != original:
            raise ValueError('Archive publication source directory changed')
        if receipt.read_bytes() != expected_receipt:
            raise ValueError('Archive publication receipt changed')
        if os.path.lexists(destination):
            raise FileExistsError(errno.EEXIST, 'Archive publication destination appeared', str(destination))

    last_error = None
    while True:
        unchanged()
        if last_error is not None and time.monotonic() >= deadline:
            raise last_error
        try:
            partial.rename(destination)
            return
        except OSError as exc:
            if exc.errno not in {errno.EACCES, errno.EPERM, errno.EBUSY}:
                raise
            # Recheck immediately after failure as well as after the short wait.
            unchanged()
            remaining = deadline-time.monotonic()
            if remaining <= 0:
                raise
            last_error = exc
            time.sleep(min(.1, remaining))


def archive_trial(trial, output_root, archive_root, *, inventory=None):
    """Verify an archive, releasing local bytes when directory links are supported."""
    if archive_root is None:
        if inventory is not None:
            inventory.seal(trial)
        return None
    trial, output_root, archive_root = map(lambda p: Path(p).absolute(), (trial, output_root, archive_root))
    relative = trial.relative_to(output_root)
    if len(relative.parts) != 2 or relative.parts[0] not in ('trials', 'best'):
        raise ValueError('Only individual calibration trials may be archived')
    destination = archive_root/relative
    if trial.is_symlink():
        receipt = verify_archive(trial, destination)
        if inventory is not None:
            inventory.seal(trial)
        return receipt
    if json.loads((trial/'trial.json').read_text())['status'] == 'running':
        raise ValueError('Cannot archive a running trial')
    files = {}
    for path in sorted(trial.rglob('*')):
        if path.is_symlink():
            raise ValueError(f'Unexpected link inside a model trial: {path}')
        if path.is_dir():
            continue
        if not path.is_file():
            raise ValueError(f'Unsupported trial object: {path}')
        st = path.stat()
        files[str(path.relative_to(trial))] = dict(size=st.st_size, mtime_ns=st.st_mtime_ns, sha256=sha256(path))
    # A previous interrupted copy can be continued, but never overwrite other contents.
    partial = destination.with_name(destination.name+'.copying')
    if destination.exists():
        receipt = json.loads((destination/'archive_receipt.json').read_text())
        if (receipt['files'] != files or receipt['source'] != str(trial)
                or receipt.get('status') != 'verified' or receipt['destination'] != str(destination)):
            raise ValueError('Existing archive differs from the local trial')
    else:
        partial.mkdir(parents=True, exist_ok=True)
        required = sum(v['size'] for v in files.values())
        if shutil.disk_usage(partial).free < required+64*1024**2:
            raise StorageLimitError('Insufficient archive space; local trial retained')
        for relative_file, info in files.items():
            source, target = trial/relative_file, partial/relative_file
            target.parent.mkdir(parents=True, exist_ok=True)
            if target.exists():
                # An incomplete prior transfer can be rewritten; the local source is authoritative.
                if target.stat().st_size == info['size'] and sha256(target) == info['sha256']:
                    continue
            shutil.copyfile(source, target)
            if sha256(target) != info['sha256']:
                raise ValueError(f'Archive copy verification failed: {target}')
        receipt = dict(status='verified', source=str(trial), destination=str(destination), files=files,
                       timestamp_policy='original nanoseconds recorded; relocated files verified by SHA256')
        atomic_json(partial/'archive_receipt.json', receipt)
        publish_archive(partial, destination)
    # Recheck source and destination before releasing any local data.
    verify_published_files(destination, files)
    for relative_file, info in files.items():
        if sha256(trial/relative_file) != info['sha256']:
            raise ValueError('Trial changed during archive transfer; local data retained')
    if receipt.get('local_storage') == 'retained':
        # A previous unsupported-link fallback keeps the original timestamps and
        # paths authoritative. Recheck both copies above, without retrying the move.
        if inventory is not None:
            inventory.seal(trial)
        return receipt
    backup = trial.with_name(trial.name+'.moving')
    if backup.exists():
        raise ValueError(f'Interrupted local archive move requires inspection: {backup}')
    trial.rename(backup)
    try:
        trial.symlink_to(destination, target_is_directory=True)
    except BaseException as exc:
        if trial.is_symlink():
            trial.unlink()
        backup.rename(trial)  # Restoration must succeed before any fallback is accepted.
        if not isinstance(exc, OSError) or exc.errno not in {errno.EPERM, errno.EOPNOTSUPP, errno.ENOTSUP}:
            raise
        receipt.update(local_storage='retained', local_storage_reason={
            'operation': 'symlink', 'errno': exc.errno, 'message': str(exc)})
        # This receipt belongs only to the archive, outside the recorded trial files.
        atomic_json(destination/'archive_receipt.json', receipt)
        if inventory is not None:
            inventory.seal(trial)
        return receipt
    try:
        verify_archive(trial, destination)
    except BaseException:
        if trial.is_symlink():
            trial.unlink()
        backup.rename(trial)
        raise
    shutil.rmtree(backup)
    if inventory is not None:
        inventory.seal(trial)
    return receipt


def archived_fingerprints_match(trial, fingerprints):
    """Preserve historical workflow fingerprints across a content-verified move."""
    receipt = verify_archive(trial)
    source = Path(receipt['source'])
    for raw, expected in fingerprints.items():
        try:
            record = receipt['files'][str(Path(raw).relative_to(source))]
        except (ValueError, KeyError):
            return False
        if any(expected.get(key) != record[key] for key in ('size', 'mtime_ns')):
            return False
        if 'sha256' in expected and expected['sha256'] != record['sha256']:
            return False
    return True


def checkpoint_control(settings):
    """Persist small search state on the archive disk after each model response."""
    archive = getattr(settings, 'archive_dir', None)
    if archive is None:
        return
    root = settings.output_dir
    target = archive/'control'
    selected = [p for p in root.iterdir() if p.is_file() and p.name != '.lock']
    selected += list((root/'optimizer_journal').glob('*.json'))
    selected += [p for p in (root/'best').glob('*') if p.is_file()]
    for source in selected:
        dest = target/source.relative_to(root)
        dest.parent.mkdir(parents=True, exist_ok=True)
        temporary = dest.with_name(dest.name+'.tmp')
        shutil.copyfile(source, temporary)
        temporary.replace(dest)
        if sha256(source) != sha256(dest):
            raise ValueError(f'Control checkpoint mismatch: {source}')
