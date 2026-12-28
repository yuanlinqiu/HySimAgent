#!/usr/bin/env python3
"""Compare the maintained MetSim source with a pristine upstream 2.4.4 snapshot."""

import argparse
import importlib.util
import json
import sys
from pathlib import Path


def load_reference(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline-dir', required=True, type=Path,
                        help='Parent directory of the unmodified metsim package')
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[3]
    sys.path.insert(0, str(root / 'scripts/metsim'))
    from metsim_runtime import load_metsim
    load_metsim()
    import numpy as np
    import metsim.disaggregate as candidate
    import metsim.physics as physics

    reference = load_reference(
        'reference_disaggregate', args.baseline_dir / 'metsim/disaggregate.py')
    reference_physics = load_reference(
        'reference_physics', args.baseline_dir / 'metsim/physics.py')
    rng = np.random.default_rng(20261015)
    day_of_year = np.r_[np.arange(1, 367), np.arange(1, 366)]
    cases = 0
    for lat in (-80., -55., 0., 55., 80.):
        geometry = physics.solar_geom(800., lat, .0065)
        original_geometry = reference_physics.solar_geom(800., lat, .0065)
        for actual, expected in zip(geometry, original_geometry):
            np.testing.assert_array_equal(actual, expected)
        geometry_before = geometry[0].copy()
        for step in (1, 30, 60, 180, 360):
            for utc in (False, True):
                for dtype in (np.float32, np.float64):
                    radiation = rng.uniform(0, 400, len(day_of_year)).astype(dtype)
                    radiation[0] = 0
                    daylength = geometry[1][day_of_year - 1].astype(dtype)
                    params = dict(time_step=str(step), method='mtclim',
                                  utc_offset=utc, lon=-100.3,
                                  tmax_daylength_fraction=.67)
                    inputs = (radiation, daylength, day_of_year, geometry[0], params)
                    np.testing.assert_array_equal(candidate.shortwave(*inputs),
                                                  reference.shortwave(*inputs))
                    inputs = (geometry[0], day_of_year - 1, geometry[1],
                              len(day_of_year), step, params)
                    np.testing.assert_array_equal(candidate.set_min_max_hour(*inputs),
                                                  reference.set_min_max_hour(*inputs))
                    cases += 1
        np.testing.assert_array_equal(geometry[0], geometry_before)
    # Preserve missing-value propagation and the passthrough daylight branch.
    radiation = np.array([0., np.nan, np.inf, 200.])
    params = dict(time_step='360', method='passthrough',
                  sw_averaging='daylight', utc_offset=False)
    with np.errstate(invalid='ignore'):
        inputs = (radiation, np.full(4, 43200.), np.array([1, 180, 365, 366]),
                  geometry[0], params)
        np.testing.assert_array_equal(candidate.shortwave(*inputs),
                                      reference.shortwave(*inputs))
    print(json.dumps(dict(status='passed', radiation_cases=cases + 1,
                          solar_geometry_cases=5, exact_array_equality=True,
                          candidate=str(candidate.__file__)), indent=2))


if __name__ == '__main__':
    main()
