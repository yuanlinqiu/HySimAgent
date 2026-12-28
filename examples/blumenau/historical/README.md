# BLUMENAU calibration and validation

[Read the hydrological analysis](analysis-example.md) · [View daily simulated flow](simulated_flow.csv) · [Inspect the original scores](metrics.json)

This experiment used two years of warm-up (2001–2002), followed by calibration and independent validation. It predates the [60-day example](../README.md).

| Period | Daily pairs | KGE (2009) | NSE |
| --- | ---: | ---: | ---: |
| Calibration, 2003–2010 | 2,922 | 0.643 | 0.401 |
| Validation, 2011–2015 | 1,826 | 0.661 | 0.640 |

The model underestimated total flow in both periods. During validation the daily series correlated more strongly with observations, but its variability was lower than observed. The [analysis](analysis-example.md) examines these differences alongside the six [calibrated parameters](parameters.json).

The observations used to calculate these scores for BLUMENAU (3653352) came from **The Global Runoff Data Centre, 56068 Koblenz, Germany**. Obtain the original series from the [GRDC Data Portal](https://grdc.bafg.de/data/data_portal/) under its data sharing conditions. The daily file below contains simulated flow only.

## Inspect the evidence

- [Parameter context](parameter-context.json) records search bounds, zero-based layer indices, the fixed first-layer depth and initial soil moisture handling. Units follow the [VIC Image Driver definitions](https://vic.readthedocs.io/en/vic.5.0.0/Documentation/Drivers/Image/Params/). The original NetCDF fields lack unit attributes.
- [Simulated discharge](simulated_flow.csv) covers 5,478 days in 2001–2015, in m³/s. The observation column and period masks are excluded.
- [Run provenance](provenance.json) identifies the original 20-station experiment, the 10-station reporting subset and the original code revision `0c81fbf51bf6fcb388788b327c00d429d3d20259`. The experiment included 50 search evaluations and one independent full-period rerun.

## Reproduce the summary calculations

Run this command from the repository root to derive the [recorded calculations](metric-analysis.json) from the archived scores and parameter context.

```sh
python examples/blumenau/historical/analyze_metrics.py
```

The [script](analyze_metrics.py) uses the saved scores. It does not read observations, rescore discharge or fit the model. For a new experiment, see [full-period modeling](../FULL_MODELING.md) and the [dataset terms](../DATA.md#source-attribution-and-component-terms).
