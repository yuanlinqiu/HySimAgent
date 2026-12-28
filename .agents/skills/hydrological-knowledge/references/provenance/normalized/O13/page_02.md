# ERA5 family post-processed daily statistics documentation - Copernicus Knowledge Base - ECMWF Confluence Wiki

- Original: [page_02.html](../../index.md#o13)
- URL: https://confluence.ecmwf.int/spaces/CKB/pages/462888259/ERA5%2Bfamily%2Bpost-processed%2Bdaily%2Bstatistics%2Bdocumentation
- SHA-256: `b40dea03a2b00c987d99455892a155f47c663338502e09dff1459e09c2a0c79e`
- Status: normalized reading aid; complex table spans and mathematical notation require original-page checks.

<a id="block-0001"></a>
- Jira links

<a id="block-0002"></a>
- Attachments (0) Page History Page Information Resolved comments View in Hierarchy View Source Export to PDF Export to Word Hide Inline Comments Explore Built-in Scripts

<a id="block-0003"></a>
# ERA5 family post-processed daily statistics documentation

<a id="block-0004"></a>
- Created by Michela Giusti, last updated on Jul 30, 2026 5 minute read

<a id="block-0005"></a>
Last modified on Jul 30, 2026 10:32

<a id="block-0006"></a>
Table of Contents

<a id="block-0007"></a>
# Introduction

<a id="block-0008"></a>
The ERA5 family daily statistics catalogue entries provide post-processed daily aggregated data (for four statistics) for the ERA5 and ERA5-Land hourly data. These entries replace the ERA5 daily statistics application in the legacy Climate Data Store. This gives users a more consistent feel to accessing the data, and means that the returned data is more inline with other data files produced by the CDS.

<a id="block-0009"></a>
The daily statistics are calculated as part of the retrieval and the data are not permanently archived. The daily statistics are calculated using the aggregate submodule in the earthkit-transforms python package. However, to ensure that the daily statistics calculated represent the period requested (e.g. for accumulated variables), several additional steps are taken, as documented here.

<a id="block-0010"></a>
# How the daily statistics are calculated

<a id="block-0011"></a>
This section describes in details the process for calculating the daily statistics. Most users will only need to use the CDS webforms or the CDS API to access the data.

<a id="block-0012"></a>
For a full technical demonstration of the calculation, please view the Jupyter Notebook below. The general workflow is:

<a id="block-0013"></a>
- Initialise the request and map all the variables, including:the time zone selection is converted to a time_shift integer which represents the number of hours.The frequency selected is converted to an integer representing the number of hours

<a id="block-0014"></a>
- Loop over the requested variables:If the variable is an accumulated or mean-rate variable, we subtract one hour from the time_shiftFor ERA5 single-levels and ERA5 pressure-levels, the accumulated and mean rate variables represent the hour to the time-stamp, that is, the data time-stamped as YYYY/MM/DD 00:00, represents the accumulation/mean-rate of the data for the time period 23:00 to 00:00 for the date YYYY/MM/DD-1.If the time_shift is greater than zero, the preceding day is added to the requestTo ensure a full sampled period, only the UTC time-zone or time-zones West of UTC (i.e. UTC-HH:00) can be retrieved for the first available day of date (01/01/1940 for ERA5 and 01/01/1950 for ERA5-Land)If the time_shift is less than zero, the following day is added to the requestThe time steps required for the daily statistics calculation are created as a list and added to the request:time steps list this_time: list[str] = [f"{i+(this_hour%frequency):02d}:00:00" for i in range(0, 24, frequency)] The data is requested and returned in grib formatThe data is opened using xarray with args and kwargs used by the parent entry.The daily statistic is calculated using the following command:time steps list daily_data = earthkit.transforms.aggregate.daily_reduce(how=HOW, time_shift = {"hours": this_hour}, remove_partial_periods= True) # Where: # daily_mean, HOW="mean" # daily_max, HOW="max" # daily_min, HOW="min" # daily_sum, HOW="sum" The xarray objects is written to netCDF

<a id="block-0015"></a>
- The netCDF file[s] are returned to the user

<a id="block-0016"></a>
## Jupyter notebook demonstrating the calculation of the daily statistics

<a id="block-0017"></a>
For the latest version please see here: Daily statistics

<a id="block-0018"></a>
# Data organisation and access

<a id="block-0019"></a>
The following table provides an overview of which daily data are available.

<a id="block-0020"></a>
Table 1:

<a id="block-0021"></a>
|  | Instantaneous parameters | Accumulated parameters |
| --- | --- | --- |
| ERA5 single levels(reanalysis and ensemble) | ✔ | ✔ |
| ERA pressure levels(reanalysis and ensemble) | ✔ | ✔ |
| ERA5-Land | ✔ | X |

<a id="block-0022"></a>
The data are available from the Climate Data Store (CDS) webforms:

<a id="block-0023"></a>
- Derived ERA5 daily statistics on single levels from 1940 to present

<a id="block-0024"></a>
- Derived ERA5 daily statistics on pressure levels from 1940 to present

<a id="block-0025"></a>
- Derived ERA5-Land daily statistics from 1950 to present

<a id="block-0026"></a>
or programatically from the CDS API:

<a id="block-0027"></a>
```text
import cdsapi

dataset = "derived-era5-single-levels-daily-statistics"
request = {
    'product_type': 'reanalysis',
    'variable': ['10m_u_component_of_wind'],
    'year': '2024',
    'month': ['01'],
    'day': ['01'],
    'daily_statistic': 'daily_mean',
    'time_zone': 'utc+00:00',
    'frequency': '1_hourly'
}

client = cdsapi.Client()
client.retrieve(dataset, request).download()
```

<a id="block-0028"></a>
# Spatial grid

<a id="block-0029"></a>
The ERA5 reanalysis atmospheric data resolution is 0.25° and the ERA5 ensemble atmospheric data resolution is 0.5°.

<a id="block-0030"></a>
The ERA5 wave data resolution is 0.5° and the ERA5 ensemble wave data resolution is 1.0°.

<a id="block-0031"></a>
The ERA5-Land data resolution is on 0.1°.

<a id="block-0032"></a>
# Temporal frequency

<a id="block-0033"></a>
Users can select to calculate daily statistics from 1 hour, 3 hours and 6 hours data.

<a id="block-0034"></a>
# Data format

<a id="block-0035"></a>
The post-processed daily statistics are provided in netCDF format only (in a zip file). The structure and naming conventions used are the same as the hourly dataset used as input. The data is provided as one netCDF file per variable, and all files will be archived in a zip file for downloading.

<a id="block-0036"></a>
# Accumulated variables for ERA5 land

<a id="block-0037"></a>
Please note that ERA5-Land daily accumulated parameters are not available from the catalogue entry.

<a id="block-0038"></a>
Please, note that the convention for accumulations used in ERA5-Land differs with that for ERA5. The accumulations in the short forecasts of ERA5-Land (with hourly steps from 01 to 24) are treated the same as those in ERA-Interim or ERA-Interim/Land, i.e., they are accumulated from the beginning of the forecast to the end of the forecast step. For example, runoff at day=D, step=12 will provide runoff accumulated from day=D, time=0 to day=D, time=12. The maximum accumulation is over 24 hours, i.e., from day=D, time=0 to day=D+1,time=0 (step=24).

<a id="block-0039"></a>
- HRES: accumulations are from 00 UTC to the hour ending at the forecast step

<a id="block-0040"></a>
- For the CDS time, or validity time, of 00 UTC, the accumulations are over the 24 hours ending at 00 UTC i.e. the accumulation is during the previous day

<a id="block-0041"></a>
The data time-stamped YYYY/MM/DD 00:00 represents the total daily accumulation for the date YYYY/MM/DD-1. Therefore:

<a id="block-0042"></a>
- To calculate the daily accumulation for UTC, you just need to sample the ERA5-Land data at 00:00 and be aware that the data is representative of the day before the time stamp in the dataNote, this is why we do not include this, as it would in effect be the same data but with a different time stamp, leading to confusion

<a id="block-0043"></a>
- To calculate the daily accumulation for non-UTC time-zones we must sample the data at 2 time steps and then carefully combine them so that they are associated to the correct. This is quite complex and we provide the following notebook as guidance:

<a id="block-0044"></a>
For the latest version please see here: Daily accumulation for ERA5-land

<a id="block-0045"></a>
# Known Issues

<a id="block-0046"></a>
- Issue with ERA5 family daily accumulated variables for non-UTC timezones now resolved

<a id="block-0047"></a>
# Resolved issues

<a id="block-0048"></a>
- Incorrect Time Alignment for Certain Daily Aggregated Variables resolvedThe incorrect Time Alignment issue affecting the following variables identified in June 2026 is now been solved:- maximum_2m_temperature_since_previous_post_processing- minimum_2m_temperature_since_previous_post_processing- 10m_wind_gust_since_previous_post_processing- maximum_total_precipitation_rate_since_previous_post_processing- minimum_total_precipitation_rate_since_previous_post_processingWhat was the problem?For aggregated variables, the 00:00 time step represents the aggregation period of the previous day and requires a one-hour time shift during processing. Due to an error, this correction was not applied to the affected variables listed above.As a result, downloaded values for these variables are associated with a time period that is shifted by +1 hour relative to the timezone selected by the user.Who is affected?Users who downloaded any of the affected variables before the fix was implemented on 30-Jul-2026 will have incorrectly time-aligned data.For example, if a user had selected UTC+0, the downloaded values actually corresponded to UTC+1.Current StatusThe issue has been resolved.RecommendationIf you downloaded data before 30-07-2026, please request the data again.

<a id="block-0049"></a>
This document has been produced in the context of the Copernicus Climate Change Service (C3S).

<a id="block-0050"></a>
The activities leading to these results have been contracted by the European Centre for Medium-Range Weather Forecasts, operator of C3S on behalf of the European Union (Delegation Agreement signed on 11/11/2014 and Contribution Agreement signed on 22/07/2021). All information in this document is provided "as is" and no guarantee or warranty is given that the information is fit for any particular purpose.

<a id="block-0051"></a>
The users thereof use the information at their sole risk and liability. For the avoidance of all doubt , the European Commission and the European Centre for Medium - Range Weather Forecasts have no liability in respect of this document, which is merely representing the author's view.

<a id="block-0052"></a>
# Related articles

<a id="block-0053"></a>
- Page: The family of ERA5 datasets

<a id="block-0054"></a>
- Page: Conversion table for accumulated variables (total precipitation/fluxes)

<a id="block-0055"></a>
- Page: ERA5-Land hourly Analysis Ready Cloud Optimised (ARCO) data on single levels from 1950 to present: Product User Guide (PUG)

<a id="block-0056"></a>
- Page: ENSO impacts (based on ERA5 reanalysis)

<a id="block-0057"></a>
- Page: ERA5 - Q & A

<a id="block-0058"></a>
- No labels

<a id="block-0059"></a>
Feedback: C3S User Satisfaction Survey - CAMS User Satisfaction Survey

<a id="block-0060"></a>
Training: ECMWF training resources

<a id="block-0061"></a>
Web: C3S Help and Support - CAMS Help and Support

