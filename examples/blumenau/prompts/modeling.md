Please set up HySimAgent using this repository's installation instructions and obtain the BLUMENAU Case
data through its documented access route. Use the basin-modeling Skill and shared backend to model
BLUMENAU, Brazil (GRDC station 3653352), from longitude -49.0653 and latitude -26.9181 (WGS84),
reference drainage area 11,803 km2, a 5 km snapping radius and 1 km2 minimum channel area.

Run 2010-01-01 through 2010-03-01 inclusive on the supported 0.1-degree grid, with six-hour VIC
calculation and daily routed flow. Use a cold start without multi-year warm-up or calibration.
Resolve the reach and native outlet through the existing workflow.
Show the spatial check and request the required user authorization before submission; do not treat
historical IDs or results as a new run. Use the user's locally authorized output directory and VIC build.

Complete the real model workflow, read and check the generated results, and deliver the run ID,
configuration, dates, output locations and a concise explanation of what passed or failed. State the
cold-start and short-period limitations. Compare all 60 daily routed flows with the Case reference
in `examples/blumenau/reference/streamflow.csv`. Report date coverage, units and the maximum absolute
difference. If a stage fails, explain the error and identify any outputs that are available.
