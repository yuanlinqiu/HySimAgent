# Check GRDC station suitability

This task writes a new check report. Preparing selected upstream station routing
is optional; neither action launches a VIC simulation or optimization.

```text
Use $basin-modeling, or read .agents/skills/basin-modeling/SKILL.md and its references/calibration.md.
Follow preprocessing/rvic_route_prep/GRDC.md for this exact accepted MERIT basin.

Action: {check suitability only | check and prepare selected station routing}
Parent routing configuration, run ID and manifest: {exact accepted paths/identity}
GRDC catalog/version and candidate station IDs: {actual catalog and IDs | search local catalog within configured limits}
If only raw GRDC data are available: {original data root and station metadata | not applicable}
Check scope: {spatial only | spatial and temporal}
Observation root, calibration dates and validation dates: {actual root and ranges; validation may be none | not applicable for spatial-only}
GRDC check INI: {existing path | new local destination}
Selected station for routing, if requested: {explicit GRDC ID | unresolved, report candidates first}
Spatial/coverage policies: {existing declared settings | inspect and propose}
New check output and optional station-routing output: {data-disk paths}
Project interpreters/resources: {actual values | inspect current runtime records}

Resolve the station catalog fields and observation paths first; raw archives
are not direct CLI inputs. Determine eligibility from the native D8/area check
and actual observation coverage.
Run grdc-check with a new output directory configured in the INI. Read the exact
stations.json, manifest and observation products. Distinguish spatial suitability
from spatial_temporal_eligible; preserve missing dates, valid zeros and separate
calibration/validation masks. Do not download observations or relax thresholds.

For routing preparation, require upstream_routing_candidate and use grdc-parameters
for the selected station, including a gauge at the parent's exact native pixel.
Keep its domain/parameters paired; never substitute the MERIT outlet based on
proximity or a shared coarse cell. Old outlet_equivalent checks need a fresh check. Unresolved or
ambiguous selection stops this step with candidate evidence, not a guessed station.

Stop at the chosen boundary. Report per-station decisions, reasons, coverage,
exact outputs and the calibration handoff if eligible. No optimization is requested.
```
