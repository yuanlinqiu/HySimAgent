<h1>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/hysimagent-wordmark-dark.png">
    <img src="frontend/public/hysimagent-wordmark.svg" width="310" alt="HySimAgent">
  </picture>
</h1>

<p><img src="frontend/public/mark.svg" width="22" height="22" align="absmiddle" alt=""> &nbsp;<strong>VIC–RVIC</strong> &nbsp;·&nbsp; Basin delineation, streamflow simulation and calibration</p>

HySimAgent is a hydrological modeling agent. Select a gauging station or a point on a river, review its upstream basin, then ask the agent to simulate streamflow and interpret the hydrograph.

[Get started](docs/setup/FIRST_RUN.md) · [Workbench](frontend/README.md#launch) · [Coding agent](.agents/prompts/README.md) · [BLUMENAU case study](#run-blumenau) · [Documentation](docs/README.md) · [Study reproducibility](#study-reproducibility)

## Video overview

<p align="center">
  <a href="docs/assets/hysimagent-demo-en.mp4?raw=true"><img src="docs/assets/hysimagent-demo-en.jpg" width="680" alt="Download the 49-second HySimAgent demo showing the BLUMENAU watershed and simulated discharge"></a>
  <br>
  <a href="docs/assets/hysimagent-demo-en.mp4?raw=true">Download the English demo (49 s, MP4, 9.1 MB)</a>
</p>

## From outlet to streamflow

<p align="center">
  <a href="docs/assets/hysimagent-workflow.png"><img src="docs/assets/hysimagent-workflow.png" alt="HySimAgent architecture and workflow. The researcher and agent plan the task, prepare inputs, run VIC and RVIC, then review and report the results." width="720"></a>
</p>

*The dashed arrow from RVIC back to VIC shows how calibration repeats the simulation with updated parameters.*

> Show me the catchment upstream of BLUMENAU. Once I confirm the outlet, simulate daily discharge from 1 January to 1 March 2010 and identify the peak.

HySimAgent checks the outlet against the river network and flow directions. MetSim prepares the meteorological forcing, VIC computes runoff and baseflow, and RVIC routes them to the outlet.

<p align="center">
  <a href="docs/assets/workbench-interface.png"><img src="docs/assets/workbench-interface.png" alt="HySimAgent workbench showing the BLUMENAU outlet and its upstream catchments in southern Brazil" width="720"></a>
</p>

*The model domain at BLUMENAU on the Itajaí-Açu River includes 255 MERIT catchments.*

<sub>Basemap © 2026 Esri and its licensors (Esri, HERE, Garmin, USGS, NGA). [Map terms](https://doc.esri.com/en/arcgis-online/latest/reference/static-maps.html) · Rivers and catchments from [MERIT-Basins](https://www.reachhydro.org/home/params/merit-basins).</sub>

| Interface | Where to start |
| --- | --- |
| [Web workbench](frontend/README.md#launch) | Select an outlet on the map and inspect the basin before submitting a run. |
| [Coding agent](.agents/prompts/README.md) | Open the repository in your agent and describe the station, dates and outputs you need. |
| [Command line](docs/orchestration/WORKBENCH.md) | Draft a run from JSON, review the proposed configuration and retrieve results by run ID. |

All three interfaces use the same [modeling workflow](MODELING.md).

<a name="run-blumenau"></a>

## Case study · BLUMENAU, Brazil

The [60-day example](examples/blumenau/README.md) uses a regional subset of the global inputs. With the [companion data archive](examples/blumenau/DATA.md#obtain-verify-and-unpack), you can run it on Linux without downloading the global datasets.

<p align="center">
  <a href="docs/assets/blumenau-hydrograph.png"><img src="docs/assets/blumenau-hydrograph.png" alt="Area-weighted daily precipitation from VIC above simulated daily discharge routed by RVIC at BLUMENAU" width="640"></a>
</p>

*Simulated daily discharge at GRDC station 3653352 peaked at **1,136.74 m³/s on 13 January 2010**. This cold-start run uses default VICGlobal parameters. The upper panel shows basin-mean precipitation from VIC.*

[Run the case](examples/blumenau/README.md#run-the-example) · [Compare daily flows](examples/blumenau/VERIFICATION.md#check-the-results-of-your-run) · [View the completed run](docs/assets/blumenau-workbench.png)

## Study reproducibility

**Numerical reproducibility.** The short run checks the workflow against a [reference series](examples/blumenau/reference/README.md). [Paired simulations](examples/blumenau/VERIFICATION.md#three-paired-short-runs-v6) compare the regional and global inputs at the gauge, a tributary and the estuary.

**Hydrological performance.** The [historical analysis](examples/blumenau/historical/analysis-example.md) uses a separate experiment calibrated over 2003–2010 and validated over 2011–2015. Recomputing the scores requires [GRDC observations](https://grdc.bafg.de/data/data_portal/).

These materials cover BLUMENAU. A tagged archive for the full study is not yet available. When reporting results, cite the exact HySimAgent commit, model versions and [input datasets](examples/blumenau/DATA.md#source-attribution-and-component-terms).

## Model sources and license

Build [VIC 5.1.0](https://github.com/UW-Hydro/VIC/releases/tag/5.1.0) separately using the [pinned revision and build instructions](docs/setup/bootstrap.md#3-vic-image-and-fonts). The repository maintains local versions of [RVIC](src/rvic/README.md) and [MetSim](src/metsim/README.md), derived from [UW-Hydro/RVIC](https://github.com/UW-Hydro/RVIC) and [UW-Hydro/MetSim](https://github.com/UW-Hydro/MetSim).

HySimAgent's original code, documentation and Skills use [GPL-3.0-only](LICENSE). Third-party software, data, maps and literature retain their own terms. The [BLUMENAU data terms](examples/blumenau/DATA.md#source-attribution-and-component-terms) include noncommercial use conditions and explain what to check before sharing the input files.

[Third-party notices](THIRD_PARTY_NOTICES.md) · [Literature attributions](.agents/skills/hydrological-knowledge/references/provenance/SOURCE_RIGHTS.md)
