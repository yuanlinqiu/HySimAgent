"""Task-local polling budgets and cached, explicitly selected source checksums."""
from datetime import datetime
import hashlib
import math
import os
from pathlib import Path
import shutil
import signal
import stat
import time

from engine_json import write_json
from request import read_json, require


def process_tree(pid):
    records = {}
    for folder in Path('/proc').iterdir():
        if folder.name.isdigit():
            try:
                fields = (folder / 'stat').read_text().rsplit(')', 1)[1].split()
                if fields[0] != 'Z':
                    rss = int(fields[21]) * os.sysconf('SC_PAGE_SIZE')
                    records[int(folder.name)] = dict(pid=int(folder.name), ppid=int(fields[1]),
                                                     process_group=int(fields[2]), start_ticks=fields[19], rss=rss)
            except (OSError, IndexError, ValueError):
                continue
    chosen = {pid}
    while True:
        added = {n for n, r in records.items() if r['ppid'] in chosen} - chosen
        if not added:
            break
        chosen.update(added)
    return [records[n] for n in chosen if n in records]


def stop_tree(pid):
    records = process_tree(pid)
    for sig in (signal.SIGTERM, signal.SIGKILL):
        for r in reversed(records):
            try:
                current = (Path('/proc') / str(r['pid']) / 'stat').read_text().rsplit(')', 1)[1].split()
                if current[19] == r['start_ticks']:
                    os.kill(r['pid'], sig)
            except (OSError, IndexError):
                pass


class SealedTreeCache:
    """Cache published, owner-matched subtrees for one executor lifetime.

    The workflow never writes into accepted attempts, terminal model trials, or
    published trial archives.
    Directory/receipt replacement invalidates this cache; arbitrary in-place
    external modification of their descendants violates that ownership contract.
    Active directories and control checkpoints are never sealed.
    """
    def __init__(self, root, task, archive=False):
        self.root, self.task = Path(root).absolute(), Path(task).absolute()
        self.archive = archive
        self.records = {}

    @staticmethod
    def identity(path):
        try:
            st = path.lstat()
        except (FileNotFoundError, NotADirectoryError):
            return None
        # Do not accept markers or published roots replaced with symlinks.
        if stat.S_ISLNK(st.st_mode):
            return None
        return st.st_mode, st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns

    def token(self, folder, marker):
        directory, receipt = self.identity(folder), self.identity(marker)
        if (directory is not None and receipt is not None
                and stat.S_ISDIR(directory[0]) and stat.S_ISREG(receipt[0])):
            return directory, receipt
        return None

    def begin(self, folder):
        folder = Path(folder)
        try:
            parts = folder.relative_to(self.root).parts
        except ValueError:
            return None, None
        if any(p.endswith(('.copying', '.moving')) for p in parts):
            return None, None
        if self.archive:
            if len(parts) != 3 or parts[1] not in ('trials', 'best'):
                return None, None
            kind = 'archive'
            marker = folder / 'archive_receipt.json'
        elif len(parts) == 3 and parts[0] == 'stages':
            kind = 'accepted'
            marker = folder / 'accepted.json'
        elif (len(parts) == 6 and parts[:2] == ('stages', 'calibration')
              and parts[3] == 'work'
              and ((parts[4] == 'trials' and len(parts[5]) == 6 and parts[5].isdigit())
                   or (parts[4] == 'best' and parts[5].startswith('full_')
                       and len(parts[5]) == 11 and parts[5][5:].isdigit()))):
            kind = 'trial'
            marker = folder / 'trial.json'
        else:
            return None, None
        token = self.token(folder, marker)
        cached = self.records.get(folder)
        if token is not None and cached is not None and cached[0] == token:
            return cached[1], None
        self.records.pop(folder, None)
        if token is None:
            return None, None
        try:
            record = read_json(marker)
        except (FileNotFoundError, NotADirectoryError, ValueError):
            return None, None  # Missing/unpublished records remain live scans.
        if not isinstance(record, dict):
            return None, None
        if kind == 'archive':
            expected_source = self.task / 'stages/calibration' / parts[0] / 'work' / parts[1] / parts[2]
            owned = (record.get('status') == 'verified'
                     and record.get('destination') == str(folder)
                     and record.get('source') == str(expected_source))
        elif kind == 'accepted':
            owned = record.get('status') == 'complete' and record.get('attempt') == str(folder)
        else:
            owned = (record.get('status') in ('complete', 'failed', 'interrupted')
                     and record.get('purpose') == ('search' if parts[4] == 'trials' else 'best_full_rerun'))
        return None, (marker, token) if owned else None

    def finish(self, folder, publication, summary, complete):
        if publication is None or not complete:
            return
        folder = Path(folder)
        marker, token = publication
        if self.token(folder, marker) == token:
            self.records[folder] = token, tuple(summary)


def tree_bytes(root, max_file=None, max_log=None, cache=None):
    """Count live files, optionally reusing only published subtree summaries."""
    def enforce(summary):
        if max_file is not None:
            require(summary[1] <= max_file, 'Task file budget exceeded: ' + str(summary[2]))
        if max_log is not None:
            require(summary[3] <= max_log, 'Task log budget exceeded: ' + str(summary[4]))

    def merge(total, child):
        total[0] += child[0]
        if child[1] > total[1]:
            total[1:3] = child[1:3]
        if child[3] > total[3]:
            total[3:5] = child[3:5]

    def scan(folder):
        summary, publication = cache.begin(folder) if cache else (None, None)
        if summary is not None:
            enforce(summary)
            return summary, True
        summary, complete = [0, 0, None, 0, None], True
        try:
            # Release the directory handle before visiting children. Keeping
            # archive directory iterators open across recursive scans can
            # interfere with concurrent publication on mounted filesystems.
            with os.scandir(folder) as entries:
                children = list(entries)
        except (FileNotFoundError, NotADirectoryError):
            return summary, False
        for entry in children:
            # Reuse directory-entry metadata on mounted disks. Atomic
            # archive moves may remove an entry between listing and stat.
            try:
                if entry.is_symlink():
                    continue
                if entry.is_dir(follow_symlinks=False):
                    child, stable = scan(entry.path)
                    merge(summary, child)
                    complete &= stable
                    continue
                size = entry.stat(follow_symlinks=False).st_size
            except (FileNotFoundError, NotADirectoryError):
                complete = False
                continue
            child = [size, size, entry.path, 0, None]
            if Path(entry.name).suffix == '.log':
                child[3:5] = size, entry.path
            enforce(child)
            merge(summary, child)
        if cache:
            cache.finish(folder, publication, summary, complete)
        return summary, complete

    return scan(os.path.abspath(root))[0][0]


class TaskWallTimeout(TimeoutError):
    pass


def remaining_wall_seconds(deadline):
    remaining = deadline - time.time()
    if remaining <= 0:
        raise TaskWallTimeout('This simulation has reached its wall-clock time limit.')
    return remaining


class TaskBudget:
    def __init__(self, request, task, *, deadline_epoch=None):
        self.request, self.task = request, Path(task)
        self.started = time.monotonic()
        self.path = self.task / 'budget.json'
        self.old = read_json(self.path) if self.path.is_file() else {}
        self.elapsed = self.old.get('active_seconds', 0)
        # Prefer the parent or original execution deadline; pauses, resumes and final reruns share it.
        deadlines = [float(value) for value in (os.environ.get('VIC_RUN_DEADLINE_EPOCH'),
                     self.old.get('deadline_epoch'), deadline_epoch) if value is not None]
        require(all(math.isfinite(value) and value > 0 for value in deadlines), 'Invalid task wall-clock deadline')
        if deadlines:
            self.deadline_epoch = min(deadlines)
        else:
            start = time.time()
            state = self.task / 'state.json'
            created = read_json(state).get('created_utc') if state.is_file() else None
            if created:
                start = datetime.fromisoformat(created).timestamp()
            elif self.old:
                start = self.path.stat().st_mtime - self.elapsed
            self.deadline_epoch = start + request['resources']['max_task_seconds']
        self.local_cache = SealedTreeCache(self.task, self.task)
        archive = self.request.get('calibration', {}).get('archive_root')
        self.archive_root = Path(archive) / self.request['task_id'] if archive else None
        self.archive_cache = (SealedTreeCache(self.archive_root, self.task, archive=True)
                              if self.archive_root is not None else None)

    def check(self, pid=None):
        limits = self.request['resources']
        active = self.elapsed + time.monotonic() - self.started
        remaining_wall_seconds(self.deadline_epoch)
        total = tree_bytes(self.task, limits['max_file_gb'] * 1024**3,
                           limits['max_log_mb'] * 1024**2, cache=self.local_cache)
        require(total <= limits['max_task_gb'] * 1024**3, 'Cumulative task disk budget exceeded')
        require(shutil.disk_usage(self.task).free >= limits['min_free_gb'] * 1024**3, 'Task free-space reserve reached')
        archive_bytes = (tree_bytes(self.archive_root, cache=self.archive_cache)
                         if self.archive_root is not None else 0)
        require(archive_bytes <= limits['max_archive_gb'] * 1024**3, 'Task archive budget exceeded')
        processes = process_tree(pid) if pid else []
        memory = sum(r['rss'] for r in processes)
        require(memory <= limits['max_memory_gb'] * 1024**3, 'Task process-tree RSS budget exceeded')
        data = dict(deadline_epoch=self.deadline_epoch, active_seconds=active, local_bytes=total, archive_bytes=archive_bytes,
                    peak_local_bytes=max(total, self.old.get('peak_local_bytes', 0)),
                    peak_rss_bytes=max(memory, self.old.get('peak_rss_bytes', 0)),
                    limits=limits, enforcement='polling; RSS sum may count shared pages; file hard limit inherited')
        write_json(self.path, data)
        self.old = data
        return processes


def verified_sources(paths, verification, cache_path, fingerprint):
    records = fingerprint(paths)
    if verification.get('mode') != 'cached-sha256':
        return records
    manifest_path = Path(verification['checksums'])
    manifest = read_json(manifest_path)
    require(manifest.get('schema_version') == 1 and isinstance(manifest.get('files'), dict), 'Checksum manifest requires schema_version=1 and files mapping')
    selected = {str((manifest_path.parent / p).resolve()): h for p, h in manifest['files'].items()}
    require(bool(selected), 'Checksum manifest cannot be empty')
    cache_path = Path(cache_path)
    cache = read_json(cache_path) if cache_path.is_file() else {}
    for raw, expected in selected.items():
        require(isinstance(expected, str) and len(expected) == 64 and all(c in '0123456789abcdef' for c in expected), 'Invalid SHA-256 in source manifest')
        if raw not in records:
            continue  # Explicitly scoped sources only; never hash an unrelated global archive.
        key = raw + ':' + str(records[raw]['size']) + ':' + str(records[raw]['mtime_ns']) + ':' + expected
        if cache.get(key) != expected:
            h = hashlib.sha256()
            with Path(raw).open('rb') as f:
                for block in iter(lambda: f.read(8 * 1024**2), b''):
                    h.update(block)
            require(h.hexdigest() == expected, 'Registered source checksum mismatch: ' + raw)
            after = Path(raw).stat()
            require((after.st_size, after.st_mtime_ns) == (records[raw]['size'], records[raw]['mtime_ns']), 'Source changed while hashing')
            cache[key] = expected
        records[raw]['sha256'] = expected
        records[raw]['content_verification'] = 'cached_by_path_size_mtime_and_expected_hash'
    write_json(cache_path, cache)
    return records
