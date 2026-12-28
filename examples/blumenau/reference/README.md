# BLUMENAU reference hydrograph

[Daily discharge CSV](streamflow.csv) · [Simulation summary](summary.json) · [Model grid](grid.json) · [Run provenance](provenance.json)

The reference series contains **60 simulated daily flows** at GRDC station 3653352, from 1 January through 1 March 2010 inclusive. The highest daily discharge was **1,136.74 m³/s on 13 January**.

![Daily precipitation and simulated discharge at BLUMENAU](../../../docs/assets/blumenau-hydrograph.png)

The upper panel shows daily precipitation from VIC (`OUT_PREC`), weighted by the area of each grid cell within the catchment upstream of the gauge (`area × frac`). The lower panel shows discharge routed to the gauge by RVIC. [Check a new run against this series](../VERIFICATION.md#check-the-results-of-your-run).

## How the reference was produced

The original **v5** comparison used the same code and configuration for the regional and global inputs. The 16 × 14 grid had 145 active cells. Both runs used default VICGlobal parameters and a cold start without calibration or multi-year warm-up.

MetSim used the preceding 90 days of weather to initialize its state. VIC then ran at six-hour intervals. The [RVIC configuration](../../../preprocessing/rvic_route_prep/configs/merit_vector_basin.ini) specifies 50 days of support for the basin unit hydrograph and five for the cell unit hydrograph. The series retains all 60 dates, including the initial routing period.

## What the comparison establishes

All 195 scientific variables matched exactly across 15 NetCDF files. The [v5 comparison](../numerical-comparison.json) also records five generated identifiers or paths and a difference in the restart character dimension. The [v6 checks](../VERIFICATION.md#three-paired-short-runs-v6) cover the extended river network.

There are no observations in this series. For performance against measured discharge, see the [historical experiment](../historical/README.md). [Dataset terms](../DATA.md#source-attribution-and-component-terms) apply to these outputs.
