# Results analysis and observation evaluation

Managed simulations generate hydrographs, spatial means of VIC variables and descriptive statistics. An explicit evaluation JSON adds observation-based metrics for the registered station, outlet and periods. This is postprocessing of model outputs; it does not change model parameters or rerun the model.

`hydro_metrics.py` supplies shared metric calculations. `flow_evaluation.py` parses observations, matches dates and writes reports. Calibration uses the same definitions, while independent acceptance recomputes metrics separately.

## Entry and evaluation configuration

Copy [evaluation.example.json](../config/analysis/evaluation.example.json), fill actual station/observation/date values, and register its path in `analysis.evaluation_config` (or `request.analysis.evaluation_config` for input preparation). Paths in a task request are relative to that request; `request.analysis` in an input-preparation configuration is relative to that input-preparation JSON. The observation path is relative to the evaluation JSON.

For a `simulate` task with `purpose=evaluation`, scoring periods must lie inside `time_policy.evaluation` and exclude warmup. Evaluation tasks require at least a complete calendar year of warmup. The purpose alone exports model results; it does not automatically select or bind observations. Current Web/native creation paths expose engineering simulations and calibration; evaluation configurations on existing runs remain readable.

Schema version 1 rejects unknown fields, duplicate JSON keys and non-finite numbers.

| Field | Contract |
| --- | --- |
| `station.id` | Explicit string; use the actual digit-only GRDC identifier for a GRDC station |
| `station.outlet` | Must match the routed output exactly |
| `station.source` | Explicit `custom` or `grdc`; never inferred from a filename |
| `station.observations` | Explicit path; optional `station.sha256` binds the file |
| `station.format` | `csv_ymd`, `csv_date`, or `grdc_daily` for a GRDC source |
| `station.units` | Daily discharge in `m3/s`; depth or daily volume is not accepted |
| `station.day_timezone` | `UTC` or `unknown`; `Etc/UTC`, `Etc/GMT` and `GMT` normalize to UTC |
| `periods` | At least one inclusive period; periods must not overlap and must be within the simulation |
| `metrics` | Default six metrics below, or an explicit nonempty list without duplicates |
| `minimum_valid_fraction` | Between 0 and 1; default 0.6 |
| `warmup` | Null or explicit start/end within the simulation; it ends before every scoring period |

A period name is at most 64 characters, starts with a letter and contains only letters, digits, underscores or hyphens. Names do not change model parameters.

## Outlet and observation identity

| Routing target | Output identity |
| --- | --- |
| MERIT parent outlet | `merit<COMID>_OUTLET`; binding observations manually does not independently validate station location |
| GRDC station | `GRDC_<station_id>_OUTLET`, with the exact GRDC identifier |
| Custom station | `CUSTOM_<station_id>_OUTLET` |
| Accepted Web D8 station | `<station.id>_OUTLET`; no `CUSTOM_` prefix is added |

For the accepted Web route, use the station ID returned by extraction. A GRDC observation binding must retain its GRDC identity; otherwise register an exact custom identity. Station discharge cannot be replaced with the MERIT parent-outlet discharge, even though VIC runs on the full parent grid.

The supported CSV layouts are:

```csv
year,month,day,discharge_m3_s
2000,1,1,12.5
2000,1,2,
2000,1,3,0
```

```csv
date,discharge_m3_s
2000-01-01,12.5
2000-01-02,
2000-01-03,0
```

Dates must be valid and unique. Finite nonnegative values are valid, including zero. Blank values and absent dates are missing observations; they are never filled with zero or interpolated. The GRDC daily parser reads the original daily `Value` column, not monthly or computed columns.

When timezone is `unknown`, matching uses the original dates and reports `day_boundary_status=unverified`. This does not establish UTC alignment. A known non-UTC daily boundary is rejected; do not relabel it UTC to bypass the check.

## Fixed masks and metrics

Each period has a fixed observation mask. Coverage uses all calendar days in that period, including leap days and missing dates, as its denominator. Simulation output must cover the complete simulation period with finite nonnegative values; invalid simulated days cannot be dropped to improve a score.

| Metric | Definition |
| --- | --- |
| `nse` | `1 - sum((Qsim-Qobs)^2) / sum((Qobs-mean(Qobs))^2)` |
| `kge_2009` | `1-sqrt((r-1)^2+(alpha-1)^2+(beta-1)^2)`, using correlation `r`, standard-deviation ratio `alpha`, and mean ratio `beta` |
| `pbias` (%) | `100 * sum(Qsim-Qobs) / sum(Qobs)`; positive means overestimation |
| `rmse` | Root mean square error on valid pairs |
| `mae` | Mean absolute error on valid pairs |
| `log_nse` | NSE of `ln(Q + epsilon)`, with `epsilon = 0.01 * mean(Qobs)` for the fixed period sample |
| `volume_error_m3` (optional) | `86400 * sum(Qsim-Qobs)` on valid daily pairs; positive means overestimation |

The first six are the default set. KGE uses the 2009 definition, not a later variant. The report records log-NSE's epsilon. Insufficient observation coverage yields a null metric with reason `insufficient_observation_coverage`, while retaining paired data. No observations, constant observations, zero observed volume and undefined correlation have distinct reasons. Some metrics may remain defined while KGE is undefined; undefined values are never replaced with zero.

A zero coverage threshold allows scores on the available pairs; it does not establish adequate coverage. The best-parameter full rerun uses that threshold to retain existing validation-period reporting semantics. Calibration admission still uses its own threshold, and validation data never choose parameters.

## Outputs and provenance

```text
<analysis directory>/
├── report.json
└── evaluation/
    ├── metrics.json
    ├── metrics.csv
    ├── paired_daily.csv
    ├── <period>_hydrograph.{png,pdf,svg}
    ├── <period>_scatter.{png,pdf,svg}
    └── <period>_fdc.{png,pdf,svg}
```

Open the `report.json` referenced by the managed simulation's `status.json.report`. Plot exports include PNG, PDF and SVG. `report.json`'s evaluation block matches `metrics.json`. Schema version 1 records station identity, units, time alignment, period dates, valid-day counts, coverage, scoring-mask SHA-256, metric status/value/reason/components and epsilon. Provenance includes the evaluation configuration, observation hashes, parser, flow-output hashes and resolved absolute paths.

`paired_daily.csv` retains the full simulation calendar with `date,Q_sim_m3_s,Q_obs_m3_s` and one `<name>_mask` column per scoring period. The mask hash is calculated from `YYYY-MM-DD,0|1` rows covering each entire period. Each period hydrograph shows its full simulated series and observation gaps. Scatter plots and flow-duration curves use valid pairs only; each FDC sorts its own values in descending order and uses rank divided by `n+1` as exceedance probability, including zeros.

Completed runs can be analyzed with `scripts/workflow/analyze_results.py`; consult its `--help` for the existing run/config arguments. This does not require another model execution. Candidate `Q.csv` and metrics remain unchanged, while the best full rerun receives the unified evaluation products. Fixed VIC spatial means still include all simulated days, including warmup; scoring masks do not change those means.

A `complete` postprocessing status means the analysis executed successfully. It does not mean every metric is defined, hydrological accuracy is sufficient, warmup has equilibrated, or calibration has converged.
