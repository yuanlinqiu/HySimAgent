"""Daily discharge metrics on an already fixed, paired observation sample.

There is no model or optimizer dependency. PBIAS is explicitly positive for
overprediction; KGE uses the original 2009 standard-deviation-ratio definition.
"""
from __future__ import annotations


DEFAULT_METRICS = ('nse', 'kge_2009', 'pbias', 'rmse', 'mae', 'log_nse')
SUPPORTED_METRICS = DEFAULT_METRICS + ('volume_error_m3',)


def metric_names(metrics=None):
    selected = list(DEFAULT_METRICS if metrics is None else metrics)
    if (not selected or any(not isinstance(name, str) or name not in SUPPORTED_METRICS
                            for name in selected) or len(set(selected)) != len(selected)):
        raise ValueError('Select unique supported discharge metrics')
    return selected


def calculate_metrics(observed, simulated, metrics=None):
    """Return explicit unavailable results rather than replacing undefined scores."""
    import numpy as np

    names = metric_names(metrics)
    obs, sim = np.asarray(observed, float), np.asarray(simulated, float)
    if obs.shape != sim.shape or obs.ndim != 1:
        raise ValueError('Metrics require paired one-dimensional samples')
    if not np.isfinite(obs).all() or not np.isfinite(sim).all():
        raise ValueError('Metrics require finite samples; selected dates must not change')
    if np.any(obs < 0) or np.any(sim < 0):
        raise ValueError('Discharge must be nonnegative')

    def unavailable(reason):
        return dict(status='unavailable', value=None, reason=reason)

    def scored(value, **metadata):
        if not np.isfinite(value):
            return dict(unavailable('nonfinite_metric'), **metadata)
        return dict(status='scored', value=float(value), **metadata)

    result = {name: unavailable('no_valid_observations') for name in names}
    if not len(obs):
        return result
    error = sim - obs

    def nse(a, b):
        denominator = float(np.sum((a-a.mean())**2))
        if len(a) < 2 or denominator <= 0:
            return unavailable('constant_or_insufficient_observations')
        return scored(1-float(np.sum((b-a)**2))/denominator)

    for name in names:
        if name == 'nse':
            result[name] = nse(obs, sim)
        elif name == 'kge_2009':
            if len(obs) < 2 or obs.mean() <= 0 or obs.std() <= 0 or sim.std() <= 0:
                result[name] = unavailable('undefined_kge_moments')
            else:
                correlation = float(np.corrcoef(obs, sim)[0, 1])
                alpha, beta = float(sim.std()/obs.std()), float(sim.sum()/obs.sum())
                result[name] = scored(1-np.sqrt((correlation-1)**2+(alpha-1)**2+(beta-1)**2),
                                      correlation=correlation, alpha=alpha, beta=beta)
            result[name]['definition'] = 'KGE_2009'
        elif name == 'pbias':
            result[name] = (scored(100.*float(error.sum())/float(obs.sum()))
                            if obs.sum() > 0 else unavailable('zero_observed_volume'))
            result[name].update(units='%', sign='positive_is_overprediction',
                                definition='100 * sum(Q_sim - Q_obs) / sum(Q_obs)')
        elif name == 'rmse':
            result[name] = scored(np.sqrt(np.mean(error**2)), units='m3/s')
        elif name == 'mae':
            result[name] = scored(np.mean(np.abs(error)), units='m3/s')
        elif name == 'volume_error_m3':
            result[name] = scored(float(error.sum())*86400., units='m3',
                                  sign='positive_is_overprediction',
                                  definition='86400 * sum(Q_sim - Q_obs) on fixed valid daily pairs')
        elif name == 'log_nse':
            epsilon = float(obs.mean())*.01
            result[name] = (nse(np.log(obs+epsilon), np.log(sim+epsilon))
                            if epsilon > 0 else unavailable('zero_observed_mean'))
            result[name].update(epsilon_m3_s=epsilon,
                epsilon_rule='0.01 * mean_observed_flow_on_fixed_period_mask',
                transform='natural_log(Q + epsilon)')
    return result
