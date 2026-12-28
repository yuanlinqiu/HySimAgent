# BLUMENAU data and attribution

The **v6 regional archive** supplies the spatial inputs and daily weather for the [60-day example](README.md). You can use it without downloading global datasets or assembling weather files. The archive contains 26 data files (29.3 MiB unpacked) plus source records and notices.

## Obtain, verify and unpack

Check for `case-data/blumenau_sources_v6.tar.gz` at the repository root. If you received the archive separately, create `case-data/` if needed and put the archive there. A standalone public download URL is not yet available.

From the repository root on Linux, verify the [archive checksum](data-package-receipt.json). The first command must print `OK` before extraction proceeds.

```sh
echo 'a5aa9cadc38194e141799c831154ae312c5c726de4e32d52fbf6baaae3fb1e9b  case-data/blumenau_sources_v6.tar.gz' | sha256sum --check - &&
tar -xzf case-data/blumenau_sources_v6.tar.gz -C case-data
```

Keep the layout of `case-data/blumenau_sources_v6/` intact. Pass this directory to [the setup script](README.md#configure-a-local-installation) and write outputs elsewhere.

- [Package receipt](data-package-receipt.json) records the compressed size (27,444,930 bytes) and SHA-256.
- [Source inventory](source-package-manifest.json) records the original paths, subset windows, file sizes and checksums.
- Keep `ATTRIBUTION.md`, `LICENSES/`, `source_subset_manifest.json` and `file-manifest.json` with the data. Review the component terms before use or redistribution.

## Source attribution and component terms

| Dataset | Frozen version | Redistribution condition to preserve |
| --- | --- | --- |
| [MERIT-Basins](https://www.reachhydro.org/home/params/merit-basins) | v01_bugfix1, partition 64, selected whole features | Producer-dependent contributor CC BY-NC-SA 4.0 or UCSD notice; exact producer branch remains unresolved |
| [MERIT Hydro](https://global-hydrodynamics.github.io/MERIT_Hydro/) | v1.0.1, original D8 and official UPA | Applicable CC BY-NC 4.0 option and attribution |
| [MERIT DEM](https://global-hydrodynamics.github.io/MERIT_DEM/) | Historical frozen v1.0.3 | Applicable CC BY-NC 4.0 option and attribution |
| [VICGlobal](https://zenodo.org/records/5038653) | v1.6d, South America | CC BY 4.0 and attribution |
| [MSWEP](https://www.gloh2o.org/mswep/) | V280/Past, 2009-2010 daily values in annual files | Attribution under CC BY-NC 4.0. Review [GloH2O terms](#weather-data-redistribution) before sharing |
| [MSWX](https://www.gloh2o.org/mswx/) | V100/Past, Tmin/Tmax/Wind, 2009-2010 | Attribution under CC BY-NC 4.0. Review [GloH2O terms](#weather-data-redistribution) before sharing |
| [GRDC](https://grdc.bafg.de/data/data_portal/) | Station 3653352 metadata and historical statistical results | No GRDC catalog or raw daily observations in this package |

Each dataset retains its own terms and any applicable user agreement. The software license does not cover these data. Keep the provider credits, license texts and descriptions of changes in the archive with the data.

### Weather data redistribution

GloH2O lists [MSWEP](https://www.gloh2o.org/mswep/) and [MSWX](https://www.gloh2o.org/mswx/) under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). This license permits noncommercial sharing and adaptation subject to its conditions. Credit Hylke E. Beck and coauthors and GloH2O, link to the license and identify the changes. Cite [Beck et al. (2019)](https://doi.org/10.1175/BAMS-D-17-0138.1) for MSWEP V2 and [Beck et al. (2022)](https://doi.org/10.1175/BAMS-D-21-0145.1) for MSWX.

The [eight regional files](#daily-meteorology-stored-by-year) preserve daily source values after annual concatenation and cropping. We treat sharing them as redistribution of data subsets. Section 5.3 of the [GloH2O terms](https://www.gloh2o.org/terms-and-conditions/) allows distribution expressly permitted by a license. Section 6.1 recognizes dataset-specific licenses. Sections 6.2 and 7 also require prior written consent for redistribution. We have not verified whether the license exception covers these V280 and V100 files under the terms accepted at download. Check those terms before redistributing the archive.

### GRDC observations

The station information and observations used for [historical evaluation](historical/README.md) are credited to **The Global Runoff Data Centre, 56068 Koblenz, Germany**. The example reports simulated flow and summary statistics. To recompute the scores, request observations for BLUMENAU (3653352) directly from the [GRDC Data Portal](https://grdc.bafg.de/data/data_portal/). GRDC prohibits forwarding its downloaded records in whole or in part.

### MERIT-Basins notices

The [provider](https://www.reachhydro.org/home/params/merit-basins) distinguishes contributor data under CC BY-NC-SA 4.0 from UCSD/CW3E data under the [UCSD notice](https://www.reachhydro.org/home/ucsd-license). The archived metadata do not identify which producer supplied these features. Both notices accompany the package. The applicable terms depend on the producer and cannot be selected by the recipient.

If the contributor terms apply, preserve attribution and ShareAlike conditions for adaptations. If the UCSD terms apply, retain the full notice and its purpose restrictions. Neither notice changes the terms for other components.

## Spatial coverage

The 329 river reaches and their catchments drain to COMID 64047633. Select a point on the network and [check the snapped outlet](README.md#choose-an-outlet-on-the-river-network) before simulation.

- **Flow direction and upstream area.** Native D8 and UPA windows span the full upstream domain, a 10 km buffer and the reader's halo. Each raster has 2,337 columns and 2,004 rows.
- **Elevation.** Two native DEM windows and their relative VRTs preserve the original tile origins, ordering and 6,000 × 6,000 virtual grids. Areas outside the windows are NoData. Keep the filenames and layout intact for [consistent elevation aggregation](VERIFICATION.md#original-station-numerical-comparison-v5).
- **NetCDF inputs.** Cropping preserves source coordinates, raw values, time coverage and scientific attributes. Two provenance attributes use [portable paths](#portable-metadata).

## Daily meteorology stored by year

The original MSWEP and MSWX downloads contain one file per day. The project combined `MSWEP/V280/Past/Daily` and `MSWX/V100/Past/{Tmin,Tmax,Wind}/Daily` records along the time axis, writing one NetCDF file per variable and calendar year. Spatial cropping then retained the regional grid cells. Their daily values and timestamps are unchanged.

| Case path (each `{year}` is 2009 or 2010) | Variable | Retained units | Daily quantity |
| --- | --- | --- | --- |
| `MSWEP/V280/Past/Daily_ByYear/MSWEP_Prec_{year}.nc` | `precipitation` | `mm d-1` | Daily precipitation total |
| `MSWX/V100/Past/Tmin/Daily_ByYear/MSWX_Tmin_{year}.nc` | `air_temperature` | `degree_Celsius` | Daily minimum temperature |
| `MSWX/V100/Past/Tmax/Daily_ByYear/MSWX_Tmax_{year}.nc` | `air_temperature` | `degree_Celsius` | Daily maximum temperature |
| `MSWX/V100/Past/Wind/Daily_ByYear/MSWX_Wind_{year}.nc` | `wind_speed` | `m s-1` | Daily mean wind speed |

Each of the eight files contains 365 daily records on the same 24 × 22 longitude–latitude grid. Timestamps run from 1 January to 31 December at 00:00. The source units remain `days since 1900-1-1 00:00:00`. No `calendar` attribute was added.

**Time coverage.** The reader requires complete calendar years. MetSim uses 3 October – 31 December 2009 for its 90-day state window. VIC uses 1 January – 1 March 2010. [Full-period modeling](FULL_MODELING.md) requires additional years.

**Day boundary.** The configuration assumes UTC days for MSWEP. The archived headers and preparation record do not independently establish the provider's exact daily interval. This example uses the V280/V100 `Past/Daily` layers. Descriptions of three-hourly products or newer releases do not establish the timing of these daily files.

See [weather preparation and verification](../../preprocessing/met_forcing_prep/README.md#blumenau-prepared-annual-files) for the original daily paths, the annual reader and the available preprocessing code.

## Portable metadata

The v6 source manifest records the selected spatial slices, raw variable hashes and portable replacements
for two path-valued global attributes in the eight meteorology files, `annual_source_directory`
and `annual_processing_code`. The earlier [v5 metadata comparison](portable-metadata-comparison.json)
documents the original station package. Its spatial dimensions and whole-file checksums apply to v5.
