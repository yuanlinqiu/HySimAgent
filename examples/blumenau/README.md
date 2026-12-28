# BLUMENAU case study

**Itajaí-Açu River, Brazil** · GRDC 3653352 · 1 January – 1 March 2010

Simulate 60 days of streamflow at BLUMENAU and compare the daily values with a reference run. The regional data package covers the river network to the estuary.

[Run the example](#run-the-example) · [Check your results](VERIFICATION.md#check-the-results-of-your-run) · [Explore historical performance](historical/README.md)

![Basin-mean daily precipitation and simulated daily discharge at BLUMENAU](../../docs/assets/blumenau-hydrograph.png)

The simulated daily discharge peaked at **1,136.74 m³/s on 13 January**. This cold-start run tests numerical reproducibility. Evaluating model performance requires observations and a longer record.

## Run the example

First check for [the v6 data archive](DATA.md#obtain-verify-and-unpack). It supplies the regional inputs, including daily weather for 2009 and 2010. No global download is needed. There is no separate public download link yet.

**With a coding agent**, open the repository and paste the [BLUMENAU request](prompts/modeling.md). Give the agent the archive location and a new output directory. Review the proposed outlet and settings before authorizing the run.

**For the web workbench or CLI**, follow the local setup below. Both use the same data and execution settings.

### Configure a local installation

On Linux, [install the five environments](../../docs/setup/bootstrap.md#2-five-independent-conda-environments), [build VIC](../../docs/setup/bootstrap.md#3-vic-image-and-fonts) and [verify and unpack the archive](DATA.md#obtain-verify-and-unpack). Keep `VIC_BINARY` set to the executable you built.

Run from the repository root. Choose a new output directory outside the data directory. The script checks the inputs and writes local configuration files without starting a simulation.

```bash
CASE_OUT="$PWD/../blumenau-run"
.venv/route-prep/bin/python examples/blumenau/configure.py \
  --data-root "$PWD/case-data/blumenau_sources_v6" \
  --output-root "$CASE_OUT" --vic-binary "$VIC_BINARY"
REG="$CASE_OUT/config/execution.local.json"
```

In the same terminal, choose **Web workbench** or **Command line**.

### Web workbench

[Register the local interpreters](../../docs/setup/bootstrap.md#register-the-checkout-interpreters-for-the-web-launcher) before the first launch.

```bash
bash frontend/launch.sh --registration "$REG"
```

Open `http://127.0.0.1:8876` and select the red BLUMENAU marker. Set the snap distance to 5,000 m and check the minimum channel area (1 km²). [Delineate the basin and start the simulation](../../frontend/README.md#run-a-simulation). Chat requires a [model connection](../../docs/configuration/harness.md#connect-from-the-workbench).

### Command line

```bash
vicrun() { .venv/route-prep/bin/python -B -m backend.run_cli --registration "$REG" "$@"; }
vicrun capabilities
vicrun draft --input examples/blumenau/short-simulation.json
```

Check the resolved paths and workflow status. Keep the returned draft ID and revision. Continue at [outlet review and submission](../../docs/setup/FIRST_RUN.md#review-the-outlet-and-submit-the-run) with `vicrun candidates`. Use the same registration for the execution host and all subsequent commands.

## Short simulation

| Setting | Reference run |
| --- | --- |
| Station coordinates (WGS84) | 49.0653° W, 26.9181° S |
| Reference drainage area | 11,803 km² |
| Reach selection | 5 km search radius, 1 km² minimum channel area |
| Model | 0.1° grid, six-hour VIC time step, daily RVIC discharge |
| Initial conditions | Cold start, default VICGlobal parameters, no calibration |

Use the [station coordinates](short-simulation.json) to find the reach. Check the resulting MERIT reach and native D8 outlet against the [station and outlet records](VERIFICATION.md#station-and-outlet). If the workflow asks you to select a reach, compare the map with the reference reach (COMID **64047649**) before choosing. The station point and the grid outlet differ slightly.

After the run, open `streamflow.csv` beside the analysis report. [Compare all 60 dates and flows](VERIFICATION.md#check-the-results-of-your-run) with the [reference series](reference/README.md). The reference comes from v5. The [v6 comparison](VERIFICATION.md#three-paired-short-runs-v6) tests the current regional package against global inputs at three outlets.

### Choose an outlet on the river network

1. Select a reach on the map or enter its coordinates. Set **Outlet** to **Selected point**. Leave the reference area blank if unknown.
2. Select **Delineate upstream basin**. Review the reach, outlet and drainage area. The model domain includes the full upstream area of the selected MERIT reach. The D8 outlet can lie within that reach.
3. Choose **Configure simulation** and keep the example dates. Check the resulting flow at your chosen outlet. Only the BLUMENAU gauge has a reference series here.

For the CLI, copy `short-simulation.json` and change `space.name`, `space.longitude` and `space.latitude`. Use `null` for an unknown `space.reference_area_km2`. Pass the copy to `vicrun draft --input`.

**Small basins.** All 329 reaches support delineation and export. At 0.1°, [38 outlets](model-grid-limits.json) produce a single row or column. Snow-band and weather preparation require at least two of each. Choose a larger downstream basin to include these headwaters in a simulation.

## Historical expert analysis

[Explore the calibrated model](historical/README.md) or give an agent the [analysis request](prompts/analysis.md) to interpret existing scores and parameter values. This separate experiment used 2001–2002 for warm-up, 2003–2010 for calibration and 2011–2015 for validation.

[Full-period modeling](FULL_MODELING.md) requires additional years of weather data and authorized GRDC observations. The regional archive excludes observed discharge.
