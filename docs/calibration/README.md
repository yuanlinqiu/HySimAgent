# Single-station calibration

[Configure inputs](#configuration-and-admission) · [Set a budget](#optimizer-budgets) · [Track a run](#progress-execution-and-recovery) · [Check the best run](#best-results-and-acceptance)

HySimAgent fits one parameter set to discharge at a single station. CMA-ES (default) or SPOTPY SCE-UA minimizes `1 − KGE` using the 2009 definition. Each candidate runs through the same `run_simulation.py` workflow as an ordinary simulation. Validation observations are held out of parameter selection.

For a worked example, see the [BLUMENAU design](../../examples/blumenau/FULL_MODELING.md) and [historical scores](../../examples/blumenau/historical/README.md).

## Configuration and admission

Copy [the calibration template](../../config/calibration/spotpy.example.ini). Register the normal simulation configuration and reusable forcing, station identity, accepted station-routing parameters and calibration/validation periods. The INI's `[optimizer] algorithm` accepts `cmaes` (default) or `sceua`; the task request field is `calibration.algorithm`.

`max_evaluations` counts actual candidate model calls, including failed/interrupted calls and SCE-UA calls later discarded by the optimizer. Cache hits and journal replay do not count as new model calls. The best full rerun and any retry are additional and separately recorded.

GRDC calibration requires a successful `grdc_check` with both spatial and temporal eligibility; periods and coverage come from that result. A custom station requires an accepted native outlet and explicitly bound observations. Calibration coverage defaults to at least 60% of all calendar days. Validation dates must both be present or both absent, must be separate from calibration, and retain their own fixed masks. Validation coverage is reported without imposing the calibration admission threshold.

The routed target is the actual station, not the MERIT parent outlet, even when both fall in the same coarse grid cell. VIC uses the complete parent grid and one parameter set over all active cells, including any downstream portion; observation scores use the station's upstream discharge only.

Calibration requires at least a full calendar year of warmup before the scored periods. For example, a 1999-2010 simulation can support calibration in 2000-2006 and validation in 2007-2010. The preceding 90 days of weather required by MetSim are separate from hydrological warmup. Meeting these duration rules does not prove equilibrium.

### Custom observations

Use UTF-8 CSV with fixed `year,month,day,discharge_m3_s` columns and daily mean discharge in `m3/s`. Invalid or duplicate dates, negative values, NaN/Infinity and invalid text are rejected. Empty values and absent dates are missing. Zero is valid. Do not interpolate or fill missing observations with zero. File fingerprints are checked. Changed observations require a new plan.

Model days start at midnight UTC. The four CSV columns do not specify which 24 hours each daily mean covers. The workbench pairs the original dates without shifting daily means. If a UTC day boundary has not been declared, the observation check and final evaluation flag it as unverified. For local-day data, check the reporting interval before interpreting daily errors. Where possible, recompute UTC daily means from subdaily measurements. Handwritten D8 bindings still require an explicit UTC declaration in `station-observations.json`.

A GRDC map may bind its registered local observations, but the same checks still apply. Custom-station preparation reuses accepted parent fingerprints under `inputs_once`, while station routing receives its required acceptance checks. Calibration's full model preflight remains in force.

### Paths and archives

Every candidate starts its own warmup. Do not use shared `INIT_STATE` or `STATENAME` settings. Normal simulation paths are relative to the repository root; calibration paths are relative to the calibration INI.

An optional `archive_dir` copies each completed batch in order, verifies SHA-256, then releases local files and links the archived result for later batches. The best full rerun is archived the same way. Without symlink support, both copies remain and count toward capacity. Copy/hash failures stop execution. Transient publication errors may be retried for up to five seconds; changes to source, record or destination stop immediately. Persistent failure retains the source and unpublished copy. Control files are backed up after every batch.

Fingerprints bind environments, configurations, code and inputs. Cross-filesystem archives preserve modification times and verify full hashes. An archive is immutable evidence, not a resumable simulation directory. An optional `preparation_manifest` adds verified artifact-path and SHA provenance.

Exact configuration fields include `simulation_config`, `station_id`, `station_parameters`, `forcing.mode=reuse` and `runtime.launch_mode=direct`. Request overrides are `calibration.algorithm`, `calibration.candidate_workers`, `calibration.model_threads` and `calibration.max_total_cores`, falling back to `resources.threads` where specified. The INI uses `[optimizer] sigma`, `[optimizer] max_total_cores`, `[constraints] max_draws` and `[storage] archive_dir`. Control backups are stored under `archive_dir/control/`. Optional parameters use `enabled=false` until explicitly selected, with `mode=scale` for factors and explicit `layer`/`root_zone` indices.

## Parameters

The default search calibrates six basin-wide soil parameters:

| Parameter | Range | Meaning |
| --- | --- | --- |
| `infilt` | 0.001-0.4 | Variable infiltration parameter |
| `Ds` | 0.001-1 | Fraction of maximum baseflow velocity |
| `Dsmax` | 0.01-30 mm/day | Maximum baseflow velocity |
| `Ws` | 0.01-0.99 | Fraction of maximum soil moisture for nonlinear baseflow |
| `D2` | 0.05-1 m | Soil layer index 1 thickness |
| `D3` | 0.5-2.5 m | Soil layer index 2 thickness |

Optional parameters are disabled by default: `D1` 0.01-0.5 m (layer 0), `expt2` 8-30 (layer 1), `c` 1-3, LAI and minimum stomatal-resistance factors 0.5-1.5, and root-depth factors for root zones 0/1 of 0.5-1.5. Literature examples of `Ksat1/2/3` use 163-4765 mm/day; this is not a universal default and requires basin-specific justification.

Sources include [Gou et al. (2020)](https://doi.org/10.1029/2019WR025968), [Vu et al. (2023)](https://hess.copernicus.org/articles/27/3485/2023/) and [Yeste et al. (2023)](https://doi.org/10.1029/2022WR033235). The vegetation study evaluates discharge and evapotranspiration; this implementation optimizes discharge KGE only.

Layer and root-zone indices are zero-based and refer to different dimensions. Scale factors always apply to the original values, preserving monthly, vegetation and spatial variation; they do not compound across candidates. Vegetation changes affect existing vegetation only, leaving bare or missing cells unchanged. A whole-root-profile factor omits `root_zone` and cannot be combined with individual root-zone factors. LAI calibration is rejected when LAI comes from forcing.

Changing soil thickness scales `init_moist` by the thickness ratio to preserve volumetric water content. This is a derived initial value, not an extra independent search parameter. Every candidate still has its own warmup. Other values remain unchanged; additional parameter types require explicit constraints.

## Optimizer budgets

CMA-ES uses pycma, feasibility checks, normalized coordinates in [0,1], initial sigma 0.2 and population size `4 + floor(3*ln(n))` (nine for six parameters). Web, backend and direct entrypoints accept a positive budget smaller than one generation. They evaluate that partial set and select its best result, but update the covariance only after a complete generation.

SCE-UA uses three complexes; six parameters require 39 initial points. Web/backend requests must meet the minimum initialization population exposed by capabilities. A six-parameter CMA-ES test with budget three therefore runs three of nine initial candidates plus a separate best full rerun. Zero completed generations means initial screening, not an adapted search. The default larger budget does not authorize a formal calibration run by itself.

## Candidate concurrency and VIC threads

`[optimizer] candidate_workers` defaults to one. `[runtime] threads` controls the model threads; task requests can specify candidate workers and model threads, falling back to their resource settings. The best rerun uses the same model-thread setting.

The requested CPU demand is workers times model threads. It is limited by available logical CPUs, cgroup limits and optional `max_total_cores`. A configuration unable to fit even one group fails preflight. For example, four workers with six threads each become two concurrent workers on a 16-core limit.

CMA-ES candidates can run concurrently within a generation. SCE-UA can parallelize initialization and complexes, while dependent steps within each complex remain sequential. Preflight records `candidate_parallelism`.

## Physical constraints

Candidates must pass physical checks before VIC runs. The sampler retries infeasible combinations up to `max_draws=10000`; exhausting the limit is an error. Rejected samples do not consume model evaluations. Explicit manual values are rejected rather than resampled; `--evaluate` without explicit values selects a deterministic feasible set.

The default ARNO calibration policy requires `0 < Ds <= Ws < 1`, `Dsmax > 0` and `c >= 1`. Its monotonic alternative uses `Ds <= c*Ws/(c-1+Ws)`. These are calibration search policies, separate from general VIC input legality: a finite source `Dsmax=0` remains valid outside this search policy and is not automatically repaired.

The baseflow-step policy checks:

```text
a = Ds / Ws
C3 = 1000 * depth_last * (porosity - residual_moisture)
Dsmax * max(a, a + c*(1-a)/(1-Ws)) <= Nr * C3
Nr = RUNOFF_STEPS_PER_DAY
```

The policy bounds the baseflow derivative over relative saturation from zero to one and limits its discrete step. It is not a general solver guarantee or an upstream VIC error rule.

Other checks include:

- Bulk density below soil density; valid porosity and residual water content; `residual/porosity <= Wpwp_FRACT <= Wcr_FRACT <= 1`; valid organic/mineral mixtures.
- Soil layers at least 0.001 m thick and `D1 <= D2`; no imposed ordering between D2 and D3. Initial moisture must exceed residual storage. Known inherited cold-start oversaturation is recorded under its existing policy.
- Nonnegative LAI, stomatal resistance and root depth; positive effective root depth; root fractions in [0,1] summing to one. Roots extending beyond the soil column enter its bottom layer; no arbitrary maximum is added.
- Finite `infilt > 0`, `expt > 3`, `bubble > 0`, `Ksat >= 0`, and quartz fraction in [0,1].
- Soil-column and thermal-depth consistency. Exponential thermal nodes require `NODES >= 5*ln(dp+1)+1`, together with the applicable spacing constraints.

VIC's Image driver warns and clips inherited oversaturated initial water; source metadata and even an empty version label do not suppress its record. The checked 5.1 source applies the relevant handling across layers. Reports retain affected cells, maximum excess and VIC's effective clipping. Explicit calibrated initial moisture must lie between residual and saturation; a candidate that worsens volumetric oversaturation is rejected.

Use the [VIC documentation](https://vic.readthedocs.io/en/master/) and [VIC ARNO source](https://github.com/UW-Hydro/VIC) to distinguish model equations from these additional search policies. No unsupported universal `Dsmax <= Ksat`, `Ws >= Wpwp_FRACT`, or ordering between `infilt` and baseflow parameters is imposed.

Preflight saves the policy, fixed-parameter checks and feasible combinations. Candidate values are checked again at the actual NetCDF storage precision. Policies, code and inputs bind the resume fingerprint; changed constraints require a new attempt, without reusing old caches or populations. All active cells must satisfy joint constraints despite their spatially varying fixed properties. For example, fixed D1=0.1 m excludes any D2 candidate below 0.1 m.

## Metrics

Both optimizers minimize `1-KGE` using [SPOTPY KGE 2009](https://github.com/thouska/spotpy/blob/v1.6.7/src/spotpy/objectivefunctions.py). Calibration and validation report KGE, correlation, standard-deviation ratio, mean ratio and supplementary metrics on their separate fixed observation masks.

| Metric | Definition |
| --- | --- |
| NSE | `1 - sum((Qsim-Qobs)^2) / sum((Qobs-mean(Qobs))^2)` |
| Volume bias (%) | `100 * sum(Qsim-Qobs) / sum(Qobs)`; positive is overestimation |
| Volume error (m3) | `86400 * sum(Qsim-Qobs)` on the same valid daily pairs |
| Low-flow log-NSE | NSE of `ln(Q + epsilon)` with `epsilon = 0.01 * mean(Qobs)` recorded separately for each fixed period sample |

The log-NSE offset includes zero flows; see [the low-flow transformation discussion](https://hess.copernicus.org/articles/22/4583/2018/hess-22-4583-2018.html). KGE is not log-transformed. Undefined metrics retain null and a reason. Missing observations are not filled or interpolated, and invalid model values cannot be removed by dropping dates. Supplementary metrics do not alter the selection objective.

The best full rerun also generates [unified observation evaluation](../results-analysis.md), with NSE, KGE-2009, PBIAS, RMSE, MAE, log-NSE and period hydrographs, scatter plots and flow-duration curves. Candidate `volume_bias_percent` and report `pbias` share the positive-overestimation convention. Analyze existing outputs without rerunning models using that guide.

## Progress, execution and recovery

Web and native CLI share the trial ledger. Registered candidates count toward the budget; input preparation through archiving may appear as ongoing. `current_trials` lists all currently preparing or executing candidates.

The optimizer has a separate Conda environment; VIC/RVIC use the environments registered by the normal simulation. Calibration requires pycma 4.6.0, installed as `cma` from the local Conda channel. Build it from the verified upstream wheel using the [recipe](../../scripts/calibration/conda/pycma/recipe.yaml), then use the [environment specification](../../scripts/calibration/environment.yml):

```bash
conda create --prefix "$PWD/.venv/calibration-build" --override-channels -c conda-forge rattler-build=0.80.2
.venv/calibration-build/bin/rattler-build build \
  --recipe scripts/calibration/conda/pycma/recipe.yaml \
  --channel conda-forge --output-dir "$PWD/.venv/conda-bld"
CONDA_BLD_PATH="$PWD/.venv/conda-bld" conda env create \
  --prefix "$PWD/.venv/calibration" -f scripts/calibration/environment.yml
# For an existing environment, use update instead of create.
CONDA_BLD_PATH="$PWD/.venv/conda-bld" conda env update \
  --prefix "$PWD/.venv/calibration" -f scripts/calibration/environment.yml

cp config/calibration/spotpy.example.ini config/calibration/my_basin.local.ini
.venv/calibration/bin/python scripts/calibration/run_calibration.py \
  --config config/calibration/my_basin.local.ini --check-only
.venv/calibration/bin/python scripts/calibration/run_calibration.py \
  --config config/calibration/my_basin.local.ini --optimize
# Resume only this exact attempt with unchanged configuration, inputs, code and environments.
.venv/calibration/bin/python scripts/calibration/run_calibration.py \
  --resume /path/to/exact/calibration/attempt
```

`--evaluate` evaluates one parameter set and performs a full rerun; `--values` accepts a parameter JSON. New runs require a new `output_dir`. Existing attempts use `--resume`; concurrent writers to one directory are prohibited. Changing limits, dates, code or inputs requires a new attempt, not an edited old fingerprint.

Successful evaluations are cached by complete context and parameters. Reuse verifies discharge, parameter and metric checksums and calendars. Model failures or undefined KGE preserve their files and return infinite loss, allowing search to continue; input changes, preflight and integrity errors stop immediately. No successful candidate means no best result.

Candidates share local `[storage]` total/free-space limits. Defaults are 64 MiB per log, 2048 MiB total local output, 1024 MiB per file, 10240 MiB reserved free space and 3600 seconds per model command. Total/log usage is sampled each second and may briefly overshoot; the operating-system file limit propagates to all model children and core dumps are disabled. Limits terminate the whole model process group, archive written files and stop the search. They are not treated as ordinary failed candidates followed by more writes.

Completed, cleaned/archived candidates are sized once per process, while active files and control files are rescanned. Resume rebuilds this in-memory ledger; completed files must remain immutable. Input fingerprints, archive checksums and independent acceptance still apply.

For virtual disks, check free space both inside the virtual filesystem and on its actual host volume. `space_check_paths` must name host paths visible to the runtime. `minimum_free_mb` applies to the working filesystem; `space_check_minimum_free_mb` optionally sets a distinct host reserve. Deleting internal files may not shrink the host disk image, although internal free space is reusable. Verify the real host location rather than inferring it from a Windows registration path.

`optimizer_journal/` records parameters, model responses, failures and NumPy/Python random states. Resume preserves the original algorithm and seed, verifies candidate/random-state history, replays completed responses and rebuilds optimizer state. An interrupted unfinished call retains its directory and budget count and is retried in a new directory. Ordinary interruption terminates candidate process groups. After an external forced kill, resume refuses to proceed while old model processes remain alive.

## Best results and acceptance

Each trial saves and rereads full-period `Q.csv`, parameters and metrics before removing its VIC grid outputs. RVIC reads the VIC runoff manifest directly without a duplicate conversion. Shared inputs, routing parameters, failure directories and logs are retained.

| Path | Contents |
| --- | --- |
| `trials/<number>/` | Parameters, full daily discharge, period metrics, status, persistence and cleanup records |
| `trials.json` | Successful trials and actual call counts; failures are detailed in each `trial.json` |
| `best/` | Best parameters by calibration KGE and lightweight products |
| `best/full_<number>/` | Full warmup-to-end rerun through the normal preflight and simulation, retaining VIC grids, RVIC discharge and fixed analysis |
| `independent_acceptance.json` | Independent-process checks of rerun discharge, complete grids, source fingerprints, common values/factors/derived initial moisture, unchanged other parameters and separately recomputed metrics |

```bash
.venv/calibration/bin/python scripts/calibration/verify_calibration.py \
  --run /path/to/exact/calibration/attempt
```

The main manifest becomes `complete` only when the full rerun and independent acceptance both pass. Validation scores describe this result; successful execution does not establish an accuracy threshold or optimizer convergence. Results never automatically replace production inputs.
