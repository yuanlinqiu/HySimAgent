# BLUMENAU: interpreting the historical calibration and validation

The historical simulation captures part of the observed daily variation, but underestimates total discharge in both periods. Validation has stronger correlation and a slightly higher KGE, while its simulated daily variability is appreciably smaller than observed. The saved scores support those conclusions; they do not identify a unique parameter error or demonstrate reliable low-flow prediction. The near-boundary third-layer thickness is a reason to examine the existing search evidence, not a measured soil depth or a reason to change the model automatically.

## Evidence and scope

This report interprets existing BLUMENAU results, GRDC station **3653352**, execution Run `f276d7e4c31d4ac2a485474645c355d8`, from `formal20_cal_20261128`, subsequently selected into `formal10_cal_20261130`. The historical product commit is `0c81fbf51bf6fcb388788b327c00d429d3d20259`; this is distinct from the release candidate. The recorded setup uses a 0.1° grid, six-hour VIC calculations and daily routed flow. Warm-up is 2001–2002, calibration 2003–2010 and validation 2011–2015. Recorded sources include MERIT-Basins v01_bugfix1, MERIT Hydro v1.0.1 official UPA, DEM v1.0.3, VICGlobal v1.6d, MSWEP V280 and MSWX V100. Run identities, source hashes and periods are retained in [provenance.json](provenance.json).

The public example supplies historical scores and simulated flow, but no raw GRDC discharge or paired observation table. Accordingly, the calculations below reconstruct the supplied statistics; they are **not independent rescoring**. [analyze_metrics.py](analyze_metrics.py) reproduces [metric-analysis.json](metric-analysis.json) from [metrics.json](metrics.json) and [parameter-context.json](parameter-context.json), including input hashes. No simulation, preprocessing or calibration was run for this analysis. These results must not be presented as the performance of the separate 60-day cold-start deployment example.

## What the reported performance shows

| Quantity | Calibration, 2003–2010 | Validation, 2011–2015 |
| --- | ---: | ---: |
| Valid daily pairs | 2,922 | 1,826 |
| KGE, original 2009 definition | 0.6426 | 0.6608 |
| Correlation, r | 0.7130 | 0.8150 |
| Standard-deviation ratio, alpha | 0.9620 | 0.7674 |
| Mean-flow ratio, beta | 0.7904 | 0.8366 |
| NSE | 0.4013 | 0.6398 |
| log-NSE | -0.5612 | 0.2061 |
| Volume bias relative to observations | -20.96% | -16.34% |

Values and valid-day support come from [metrics.json](metrics.json). Positive volume bias means overprediction; here both signs are negative. The mean ratios therefore indicate simulated total discharge of about 79.04% and 83.66% of the corresponding observed totals on the fixed paired days. This establishes a historical flow-volume deficit relative to those observations, not a diagnosis of deficient precipitation or excessive evapotranspiration.

Calibration nearly reproduces the overall daily standard deviation, with alpha = 0.9620, despite its mean deficit and imperfect correlation. Validation has better correlation, but alpha = 0.7674 means its standard deviation is **23.26% smaller** than observed. This is attenuation of aggregate daily variability; it does not show that each flood peak is underestimated by that percentage. The higher validation KGE and NSE do not by themselves prove improved physical fidelity or generalization to other climates or basins: the evaluation periods and their discharge distributions differ.

For this original KGE variant:

```text
KGE = 1 - sqrt((r - 1)^2 + (alpha - 1)^2 + (beta - 1)^2)
alpha = standard_deviation(simulated) / standard_deviation(observed)
beta  = mean(simulated) / mean(observed)
```

The diagnostic script gives the following shares of the **squared distance from the ideal component vector**:

| Squared-distance component | Calibration share | Validation share |
| --- | ---: | ---: |
| Correlation | 64.47% | 29.74% |
| Variability ratio | 1.13% | 47.04% |
| Mean-flow ratio | 34.40% | 23.22% |

These are arithmetic descriptors of the reported KGE components, not causal contributions, parameter sensitivities or additive percentages of KGE itself. They identify association/shape as the largest calibration component departure and underdispersion as the largest validation component departure. Correlation alone cannot distinguish a timing error from other hydrograph-shape differences. See the repository's [metric definitions and diagnostic reasoning](../../../.agents/skills/hydrological-knowledge/references/topics/calibration-and-diagnostic-reasoning.md#decompose-a-score-into-observable-errors).

The historical log-NSE uses `ln(Q + epsilon)`, with epsilon equal to 1% of mean observed flow on each fixed period mask: **2.7334 m³/s** in calibration and **3.5179 m³/s** in validation. Negative calibration log-NSE means worse squared-error performance than the constant mean of the transformed observations for that period; validation log-NSE is positive but only 0.2061. The transform emphasizes relative errors at smaller flows, yet it still scores the full period and depends on epsilon. These scores do not isolate drought minima, flow-duration quantiles, recession rates, or dry-season bias. The package lacks the licensed observed series needed to verify those diagnoses; the simulated series alone cannot establish observed low-flow error.

## Parameter plausibility and coupling

The six fitted values were applied uniformly to **145 active cells**. Bounds below are the actual historical search bounds, not generic literature recommendations. The original parameter NetCDF lacks unit attributes; units and layer mappings were checked against the recorded VIC definitions and frozen calibration code in [parameter-context.json](parameter-context.json). The [VIC Image Driver parameter documentation](https://vic.readthedocs.io/en/vic.5.0.0/Documentation/Drivers/Image/Params/) provides the corresponding parameter definitions.

| Parameter | Fitted value | Historical bounds | Interpretation |
| --- | ---: | ---: | --- |
| infilt | 0.174607 | 0.001–0.4 | Dimensionless infiltration-capacity curve shape |
| Ds | 0.710548 | 0.001–1.0 | Fraction of the maximum rate at the ARNO nonlinear transition |
| Dsmax | 20.048895 mm/day | 0.01–30.0 mm/day | Potential maximum lower-layer baseflow rate per unit land area |
| Ws | 0.942197 | 0.01–0.99 | Relative lower-layer moisture threshold for the nonlinear ARNO branch |
| D2 | 0.557738 m | 0.05–1.0 m | Second soil-layer thickness, `depth[1]` |
| D3 | 0.505783 m | 0.5–2.5 m | Third soil-layer thickness, `depth[2]` |

All six values lie within their recorded intervals. D3 is only **0.005783 m (5.78 mm)** above its lower bound, or **0.289%** of the interval width above that bound. The first-layer thickness D1 was retained at 0.1 m, giving total represented thickness **1.163521 m**. D2 and D3 are individual layer thicknesses, not cumulative depths and not the similarly named NIJSSEN2001 baseflow coefficients. The accepted historical constraints also restrict feasible parameter combinations, including ARNO shape and soil/root-state legality; the table is not a claim that the entire Cartesian product of these bounds was admissible.

The joint setting combines a relatively wet nonlinear-onset fraction with a substantial linear-branch rate fraction. The product **Ds × Dsmax = 14.245694 mm/day** describes the **potential ARNO transition rate**. It is not an observed or simulated daily baseflow, a basin-average flux, or an outlet discharge. Actual release depends on evolving lower-layer moisture, available water and the model's other constraints; the public example does not include the state/flux records needed to establish how often that transition was reached. The conditional roles of [Ds](../../../.agents/skills/hydrological-knowledge/references/parameters/ds.md), [Dsmax](../../../.agents/skills/hydrological-knowledge/references/parameters/dsmax.md) and [Ws](../../../.agents/skills/hydrological-knowledge/references/parameters/ws.md) should therefore be interpreted together.

The six parameters can compensate for one another. Infiltration shape affects the division between rapid runoff and infiltration under comparable input, capacity and antecedent moisture. D2 and D3 change storage capacities and the conditions for interlayer drainage, root access and lower-store release. Changing thickness also changes the absolute water amount associated with a relative moisture threshold. The historical implementation scales initial water amount with changed layer thickness to preserve source volumetric moisture; it does not hold initial millimetres of water fixed. Subsequent ET, storage and runoff can all adjust. Thus a fixed-state increase in Dsmax does not establish the sign or size of its long-period outlet-volume effect. These are conditional mechanisms from the [infiltration](../../../.agents/skills/hydrological-knowledge/references/parameters/infilt.md) and [soil-layer](../../../.agents/skills/hydrological-knowledge/references/parameters/depth.md) references, not demonstrated causes of this run's bias.

A D3 value near its lower bound is compatible with a search preferring less lower-layer storage within the allowed domain, but it cannot establish the basin's true soil thickness, parameter identifiability, or that widening the bound would improve prediction. The existing experiment used **50 search evaluations and one independent full-period recomputation**. Successful recomputation verifies the selected result; that budget and a single best parameter set do not guarantee optimizer convergence, a global optimum or unique parameters. The candidate history is needed to distinguish repeated boundary preference from a sparsely explored search.

## Focused next checks

1. **Verify the comparison using separately authorized observations.** Obtain BLUMENAU discharge under GRDC's terms, confirm outlet identity, units, quality flags and physical daily intervals, then reproduce the two fixed-period masks and scores. This tests whether the supplied deficits survive independent reconstruction without publishing the raw observations. A date label alone does not establish a matching observation-day boundary.
2. **Audit the saved historical water balance before selecting a parameter correction.** On the land support contributing to the station, inspect precipitation, complete net atmospheric loss, generated surface runoff and baseflow, and endpoint storage changes. Use consistent areas, time intervals and units; avoid counting overlapping storage or ET components twice. A land residual of `P - E - R_surface - R_base - delta(S)` requires all relevant terms. Comparing generated runoff with outlet volume additionally needs routing memory and contribution weights. This would separate an accounting or support problem from evidence of a partitioning error; a closed simulated balance alone would not identify the cause of the observed deficit. These fields and endpoint states are not included in this small example, so no closure result is claimed. See [balance and observation support](../../../.agents/skills/hydrological-knowledge/references/topics/outputs-observations-and-balance.md#aggregation-and-dimensional-balance).
3. **Localize errors with matched licensed observations and existing model products.** Examine seasonal volume bias, flow-duration segments, recessions and event timing separately for calibration and validation. Compare generated and routed flow timing where saved outputs allow it. Persistent low-flow error paired with lower-layer moisture and baseflow evidence would constrain a different explanation from delayed routing or biased storm input. The current scalar metrics cannot choose among these explanations.
4. **Review the existing search before proposing another experiment.** Inspect objective improvement over the 50 evaluations, the frequency of near-boundary D3 candidates, feasible parameter combinations and alternative sets with similar scores. Combine that evidence with independent soil or flux constraints before proposing sensitivity tests or revised bounds. Any later recalibration or parameter change would need its own authorization and evaluation design; none was performed or implicitly recommended as an automatic fix here.
