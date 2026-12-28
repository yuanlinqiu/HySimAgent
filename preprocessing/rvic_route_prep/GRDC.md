# GRDC station checks and routing

After accepting a MERIT parent domain, use native D8 flow direction and official upstream area (`upa`) to verify the station outlet. Distances are straight-line distances in WGS84. The selected COMID defines the complete upstream modeling domain; the station may lie on an upstream tributary rather than at its downstream outlet. See [domain selection](../../docs/orchestration/INPUT_PREPARATION.md#0-select-the-modeling-domain).

## Station catalog and observations

The `[grdc] stations` CSV requires a unique digit-only string `grdc_no`, `latitude`, `longitude` and positive source-reported `catchment_area_km2`. `daily_path` is needed only for temporal checks and may be absolute or relative to the registered daily-data root. Station names are optional. Resolve any `metadata_conflict` before acceptance.

Read original GRDC daily `Value` data, not monthly summaries or computed columns. The CLI does not unpack archives or create a station index; organize the authorized source files before registration.

## Spatial and temporal rules

Default station snapping considers native cells within 5 km whose official upstream area differs from the station's reference area by no more than 10%, selecting the nearest eligible cell. Ambiguous cases require review.

A separate station-routing target may be the same native pixel as the parent outlet or lie upstream on its mainstem, within 50 km and with remaining downstream area no greater than 10% of the parent. The actual native station pixel is retained. Sharing a 0.1-degree model cell never establishes outlet equivalence.

For calibration, at least 60% of all calibration calendar days must have valid observations. Zero discharge is valid; missing/NaN values are excluded without filling. Validation reports coverage without applying that admission threshold; no validation observations yields undefined scores. Thresholds are configurable. `spatial_temporal_eligible=true` requires both spatial and temporal acceptance. A normal simulation can omit temporal checks: `spatial_status=upstream_routing_candidate` with `spatial_temporal_eligible=null` means observations were not checked, not that station routing is blocked.

### Native search windows

The parent raster buffer and station snap radius are independent. When the parent window is too small, the checker reads a separate small window from the registered paired native sources, including a pixel margin. It does not change the parent extent or model grid. Grid, coverage, resource limits and source fingerprints still apply. Candidate positions are mapped back to the parent indices before upstream checks.

Insufficient source coverage produces `snap_window_outside_source_coverage`. A selected cell outside the parent window requires review; the tool does not silently move the outlet or expand the model domain. `stations.json` records `snap.search_window`, spatial status/reason and temporal checks. A successful process exit means checking finished, not that the station is eligible.

## Configuration and execution

Copy [the GRDC template](configs/grdc_spatial.ini). Register the accepted routing configuration, exact parent run ID, station index and a new output directory. Under `inputs_once`, the parent `build_report.json` can provide the handoff evidence; a full-check run uses its validation report. Both bind fingerprints, without an additional repeated preflight.

For temporal checks, also register the daily-data root and explicit calibration dates, for example 2000-2006, with optional separate validation dates. Paths in the INI are relative to the INI; daily file paths are relative to the registered daily-data root.

```bash
.venv/route-prep/bin/python -m rvic_route_prep grdc-check /path/to/grdc.local.ini
.venv/route-prep/bin/python -m rvic_route_prep grdc-parameters /path/to/completed/grdc-check \
  --station-id 1234567 --output-dir /path/to/new/station-routing
```

Use the installed CLI's `--help` for argument details. These commands check and prepare routing; they do not launch calibration.

### Accepted outlets from the shared backend

The `[grdc] accepted_outlet` JSON with explicit unique `station_ids` binds a station ID, the GRDC identity, catalog hash, accepted native D8 outlet and manifest fingerprint. Reuse still checks the native pixel, MERIT parent/reach evidence and required distance, area and parent-coverage conditions. It does not rewrite catalog coordinates or observations.

The GRDC map uses original station coordinates and the user-configured snap radius. A standalone point/reach explicitly bound to GRDC observations follows the GRDC radius policy, not the one-metre tolerance used to lock an already accepted pixel. Subsequent station routing verifies the binding fingerprints and blocks on missing or changed evidence. Without an accepted-outlet binding, the original nearest-area-eligible selection remains in effect.

## Outputs and compatibility

An upstream routing candidate, including the same native pixel as the parent outlet, is acceptable only if its entire upstream area lies inside the parent. A downstream station requires a new parent domain.

Outputs include `stations.json`, a manifest, `observations/<station-id>.csv` when observations are checked, and same-grid RVIC/domain files. `region_partition.nc` separates station-upstream and downstream areas. Coarse-grid parameters are shared, with area allocated to the relevant region.

The obsolete `near_outlet_distance_m` and `maximum_incremental_area_fraction` options must be removed before rechecking an old configuration. Historical `outlet_equivalent` records are not accepted for a new calibration: preserve the old attempt and create a new one. See the [normal GRDC simulation guide](../../docs/orchestration/README.md#normal-simulation-at-a-grdc-station) and [calibration guide](../../docs/calibration/README.md).
