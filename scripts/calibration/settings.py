"""Portable calibration settings and extensible VIC parameter definitions."""
from __future__ import annotations

import configparser
from dataclasses import dataclass, field
from datetime import date
import math
import os
from pathlib import Path
import re

DEFAULT_ALGORITHM = 'cmaes'
ALGORITHMS = {'cmaes': 'CMA-ES', 'sceua': 'SCE-UA'}


def candidate_parallelism(optimizer, threads, *, available_cpu_threads=None):
    """Use the same integer thread budget for plan previews and execution."""
    workers = optimizer.get('candidate_workers', 1)
    maximum = optimizer.get('max_total_cores')
    if (type(workers) is not int or workers < 1 or type(threads) is not int or threads < 1 or
            (maximum is not None and (type(maximum) is not int or maximum < 1))):
        raise ValueError('candidate_workers, model threads and max_total_cores must be positive integers')
    maximum = workers * threads if maximum is None else maximum
    usable = min(maximum, available_cpu_threads) if available_cpu_threads is not None else maximum
    effective = min(workers, usable // threads)
    if not effective:
        raise ValueError(f'One VIC candidate requires {threads} threads, but the CPU budget is {usable}')
    return dict(candidate_workers=workers, model_threads=threads, max_total_cores=maximum,
                available_cpu_threads=available_cpu_threads, effective_candidate_workers=effective)


def optimizer_options(section, dimensions):
    algorithm = section.get('algorithm', DEFAULT_ALGORITHM).strip().lower()
    if algorithm not in ALGORITHMS:
        raise ValueError('Supported optimizers: cmaes, sceua')
    options = dict(algorithm=algorithm, max_evaluations=section.getint('max_evaluations'),
                   seed=section.getint('seed', 42))
    options['candidate_workers'] = section.getint('candidate_workers', 1)
    if 'max_total_cores' in section:
        options['max_total_cores'] = section.getint('max_total_cores')
    candidate_parallelism(options, 1)
    if options['max_evaluations'] is None or options['max_evaluations'] < 1 or not 0 <= options['seed'] < 2**32:
        raise ValueError('Optimizer max_evaluations must be positive and seed must be a uint32')
    if algorithm == 'cmaes':
        options.update(sigma=section.getfloat('sigma', .2),
                       population_size=section.getint('population_size', 4 + int(3*math.log(dimensions))))
        if not 0 < options['sigma'] <= 1 or options['population_size'] < 4:
            raise ValueError('CMA-ES requires 0 < sigma <= 1 and population_size >= 4')
    else:
        options.update(complexes=section.getint('complexes', dimensions+1),
                       kstop=section.getint('kstop', 10), pcento=section.getfloat('pcento', .1),
                       peps=section.getfloat('peps', .001))
        if any(options[key] < 1 for key in ('complexes', 'kstop')):
            raise ValueError('SCE-UA complexes and kstop must be positive')
        if any(not math.isfinite(options[key]) or options[key] <= 0 for key in ('pcento', 'peps')):
            raise ValueError('SCE-UA convergence tolerances must be finite and positive')
    return options


def initial_population_size(optimizer, dimensions):
    if optimizer['algorithm'] == 'cmaes':
        return optimizer['population_size']
    return (2*dimensions+1)*optimizer['complexes']


def minimum_evaluations(optimizer, dimensions):
    # CMA-ES may evaluate only part of its first generation; SCE-UA still requires admission of its complete initial population.
    return 1 if optimizer['algorithm'] == 'cmaes' else initial_population_size(optimizer, dimensions)


@dataclass(frozen=True)
class Parameter:
    name: str
    variable: str
    lower: float
    upper: float
    layer: int | None = None
    mode: str = 'value'
    root_zone: int | None = None

    def validate(self):
        if not re.fullmatch(r'[A-Za-z][A-Za-z0-9_]*', self.name):
            raise ValueError(f'Invalid parameter name: {self.name}')
        if not self.variable or not all(math.isfinite(v) for v in (self.lower, self.upper)) or self.lower >= self.upper:
            raise ValueError(f'{self.name}: require finite lower < upper and a NetCDF variable')
        if self.layer is not None and self.layer < 0:
            raise ValueError(f'{self.name}: layer must be a zero-based nonnegative index')
        if self.mode not in ('value', 'scale'):
            raise ValueError(f'{self.name}: mode must be value or scale')
        vegetation = self.variable in ('LAI', 'rmin', 'root_depth')
        if vegetation != (self.mode == 'scale') or (vegetation and self.layer is not None):
            raise ValueError(f'{self.name}: vegetation requires mode=scale; soil parameters use mode=value')
        if self.mode == 'scale' and self.lower <= 0:
            raise ValueError(f'{self.name}: multiplier bounds must be positive')
        if self.root_zone is not None and (self.variable != 'root_depth' or self.root_zone < 0):
            raise ValueError(f'{self.name}: root_zone is a zero-based root_depth index, not a soil layer')
        if self.variable in ('infilt', 'Ds', 'Dsmax', 'Ws') and self.lower <= 0:
            raise ValueError(f'{self.name}: ARNO parameter lower bound must be positive')
        if self.variable == 'Ds' and self.upper > 1:
            raise ValueError('Ds must be at most one')
        if self.variable == 'Ws' and self.upper >= 1:
            raise ValueError('Ws must be below one')

    def value(self, value):
        value = float(value)
        if not math.isfinite(value) or not self.lower <= value <= self.upper:
            raise ValueError(f'{self.name}={value} outside [{self.lower}, {self.upper}]')
        return value


@dataclass(frozen=True)
class StorageLimits:
    max_local_mb: float = 2048
    max_log_mb: float = 64
    max_file_mb: float = 1024
    minimum_free_mb: float = 10240
    space_check_minimum_free_mb: float | None = None
    max_task_seconds: float = 86400
    check_interval_seconds: float = 1
    space_check_paths: tuple[Path, ...] = ()


@dataclass(frozen=True)
class ConstraintOptions:
    arno_shape: str = 'convex'
    max_draws: int = 10000


@dataclass(frozen=True)
class Settings:
    path: Path
    output_dir: Path
    simulation_config: Path
    grdc_check: Path | None
    station_id: str
    station_parameters: Path | None
    parameters: tuple[Parameter, ...]
    optimizer: dict
    preparation_manifest: Path | None = None
    archive_dir: Path | None = None
    storage_limits: StorageLimits = field(default_factory=StorageLimits)
    constraints: ConstraintOptions = field(default_factory=ConstraintOptions)
    observation_source: str = 'grdc'
    custom_station: Path | None = None
    observation_policy: dict | None = None


def observation_policy(section):
    """Keep calibration and validation dates separate, inclusive and explicit."""
    from observation_gate import minimum_valid_fraction

    result = {}
    for key in ('calibration_start', 'calibration_end', 'validation_start', 'validation_end'):
        raw = section.get(key, '').strip()
        if not raw and key.startswith('validation_'):
            result[key] = None
            continue
        if not re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}', raw):
            raise ValueError(f'observations.{key} must be an explicit YYYY-MM-DD date')
        date.fromisoformat(raw)
        result[key] = raw
    if (result['validation_start'] is None) != (result['validation_end'] is None):
        raise ValueError('Specify both validation_start and validation_end, or neither')
    for period in ('calibration', 'validation'):
        if result[period+'_start'] and result[period+'_end'] < result[period+'_start']:
            raise ValueError(f'{period} end precedes start')
    if result['validation_start'] and max(result['calibration_start'], result['validation_start']) <= min(result['calibration_end'], result['validation_end']):
        raise ValueError('Calibration and validation periods must be disjoint')
    result['minimum_valid_fraction'] = minimum_valid_fraction(section)
    start = min(result['calibration_start'], result['validation_start'] or result['calibration_start'])
    end = max(result['calibration_end'], result['validation_end'] or result['calibration_end'])
    if (date.fromisoformat(end)-date.fromisoformat(start)).days >= 73200:
        raise ValueError('Observation calendar must contain at most 73200 days')
    return result


def load_settings(path):
    path = Path(path).expanduser().resolve()
    cp = configparser.ConfigParser(interpolation=None)
    with path.open() as stream:
        cp.read_file(stream)
    if 'calibration' not in cp or 'optimizer' not in cp:
        raise ValueError('Configuration requires [calibration] and [optimizer]')
    allowed = {'calibration': {'output_dir', 'simulation_config', 'grdc_check', 'station_id', 'station_parameters', 'preparation_manifest',
                               'observation_source', 'custom_station'},
               'optimizer': {'algorithm', 'max_evaluations', 'seed', 'sigma', 'population_size',
                             'complexes', 'kstop', 'pcento', 'peps', 'candidate_workers', 'max_total_cores'},
               'constraints': {'arno_shape', 'max_draws'},
               'observations': {'calibration_start', 'calibration_end', 'validation_start',
                                'validation_end', 'minimum_valid_fraction'},
               'storage': {'archive_dir', 'max_local_mb', 'max_log_mb', 'max_file_mb',
                           'minimum_free_mb', 'space_check_minimum_free_mb', 'max_task_seconds',
                           'check_interval_seconds', 'space_check_paths'}}
    for section in cp.sections():
        keys = {'variable', 'lower', 'upper', 'layer', 'mode', 'root_zone', 'enabled'} if section.startswith('parameter:') else allowed.get(section)
        if keys is None or set(cp[section])-keys:
            raise ValueError(f'Unknown calibration section or option: {section}')
    def resolve(key, optional=False, section='calibration'):
        value = cp[section].get(key, '').strip()
        if not value:
            if optional:
                return None
            raise ValueError(f'Missing [{section}] {key}')
        expanded = os.path.expandvars(os.path.expanduser(value))
        if '$' in expanded:
            raise ValueError(f'Unresolved environment variable in {key}')
        p = Path(expanded)
        return (p if p.is_absolute() else path.parent/p).resolve()
    station = cp['calibration'].get('station_id', '').strip()
    source = cp['calibration'].get('observation_source', 'grdc').strip()
    if source not in ('grdc', 'custom_d8'):
        raise ValueError('observation_source must be grdc or managed custom_d8')
    if source == 'grdc' and (not station.isascii() or not station.isdigit()):
        raise ValueError('station_id must be an explicit numeric GRDC identifier')
    if source == 'custom_d8' and not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,172}', station):
        raise ValueError('Custom station_id must be an explicit simple identifier (up to 173 characters)')
    grdc_check = resolve('grdc_check', source != 'grdc')
    custom_station = resolve('custom_station', source != 'custom_d8')
    if source == 'custom_d8' and grdc_check is not None:
        raise ValueError('Custom calibration uses custom_station, not grdc_check')
    if source == 'grdc' and custom_station is not None:
        raise ValueError('GRDC calibration uses grdc_check, not custom_station')
    if source == 'custom_d8' and 'observations' not in cp:
        raise ValueError('Custom calibration requires explicit [observations] evaluation dates')
    if source == 'grdc' and 'observations' in cp:
        raise ValueError('GRDC observation dates come from the accepted grdc_check product')
    policy = observation_policy(cp['observations']) if source == 'custom_d8' else None
    parameters = []
    for section in cp.sections():
        if section.startswith('parameter:'):
            p = cp[section]
            parameter = Parameter(section.split(':', 1)[1], p.get('variable', section.split(':', 1)[1]),
                                  p.getfloat('lower'), p.getfloat('upper'), p.getint('layer', fallback=None),
                                  p.get('mode', 'value'), p.getint('root_zone', fallback=None))
            parameter.validate()
            if p.getboolean('enabled', True):
                parameters.append(parameter)
    if not parameters:
        raise ValueError('Specify at least one enabled parameter')
    for i, p in enumerate(parameters):
        for q in parameters[:i]:
            if p.variable == q.variable and (p.layer == q.layer) and (p.root_zone == q.root_zone or None in (p.root_zone, q.root_zone)):
                raise ValueError('Specify parameters with nonoverlapping NetCDF targets')
    depth_layers = {p.layer for p in parameters if p.variable == 'depth'}
    if any(p.variable == 'init_moist' and p.layer in depth_layers for p in parameters):
        raise ValueError('init_moist is derived from depth in calibrated layers; do not calibrate both')
    optimizer = optimizer_options(cp['optimizer'], len(parameters))
    archive = resolve('archive_dir', True, 'storage') if 'storage' in cp else None
    limits = StorageLimits()
    if 'storage' in cp:
        values = {key: cp['storage'].getfloat(key, getattr(limits, key))
                  for key in limits.__dataclass_fields__ if key != 'space_check_paths'}
        if any(v is not None and (not math.isfinite(v) or v <= 0) for v in values.values()):
            raise ValueError('Storage limits must be finite and positive')
        if values['max_log_mb'] > values['max_file_mb'] or values['max_file_mb'] > values['max_local_mb']:
            raise ValueError('Require max_log_mb <= max_file_mb <= max_local_mb')
        paths = []
        for raw in cp['storage'].get('space_check_paths', '').splitlines():
            if raw.strip():
                expanded = os.path.expandvars(os.path.expanduser(raw.strip()))
                if '$' in expanded or not Path(expanded).is_absolute():
                    raise ValueError('space_check_paths must be explicit absolute paths')
                paths.append(Path(expanded).resolve())
        limits = StorageLimits(**values, space_check_paths=tuple(paths))
    output = resolve('output_dir')
    constraints = ConstraintOptions()
    if 'constraints' in cp:
        constraints = ConstraintOptions(cp['constraints'].get('arno_shape', 'convex').lower(),
                                        cp['constraints'].getint('max_draws', 10000))
    if constraints.arno_shape not in ('convex', 'monotonic') or constraints.max_draws < 1:
        raise ValueError('Require constraints.arno_shape=convex|monotonic and max_draws >= 1')
    if archive and (archive.is_relative_to(output) or output.is_relative_to(archive)):
        raise ValueError('Archive and active output directories must be separate trees')
    return Settings(path, output, resolve('simulation_config'), grdc_check,
                    station, resolve('station_parameters', True), tuple(parameters), optimizer,
                    resolve('preparation_manifest', True), archive, limits, constraints, source, custom_station, policy)
