# HySimAgent workbench

Select an outlet on a river map, delineate its upstream basin and inspect daily streamflow from a VIC–RVIC simulation.

## Launch

On Linux, [install the environments](../docs/setup/bootstrap.md#2-five-independent-conda-environments) and [register the launcher interpreters](../docs/setup/bootstrap.md#register-the-checkout-interpreters-for-the-web-launcher). Run one command below from the repository root.

**BLUMENAU case study.** Follow the [case instructions](../examples/blumenau/README.md#configure-a-local-installation) to prepare the regional data and create a registration file. Pass the path printed by `configure.py` to the launcher.

```bash
bash frontend/launch.sh --registration /absolute/path/to/blumenau-run/config/execution.local.json
```

**Your own basin.** With the [default local registration](../docs/orchestration/WORKBENCH.md#local-registration) in place, run the launcher without arguments.

```bash
bash frontend/launch.sh
```

Open `http://127.0.0.1:8876` on the workbench host. The server listens on the loopback interface only. If the port is in use, append `--port 8877` to the command and open `http://127.0.0.1:8877`.

## Run a simulation

**First time using chat?** In **Settings → Connections**, enter the API base URL, key and one model ID per line. **Test connection** can send up to three short requests using the first model. Select **Save connection** to apply it to new conversations. Use personal credentials only on your own deployment. See [model and CLI setup](../docs/configuration/harness.md#connect-from-the-workbench) for installation and file-based configuration.

For the **BLUMENAU** reference run, select GRDC station **3653352**. Check that the maximum snap distance is 5,000 m and the minimum channel area is 1 km² before delineating the basin.

1. **Choose an outlet.** Select a station or click a river and review the nearby reaches. Use **Selected point** for a gauge or a point along a reach. Use **Reach outlet** for its downstream end.
2. **Delineate upstream basin.** Check the reach identifier (COMID), outlet position and upstream area. If the workbench asks you to choose a channel, inspect the candidates before continuing.
3. **Configure simulation.** Choose **Test run**, enter the dates and select **Save settings**. For BLUMENAU, use 1 January through 1 March 2010, inclusive.
4. **Start simulation.** Open the chat for this delineation, choose an installed CLI and a compatible model, then select **Start simulation**. Review any requests for confirmation before proceeding. Saving settings alone leaves the run unsubmitted.

## Check the outlet and results

VIC simulates the selected MERIT catchment and all upstream catchments. For a selected point, RVIC routes only the contributions upstream of the outlet on the native D8 flow grid. The two areas can differ. Compare a station's drainage area with the **contributing area at the outlet**.

Open **Run details → Results** for the run you submitted. Check the outlet and dates, inspect the hydrograph and download the full daily series. Missing values remain blank. For the BLUMENAU gauge, [compare the 60 daily values](../examples/blumenau/VERIFICATION.md#check-the-results-of-your-run) with the reference simulation. Other outlets have different contributing areas and require their own checks.

A completed test establishes that the workflow ran. Assessing hydrological performance requires [independent observations and an evaluation period](../docs/results-analysis.md). For [single-station calibration](../docs/calibration/README.md), check the observation day boundary against UTC and keep validation dates separate from parameter selection.

## Common questions

| Question | What to check |
| --- | --- |
| Why can I delineate a basin but not run it? | Check the grid dimensions and input coverage in **Configure simulation**. A single row or column is insufficient for the current snow-band and meteorological preparation. Boundary export remains available. |
| Can I close the browser? | Submitted runs continue independently. Reopen **Delineation history** and select the original record. Use **Stop simulation** in **Run details** to request cancellation. |
| Where are my earlier runs? | Check the active task archive. Switching archives changes the visible records and conversations. Reopen the original archive to find its history. |

Open **Settings → User guide** for offline instructions. Language and theme controls are in the header.

[Technical reference](REFERENCE.md) · [Modeling workflow](../docs/orchestration/WORKBENCH.md) · [Results and evaluation](../docs/results-analysis.md)
