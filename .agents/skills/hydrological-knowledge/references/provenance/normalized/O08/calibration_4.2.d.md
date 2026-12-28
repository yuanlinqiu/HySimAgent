# Calibration - VIC

- Original: [calibration_4.2.d.html](../../index.md#o08)
- URL: https://vic.readthedocs.io/en/vic.4.2.d/Documentation/Calibration/
- SHA-256: `68f64471762ad483da870680dd54a6ad114f3846a991a48eeabc5387c081b03f`
- Status: normalized reading aid; complex table spans and mathematical notation require original-page checks.

<a id="block-0001"></a>
# Calibration of VIC and Routing Model¶

<a id="block-0002"></a>
While many of the parameters for these models are based on satellite observations or geological surveys, some of them are either so hetergeneous in space that in situ measurements cannot capture the large-scale "effective" values, or are more conceptual (such as soil layer boundaries) and do not correspond to actual physically-observable quantities. For these parameters, we either must make assumptions about their values or calibrate them (find optimal values for them) that minimize the differences between model output and observations.

<a id="block-0003"></a>
# General Notes on Calibration¶

<a id="block-0004"></a>
We can think of the VIC model and routing model as two parts of one larger modeling framework. Both models contain parameters that require either calibration or a priori estimates of their values.

<a id="block-0005"></a>
The total set of calibratable parameters from the two models can be quite large, so here at UW we typically make educated guesses about some of them to reduce the number of parameters to calibrate. Routing model parameters usually fall into the category of educated guesses. For some reasonable parameter values, see the section on Routing Model Calibration, below.

<a id="block-0006"></a>
The most common observation to use for calibration is streamflow. To use streamflow to calibrate VIC model parameters, we must convert VIC's simulated runoff and baseflow into simulated discharge using the routing model (presumably using reasonable estimates for the routing model parameters).

<a id="block-0007"></a>
It is also possible, of course, to calibrate the model to match other observations such as in situ measurements of soil moisture, ET or snow depth, or satellite observations of soil moisture, inundation, or snow coverage/depth. For these, obviously the routing model need not be run.

<a id="block-0008"></a>
Dividing the record: for most applications it is necessary to ensure that you have an independent record for calibration and validation (or evaluation) of the streamflow hydrograph. i.e. DO NOT calibrate on your entire period of record, save approximately one half of the time series for an independent evaluation of the calibration.

<a id="block-0009"></a>
# VIC Model Calibration¶

<a id="block-0010"></a>
Although the VIC model contains many parameters, it is more appropriate to adjust some of these parameters during calibration than others. Often the distinction is based on the degree to which the parameter values can actually be measured or observed. The parameters most often adjusted during calibration of the VIC model include, b_infilt, Ds, Ws, Dsmax and soil depth.

<a id="block-0011"></a>
## Soil Parameters¶

<a id="block-0012"></a>
For calibration information involving soil parameters, click here.

<a id="block-0013"></a>
## Snow Parameters¶

<a id="block-0014"></a>
For calibration information involving snow parameters, click here.

<a id="block-0015"></a>
## Other Parameters¶

<a id="block-0016"></a>
For calibration information involving parameters other than soil and snow, click here.

<a id="block-0017"></a>
Care should always be taken to ensure that the parameters are within physically-realistic ranges. In many cases these ranges are provided by clicking on the variable name in the parameter file description, but they must always be tailored to the specific application area.

<a id="block-0018"></a>
## Calibration Methods¶

<a id="block-0019"></a>
There are a variety of methods that may be used to optimize the parameters in the VIC model. The hydrology lab at UW most commonly uses the MOCOM-UA method.

<a id="block-0020"></a>
- MOCOM-UA

<a id="block-0021"></a>
- Other Methods

<a id="block-0022"></a>
## Tips¶

<a id="block-0023"></a>
- Vegetation Classes and Snowbands Vegetation classes and number of snowbands strongly controls computational expense. Gridcells with vegetation classes that cover less than 1-2 % of the gridcell can be removed. This will save time when running the model. If you are looking at change in streamflow as a function of change in vegetation, this should not be done.

<a id="block-0024"></a>
- Compiler Optimazation The GNU gcc compiler has three levels of optimization: -O1, -O2, -O3. Use of these optimizations must be done carefully. As long as the results are the same as for the non-optimized code you can use any optimization level you want.

<a id="block-0025"></a>
- Filter on Precipitation Another way to save time during calibration is to calibrate only the gridcells that contribute to about 75% of the basin's streamflow. Some sub-basins in the Columbia River had areas with very little precipitation and some areas with high precipitation. We filtered out the dry areas and ran only the wet ones.

<a id="block-0026"></a>
- Aggregation to One Degree If you are working at resolutions as low as 1/8 or 1/16 of a gridcell it might help to run the basin at 1 degree. When you have found a parameter set that gives you reasonable results, the parameters can be extracted out to the closest 1/8 degree gridcells. This can get you close to good results very fast. Currently, there is no program available for this.

<a id="block-0027"></a>
# Routing Model Calibration¶

<a id="block-0028"></a>
Our advice regarding routing model calibration is less specific than for the VIC model. Most of our applications here have focused on monthly discharge from large basins, which does not require high accuracy in the routing model parameters. For this reason, we generally do not calibrate the routing model. For parameters, such as flow direction and contributing fraction, that can be obtained automatically from a DEM, we have tools to generate these files. For other parameters such as flow velocity, diffusivity, and the grid cell unit hydrograph, we tend to choose physically reasonable values without further calibration. For details on the calibration process, we refer interested users to the papers by Lohmann, et al. (1996, 1998).

<a id="block-0029"></a>
## Parameters¶

<a id="block-0030"></a>
The routing model contains many parameters, but it is more appropriate to adjust some of these parameters during calibration than others. Often the distinction is based on the degree to which the parameter values can actually be measured or observed. The routing model parameters most often adjusted during calibration are velocity, diffusivity, and the unit hydrograph.

<a id="block-0031"></a>
Lohmann et al. (1996) suggest velocity values in the range of 1 to 3 m/s and diffusivity of 200 to 4000 m2/s for the Weser basin in Germany.

<a id="block-0032"></a>
Nijssen et al. (1997) quote velocity values of 0.5 to 2.0 m/s for the Columbia basin and 1.0 m/s for the Delaware.

<a id="block-0033"></a>
If only monthly mean flows are required then diffusivity of 800 m2/s and velocity of 1.5 m/s are deemed acceptable. If daily values are required then the calibration methodology outlined in Lohmann et al. (1996, 1998a and 1998b) should be followed.

<a id="block-0034"></a>
The example routing parameter files in the Stehekin dataset (vic.sample.stehekin.tgz, available under Sample Data Sets on the download page) should serve as a good starting point for your routing parameters.

