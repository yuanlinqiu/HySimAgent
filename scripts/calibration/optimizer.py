"""Serial optimizer adapters backed by the shared model trial ledger."""
from __future__ import annotations

from collections import Counter
import random

import numpy as np
import spotpy
from spotpy.algorithms import _algorithm

from constraints import ConstraintViolation
from observations import kge_report
from recovery import EvaluationBudgetReached, EvaluationJournal, ModelEvaluationFailed
from storage import checkpoint_control


def load_cma():
    try:
        import cma
    except ImportError as exc:
        raise RuntimeError('CMA-ES requires pycma in the project calibration Conda environment') from exc
    return cma


class CalibrationSetup:
    def __init__(self, specs, observations, evaluate, max_evaluations, journal=None, constraints=None, workers=1):
        self.specs, self.observed, self.evaluate = specs, np.asarray(observations, float), evaluate
        self.maximum, self.calls = max_evaluations, 0
        self.workers = workers
        self.runner = getattr(evaluate, '__self__', None)
        if self.runner is not None and not hasattr(self.runner, 'model_calls'):
            self.runner = None
        self.constraints = constraints or getattr(self.runner, 'constraints', None)
        self.rejections = Counter()
        self.journal = (EvaluationJournal(journal, getattr(self.runner, 'context', None))
                        if journal is not None else None)
        if self.journal and self.runner is None:
            self.calls = len(self.journal.files)
        self.failures = 0

    def feasible(self, vector):
        if self.constraints is None:
            return True
        try:
            self.constraints.validate(self.constraints.candidate(vector))
            return True
        except ConstraintViolation as exc:
            self.rejections[exc.rule] += 1
            return False

    def candidate(self, vector):
        if len(vector) != len(self.specs):
            raise ValueError('Candidate length differs from specification')
        candidate = {p.name:p.value(value) for p, value in zip(self.specs, vector)}
        if self.constraints:
            # Evolution must already have rejected invalid proposals. Never silently
            # substitute a different vector here: the population must match its score.
            self.constraints.validate(candidate)
        return candidate

    def _response(self, candidate, call):
        try:
            return self.journal.evaluate(candidate, call) if self.journal else call(candidate)
        except ModelEvaluationFailed:
            self.failures += 1
            return np.full(self.observed.shape, np.nan)

    def simulation(self, vector):
        candidate = self.candidate(vector)

        def call(values):
            # A ModelRunner enforces its durable budget after checking its cache.
            if self.runner is None and self.calls >= self.maximum:
                raise EvaluationBudgetReached()
            self.calls += 1
            return self.evaluate(values)
        try:
            return self._response(candidate, call)
        finally:
            if self.runner is not None:
                checkpoint_control(self.runner.settings)

    def simulations(self, vectors):
        if len(vectors) > self.workers:
            raise ValueError('Optimizer submitted more candidates than its concurrent group limit')
        if self.workers == 1 or self.runner is None:
            return [self.simulation(vector) for vector in vectors]

        def replay_only(_):
            raise ValueError('Missing recorded response during optimizer replay')

        def deliver(result):
            if isinstance(result, ModelEvaluationFailed):
                raise result
            return result

        candidates = [self.candidate(vector) for vector in vectors]
        responses = []
        try:
            if self.journal:
                count = min(len(candidates), len(self.journal.files)-self.journal.position)
                responses.extend(self._response(candidate, replay_only) for candidate in candidates[:count])
            remaining = candidates[len(responses):]
            for candidate, result in zip(remaining, self.runner.evaluate_many(remaining)):
                responses.append(self._response(candidate, lambda _, result=result: deliver(result)))
            if len(responses) != len(candidates):
                raise EvaluationBudgetReached()
            return responses
        finally:
            checkpoint_control(self.runner.settings)

    def evaluation(self):
        return self.observed.copy()

    def objectivefunction(self, simulation, evaluation, params=None):
        if np.isnan(simulation).all():
            return float('inf')
        report = kge_report(evaluation, simulation)
        if report['status'] != 'scored':
            raise ValueError('Cannot supply an undefined KGE to the optimizer')
        return report['loss']

    @property
    def model_evaluations(self):
        return self.runner.model_calls if self.runner else self.calls

    def report(self, **outcome):
        if self.journal and self.journal.position != len(self.journal.files):
            raise ValueError('Optimizer stopped before replaying its complete journal')
        return dict(parallel='seq' if self.workers == 1 else 'local',
                    effective_candidate_workers=self.workers, objective='1-KGE_2009', direction='minimize',
                    model_evaluations=self.model_evaluations, penalized_proposals=self.failures,
                    replayed_proposals=self.journal.replayed if self.journal else 0,
                    constraint_rejections=dict(self.rejections), constraint_policy=(
                        self.constraints.policy.arno_shape if self.constraints else None),
                    convergence_assessed=False, **outcome)


class SpotSetup(CalibrationSetup):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.params = [spotpy.parameter.Uniform(p.name, p.lower, p.upper,
                       minbound=p.lower, maxbound=p.upper, optguess=(p.lower+p.upper)/2) for p in self.specs]

    def parameters(self):
        maximum = self.constraints.policy.max_draws if self.constraints else 1
        for _ in range(maximum):
            draw = spotpy.parameter.generate(self.params)
            if self.feasible(draw['random']):
                return draw
        raise ValueError(f'Unable to draw a feasible candidate after {maximum} attempts; rejections={dict(self.rejections)}')


class ConstrainedSCEUA(spotpy.algorithms.sceua):
    """SCE-UA with rejection sampling at every proposal boundary.

CCE reflection/contraction ordering follows SPOTPY 1.6.7 (MIT; Tobias Houska
    and Stijn Van Hoey; see LICENSE.spotpy). Population updates, objective, stopping and serial
execution remain inherited. Rejected points never receive a model score.
"""
    def cce_proposals(self, s, sf):
        nopt = s.shape[1]
        constant = np.invert(self.stochastic_parameters)
        worst, worst_loss = s[-1, :], sf[-1]
        centroid = np.mean(s[:-1, :], axis=0)

        def admissible(point):
            point[constant] = worst[constant]
            if np.any(point < self.bl) or np.any(point > self.bu) or not self.setup.feasible(point):
                return self._sampleinputmatrix(1, nopt)[0]
            return point

        new = admissible(centroid + (centroid-worst))
        loss, simulation = yield 1, new
        evaluated = 1
        if loss > worst_loss:
            new = admissible(worst + .5*(centroid-worst))
            loss, simulation = yield 2, new
            evaluated += 1
            if loss > worst_loss:
                new = self._sampleinputmatrix(1, nopt)[0]
                loss, simulation = yield 3, new
                evaluated += 1
        return new, loss, simulation, evaluated

    def _cceua(self, s, sf, discarded_runs):
        proposals = self.cce_proposals(s, sf)
        identifier, point = next(proposals)
        try:
            while True:
                _, _, simulation = _algorithm.simulate(self, (identifier, point))
                loss = self.postprocessing(identifier, point, simulation, save_run=False, block_print=True)
                identifier, point = proposals.send((loss, simulation))
        except StopIteration as stop:
            new, loss, simulation, evaluated = stop.value
        return new, loss, simulation, discarded_runs + evaluated


def sceua(setup, options, database):
    sampler = ConstrainedSCEUA(setup, dbname=str(database), dbformat='csv',
        save_sim=False, parallel='seq', random_state=options['seed'])
    if setup.workers > 1:
        from parallel_sceua import ParallelSCERepeater
        sampler.repeat = ParallelSCERepeater(sampler, setup.workers)
    stopped = 'sampler_finished'
    try:
        sampler.sample(options['max_evaluations'], ngs=options['complexes'], kstop=options['kstop'],
                       pcento=options['pcento'], peps=options['peps'])
    except EvaluationBudgetReached:
        stopped = 'model_evaluation_budget_reached'
        if hasattr(sampler, 'datawriter'):
            sampler.final_call()
    return setup.report(algorithm='sceua', stop_reason=stopped,
        recovery='deterministic_SCEUA_population_reconstruction_with_verified_numpy_and_python_RNG')


def cmaes(setup, options, initial):
    cma = load_cma()
    lower = np.array([spec.lower for spec in setup.specs])
    upper = np.array([spec.upper for spec in setup.specs])
    span = upper - lower
    mean = (np.array([initial[spec.name] for spec in setup.specs]) - lower) / span
    maximum_draws = setup.constraints.policy.max_draws if setup.constraints else 1

    # The journal verifies this same RNG stream at each model-response boundary.
    np.random.seed(options['seed'])
    random.seed(options['seed'])
    sampler = cma.CMAEvolutionStrategy(mean, options['sigma'], {
        'bounds': [0., 1.], 'popsize': options['population_size'],
        'seed': np.nan, 'CMA_mirrors': 0, 'verbose': -9, 'verb_log': 0,
    })
    stop_conditions = {}
    try:
        while not (stop_conditions := sampler.stop()):
            population, scores = [], []
            for offset in range(0, sampler.popsize, setup.workers):
                # A resumed runner already counts earlier model calls. Rebuild the
                # recorded population before applying the remaining-call limit.
                if (setup.model_evaluations >= setup.maximum and
                        (setup.journal is None or setup.journal.position == len(setup.journal.files))):
                    raise EvaluationBudgetReached()
                vectors = []
                for _ in range(min(setup.workers, sampler.popsize-offset)):
                    for _draw in range(maximum_draws):
                        point = sampler.ask(1)[0]
                        vector = np.clip(lower + span*point, lower, upper)
                        if setup.feasible(vector):
                            break
                    else:
                        raise ValueError(f'Unable to draw a feasible CMA-ES candidate after {maximum_draws} attempts; '
                                         f'rejections={dict(setup.rejections)}')
                    vectors.append(vector)
                    population.append(point)
                scores.extend(setup.objectivefunction(simulation, setup.observed)
                              for simulation in setup.simulations(vectors))
            sampler.tell(population, scores)
    except EvaluationBudgetReached:
        pass  # Earlier scores in a partial generation remain in the trial ledger.
    stopped = ('model_evaluation_budget_reached' if setup.model_evaluations >= options['max_evaluations']
               else 'sampler_finished')
    return setup.report(algorithm='cmaes', implementation=f'pycma {cma.__version__}', stop_reason=stopped,
        sampler_stop_conditions=sorted(stop_conditions), completed_generations=sampler.countiter,
        search_scope='initial_candidate_screening' if sampler.countiter == 0 else 'cmaes_search',
        recovery='deterministic_CMAES_population_reconstruction_with_verified_numpy_and_python_RNG')


OPTIMIZERS = {'cmaes': cmaes, 'sceua': sceua}
