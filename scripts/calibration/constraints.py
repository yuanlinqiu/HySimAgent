"""Hard ARNO/soil constraints evaluated on the values VIC will actually read.

Native soil contracts follow VIC's vic_init.c and Image Driver documentation.
The ARNO shape and non-oscillating explicit drainage conditions are derived from
runoff.c; they are additional calibration policies, not native error messages.
They do not guarantee stability of the coupled soil-temperature calculation.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import asdict
from pathlib import Path
import sys

import numpy as np
from netCDF4 import Dataset

from settings import ConstraintOptions
from parameter_fields import VEGETATION, apply_fields, vegetation_tiles, validate_layout

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'workflow'))
from vic_residual_default import residual_default_warning, residual_moisture_default
sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'preprocessing/vic_parameter_prep/src'))
from vic_parameter_prep.image_fractions import mapped_root_sums
from vic_soil_state import clip_report, image_soil_options, soil_densities


class ConstraintViolation(ValueError):
    def __init__(self, rule, detail):
        self.rule = rule
        super().__init__(f'{rule}: {detail}')


SURFACE = ('infilt', 'Ds', 'Dsmax', 'Ws', 'c', 'dp')
LAYERS = ('depth', 'bulk_density', 'soil_density', 'resid_moist', 'Wpwp_FRACT',
          'Wcr_FRACT', 'init_moist', 'expt', 'Ksat', 'bubble', 'quartz')
ORGANIC = ('organic', 'soil_density_org', 'bulk_density_org', 'bulk_density_comb')


def global_options(text):
    """Mirror the relevant defaults and FROZEN_SOIL side effects in file order."""
    options = dict(BASEFLOW='ARNO', NLAYER=3, NODES=3, MODEL_STEPS_PER_DAY=4,
                   SNOW_STEPS_PER_DAY=4, RUNOFF_STEPS_PER_DAY=4, FROZEN_SOIL=False,
                   FULL_ENERGY=False, QUICK_FLUX=True, IMPLICIT=True, EXP_TRANS=True,
                   QUICK_SOLVE=False, NOFLUX=False, CLOSE_ENERGY=False,
                   ORGANIC_FRACT=False, BULK_DENSITY_COMB=False, LAI_SRC='FROM_VEGLIB')
    for line in text.splitlines():
        row = line.split('#', 1)[0].split()
        if not row or row[0].upper() not in options:
            continue
        key = row[0].upper()
        if len(row) != 2:
            raise ValueError(f'Expected one value for VIC option {key}')
        if isinstance(options[key], bool):
            if row[1].upper() not in ('TRUE', 'FALSE'):
                raise ValueError(f'{key} must be TRUE or FALSE')
            options[key] = row[1].upper() == 'TRUE'
        elif isinstance(options[key], int):
            options[key] = int(row[1])
        else:
            options[key] = row[1].upper()
        if key == 'FROZEN_SOIL':
            if options[key]:
                options['QUICK_FLUX'] = False
            else:
                options['IMPLICIT'] = options['EXP_TRANS'] = False
    model, snow, runoff = (options[k] for k in ('MODEL_STEPS_PER_DAY', 'SNOW_STEPS_PER_DAY', 'RUNOFF_STEPS_PER_DAY'))
    if model < 1 or snow < 1 or runoff < model or runoff % model or (model > 1 and snow != model):
        raise ValueError('VIC time steps require positive model/snow steps, matching subdaily snow steps, and runoff steps divisible by model steps')
    if options['BASEFLOW'] != 'ARNO' or options['NLAYER'] < 3:
        raise ValueError('Calibration constraints require BASEFLOW ARNO and at least three soil layers')
    if not 3 <= options['NODES'] <= 50:
        raise ValueError('VIC thermal NODES must be between 3 and 50')
    if options['QUICK_FLUX'] and (options['IMPLICIT'] or options['EXP_TRANS']):
        raise ValueError('QUICK_FLUX conflicts with IMPLICIT or EXP_TRANS')
    if not options['QUICK_FLUX'] and not (options['FULL_ENERGY'] or options['FROZEN_SOIL']):
        raise ValueError('QUICK_FLUX=FALSE requires FULL_ENERGY or FROZEN_SOIL')
    if options['QUICK_SOLVE'] and not options['QUICK_FLUX'] and (options['NOFLUX'] or options['EXP_TRANS']):
        raise ValueError('QUICK_SOLVE conflicts with NOFLUX or EXP_TRANS')
    if options['CLOSE_ENERGY'] and not options['FULL_ENERGY']:
        raise ValueError('CLOSE_ENERGY requires FULL_ENERGY')
    return options


class ParameterConstraints:
    def __init__(self, specs, fields, options, policy=None, dtypes=None, vegetation=None,
                 *, native_warnings=None, coordinates=None):
        self.specs = tuple(specs)
        self.fields = {k: np.asarray(v, dtype=float) for k, v in fields.items()}
        self.options, self.policy = options, policy or ConstraintOptions()
        self.dtypes = dtypes or {}
        self.vegetation = vegetation
        self.native_warnings = list(native_warnings or ())
        self.coordinates = coordinates
        source_bulk, source_soil = soil_densities(self.fields, options)
        with np.errstate(divide='ignore', invalid='ignore'):
            self.source_porosity = 1-source_bulk/source_soil
        self.source_capacity = self.fields['depth']*self.source_porosity*1000.
        self.source_clip_layers = np.zeros(self.source_capacity.shape[0], dtype=bool)
        if options.get('COLD_START'):
            if options.get('AUDITED_IMAGE_DRIVER'):
                self.source_clip_layers[:] = True
            elif options.get('IMAGE_DRIVER'):
                # Let Image initialize inherited third-layer water even without a release tag.
                self.source_clip_layers[2:3] = True
        self.changed = {p.variable for p in specs}
        for p in specs:
            p.validate()
            if p.variable not in self.fields:
                raise ValueError(f'{p.name}: no audited constraints for variable {p.variable}')
            if p.variable in VEGETATION:
                if vegetation is None or not vegetation.any():
                    raise ValueError(f'{p.name}: no active vegetation tiles to calibrate')
                if p.variable == 'LAI' and options['LAI_SRC'] not in ('FROM_VEGPARAM', 'FROM_VEGLIB'):
                    raise ValueError('LAI multiplier requires LAI_SRC FROM_VEGPARAM or FROM_VEGLIB; forcing LAI overrides parameters')
                continue
            expected_layer = self.fields[p.variable].ndim == 2
            if expected_layer != (p.layer is not None) or (expected_layer and p.layer >= options['NLAYER']):
                raise ValueError(f'{p.name}: layer must address an active soil layer')
        if 'depth' in self.changed and np.any(self.fields['depth'] <= 0):
            raise ValueError('Source depth must be positive to preserve initial volumetric moisture')
        self.validate({}, fixed_only=True)

    @classmethod
    def from_case(cls, case, specs, policy=None):
        template = Path(case['vic']['global_template']).read_text()
        options = global_options(template)
        options.update(image_soil_options(template, case['vic'].get('binary')))
        native_warnings = []
        with Dataset(case['vic']['domain']) as d:
            active = np.asarray(d['mask'][:]) > 0
            coordinates = None
            if 'lat' in d.variables and 'lon' in d.variables:
                row, col = np.nonzero(active)
                coordinates = (np.asarray(d['lat'][:])[row], np.asarray(d['lon'][:])[col])
        if not active.any():
            raise ValueError('Constraint domain has no active cells')
        fields, dtypes = {}, {}
        needed = list(SURFACE + LAYERS)
        if options['ORGANIC_FRACT']:
            needed += ['organic', 'soil_density_org']
            if not options['BULK_DENSITY_COMB']:
                needed += ['bulk_density_org']
        if options['BULK_DENSITY_COMB']:
            needed += ['bulk_density_comb']
        vegetation = None
        with Dataset(case['vic']['parameters']) as d:
            if not np.array_equal(np.asarray(d['run_cell'][:]) > 0, active):
                raise ValueError('Constraint mask differs from VIC run_cell')
            for name in needed:
                v = d[name]
                if v.dimensions[-2:] != ('lat', 'lon') or v.shape[-2:] != active.shape:
                    raise ValueError(f'Unexpected constraint field dimensions: {name}')
                a = v[:][..., active]
                if a.ndim != (1 if name in SURFACE else 2):
                    raise ValueError(f'Unexpected constraint field rank: {name}')
                if a.ndim == 2:
                    if a.shape[0] < options['NLAYER']:
                        raise ValueError(f'{name} has fewer layers than NLAYER')
                    a = a[:options['NLAYER']]
                if name == 'resid_moist' and options['AUDITED_IMAGE_DRIVER']:
                    raw = np.ma.getdata(a)
                    missing = raw == -99999.0
                    if missing.any():
                        default = residual_moisture_default(options)
                        # Preserve the source NetCDF and reject every other active fill value.
                        a = np.ma.array(np.where(missing, default, raw),
                                        mask=np.ma.getmaskarray(a) & ~missing)
                        native_warnings.append(residual_default_warning(options, default, missing.sum()))
                if np.ma.getmaskarray(a).any() or not np.isfinite(a).all():
                    raise ValueError(f'Missing or nonfinite active constraint field: {name}')
                fields[name], dtypes[name] = np.asarray(a, float), v.dtype
            vegetation_names = {p.variable for p in specs} & set(VEGETATION)
            if any(p.variable == 'depth' for p in specs) and 'Cv' in d.variables:
                vegetation_names.add('root_depth')
            if vegetation_names:
                vegetation = vegetation_tiles(d, active)
                # Root fractions remain fixed; VIC maps root zones to candidate soil layers.
                if 'root_depth' in vegetation_names:
                    vegetation_names.add('root_fract')
                for name in vegetation_names:
                    v = d[name]
                    a = np.ma.asarray(v[:][..., active])
                    tile_mask = np.broadcast_to(vegetation if a.ndim == 2 else vegetation[:, None, :], a.shape)
                    if np.any(np.ma.getmaskarray(a)[tile_mask]) or not np.isfinite(a[tile_mask]).all():
                        raise ValueError(f'Missing or nonfinite values on active vegetation tiles: {name}')
                    fields[name] = np.where(tile_mask, np.asarray(a), 0.)
                    dtypes[name] = v.dtype
            if 'root_fract' in fields and options['AUDITED_IMAGE_DRIVER']:
                sums = fields['root_fract'].sum(axis=1)[vegetation]
                adjusted = np.abs(sums - 1.) > 1e-6
                if adjusted.any():
                    native_warnings.append({'rule': 'image_root_fraction_roundoff',
                                            'profiles': int(adjusted.sum()),
                                            'max_sum_error': float(np.max(np.abs(sums - 1.)))})
            for spec in specs:
                if spec.variable in fields:
                    validate_layout(d, spec, active)
        return cls(specs, fields, options, policy, dtypes, vegetation,
                   native_warnings=native_warnings, coordinates=coordinates)

    def candidate(self, vector):
        if len(vector) != len(self.specs):
            raise ConstraintViolation('parameter_bounds', 'Candidate length differs from specification')
        try:
            return {p.name: p.value(value) for p, value in zip(self.specs, vector)}
        except ValueError as exc:
            raise ConstraintViolation('parameter_bounds', str(exc)) from exc

    def validate(self, values, *, fixed_only=False):
        if not fixed_only and set(values) != {p.name for p in self.specs}:
            raise ConstraintViolation('parameter_names', 'Supply exactly the configured parameter names')
        # The same storage-precision transformation is used by the NetCDF writer.
        f = self.fields if fixed_only else apply_fields(self.fields, self.specs, values, self.dtypes, self.vegetation)

        def require(rule, condition, dependencies, detail):
            if fixed_only and self.changed.intersection(dependencies):
                return
            if not np.all(condition):
                index = np.argwhere(~np.asarray(condition, dtype=bool))[0].tolist()
                raise ConstraintViolation(rule, f'{detail}; first failing layer/active-cell index {index}')

        for name in f:
            require('finite', np.isfinite(f[name]), (name,), f'{name} must be finite')
        for name in ('LAI', 'rmin', 'root_depth'):
            if name in f:
                require('vegetation_nonnegative', f[name] >= 0, (name,), f'{name} >= 0 on vegetated tiles')
        if 'root_depth' in f:
            mask = self.vegetation
            require('root_profile', (f['root_depth'].sum(axis=1)[mask] > 0), ('root_depth',), 'Root profile must have positive total thickness')
            require('root_profile', (f['root_fract'] >= 0) & (f['root_fract'] <= 1), (), 'Root fractions must be within [0,1]')
            audited = self.options.get('AUDITED_IMAGE_DRIVER', False)
            tolerance = 1e-4 if audited else 1e-6
            require('root_profile', np.isclose(f['root_fract'].sum(axis=1)[mask], 1., atol=tolerance, rtol=0),
                    (), 'Input root fractions exceed the verified tolerance on vegetated tiles')
            if audited:
                tile, cell = np.nonzero(mask)
                mapped = mapped_root_sums(f['root_fract'][tile, :, cell],
                                          f['root_depth'][tile, :, cell], f['depth'][:, cell].T)
                require('root_profile', np.isclose(mapped, 1., atol=1e-4, rtol=0),
                        ('root_depth', 'depth'), 'VIC soil-layer root fractions exceed the native tolerance')
            require('root_profile', (f['root_depth'] > 0) | (f['root_fract'] == 0), ('root_depth',), 'A zone containing roots must have positive thickness')
        for name in ('infilt', 'bubble', 'dp'):
            require('positive', f[name] > 0, (name,), f'{name} > 0')
        require('baseflow_nonnegative', f['Dsmax'] >= 0, ('Dsmax',), 'Dsmax >= 0')
        require('arno_fraction', (f['Ds'] > 0) & (f['Ds'] <= 1) & (f['Ws'] > 0) & (f['Ws'] < 1),
                ('Ds', 'Ws'), '0 < Ds <= 1 and 0 < Ws < 1')
        require('arno_exponent', f['c'] >= 1, ('c',), 'c >= 1 for the audited ARNO shape and drainage policy')
        require('soil_exponent', f['expt'] > 3, ('expt',), 'expt > 3')
        require('soil_conductivity', f['Ksat'] >= 0, ('Ksat',), 'Ksat >= 0')
        require('quartz_fraction', (f['quartz'] >= 0) & (f['quartz'] <= 1), ('quartz',), '0 <= quartz <= 1')
        require('layer_thickness', f['depth'] >= .001, ('depth',), 'Each soil layer must be at least 0.001 m')
        require('layer_order', f['depth'][0] <= f['depth'][1], ('depth',), 'depth[0] <= depth[1]')
        density_deps = {'bulk_density', 'soil_density'}
        bulk, soil = f['bulk_density'], f['soil_density']
        require('mineral_density', (bulk > 0) & (soil > bulk), density_deps, '0 < bulk_density < soil_density')
        if self.options['ORGANIC_FRACT']:
            organic = f['organic']
            require('organic_fraction', (organic >= 0) & (organic <= 1), ('organic',), '0 <= organic <= 1')
            require('organic_density', f['soil_density_org'] > 0, ('soil_density_org',), 'soil_density_org > 0')
            density_deps.update(('organic', 'soil_density_org'))
            if not self.options['BULK_DENSITY_COMB']:
                require('organic_density', (f['bulk_density_org'] > 0) & (f['bulk_density_org'] < f['soil_density_org']),
                        ('bulk_density_org', 'soil_density_org'), '0 < bulk_density_org < soil_density_org')
                density_deps.add('bulk_density_org')
        if self.options['BULK_DENSITY_COMB']:
            density_deps.add('bulk_density_comb')
        bulk, soil = soil_densities(f, self.options)
        require('effective_density', (bulk > 0) & (soil > bulk), density_deps, 'Effective bulk density must be below particle density')
        # Invalid fixed inputs are rejected above; safe divisions also handle rejected proposals.
        with np.errstate(divide='ignore', invalid='ignore', over='ignore'):
            porosity = 1-bulk/soil
            moisture_deps = density_deps | {'resid_moist', 'Wpwp_FRACT', 'Wcr_FRACT'}
            require('soil_moisture_order', (f['resid_moist'] >= 0) & (f['resid_moist'] < porosity)
                    & (f['resid_moist']/porosity <= f['Wpwp_FRACT'])
                    & (f['Wpwp_FRACT'] <= f['Wcr_FRACT']) & (f['Wcr_FRACT'] <= 1),
                    moisture_deps, '0 <= resid_moist/porosity <= Wpwp_FRACT <= Wcr_FRACT <= 1; resid_moist < porosity')
            capacity = f['depth']*porosity*1000.
            residual = f['resid_moist']*(f['depth']*1000.)
            # A depth-only change preserves inherited volumetric water at file precision.
            inherited_clip = (self.source_clip_layers[:, None] & (self.source_capacity > 0)
                              & (self.fields['init_moist'] > self.source_capacity)
                              & (porosity >= self.source_porosity))
            if not fixed_only:
                for spec in self.specs:
                    if spec.variable == 'init_moist':
                        inherited_clip[spec.layer] = False
            moisture_ok = (f['init_moist'] >= residual) & ((f['init_moist'] <= capacity) | inherited_clip)
            require('initial_moisture', moisture_ok, density_deps | {'resid_moist', 'init_moist'},
                    'Initial water below residual or oversaturated without an applicable source cold-start default')
            bound = f['Ws'] if self.policy.arno_shape == 'convex' else f['c']*f['Ws']/(f['c']-1+f['Ws'])
            require('arno_shape', f['Ds'] <= bound, ('Ds', 'Ws', 'c'),
                    'Ds <= Ws' if self.policy.arno_shape == 'convex' else 'Ds <= c*Ws/(c-1+Ws)')
            a = f['Ds']/f['Ws']
            slope = np.maximum(a, a+f['c']*(1-a)/(1-f['Ws']))
            drainage_number = f['Dsmax']*slope/(self.options['RUNOFF_STEPS_PER_DAY']*(capacity[-1]-residual[-1]))
            require('arno_drainage_step', drainage_number <= 1, density_deps | {'Ds', 'Ws', 'c', 'Dsmax', 'depth', 'resid_moist'},
                    'Dsmax * max_ARNO_slope <= runoff_steps_per_day * bottom_available_storage_mm')
        if self.options['FULL_ENERGY'] or self.options['FROZEN_SOIL']:
            require('thermal_depth', f['dp'] >= f['depth'].sum(axis=0), ('dp', 'depth'), 'Thermal damping depth must cover the soil column')
        if self.options['QUICK_FLUX']:
            require('thermal_spacing', f['dp'] > 1.5*f['depth'][0], ('dp', 'depth'), 'QUICK_FLUX requires dp > 1.5*depth[0]')
        elif self.options['EXP_TRANS']:
            require('thermal_spacing', self.options['NODES'] >= 5*np.log(f['dp']+1)+1,
                    ('dp',), 'EXP_TRANS requires NODES >= 5*ln(dp+1)+1')
        else:
            require('thermal_spacing', f['dp'] > 2.5*f['depth'][0], ('dp', 'depth'), 'Linear thermal spacing requires dp > 2.5*depth[0]')
        return values

    def initial_water_warning(self, values=None):
        if not self.source_clip_layers.any():
            return None
        if values is None:
            fields, capacity = self.fields, self.source_capacity
        else:
            fields = apply_fields(self.fields, self.specs, values, self.dtypes, self.vegetation)
            bulk, soil = soil_densities(fields, self.options)
            capacity = fields['depth'] * (1-bulk/soil) * 1000.
        return clip_report(fields['init_moist'], capacity, self.coordinates, layers=self.source_clip_layers)

    def report(self):
        """Find a feasible witness using a private RNG, never changing optimizer RNG."""
        rng = np.random.default_rng(0)
        rejected = Counter()
        for attempt in range(self.policy.max_draws):
            vector = [(p.lower+p.upper)/2 if attempt == 0 else rng.uniform(p.lower, p.upper) for p in self.specs]
            candidate = self.candidate(vector)
            try:
                self.validate(candidate)
                warning = self.initial_water_warning()
                return dict(native_warnings=self.native_warnings + ([warning] if warning else []),
                            policy=asdict(self.policy), schema_version=3, generation='reject_and_redraw_from_original_distributions',
                            active_cells=int(self.fields['Ds'].size), options=self.options,
                            feasible_witness=candidate, witness_rejections=dict(rejected),
                            rules=['arno_shape', 'arno_drainage_step', 'soil_moisture_order', 'initial_moisture',
                                   'layer_order', 'layer_thickness', 'effective_density', 'thermal_depth', 'thermal_spacing',
                                   'finite', 'positive', 'arno_fraction', 'arno_exponent', 'soil_exponent', 'soil_conductivity', 'quartz_fraction']
                                   + (['vegetation_nonnegative', 'root_profile'] if self.vegetation is not None else []),
                            initial_moisture_policy='preserve_source_volumetric_moisture_in_calibrated_depth_layers',
                            thermal_runtime_stability_guaranteed=False)
            except ConstraintViolation as exc:
                rejected[exc.rule] += 1
        raise ValueError(f'No feasible candidate found in {self.policy.max_draws} draws; check bounds and fixed inputs: {dict(rejected)}')
