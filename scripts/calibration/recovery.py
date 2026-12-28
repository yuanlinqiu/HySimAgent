"""Atomic evaluation journal for exact recovery of serial calibration.

Replaying model responses reconstructs the optimizer population and stopping
history, including SCE-UA's internal discarded trials or a partial CMA-ES
generation. Each boundary verifies the proposal and both RNGs.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import random

import numpy as np


class EvaluationBudgetReached(Exception):
    """Stop before another expensive model call."""


class ModelEvaluationFailed(Exception):
    """A retained failed model attempt may receive a penalty and search may continue."""


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, allow_nan=False).encode()).hexdigest()


def atomic_json(path, value):
    path = Path(path)
    temporary = path.with_name(path.name+'.tmp')
    temporary.write_text(json.dumps(value, indent=2, allow_nan=False)+'\n')
    temporary.replace(path)


def rng_state():
    name, keys, pos, gaussian, cached = np.random.get_state()
    return dict(numpy=[name, keys.tolist(), pos, gaussian, cached], python=random.getstate())


def restore_rng(state):
    name, keys, pos, gaussian, cached = state['numpy']
    np.random.set_state((name, np.asarray(keys, dtype=np.uint32), pos, gaussian, cached))
    version, internal, gaussian = state['python']
    random.setstate((version, tuple(internal), gaussian))


class EvaluationJournal:
    def __init__(self, directory, context=None):
        self.directory = Path(directory)
        self.context = context
        self.directory.mkdir(exist_ok=True)
        self.files = sorted(self.directory.glob('[0-9]*.json'))
        if [p.name for p in self.files] != [f'{i:08d}.json' for i in range(1, len(self.files)+1)]:
            raise ValueError('Optimizer journal has a missing or unexpected sequence number')
        self.position = 0
        self.replayed = 0

    def evaluate(self, candidate, callback):
        before = rng_state()
        if self.position < len(self.files):
            envelope = json.loads(self.files[self.position].read_text())
            entry = envelope['entry']
            if digest(entry) != envelope['sha256']:
                raise ValueError('Optimizer journal checksum mismatch')
            if entry['context'] != self.context:
                raise ValueError('Optimizer journal belongs to a different input context')
            if entry['candidate'] != candidate or digest(entry['rng_before']) != digest(before):
                raise ValueError('Optimizer replay diverged: candidate or random state mismatch')
            restore_rng(entry['rng_after'])
            self.replayed += 1
        else:
            try:
                result = np.asarray(callback(candidate), dtype=float)
                if result.ndim != 1 or not np.isfinite(result).all():
                    raise ValueError('Successful model response must be a finite one-dimensional array')
                entry = dict(candidate=candidate, result=result.tolist(), failure=None)
            except ModelEvaluationFailed as exc:
                entry = dict(candidate=candidate, result=None, failure=str(exc))
            entry.update(context=self.context, rng_before=before, rng_after=rng_state())
            path = self.directory/f'{self.position+1:08d}.json'
            atomic_json(path, dict(entry=entry, sha256=digest(entry)))
            self.files.append(path)
        self.position += 1
        if entry['failure'] is not None:
            raise ModelEvaluationFailed(entry['failure'])
        return np.asarray(entry['result'], dtype=float)
