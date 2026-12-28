"""Recoverable, no-clobber publication of validated annual forcing files.

Copy checkpoints include full content hashes and filesystem identity before the
atomic publication step. A retry can recognize its own published copy even if
interrupted before the final checkpoint. Unsupported filesystems fail closed.
"""
from __future__ import annotations

import ctypes
import errno
import hashlib
import os
from pathlib import Path
import stat
import sys
import tempfile


_UNSUPPORTED = (errno.EPERM, errno.EOPNOTSUPP, errno.ENOSYS)


def _file_record(path):
    """Fingerprint a regular file without accepting a symlink as an owned copy."""
    before = path.lstat()
    if not stat.S_ISREG(before.st_mode):
        raise ValueError(f'Expected regular forcing copy: {path}')
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    after = path.lstat()
    identity = lambda st: (st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns)
    if identity(before) != identity(after):
        raise ValueError(f'Forcing copy changed while fingerprinting: {path}')
    return {'device': after.st_dev, 'inode': after.st_ino,
            'size': after.st_size, 'mtime_ns': after.st_mtime_ns,
            'sha256': digest.hexdigest()}


def owns_target(target, record):
    """Recognize only the checkpointed inode and bytes at this exact target."""
    target = Path(target)
    publication = record.get('publication', {})
    if publication.get('target') != str(target.absolute()):
        return False
    try:
        return publication['file'] == _file_record(target)
    except (FileNotFoundError, KeyError, ValueError):
        return False


def _rename_noreplace(source, target):
    """Linux fallback for filesystems that cannot create hard links."""
    if sys.platform != 'linux':
        raise OSError(errno.ENOTSUP, 'Atomic no-clobber forcing publication is unavailable')
    renameat2 = getattr(ctypes.CDLL(None, use_errno=True), 'renameat2', None)
    if renameat2 is None:
        raise OSError(errno.ENOTSUP, 'renameat2(RENAME_NOREPLACE) is unavailable')
    renameat2.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int,
                         ctypes.c_char_p, ctypes.c_uint]
    renameat2.restype = ctypes.c_int
    if renameat2(-100, os.fsencode(source), -100, os.fsencode(target), 1):
        code = ctypes.get_errno()
        raise OSError(code, os.strerror(code), str(target))


def _publish_copy(partial, target):
    try:
        # Creating a hard link is atomic and never replaces an existing name.
        os.link(partial, target)
    except OSError as exc:
        if exc.errno not in _UNSUPPORTED + (errno.EXDEV,):
            raise
        # Never fall back to exists()+rename(): another run may share the prefix.
        _rename_noreplace(partial, target)


def publish(source, target, record, checkpoint):
    """Publish a validated source, updating record through an atomic checkpoint.

    The caller must validate the source and persist the whole annual record when
    checkpoint() is called. Partial copies are retained as recovery evidence.
    This handles process interruption; it does not promise power-loss durability.
    """
    source, target = Path(source).resolve(), Path(target).absolute()
    if os.path.lexists(target):
        if target.is_symlink() and target.resolve() == source:
            return
        if owns_target(target, record):
            if record['publication']['file']['sha256'] != _file_record(source)['sha256']:
                raise ValueError(f'Forcing copy differs from accepted source: {source}')
            record['publication']['state'] = 'published'
            checkpoint()
            return
        raise ValueError(f'Forcing target already exists: {target}')
    try:
        target.symlink_to(source)
        return
    except FileExistsError:
        # A competing publisher never gives us ownership of its regular file.
        if target.is_symlink() and target.resolve() == source:
            return
        raise ValueError(f'Forcing target already exists: {target}')
    except OSError as exc:
        if exc.errno not in _UNSUPPORTED:
            raise

    pending = record.get('publication', {})
    partial = Path(pending['partial']) if pending.get('partial') else None
    if partial is not None and pending.get('target') == str(target):
        try:
            valid_partial = pending.get('file') == _file_record(partial)
        except (FileNotFoundError, ValueError):
            valid_partial = False
        if not valid_partial:
            raise ValueError(f'Pending forcing copy missing or changed: {partial}')
    else:
        # mkstemp owns a fresh name even if another attempt shares the prefix.
        descriptor, name = tempfile.mkstemp(prefix=target.name + '.', suffix='.partial',
                                            dir=target.parent)
        partial = Path(name)
        with os.fdopen(descriptor, 'wb') as dest, source.open('rb') as src:
            for block in iter(lambda: src.read(1024 * 1024), b''):
                dest.write(block)
        copied = _file_record(partial)
        record['publication'] = {'state': 'pending', 'target': str(target),
                                 'partial': str(partial), 'file': copied}
    # Check all bytes, including files above the general metadata-only threshold.
    if record['publication']['file']['sha256'] != _file_record(source)['sha256']:
        raise ValueError(f'Forcing copy differs from accepted source: {source}')
    checkpoint()  # Must precede publication, including when retrying a pending copy.
    try:
        _publish_copy(partial, target)
    except FileExistsError:
        raise ValueError(f'Forcing target already exists: {target}')
    if not owns_target(target, record):
        raise ValueError(f'Published forcing copy changed: {target}')
    record['publication']['state'] = 'published'
    checkpoint()
