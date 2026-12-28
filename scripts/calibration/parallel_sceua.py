"""Schedule independent SCE-UA model calls through the shared candidate runner.

Complex partitioning and simplex selection follow SPOTPY 1.6.7 (MIT; Tobias
Houska and Stijn Van Hoey, see LICENSE.spotpy). SPOTPY owns population shuffling,
stopping and database output. All sampling and scoring stay in the coordinator.
"""
from itertools import batched

import numpy as np


def _simplex_indices(complex_size, simplex_size):
    """Select a simplex using SPOTPY's rank-weighted sampling."""
    indices = np.zeros(simplex_size, dtype=int)
    indices[0] = 1
    for slot in range(1, simplex_size):
        for _ in range(1000):
            position = int(np.floor(complex_size + .5 - np.sqrt(
                (complex_size + .5)**2 - complex_size*(complex_size+1)*np.random.random())))
            if position not in indices[:slot]:
                break
        indices[slot] = position
    return np.sort(indices)


class ParallelSCERepeater:
    """SPOTPY repeater for initial sampling and independent complex evolution."""

    def __init__(self, sampler, workers):
        self.sampler = sampler
        self.workers = workers
        self.phase = None

    def start(self):
        pass

    def terminate(self):
        pass

    def setphase(self, phase):
        self.phase = phase

    def __call__(self, jobs):
        return self._evolution(jobs) if self.phase else self._initial_population(jobs)

    def _initial_population(self, jobs):
        for batch in batched(jobs, self.workers):
            simulations = self.sampler.setup.simulations([point for _, point in batch])
            for (identifier, point), simulation in zip(batch, simulations, strict=True):
                yield identifier, point, simulation

    def _evolve_complex(self, job):
        index, population, scores, _, _, options = job
        complex_size, _, complex_count, steps, simplex_size, _, _, _, discarded = options
        ranks = np.arange(complex_size, dtype=int)
        members = ranks*complex_count + index
        points = population[members, :]
        losses = scores[members]
        accepted_points, accepted_losses, accepted_simulations = [], [], []
        for _ in range(steps):
            simplex = _simplex_indices(complex_size, simplex_size)
            point, loss, simulation, evaluations = yield from self.sampler.cce_proposals(
                points[simplex], losses[simplex])
            discarded += evaluations
            accepted_points.append(point)
            accepted_losses.append(loss)
            accepted_simulations.append(simulation)
            points[simplex[-1]], losses[simplex[-1]] = point, loss
            order = np.argsort(losses)
            points, losses = points[order], losses[order]
        return (index, accepted_losses, accepted_points, accepted_simulations,
                points, losses, ranks, members, discarded)

    def _evolution(self, jobs):
        sampler = self.sampler
        complexes = [self._evolve_complex(job) for job in jobs]
        pending = [(complex_, *next(complex_)) for complex_ in complexes]
        completed = {}
        next_result = 0
        while pending:
            following = []
            for batch in batched(pending, self.workers):
                simulations = sampler.setup.simulations([point for _, _, point in batch])
                for (complex_, identifier, point), simulation in zip(batch, simulations, strict=True):
                    loss = sampler.postprocessing(
                        identifier, point, simulation, save_run=False, block_print=True)
                    try:
                        following.append((complex_, *complex_.send((loss, simulation))))
                    except StopIteration as finished:
                        completed[finished.value[0]] = finished.value
                while next_result in completed:
                    yield completed.pop(next_result)
                    next_result += 1
            pending = following
