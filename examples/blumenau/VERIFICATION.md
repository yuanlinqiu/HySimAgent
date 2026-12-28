# Verifying the BLUMENAU simulation

## Check the results of your run

1. Confirm **BLUMENAU (GRDC 3653352)** and the run ID. In the CLI result, follow `evidence.analysis_report` to `report.json`. Open the adjacent `streamflow.csv` or download the daily series from the completed run in the workbench.
2. Check that discharge is in m³/s. Require exactly one value per date from **1 January through 1 March 2010**. Flag missing, duplicate or extra dates and non-finite values before comparing flows.
3. Match rows by date to [the reference CSV](reference/streamflow.csv). For each day, take the absolute difference from `Q_sim_m3_s`. Report the largest difference in m³/s and the affected dates. If values differ, check the outlet, grid, parameters and forcing.
4. Save the code revision, data version, VIC build and run ID. The [original provenance](reference/provenance.json) identifies the v5 gauge run but omits the VIC executable version.

Daily flow ranged from **1.465 to 1,136.736 m³/s**, with the [peak on 13 January](reference/summary.json). Use the unrounded CSV for the daily comparison. A matching peak alone cannot establish agreement over the period.

## Station and outlet

The [station request](short-simulation.json) uses GRDC metadata for BLUMENAU from the historical experiment. The [GloFAS evaluation table](https://hess.copernicus.org/articles/27/1/2023/hess-27-1-2023-supplement.pdf#page=162) also lists station 3653352 and its reference area. The GloFAS grid coordinates differ from the station coordinates.

| Location | Longitude (WGS84) | Latitude (WGS84) | Area (km²) |
| --- | ---: | ---: | ---: |
| Station coordinates supplied to the search | −49.0653 | −26.9181 | 11,803 (GRDC) |
| Outlet on the native drainage grid | −49.0650 | −26.91833 | 11,921.876 (MERIT Hydro) |

Use the station coordinates with a 5 km search radius and a 1 km² minimum channel area. Check the selected reach and native D8 outlet for each new run.

### Reading the areas in the workbench

The [workbench map](../../docs/assets/workbench-interface.png) reports two delineated areas. Compare each with the corresponding field in the spatial review.

- **Model basin area** (`merit_parent_area_km2`, 11,930.7 km²) includes the whole selected MERIT catchment and its upstream catchments.
- **Drainage area at the station** (`station_area_km2`, 11,930.3 km²) covers the catchment upstream of the snapped point. Compare this value with the GRDC reference of 11,803 km². The difference is about 1.08%.

The native MERIT Hydro value in the table comes directly from the upstream area raster (`native_upstream_area_km2`). The [reference precipitation calculation](reference/summary.json) uses the sum of cell area times catchment fraction on the routed grid (11,930.33 km²).

## Network-wide source checks (v6)

Both v6 and the global inputs cover the spatial domain required to delineate all 329 reaches.
The earlier v5 window covered 271. All 329 reaches drain to COMID 64047633,
and the terminal reach has the same upstream membership in the global partition and the regional subset.
All river and catchment attributes and coordinates agree. Three multipart catchments have a
different part order in the shapefile and identical geometry after canonical ordering.

The native D8 and official UPA rasters, DEM and NetCDF inputs retain the original source values.
The 329 model domains use 176 distinct active 0.1-degree cells. Each cell has a valid nearest
VICGlobal land profile, valid DEM samples, and daily precipitation, minimum and maximum temperature
and wind for the 60-day run and the preceding 90-day MetSim state.

For 291 model domains, both axes have at least two grid centres. The other 38 are listed in
[the single-axis grid inventory](model-grid-limits.json). For every one of these reaches,
the global and cropped sources yielded the same native outlet, target coordinates and active mask.
The current snow-band and meteorological readers reject both versions of each single-axis domain.
Of these 38 reaches, 27 lie upstream of the BLUMENAU gauge.

### Three paired short runs (v6)

The [v6 comparison record](network-comparison-v6.json) covers three outlets. Each pair used global and regional inputs with the same 0.1° grid, six-hour VIC time step and cold start from 1 January through 1 March 2010. The regional estuary run used a point selected in the web workbench without a GRDC ID or reference area.

| Outlet | MERIT reach | Upstream units in model domain | Minimum daily flow (m³/s) | Peak daily flow (m³/s) |
| --- | ---: | ---: | ---: | ---: |
| BLUMENAU gauge | 64047649 | 255 | 1.465 | 1,136.736 |
| Tributary outside the gauge catchment | 64048411 | 31 | 0.173 | 130.682 |
| Itajaí estuary | 64047633 | 329 | 1.110 | 1,375.082 |

All three peaks occurred on 13 January 2010. For each pair, the active grid, VIC parameters,
daily meteorology, MetSim state and forcing, VIC fluxes and RVIC daily flows agreed exactly
(195 scientific variables across 15 NetCDF files, maximum numeric difference zero).
Five generated station identifiers or run paths were checked separately. Native direction,
upstream area and contributing masks agreed pixel for pixel. At the gauge and estuary,
the largest distance between exported boundary geometries was 7.11 × 10⁻¹⁵ degrees.

[File inventory and SHA-256 checksums](artifact-manifest.json) · [Regional data sources](DATA.md) · [Historical model evaluation](historical/README.md)

## Earlier station checks (v4 and v5)

The v5 input checks covered the station and its upstream domain.

- Every written NetCDF variable has the same dtype, shape and raw-value hash as its selected source slice.
- Every selected vector geometry and attribute equals its upstream source feature exactly.
- Native D8, official UPA and DEM windows preserve cell values and geotransforms without resampling.
- D8 and UPA source-window byte hashes also match the historical spatial evidence.

The [49 spatial checks](spatial-comparison.json) compare the earlier **v4** subset with
the global sources using the shared CLI. They cover the original gauge only.
All five candidate reaches, the recommendation, complete upstream set (255 units), native outlet,
1,562,664-cell upstream mask, geometry coordinates and scientifically relevant report fields are equal.
The outlet is longitude -49.065, latitude -26.918333333333333, with official UPA 11,921.8759765625 km².
GeoJSON bytes differ only in the explicitly recorded source-fingerprint and generated station-ID fields;
the geometry and remaining content are equal.

An earlier subset preserved only upstream closure and failed the existing downstream-topology check.
The v5 329-feature vector subset included complete downstream paths and their upstream closure.
This changes the data selection, not the scientific algorithm. Both controls correctly report that the
custom-point reference needs user confirmation; no authoritative station registration was fabricated.

## Original station numerical comparison (v5)

The v5 source package and the original global sources were run separately for 60 days using the
same code version and model settings. The 16 by 14 model grid has 145 active cells.
The comparison covers 200 variables across 15 NetCDF files. All 195 scientific variables are exactly equal, including coordinates,
fractions, VIC parameters, daily weather, the 90-day MetSim state, six-hour forcing, VIC fluxes,
RVIC unit hydrographs, daily streamflow and restart storage. The maximum numeric difference is zero. No floating-point tolerance was needed. Five station/path string variables and the restart character
width differ only by verified run identities. See the [v5 comparison](numerical-comparison.json) and [reference outputs](reference/README.md).

VIC and routed records cover 2010-01-01 through 2010-03-01 (60 days). Meteorological preparation
retains the full 2010 calendar year and the preceding 90-day state. VIC itself was not run for a full year.

### Why the DEM tile layout matters

The first complete test exposed a storage-layout dependency in the unchanged DEM aggregation tool.
Combining two DEM tiles into one window preserved raw source values but changed the library's
window/mosaic selection for 921,588 pixels. Mean target-cell elevation differed by up to 4.3656005859375 m
and valid fraction by 0.008333325386047363. The original global layout produced one 1,920-pixel NoData
column, whereas the single cropped mosaic did not. That first test was not accepted for equivalence.
The v5 package preserves the original tile origins, dimensions and order using sparse relative VRTs.
Its intermediate DEM mosaic, snow-band inputs and subsequent model results now exactly match the
global control. The scientific algorithm and the global mosaic's existing NoData behavior were unchanged.
Keep the original tile layout when preparing the DEM.

## Reproducing the paired comparison

Use the same code version, environments, station requirements, model profiles and 60-day period in
separate output directories for the global-source and subset-source runs. Keep the source roots read-only.
Record the following checks and any differences.

1. Candidate reaches, recommendation, distance and area checks from the original station point.
2. Selected reach, complete upstream COMID set, native outlet, basin mask/extent and area.
3. Model-grid coordinates, cell areas, fractions, masks, parameter fields and DEM-derived quantities.
4. Daily meteorology, MetSim state input and generated six-hour forcing, including time bounds and units.
5. Dimensions, masks, finite values and maximum absolute and relative differences for VIC variables and daily RVIC flow.
6. Run status, result paths, actual first/last dates and user-visible delivery receipt.

Expected lossless fields should compare exactly. Any floating-point tolerance must be stated and justified
before accepting the numerical comparison. Record any mismatch. A historical run
with different code, calibrated parameters or a longer period is not a same-configuration control.
