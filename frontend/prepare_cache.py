#!/usr/bin/env python3
"""Prepare every local MERIT display partition and the global overview once."""
import argparse
from contextlib import closing
import fcntl
import json
from pathlib import Path
import sqlite3
import time

import server  # Configure the registered Conda interpreter's GDAL/PROJ paths.
from backend.merit import MeritStore
from backend.workbench_registration import load_spatial_settings, workbench_data_cache_default


MEMORY_CHECK_LIMIT = 256 * 1024 * 1024


def check_database(path):
    """Check a stable SQLite snapshot, avoiding random reads on small disk caches."""
    before = path.stat()
    stamp = lambda value: (value.st_dev, value.st_ino, value.st_size,
                           value.st_mtime_ns, value.st_ctime_ns)
    payload = None
    if before.st_size <= MEMORY_CHECK_LIMIT:
        with path.open('rb') as source:
            payload = source.read(before.st_size + 1)
        if len(payload) != before.st_size:
            raise RuntimeError(f'Cache changed during integrity check: {path}')
    database = ':memory:' if payload is not None else f'file:{path}?mode=ro'
    with closing(sqlite3.connect(database, uri=payload is None)) as connection:
        if payload is not None:
            connection.deserialize(payload)
            del payload
        count = connection.execute('SELECT COUNT(*) FROM reaches').fetchone()[0]
        if connection.execute('PRAGMA quick_check').fetchone()[0] != 'ok':
            raise RuntimeError(f'Cache integrity failed: {path}')
    if stamp(path.stat()) != stamp(before):
        raise RuntimeError(f'Cache changed during integrity check: {path}')
    return count, before.st_size


def prepare(config, cache, *, data_cache_default=None):
    store = MeritStore(config, cache, data_cache_default=data_cache_default)
    progress_path = store.display_cache / 'preparation.json'
    state = dict(status='running', merit_root=str(store.root), total=len(store.pairs),
                 completed=0, partitions={}, started=time.time())

    def save():
        pending = progress_path.with_suffix('.pending')
        pending.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding='utf-8')
        pending.replace(progress_path)

    with (store.display_cache/'preparation.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        save()
        try:
            for code in store.pairs:
                state['current'] = code
                save()
                started = time.monotonic()
                path = store.db(code)
                count, size = check_database(path)
                state['partitions'][code] = dict(file=path.name, features=count, bytes=size,
                                                seconds=round(time.monotonic()-started, 3))
                state['completed'] += 1
                save()
                print(json.dumps(dict(completed=state['completed'], total=state['total'], partition=code,
                                      **state['partitions'][code])), flush=True)
            state['current'] = 'overview'
            save()
            path = store.prepare_overview()
            count, size = check_database(path)
            state['overview'] = dict(file=path.name, features=count, bytes=size)
            state.update(status='completed', finished=time.time(), current=None)
            state['elapsed_seconds'] = round(state['finished']-state['started'], 3)
            manifest = store.display_cache / 'display-manifest.json'
            pending = manifest.with_suffix('.pending')
            pending.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding='utf-8')
            pending.replace(manifest)
            save()
            print(json.dumps({k: v for k, v in state.items() if k != 'partitions'}), flush=True)
        except BaseException as error:
            state.update(status='failed', error=str(error), finished=time.time())
            save()
            raise
    return state


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--config', type=Path, default=server.registered_profile('spatial'))
    args = parser.parse_args()
    config = load_spatial_settings(args.config)
    prepare(config, Path(__file__).with_name('.cache'),
            data_cache_default=workbench_data_cache_default(config, server.PROJECT))
