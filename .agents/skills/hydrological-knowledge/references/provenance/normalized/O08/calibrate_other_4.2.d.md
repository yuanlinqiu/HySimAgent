---
source_id: O08
language: en
version: VIC 4.2.d (historical)
captured_on: 2026-11-11
normalized_on: 2026-11-11
raw_sha256: f071e1a6d12a0630d2f9a11757419ab8fb28b3e651f5da607fc986420e68e019
---

# CalibrateOther - VIC

- Original: [calibrate_other_4.2.d.html](../../index.md#o08)
- URL: https://vic.readthedocs.io/en/vic.4.2.d/Documentation/CalibrateOther/
- Status: normalized reading aid; historical 4.2.d statements only. Referenced GIF assets were not supplied with the HTML and are not reconstructed or downloaded.

<a id="block-0001"></a>
# VIC Model Calibration Using Parameters Other Than Soil or Snow¶

<a id="block-0002"></a>
For grid cells with an overstory the model calculates a windspeed profile through the canopy. The wind profile through the canopy is controlled by

<a id="block-0003"></a>
- the exponential decay through the overstory and the canopy displacement

<a id="block-0004"></a>
- and roughness heights. In general these parameters are fixed for a given

<a id="block-0005"></a>
- vegetation type

<a id="block-0006"></a>
Shortwave radiation attenuation trough the canopy is calculated as a function of LAI and an exponential decay coefficient. A value of 0.5 is set as default but values in the range 0.1 to 0.6 have been used in our simulations. Care must be taken so that manipulation of the vegetation attenuation parameters for shortwave radiation and wind reflect real conditions and values. These parameters should be treated as calibration parameters only as needed to correctly describe under-canopy radiation and wind. Both the wind and the shortwave radiation under the canopy should be in the range from 0.1 to 0.5 of the above canopy values.

