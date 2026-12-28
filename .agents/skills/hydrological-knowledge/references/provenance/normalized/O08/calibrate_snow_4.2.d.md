---
source_id: O08
language: en
version: VIC 4.2.d (historical)
captured_on: 2026-11-11
normalized_on: 2026-11-11
raw_sha256: 9006f3f45ec3c52d8c1df42f1578a269a773102036f4bfe711d8e4ca329e9c95
---

# CalibrateSnow - VIC

- Original: [calibrate_snow_4.2.d.html](../../index.md#o08)
- URL: https://vic.readthedocs.io/en/vic.4.2.d/Documentation/CalibrateSnow/
- Status: normalized reading aid; historical 4.2.d statements only. Referenced GIF assets were not supplied with the HTML and are not reconstructed or downloaded.

<a id="block-0001"></a>
# VIC Model Calibration Using Snow Parameters¶

<a id="block-0002"></a>
- MAX_SNOW_TEMP - Maximum air temperature at which snow can fall. Usually set to 1.5 C. This value is set in the global control file.

<a id="block-0003"></a>
- MIN_SNOW_TEMP - Minimum air temperature at which rain can fall. Usually set to -0.5 C This value is set in the global control file.

<a id="block-0004"></a>
- SNOW_ROUGH - Snow surface roughness. Values used are in the range of 5 mm to 20 cm. This value have effect on sublimation, sensibel/latent heat fluxes. A higher value gives more sublimation, higher sensible heat fluxes. Increased snow surface roughness can be used to force the snowmelt to come alitle earlyer in the melt periods. It should be noticed that the snow surface roughness is not only the snowgrainsize in the top layer, but is a factor that describes how much irregularityes there are to make turbulent eddies to transport energy.

<a id="block-0005"></a>
SNOW ALBEDO - Very important for calculation of the snowmelt is the initial snow albedo and how the decay in albedo is calculated as the snow ages and metamorphosis changes the snow structure. All the snow albedo parameters are set in the file snow.h.

<a id="block-0006"></a>
snow.h default values: <code>```</code>

<a id="block-0007"></a>
# define NEW_SNOW_ALB 0.85¶

<a id="block-0008"></a>
# define SNOW_ALB_ACCUM_A 0.94¶

<a id="block-0009"></a>
# define SNOW_ALB_ACCUM_B 0.58¶

<a id="block-0010"></a>
# define SNOW_ALB_THAW_A 0.82¶

<a id="block-0011"></a>
# define SNOW_ALB_THAW_B 0.46¶

<a id="block-0012"></a>
<code>```</code>

<a id="block-0013"></a>
Initial albedo of new snow is by default set to 0.85. All the equations describing albedo follow Bras 1990 page 262.

<a id="block-0014"></a>
[Image referenced by original HTML; asset not supplied](https://vic.readthedocs.io/en/vic.4.2.d/Documentation/Bernt/calibration/Image4.gif)

<a id="block-0015"></a>
Where a is new snow albedo, b and c are parameters, t is number of days since last snowfall.

<a id="block-0016"></a>
[Image referenced by original HTML; asset not supplied](https://vic.readthedocs.io/en/vic.4.2.d/Documentation/Bernt/calibration/Image5.gif)

<a id="block-0017"></a>
for the accumulation season

<a id="block-0018"></a>
[Image referenced by original HTML; asset not supplied](https://vic.readthedocs.io/en/vic.4.2.d/Documentation/Bernt/calibration/Image6.gif)

<a id="block-0019"></a>
for the melt season

<a id="block-0020"></a>
New snow albedo should be in the range 0.75 to 0.95. There should be no spatial variability in the new snow albedo. These parameters should be used in a consistance way for the whole basin. Do the changes in snow.h and recompile before running the model again.

