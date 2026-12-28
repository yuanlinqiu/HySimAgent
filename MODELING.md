# Basin modeling guide

The main workflow is **MERIT preprocessing -> MetSim -> VIC -> RVIC -> fixed analysis**. It supports reproducible local basin modeling with traceable, recoverable Run records. Single-station calibration is available when requested. Hydrological accuracy requires basin-specific evaluation; additional P2 diagnostics and spin-up experiments remain deferred until requested.

See [getting started](.agents/prompts/README.md) for environment preparation and task prompts and the [documentation index](docs/README.md) for usage guides. Machine registrations and the current documentation should be sufficient to continue on a new host without private conversational memory, an old `.venv/` or private `docs/local/` notes.

## Parameter checks and run limits

A station-wide absolute deadline covers preparation, calibration search, the best-parameter full-period rerun and acceptance. Web and native Harness paths share submission records; recovery retains the initial authorization. Spatial-window limits are described in [input preparation](docs/orchestration/INPUT_PREPARATION.md).

The verified VIC 5.1.0 Image cold-start behavior can warn when source initial water exceeds layer saturation capacity and use an effective initial state. Parameter preflight retains original values, affected layers and exceedance amounts. Reject candidates whose explicitly selected initial state is out of range or introduces/increases volumetric-water violations. If a parameter file uses the exact native residual-moisture missing marker, check the actual model constant. Area, vegetation and root fractions follow native checks and build provenance; new MERIT snow bands must satisfy the construction contract.

The ARNO legality check accepts finite `Dsmax >= 0`. `Dsmax = 0` means no baseflow from that cell: it passes without a warning, is not replaced by a small positive number and does not trigger source-profile repair. Negative, missing and non-finite values are rejected. This check is independent of calibration search bounds and does not change them.

## Read first and choose an entrypoint

Read [AGENTS.md](AGENTS.md), [basin configuration](docs/configuration/basins.md) and [capabilities](config/basins/capabilities.json). Establish basin extent, dates, data locations, project interpreters and output location.

A basin may be a terminal river basin, an upstream/mainstem catchment or a tributary. COMID identifies the selected outlet reach; `NextDownID=0` is not required, and historical terminal-basin lists do not restrict selection. An explicit extent and COMID can be checked directly. A river/station name alone requires resolving the location first. Use actual records for station identity, observations and credentials.

| Available inputs or objective | Entry point |
| --- | --- |
| Configure and execute through Web or a native Harness | [Shared backend](docs/orchestration/WORKBENCH.md): configuration, spatial review, submission and independent execution |
| Local MERIT partitions and rasters, no assembled basin yet | [Input preparation](docs/orchestration/INPUT_PREPARATION.md): `prepare_inputs.py` assembles upstream polygons, native windows and requests |
| Registered single-COMID inputs | [Unified task](docs/orchestration/README.md): review the plan and orchestrate preprocessing, simulation or explicitly requested calibration |
| Manual new-basin construction | [Routing](preprocessing/rvic_route_prep/README.md) for the common domain and RVIC inputs, then [preprocessing](preprocessing/README.md) for parameters and meteorology |
| Custom station ID, coordinates or observation CSV | [Shared backend](docs/orchestration/WORKBENCH.md): MERIT/native D8 review; bind daily observations for calibration |
| Normal simulation at a GRDC station | [Unified task](docs/orchestration/README.md#normal-simulation-at-a-grdc-station): explicit parent COMID, station ID and GRDC directory; flow observations are optional |
| GRDC single-station calibration | [GRDC checks](preprocessing/rvic_route_prep/GRDC.md), then [calibration](docs/calibration/README.md) |

Single-station calibration defaults to CMA-ES; SCE-UA is optional. Both allow candidate concurrency and VIC threads per candidate, with one candidate worker by default. Validation observations do not participate in parameter selection.

## Core data and scope

### Basins and stations

MERIT-Basins input must contain the selected outlet's **complete upstream polygons** and corresponding reaches. For A -> B -> C, selecting B means A+B, excluding downstream C. A COMID alone or only B's local polygon is insufficient. The local input-preparation entrypoint assembles this geometry from registered partitions.

[GRDC normal simulation](docs/orchestration/README.md#normal-simulation-at-a-grdc-station) uses a separate `station` field for the flow target. VIC models the selected COMID's complete parent basin; RVIC routes upstream contributions to the station snapped on native D8. Normal simulation checks station geometry; calibration additionally requires valid observation coverage. Without a station, ordinary simulation reports the MERIT reach outlet.

The [shared backend](docs/orchestration/WORKBENCH.md) searches MERIT reaches near the requested location and verifies a native D8 routing point on the selected reach. Reference drainage area may be blank; review then uses location, snapping distance, coverage and topology. The native Harness path requires user confirmation of candidates, maps and the final configuration. New Web and shared CLI tasks use the complete MERIT upstream parent domain for VIC and the confirmed station's actual D8 upstream contribution for RVIC.

For a nonterminal MERIT unit, verify the parent-domain outlet using native D8 and the next confluence. Review ambiguous candidates, truncated domains or insufficient observations before proceeding.

Custom observations use `year,month,day,discharge_m3_s` CSV with daily mean discharge in m3/s. Blank values are missing; zero is valid. Station IDs and observations are independent of GRDC. Calibration requires a UTC daily boundary and separate validation periods.

### Data and model handoffs

| Dataset/model | Role and requirements |
| --- | --- |
| MERIT Hydro | Official `upa` (km2) and matching native D8 verify the reach/station outlet and support the 0.1-degree common grid |
| MERIT DEM | Snow bands and mean elevation |
| VICGlobal | Select a matching regional parameter/domain pair and check coverage. If the nearest source `mask` or `run_cell` is invalid, the new-basin default selects the nearest eligible soil/vegetation profile in its 5x5 source-cell window |
| ERA5-Land | Read [processed daily inputs](preprocessing/met_forcing_prep/configs/era5land_daily_target.ini) `tp/tmin/tmax/wind`, or derive UTC daily statistics from hourly `tp/t2m/u10/v10` |
| MSWEP + MSWX | Daily precipitation, maximum/minimum temperature and mean wind. Register [daily files](config/tasks/mswep-mswx-daily.source.example.json) (`file_layout=daily`) or [annual files containing daily data](config/tasks/mswep-mswx-yearly.source.example.json) (`file_layout=yearly`) |
| MetSim | Complete forcing years plus the 90 days preceding the first year; writes final VIC forcing directly |
| RVIC | Reads the exact VIC output list and checks time, coordinates, dimensions, units and valid source cells |

Hourly accumulated precipitation additionally requires the accumulation endpoint after the final day. Already aggregated daily totals do not. MSWEP/MSWX use their own source contract; see [meteorology preparation](preprocessing/met_forcing_prep/README.md). MetSim's 90-day weather history prepares State and is distinct from VIC spin-up.

Preserve the existing VIC I/O contract and check units at preprocessing/model boundaries:

| Product | Precipitation | Temperature | Wind | Vapor/air pressure | Radiation |
| --- | --- | --- | --- | --- | --- |
| Daily meteorology and State | `mm day-1` | `degC` | Daily input: `m s-1`; State has no wind | -- | -- |
| Six-hour VIC forcing | `PREC`: `mm` per step | `AIR_TEMP`: `C` | `m s-1` | `VP/PRESSURE`: `kPa` | `W m-2` |

Set `prec_multiplier_to_mm_day=1` for prepared daily products. MetSim writes final VIC forcing; RVIC reads runoff without an intermediate conversion copy. `forcing.mode` supports only `run` and `reuse`; see [migration and recovery](docs/configuration/basins.md#forcing-configuration-and-recovery).

MetSim's subdaily VP kernel already returns kPa and is written after one float32 rounding. Its daily VP kernel returns Pa and converts when kPa is requested. Humidity and longwave physical kernels are unchanged; the output layer does not guess units or preserve the historical double-rounding path. Historical comparisons first check units, time, grids, masks and output/kernel relationships, then isolate the VIC/RVIC handoff with identical forcing. Report forcing-precision effects separately.

### Local data and periods

The unified task uses registered local inputs, a single COMID, a 0.1-degree grid and local execution. After routing, normal simulation prepares parameters and meteorology concurrently and registers their actual paths.

Register original spatial, VICGlobal, meteorological and station data through [source registration](docs/configuration/basins.md#raw-source-registration). Basin/test directories hold configurations, candidate outputs and logs, not duplicate global sources. Manual parameter INIs can use `VICGLOBAL_ROOT`; see [parameter source requirements](preprocessing/vic_parameter_prep/README.md).

Web and native CLI expose trial simulation and calibration. The lower-level unified task retains explicit observation-evaluation configuration. Engineering trials can use short periods. Evaluation and calibration require at least one full calendar year of spin-up and export flow for explicit evaluation dates excluding spin-up. The program does not add spin-up years automatically; this minimum does not demonstrate sufficient spin-up.

Register observations and scoring periods with [evaluation JSON](config/analysis/evaluation.example.json) through `analysis.evaluation_config` before execution. Products include a fixed observation mask, coverage, paired flow and comparison figures; see [fixed result analysis](docs/results-analysis.md). Without observations, retain descriptive analysis. Mean fields use all simulated days, while scores use independently specified periods.

## Execution and recovery

Manage Python through separate Conda prefixes inside this checkout's `.venv/`. Install bundled RVIC and MetSim from `src/rvic/` and `src/metsim/` into their respective prefixes. Preflight checks import origins, and resume fingerprints include source code. VIC Image is external; the Conda dependencies do not supply its complete build toolchain. See [setup](docs/setup/bootstrap.md).

The normal unified task defaults to `inputs_once`: modules check inputs/arrays at startup, construction and writing, with one simulation preflight. Normal records identify module states, durations, logs and outputs. Diagnose the specific basin and stage after a concrete failure.

Numerical stages are `forcing -> vic -> parameters -> convolution -> analysis`. Startup preflight results go directly to the runner. New forcing is checked within MetSim; `inputs_once` does not rescan it at every stage handoff. Fixed analysis checks discharge while reading the same table used for the report; there is no additional result `validate` stage.

## Performance boundaries

Existing reductions in repeated I/O, calculation and resident arrays include:

| Stage | Existing treatment |
| --- | --- |
| Custom stations/routing | Row-block snapping distances with unchanged candidate ordering; native rasters built layerwise; explicit outlets reuse the selector's D8 graph |
| ERA5-Land/VIC parameters | Annual daily-source reads; fewer hourly copies; temperature extrema before conversion; reuse of the current build's grid/mapping checks |
| MetSim | Only required domain fields are loaded; final forcing is written in chunks with I/O unit checks |
| RVIC/fixed analysis | Exact VIC file lists; variable attributes bound on open; one flow table shared by checking, analysis and reporting |

Reuse is limited to a call or an open file. Unit, time, missing-value, topology and provenance checks remain. Static analysis does not authorize changes to VIC physics, time steps or model parallelism. Speed, memory and numerical effects require separate controlled comparisons with identical inputs.

## What success means

Read build/validation reports referenced by preprocessing manifests, then the logs, products and analysis referenced by simulation `status.json`. The completed `status.json.report` points to `stages/analysis/<attempt>/report.json`. File existence, a final log line or the newest shared output does not establish completion.

| Evidence | Supported conclusion | Still requires evaluation |
| --- | --- | --- |
| Preprocessing validation passes | Candidate meets checked structure, data and provenance requirements | Subsequent execution and observation agreement |
| Simulation preflight passes | Configuration and checked inputs meet startup requirements | Completion of the simulation |
| `simulation/analysis complete` | Recorded basin/period completed simulation and fixed analysis | Calibration and hydrological accuracy |
| Evaluation metric is `scored` | Score exists for the recorded period, fixed samples and metric definition | Unverified daily boundaries, spin-up sufficiency and accuracy thresholds |
| `calibration complete` | Requested search, best-parameter full rerun and independent checks completed | Optimizer convergence and hydrological accuracy |

## Handoff

Include case configuration, environments, Run directory, `status.json`, stage manifests, logs and unresolved issues. Distinguish configured, checked, executed and not evaluated. Store large inputs/products on the selected disk; portable guides/templates stay in the repository and private paths/evidence stay local.

Read sources in place and write derived products to independent locations. Use [storage registration](docs/configuration/basins.md#local-storage-registration) and the recorded Run paths for results, figures, logs and diagnostics. Preserve existing source data and archives.

Create a new Run after code, configuration, source-input or environment changes. Resume requires matching fingerprints and products; retain all attempts. Do not modify production inputs or old manifests to fit new settings. Large files may record size and nanosecond mtime rather than full SHA-256; a resume fingerprint is not a full content-hash audit.
