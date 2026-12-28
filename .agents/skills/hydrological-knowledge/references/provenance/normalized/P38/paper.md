---
source_id: P38
language: en
status: page_anchored_extraction_not_scientific_verification
---

# Towards reducing the high cost of parameter sensitivity analysis  in hydrologic modeling: a regional  parameter sensitivity analysis approach

DOI: https://doi.org/10.5194/hess-27-3241-2023

Reading aid extracted from the retained PDF. PDF page numbers include cover pages. Equations and tables require checking against the original PDF.


<a id="pdf-page-01"></a>

## PDF page 1

Hydrol. Earth Syst. Sci., 27, 3241–3263, 2023
https://doi.org/10.5194/hess-27-3241-2023
© Author(s) 2023. This work is distributed under
the Creative Commons Attribution 4.0 License.
Towards reducing the high cost of parameter sensitivity analysis
in hydrologic modeling: a regional parameter
sensitivity analysis approach
Samah Larabi1, Juliane Mai2, Markus Schnorbus1, Bryan A. Tolson2, and Francis Zwiers1
1Paciﬁc Climate Impacts Consortium, University of Victoria, Victoria, British Columbia, Canada
2Department of Civil and Environmental Engineering, University of Waterloo, Waterloo, Ontario, Canada
Correspondence: Samah Larabi (slarabi@uvic.ca)
Received: 16 January 2023 – Discussion started: 24 January 2023
Revised: 17 July 2023 – Accepted: 25 July 2023 – Published: 8 September 2023
Abstract. Land surface models have many parameters that
have a spatially variable impact on model outputs. In apply-
ing these models, sensitivity analysis (SA) is sometimes per-
formed as an initial step to select calibration parameters. As
these models are applied to large domains, performing sen-
sitivity analysis across the domain is computationally pro-
hibitive. Here, using a Variable Inﬁltration Capacity model
(VIC) deployment to a large domain as an example, we show
that watershed classiﬁcation based on climatic attributes and
vegetation land cover helps to identify the spatial pattern of
parameter sensitivity within the domain at a reduced cost.
We evaluate the sensitivity of 44 VIC model parameters
with regard to streamﬂow, evapotranspiration and snow wa-
ter equivalent over 25 basins with a median size of 5078 km2.
Basins are clustered based on their climatic and land cover
attributes. Performance in transferring parameter sensitivity
between basins of the same cluster is evaluated by the F1
score. Results show that two donor basins per cluster are suf-
ﬁcient to correctly identify sensitive parameters in a target
basin, with F1 scores ranging between 0.66 (evapotranspira-
tion) and 1 (snow water equivalent). While climatic attributes
are sufﬁcient to identify sensitive parameters for streamﬂow
and evapotranspiration, including the vegetation class signif-
icantly improves skill in identifying sensitive parameters for
the snow water equivalent. This work reveals that there is
opportunity to leverage climate and land cover attributes to
greatly increase the efﬁciency of parameter sensitivity analy-
sis and facilitate more rapid deployment of land surface mod-
els over large spatial domains.
1
Introduction
Land surface models (LSMs) are often used over large-scale
domains (i.e., continental or subcontinental river basins) to
analyze hydrologic variables of interest. The main purpose
of large-domain hydrologic modeling is to simulate, in a
spatially consistent manner, the processes governing water
ﬂuxes across different geographic and hydroclimatic regions
(Mizukami et al., 2017). The application of LSMs over large
domains raises several challenges, including the availability
of driving data and observations for calibration and the com-
putational cost of calibration.
Parameter estimation when modeling the hydrology of
large domains is particularly challenging due to the number
of parameters that must be estimated, the resulting compu-
tational demand and the impact of spatial heterogeneity on
parameter transferability. Given the lack of guidance on pa-
rameter transferability over large domains, LSMs often rely
on a priori parameterizations based on expert opinion, case
studies, ﬁeld data or hydrologic theory (Beck et al., 2016;
Rakovec et al., 2019). Speciﬁcally, LSM parametrization of
vegetation and soil characteristics is generally based on other
measured characteristics or is found in the literature from soil
and vegetation classes (Nasonava et al., 2009). This approach
relies on the assumption that vegetation and soil type solely
determine the ideal values of vegetation parameters and soil
parameters, respectively, neither of which is supported by
previous studies (e.g., Rosero et al., 2010; Cuntz et al., 2016;
Bennett et al., 2018).
LSM parameter estimation is a high-dimensional problem
(Göhler et al., 2013; Cuntz et al., 2016). The calibration pa-
Published by Copernicus Publications on behalf of the European Geosciences Union.



<a id="pdf-page-02"></a>

## PDF page 2

3242
S. Larabi et al.: Towards reducing the high cost of parameter sensitivity analysis
rameter space can, however, be reduced by a sensitivity anal-
ysis (SA) that serves to identify parameters that strongly in-
ﬂuence the model output variance. SA provides objective
insights into calibration parameters by eliminating param-
eters from the calibration space that do not affect model
output variance (hereafter called noninformative parameters)
and by reducing the probability of over-parameterization
(Van Griensven et al., 2006; Cuntz et al., 2015; Demirel et
al., 2018). The computational cost of SA depends on the
number of model runs needed to simulate realistic model
responses, which increases signiﬁcantly with the number of
model parameters considered (Sarrazin et al., 2016; Devak
and Dhanya, 2017). Therefore, the SA of LSMs is either
overlooked, calibration parameters are selected based on ex-
pert judgment and/or a previous SA or, when performed, the
list of model parameters analyzed is artiﬁcially shortened to
exclude numerous model parameters whose values are not
known with certainty. Recent sensitivity analysis studies of
LSMs have, however, revealed the impact of ﬁxed-value pa-
rameters (i.e., parameters assigned ﬁxed values, often within
the model code itself) on model output variance (e.g., Men-
doza et al., 2015; Cuntz et al., 2016; Houle et al., 2017), thus
raising the need to explore and estimate these parameters to
improve the spatial accuracy of LSM outputs and the repre-
sentation of hydrologic processes.
Sensitivity analysis studies show that parameter sensitivi-
ties vary geographically depending on the hydroclimatic con-
ditions (Demaria et al., 2007; Gou et al., 2020) and consid-
ered hydrologic processes (Bennett et al., 2018; Sepúlveda
et al., 2022). As land surface models are often applied to
increasingly larger domains, performing sensitivity analysis
across the entire domain to identify the spatial pattern of sen-
sitive parameters becomes increasingly computationally pro-
hibitive, particularly when one considers the large number of
parameters involved. In addition, there is a lack of guidance
in the literature on ways to extrapolate parameter sensitivity
from local to larger scales with a reduced computational cost.
One approach for extrapolating parameter sensitivity is
watershed classiﬁcation, which aims at identifying water-
sheds that are similar in some sense (i.e., according to certain
attributes). Hydrological applications of watershed classiﬁ-
cation include understanding general catchment hydrologic
behavior (e.g., Sawicz et al., 2011), estimating ﬂow duration
curves and streamﬂow at ungauged sites (e.g., Boscarello et
al., 2016; Kanishka and Eldho, 2020) and estimating envi-
ronmental model parameters in data-scarce regions (e.g., Ja-
farzadegan et al., 2020). In this paper, we investigate the util-
ity of watershed classiﬁcation for reducing the cost of large-
scale parameter sensitivity.
Our objective is to demonstrate the application of water-
shed classiﬁcation as a means of regionalizing parameter
sensitivity. We do this using an example deployment of the
Variable Inﬁltration Capacity model (VIC, Liang et al., 1994,
1996). The VIC model has been extensively used for regional
hydrological modeling but with typically only 4 to 11 param-
eters adjusted during calibration (e.g., Wenger et al., 2010;
Shreshta et al., 2012; Oubeidillah et al., 2014; Schnorbus
et al., 2014; Islam et al., 2017; Lohmann et al., 1998; Ni-
jssen et al., 2001; Xie and Yuan, 2006; He and Pang, 2015;
Melsen et al., 2016; Yanto et al., 2017; Ismail et al., 2020;
Gou et al., 2020; Waheed et al., 2020). Nevertheless, many
additional VIC parameters that are typically ﬁxed also affect
model output variance (e.g., Mendoza et al., 2015; Melsen
et al., 2016; Houle et al., 2017; Bennett et al., 2018). Hence,
we examine the regionalization of parameter sensitivity for a
much larger suite of 44 parameters that includes 14 soil pa-
rameters, 4 climate parameters, 6 snow-related parameters, 3
glacier parameters and 17 vegetation-related parameters. In
order to address a range of hydrologic processes, parame-
ter sensitivity is assessed with regard to three model outputs:
streamﬂow, evapotranspiration and snow water equivalent.
This paper is organized as follows. Section 2 describes the
study area, the VIC-GL model and its parametrization, the
sequential screening method and the watershed classiﬁcation
approach used. Section 3 presents the results of the sensitiv-
ity analysis for streamﬂow, evapotranspiration, snow cover
and the results of transferring parameter sensitivity based on
watershed classiﬁcation. Section 4 provides a discussion of
the results followed by conclusions in Sect. 5, where we also
discuss the implications of cost-effective sensitivity analysis
when considering hydrologic models with large numbers of
parameters that are deployed across large domains.
2
Methods
Section 2.1 presents the study area and the dataset used to
drive the VIC-GL model. Section 2.2 describes the version
of VIC used here, while Sect. 2.3 describes its parametriza-
tion and initialization. The parameter sampling strategy is
also described in Sect. 2.3. Section 2.4 presents the efﬁcient
elementary effects (EEE; Morris, 1991) screening method
used to identify VIC-GL informative parameters. Section 2.5
presents the physical similarity approach used to transfer pa-
rameter importance to other basins.
2.1
Study area and dataset
The study area extends over the Paciﬁc Northwest region of
North America from 40.75 to 57.6◦N and from 109.96 to
127.9◦W (see Fig. 1). It encompasses three large watersheds,
the Peace, Fraser and Columbia rivers, with a combined area
of 1 150 624 km2. This region spans many physiographic and
climatic zones, resulting in substantial hydroclimatic spatial
variability. The domain was subdivided into several smaller
basins (158 in total) according to the locations of hydro-
metric gauges. We selected 25 of these basins representing
glacierized conditions in the Coast Mountains and the Rocky
Mountains, semiarid conditions in the interior of both the
Fraser and Columbia rivers and in the eastern Peace River, as
Hydrol. Earth Syst. Sci., 27, 3241–3263, 2023
https://doi.org/10.5194/hess-27-3241-2023



<a id="pdf-page-03"></a>

## PDF page 3

S. Larabi et al.: Towards reducing the high cost of parameter sensitivity analysis
3243
Figure 1. Modeled domain with the location of the 25 selected subbasins (a), the domain digital elevation map (b), mean annual precipita-
tion (c) and mean annual temperature (d), which were calculated from the PNWNAmet dataset.
well as arid conditions of the southern Columbia River. The
locations of these basins are presented in Fig. 1, and their
characteristics are summarized in Tables 1 and 2. The se-
lected basins capture large spatial variability in precipitation,
which is largely controlled by orography, such that average
annual precipitation over the 25 basins ranges from 337 to
1666 mm yr−1. The sampled basins also capture a strong lat-
itudinal gradient of air temperature, with average annual tem-
perature ranging from −0.37 to 7.43 ◦C. The snow index,
i.e., the fraction of annual precipitation that falls as snow
when temperature is below 2 ◦C (Woods, 2009; Sawicz et al.,
2011), ranges from 0.38 to 0.70. The aridity index, i.e., the
ratio of evapotranspiration to precipitation (ET/P), ranges
from 0.28 to 1.66. Average catchment elevation ranges from
683 to 1990 m.
The climatic attributes presented in Table 2 are spatially
averaged by subbasin from the gridded Paciﬁc Climate Im-
pacts Consortium’s Northwest North America meteorology
(PNWNAmet) dataset (Werner et al., 2019), which is used
to drive the VIC model. This dataset provides gridded obser-
vations of daily precipitation (mm) and minimum and maxi-
mum temperature (◦C) for northwestern North America. The
dataset is available at a daily time step and a spatial resolution
of 1/16◦for the period 1945 to 2012. Wind speed (m s−1)
from the Twentieth Century Reanalysis (20CR) (Compo et
al., 2011) that has been spatially interpolated to 1/16◦is also
provided with the PNWNAmet dataset at a daily timescale.
For further details, see Werner et al. (2019).
2.2
VIC-GL model
VIC is a physically based macroscale model that simulates
both water and energy balances by grid cells (Liang et al.,
1994, 1996; Cherkauer and Lettenmaier, 1999). The VIC
model has been widely applied to analyze the impact of cli-
mate change on the hydrology and water resources of the
study region (e.g., Hamlet and Lettenmaier, 1999; Payne et
al., 2004; Shrestha et al., 2012; Schnorbus et al., 2014; Is-
lam et al., 2017) and to study the effect of land cover change
on streamﬂow (e.g., Matheussen et al., 2000). VIC-GL, an
upgraded version developed at the Paciﬁc Climate Impacts
Consortium (PCIC) that is used here, includes additional
functionality to simulate glacier mass balance (Schnorbus,
2018). VIC-GL was branched from VIC version 4.2, and al-
though the model physics are similar in many ways, it uses
a different model abstraction from its predecessor. Although
the computational domain of VIC-GL is still described using
a two-dimensional grid (using a spatial resolution of 1/16◦
in the current application), subgrid variability in land cover
and topography uses hydrologic response units (HRUs) as
opposed to the original vegetation tiles. Speciﬁcally, an HRU
is assigned for each land cover class within an elevation band,
with the elevation of each HRU being the median of the as-
https://doi.org/10.5194/hess-27-3241-2023
Hydrol. Earth Syst. Sci., 27, 3241–3263, 2023



<a id="pdf-page-04"></a>

## PDF page 4

3244
S. Larabi et al.: Towards reducing the high cost of parameter sensitivity analysis
Table 1. Physiographic attributes of the 25 selected basins.
Basin
Basin
Basin description
Area
Glacier
Average
Relief
ID
name
(km2)
area
elevation
(m)
(km2)
(m)
1
ADAMS
Adams River near Squilax, BC
3130
41
1266
1558
2
BCHTR
Bridge River at Terzaghi Dam, BC
2745
54
1748
1434
3
BCHWL
Shuswap River at Wilsey Dam, BC
1021
0
1339
1208
4
BONAP
Bonaparte River below Cache Creek, BC
5334
0
1216
1305
5
BRN
Snake River at Brownlee Dam, ID/OR
8877
0
1299
1692
6
CAYOO
Cayoosh Creek near Lilooet, BC
954
2
1770
1400
7
CLEAO
Clearwater River at the outlet of Clearwater Lake, BC
3031
224
1625
1540
8
DONAL
Columbia River at Donald, BC
1623
115
1767
1838
9
DWR
North Fork Clearwater River at Dworshak Dam, ID
6066
0
1307
1341
10
FRSHP
Fraser River at Hope, BC
31 557
62
1198
2015
11
FRSMG
Fraser near Marguerite, BC
20 810
0
867
968
12
HERNN
Krawchuk Drainage near Mclennan, BC
4018
0
683
160
13
HORSE
Horseﬂy River above McKinley Creek, BC
1242
0
1400
990
14
KIRNF
Kiskatinaw River near Farmington, BC
6196
0
910
555
15
LIB
Kootenai River at Libby Dam, MT
6977
0
1327
1240
16
LSRNG
Little Smoky River near Guy, AB
18 975
0
868
946
17
MAHOO
Maood River at outlet of Mahood Lake, BC
5078
0
1194
1072
18
NAUTL
Nautley River near Fort Fraser, BC
3163
0
956
565
19
QUESQ
Quesnel River near Quesnel, BC
5551
78
1251
1442
20
SEYMO
Seymour River near Seymour Arm, BC
1024
41
1516
1422
21
TASEK
Taseko River at outlet of Taseko Lake, BC
1789
194
1990
1098
22
REXI
Henry’s Fork, Rexburg, ID
8034
0
1983
1590
23
BurneauR
Bruneau River near Hot Spring, ID
7074
0
1711
1852
24
KWRNW
Kwadacha River near Ware, BC
5034
144
1538
1433
25
HRNFC
Halfway River near Farrel Creek, BC
5906
0
835
705
sociated elevation band. In this manner, the type and extent
of the land cover are allowed to vary with elevation within
grid boxes. The vertical water and energy balance is solved
separately in each HRU and then averaged to the grid-cell
scale. The current application of VIC-GL uses ﬁxed 200 m
elevation bands and three soil layers. The baseline model pro-
cesses are described in detail by Liang et al. (1994, 1996),
Cherkauer et al. (2003) and Bohn and Vivoni (2016).
Updates to address glacier mass balance modeling are de-
scribed in detail by Schnorbus (2018), but pertinent VIC-
GL parameter changes are summarized here. Glacier sur-
face mass and energy balance modeling introduces three
additional parameters: GLAC_ALB, GLAC_ROUGH and
GLAC_REDF. GLAC_ALB speciﬁes the albedo of glacier
ice, which controls the amount of incoming solar radiation
absorbed by the ice surface. The value of GLAC_ALB, once
set, is constant in time. The parameter GLAC_ROUGH spec-
iﬁes the roughness length of the glacier surface, which af-
fects the wind speed proﬁle and the transfer of energy to the
glacier surface due to the turbulent ﬂuxes. The scaling factor
for snow redistribution (GLAC_REDF) controls the redistri-
bution of precipitation between non-glacier HRUs and acts
as a proxy for mechanical snow redistribution that typically
occurs via wind and gravity in mountainous alpine environ-
ments (e.g., Kuhn, 2003). VIC-GL also uses the rain–snow
partitioning algorithm of Kienzle (2008) rather than the orig-
inal algorithm in the VIC model distribution. This is a curvi-
linear model that uses two parameters, the threshold mean
daily temperature (TEMP_TH_1, where 50 % of precipita-
tion falls as snow) and the temperature range centered on
TEMP_TH_1 within which both solid and liquid precipita-
tion occurs (TEMP_TH_2). VIC-GL has also been updated
to make certain parameters more accessible for model cal-
ibration and to allow for a more spatially explicit descrip-
tion of some hydroclimatic processes. These parameters in-
clude ﬁve that determine soil albedo decay according to the
US Army Corps of Engineers (USACE) algorithm (USACE,
1956) and the climatic parameters T_LAPSE and PGRAD.
The latter specify vertical temperature and the precipitation
gradients that are used to adjust temperature and precipita-
tion, respectively, for each HRU within a grid cell.
2.3
Model parameterization and sampling
We consider 44 VIC-GL parameters (Table 3) composed of
5 baseﬂow parameters, 1 runoff parameter, 9 drainage pa-
rameters, 4 climate parameters, 6 snow-related parameters,
3 glacier parameters and 17 vegetation-related parameters.
Hydrol. Earth Syst. Sci., 27, 3241–3263, 2023
https://doi.org/10.5194/hess-27-3241-2023



<a id="pdf-page-05"></a>

## PDF page 5

S. Larabi et al.: Towards reducing the high cost of parameter sensitivity analysis
3245
Table 2. Climatic attributes of the 25 selected basins.
Basin
Average
Average
Snow
Aridity
name
annual
annual
index
index
precipitation
temperature
(mm)
(◦C)
ADAMS
1196
3.39
0.47
0.40
BCHTR
1123
1.42
0.62
0.37
BCHWL
991
3.64
0.51
0.48
BONAP
475
3.88
0.43
1.04
BRN
557
7.42
0.40
1.01
CAYOO
995
1.93
0.60
0.43
CLEAO
1492
1.00
0.57
0.28
DONAL
1194
0.23
0.61
0.34
DWR
1271
5.88
0.48
0.41
FRSHP
951
3.96
0.44
0.51
FRSMG
634
2.94
0.44
0.76
HERNN
448
1.23
0.47
1.14
HORSE
1119
2.17
0.51
0.40
KIRNF
575
2.19
0.45
0.87
LIB
856
3.93
0.48
0.56
LSRNG
570
2.62
0.41
0.90
MAHOO
675
3.34
0.45
0.72
NAUTL
583
2.64
0.45
0.82
QUESQ
939
2.86
0.46
0.50
SEYMO
1666
2.63
0.70
0.28
TASEK
1310
−0.37
0.70
0.29
REXI
729
3.54
0.54
0.65
BruneauR
337
7.43
0.38
1.66
KWRNW
845
−1.57
0.62
0.47
HRNFC
514
1.61
0.48
0.96
The set of analyzed parameters includes the commonly cal-
ibrated parameters, parameters that have been addressed in
previous studies (e.g., Demaria et al., 2007; Houle et al.,
2017; Bennett et al., 2018) and some parameters that are typ-
ically set to ﬁxed values (Gao et al., 2009, unpublished).
The commonly calibrated parameters are limited to four
baseﬂow parameters, the runoff parameter and ﬁve drainage
parameters. The common baseﬂow parameters are the max-
imum velocity of baseﬂow (dsmax), the fraction of dsmax
where nonlinear baseﬂow begins (ds), the fraction of maxi-
mum soil moisture where nonlinear baseﬂow occurs (ws) and
the thickness of the deepest soil layer (depth3). These param-
eters describe the nonlinear relationship between baseﬂow
rate and soil moisture in the deepest soil layer (with thickness
described by depth3). The runoff parameter, or the variable
inﬁltration curve parameter (INFIL), describes the extent of
soil saturation within a grid cell (i.e., the amount of direct
runoff) as a function of soil moisture in the surface soil layers
(i.e., the variable inﬁltration curve: Liang et al., 1994), which
have thicknesses given by depth1 and depth2. The common
drainage parameters are the two parameters controlling soil
storage capacity (depth1 and depth2), the exponent in Camp-
bell’s equation for hydraulic conductivity (watn) and the sat-
urated hydrologic conductivity (ks).
The additional drainage parameters considered are the soil
bulk density (bd), soil particle density (sdens), fractional
soil moisture content at the critical point (wcr), fractional
soil moisture content at the wilting point (wpwp) and the
residual moisture (resid_moist). The wpwp parameter dic-
tates baseﬂow estimation with the ARNO model formula-
tion (Francini and Pacciani, 1991) used in VIC (Gao et al.,
2009, unpublished). We also consider the four climate pa-
rameters, which are temperature lapse rate (T_LAPSE), pre-
cipitation gradient and the rain–snow temperature thresh-
old parameters 1 and 2 (TEMP_TH_1, TEMP_TH_2).
The examined parameters also include the three glacier
mass balance parameters (GLAC_ALB, GLAC_ROUGH,
GLAC_REDF). The snow-related parameters examined are
surface roughness (SNOWROUGH), albedo of new snow
(NEW_SNOW_ALB) and albedo decay parameters dur-
ing the accumulation period (SNOW_ALB_ACCUM_A,
SNOW_ALB_ACCUM_B) and during the thaw period
(SNOW_ALB_THAW_A, SNOW_ALB_THAW_B).
The parameters describing snow and glacier properties
along with soil and climate parameters are assigned by grid
cell. These parameters were initialized with default values
and then sampled within prescribed ranges (see Table 3). The
same value is assigned to all grid cells within a catchment.
The sampling of the soil parameters critical point (wcr),
wilting point (wpwp) and residual moisture (resid_moist)
is constrained so that conditions required by VIC (Gao et
al., 2009, unpublished) are not violated. Thus, sampling is
performed so that wcr ≤(1 −bd/sdens), wpwp ≤wcr and
resid_moist ≤wpwp × (1 −bd/sdens).
The vegetation parameters consist of the thickness of the
root zone of the third soil layer (root_depth) and the root
fractions in all three soil layers. We only sample root frac-
tions in soil layers 1 and 2 (root_fract1, root_fract2) such
that the total root fraction in the three soil layers adds up
to 1. That is, the root fraction in soil layer 3 is updated
as 1 −(root_fract1 + root_fract2). The vegetation parame-
ters that are considered also include the seasonal leaf area
index (lai), the seasonal albedo (albedo), the architectural re-
sistance (Rarc), the minimum stomatal resistance (Rmin), the
minimum incoming shortwave radiation at which there will
be transpiration (RGL), the solar attenuation factor (SolAtn),
wind speed attenuation through the overstory (WndAtn) and
the fraction of the total tree height that is occupied by tree
trunks (Trunk_ratio). The lai parameter governs the amount
of water intercepted by the canopy, which controls canopy
evaporation. Leaf area index, along with Rmin, also inﬂu-
ences the estimation of vegetation transpiration, and the root
fraction dictates the amount of transpiration from each soil
layer (Gao et al., 2009, unpublished). The parameter Rarc
affects the vertical wind proﬁle.
The vegetation parameters are assigned by land cover
class. Sampling of these parameters is conducted by adjust-
https://doi.org/10.5194/hess-27-3241-2023
Hydrol. Earth Syst. Sci., 27, 3241–3263, 2023



<a id="pdf-page-06"></a>

## PDF page 6

3246
S. Larabi et al.: Towards reducing the high cost of parameter sensitivity analysis
Table 3. The 44 VIC-GL parameters selected for the sensitivity analysis.
Parameter
Description
Unit
Range
Default
Type∗
Baseﬂow parameters
ds
Fraction of dsmax where nonlinear
–
[0.001, 0.6]
0.1
Absolute
baseﬂow begins
dsmax
Maximum velocity of baseﬂow
mm d−1
[1, 200]
40
Absolute
ws
Fraction of maximum soil moisture where
–
[0.4, 1]
0.9
Absolute
nonlinear baseﬂow occurs
c
Exponent used in baseﬂow curve
–
[1, 10]
2
Absolute
depth3
Thickness of soil layer 3
m
[0.5, 10]
2
Absolute
Runoff parameters
INFIL
Variable inﬁltration curve parameter
–
[0.0001, 0.8]
0.2
Absolute
Drainage parameters
watn
Exponent in Campbell’s equation for
–
[8, 11]
9.5
Absolute
hydraulic conductivity in all layers
ks
Saturated hydrologic conductivity in all
mm d−1
[300, 3000]
1081
Absolute
layers
depth1
Thickness of soil layer 1
m
[0.001, 0.5]
0.1
Absolute
depth2
Thickness of soil layer 2
m
[0.05, 1]
0.2
Absolute
bd
Soil bulk density (applied to all layers)
kg m−3
[800, 1600]
1400
Absolute
sdens
Soil particle density (applied to all layers)
kg m−3
[2000, 2700]
2500
Absolute
wcr
Critical point (applied to all layers)
–
[0.35, 0.55]
0.40
Absolute
wpwp
Wilting point (applied to all layers)
–
[0.20, 0.50]
0.35
Absolute
resid_moist
Residual moisture (applied to all layers)
–
[0.0, 0.125]
0.08
Absolute
Climate parameters
PGRAD
Precipitation gradient
m−1
[0.0001, 0.001]
0.0005
Absolute
T_LAPSE
Temperature lapse rate
◦C m−1
[0, 9.5]
6.5
Absolute
TEMP_TH_1
Rain–snow temperature threshold
◦C
[−2.0, 5.0]
2
Absolute
parameter 1
TEMP_TH_2
Rain–snow temperature threshold
◦C
[8.0, 15.0]
12
Absolute
parameter 2
Snow parameters
SNOWROUGH
Surface roughness of snowpack
m
[0.0001, 0.1]
0.01
Absolute
NEW_SNOW_ALB
Albedo of new snow
–
[0.8, 0.9]
0.85
Absolute
SNOW_ALB_ACCUM_A
Albedo decay coefﬁcient during
–
[0.3, 0.99]
0.94
Absolute
accumulation period
SNOW_ALB_ACCUM_B
Albedo decay exponent during
–
[0, 0.99]
0.58
Absolute
accumulation period
SNOW_ALB_THAW_A
Albedo decay coefﬁcient during thaw
–
[0.1, 0.99]
0.82
Absolute
period
SNOW_ALB_THAW_B
Albedo decay exponent during thaw period
–
[0, 0.99]
0.46
Absolute
Hydrol. Earth Syst. Sci., 27, 3241–3263, 2023
https://doi.org/10.5194/hess-27-3241-2023



<a id="pdf-page-07"></a>

## PDF page 7

S. Larabi et al.: Towards reducing the high cost of parameter sensitivity analysis
3247
Table 3. Continued.
Parameter
Description
Unit
Range
Default
Type∗
Glacier parameters
GLAC_ALB
Albedo of glacier surface
–
[0.2, 0.6]
0.4
Absolute
GLAC_ROUGH
Surface roughness of glacier
m
[0.0001, 0.01]
0.001
Absolute
GLAC_REDF
Scaling factor for snow redistribution with
–
[0, 1]
0
Absolute
values in range 0 (no redistribution) to 1
(redistribution equal to area ratio)
Vegetation parameters
root_depth
Thickness of root zone layer 3
m
[0.5, 2]
1
Multiplicative
factor
root_fract1
Fraction of roots in soil layer 1
–
[0, 1]
0.7
Absolute
root_fract2
Fraction of roots in soil layer 2
–
[0, 1]
0.2
Absolute
lai_djf
Leaf area index (winter)
m2 m−2
[0.5, 2]
1
Multiplicative
factor
lai_mam
Leaf area index (spring)
m2 m−2
[0.5, 2]
1
Multiplicative
factor
lai_jja
Leaf area index (summer)
m2 m−2
[0.5, 2]
1
Multiplicative
factor
lai_son
Leaf area index (fall)
m2 m−2
[0.5, 2]
1
Multiplicative
factor
alb_dja
Albedo (winter)
–
[0.5, 2]
1
Multiplicative
factor
alb_mam
Albedo (spring)
–
[0.5, 2]
1
Multiplicative
factor
alb_jja
Albedo (summer)
–
[0.5, 2]
1
Multiplicative
factor
alb_son
Albedo (fall)
–
[0.5, 2]
1
Multiplicative
factor
Rarc
Architectural resistance
s m−1
[0.5, 2]
1
Multiplicative
factor
Rmin
Minimum stomatal resistance
s m−1
[0.5, 2]
1
Multiplicative
factor
RGL
Minimum incoming shortwave radiation at
W m−2
[0.5, 2]
1
Multiplicative
which there will be transpiration
factor
SolAtn
Solar attenuation factor
–
[0.5, 2]
1
Multiplicative
factor
WndAtn
Wind speed attenuation through the
–
[0.5, 2]
1
Multiplicative
overstory
factor
Trunk_ratio∗
Ratio of total tree height that is trunk
–
[−0.2, 0.2]
0
Additive
change
∗“Type” is the parameter sampling strategy, which is to either replace the parameter default value (i.e., “Absolute”), apply a multiplicative factor or apply an
additive change to the baseline values. The additive change is applied so that the trunk ratio remains between 0.1 and 0.8.
https://doi.org/10.5194/hess-27-3241-2023
Hydrol. Earth Syst. Sci., 27, 3241–3263, 2023



<a id="pdf-page-08"></a>

## PDF page 8

3248
S. Larabi et al.: Towards reducing the high cost of parameter sensitivity analysis
ing baseline values obtained for each land cover class. The
land cover classes were based on the North America Land
Cover dataset, edition 2 (Natural Resources Canada/Cana-
dian Centre for Remote Sensing (NRCan/CCRS) et al., 2013)
produced as part of the North America Land Change Mon-
itoring System (NALCMS). In total, 22 land cover classes
were identiﬁed. For most of these parameters, sampling is
conducted by applying a multiplication factor, sampled in
the range 0.5 to 2.0, to the baseline values. The same sam-
pled parameter is applied to all vegetation classes. To re-
duce the number of vegetation parameters, a multiplier fac-
tor is applied on a seasonal basis for the monthly parameters
LAI and albedo, following a similar approach of Bennett et
al. (2018). For example, lai_djf is the multiplier factor ap-
plied to leaf area index values during winter months (i.e.,
December, January and February). The trunk ratio is sam-
pled around the deﬁned value by applying an additive change
in the range −0.2 to 0.2 so that trunk ratio values remain
between 0.1 and 0.8. The monthly roughness and displace-
ment height parameters were not sampled. They are speciﬁed
as a function of vegetation height (which is constant within
classes but variable between classes) and leaf area index as
described by Choudhury and Monteith (1988).
2.4
Sensitivity analysis
We applied the EEE screening method introduced by Cuntz
et al. (2015) as a frugal implementation of the Morris method
(Morris, 1991). It was developed to identify the model pa-
rameters that are most informative regarding a certain model
output. The strength of the method lies in it requiring only
a small set of model evaluations to separate informative
vs. noninformative parameters. On average, EEE requires
10N model runs, with N being the number of model pa-
rameters. EEE does not require algorithmic tuning and con-
verges by itself. The method was tested for a large range of
sensitivity benchmarking functions and a hydrologic model
at several locations by Cuntz et al. (2015). The method was
further applied to obtain the informative parameters in com-
plex hydrologic (Cuntz et al., 2016) and land surface models
(Demirel et al., 2018).
The EEE approach samples model parameters in trajecto-
ries as initially described by Morris (1991) and improved by
Campolongo et al. (2007). A “trajectory” is deﬁned as a se-
quence of (N+1) parameter sets where the ﬁrst parameter set
is sampled randomly, while all subsequent sets i (i > 1) dif-
fer from the prior set (i −1) in exactly one parameter value.
Such trajectories allow an efﬁcient sampling of the whole pa-
rameter space while considering parameter interactions to a
certain extent. In the approach of Cuntz et al. (2015), only
a small number of such trajectories (M1; here M1 = 5) are
sampled in a ﬁrst EEE iteration to lower the computational
burden. The resulting (M1 × (N + 1)) model outputs are de-
rived, and the elementary effects (EEs) are computed for
each parameter following Morris (1991). The EE quantiﬁes
the change in model output f (p) when a parameter pi is
changed by a fraction of this parameter range 1. The ele-
mentary effect of parameter pi is calculated as follows:
EEi = f (pi + 1) −f (pi)
1
.
(1)
The EEs are used to identify the most informative parame-
ters by deriving a threshold that splits the parameters into a
set of Nninf noninformative parameters and a set of Ninf =
N −Nninif informative parameters. The threshold T is de-
rived automatically within the EEE method and is based on
the EEs of the model outputs provided in the ﬁrst iteration.
The threshold is derived based on ﬁtting a logistic function to
the sorted EEs derived and deﬁning the threshold as the point
of largest curvature of the ﬁtted logistic function. Deﬁning
the threshold that is used to separate informative and nonin-
formative parameters in this approach has been demonstrated
using a wide range of test functions and real-world examples,
and the reader is referred to Cuntz et al. (2015) for further
details. In the next EEE iteration, a new N-dimensional pa-
rameter set is randomly sampled, but this time only the Nninf
noninformative parameters are perturbed, while the Ninf in-
formative parameters are kept at their initially sampled val-
ues. Hence, this trajectory contains only Nninf + 1 parameter
sets. M2 parameter sets of such trajectories are sampled in
this step (here M2 = 1). The derivation of model outputs and
the calculation of EEs are repeated. If the EE of any noninfor-
mative parameter exceeds the previously derived threshold
T , the previously noninformative parameter will be added to
the set of informative parameters. This EEE iteration (sam-
pling a new trajectory and then adding parameters with an
EE above T to the set of informative parameters) is repeated
until no further parameter is reclassiﬁed as informative. The
ﬁnal EEE iteration is to sample M3 trajectories (here M3 = 5)
to conﬁrm that the set of Nninf noninformative parameters is
stable, and no further parameter is found to be informative.
The EEE method’s parameter values (M1, M2 and M3) uti-
lized here are the default settings tested and recommended by
Cuntz et al. (2015). The implementation, documentation and
examples for EEE are open source (Mai and Cuntz, 2020).
2.5
Transferability of parameter sensitivity
We applied the EEE method to each of the 25 basins and
the three model outputs (streamﬂow, evaporation, snow wa-
ter equivalent) independently, leading to 75 sets of noninfor-
mative and informative parameters. The initial set of N ran-
domly sampled model parameter values was the same for all
75 experiments. An average of 430 model runs were required
for all 75 EEE experiments to identify which of the 44 VIC-
GL parameters analyzed in this study were informative.
Informative and noninformative parameters were com-
pared over the 25 basins to identify (1) parameters that are
informative across all basins (termed invariant-informative
parameters), (2) parameters that are noninformative across
Hydrol. Earth Syst. Sci., 27, 3241–3263, 2023
https://doi.org/10.5194/hess-27-3241-2023



<a id="pdf-page-09"></a>

## PDF page 9

S. Larabi et al.: Towards reducing the high cost of parameter sensitivity analysis
3249
Table 4. Statistics of the percentage of VIC land cover classes (%) identiﬁed using NALCMS and considered in this study over the 25 selected
basins.
Class ID
Description
Min
Max
Mean
2
Temperate or subpolar needleleaf forest – high elevation
0.1
46
18
4
Temperate or subpolar needleleaf forest – coastal/humid/dense
0
29
9
9
Mixed forest
0
34
4
11
Temperate or subpolar shrubland
0.4
91
19
all basins (invariant-noninformative) and (3) parameters that
are informative in some basins but not others (variant-
informative).
We evaluated the potential of using watershed classiﬁca-
tion as a tool to transfer parameter SA information. Climatic
conditions exert a major control on runoff generation (Ya-
dav et al., 2007; Sawicz et al., 2011) and have been found to
have a higher impact on parameter sensitivity than vegetation
and soil conditions (Rosero et al., 2010). However, vegeta-
tion and soil conditions can affect other hydrologic quanti-
ties. For example, Bennett et al. (2018) found that canopy
spacing plays an important role in snow water equivalent
simulation by VIC. Here, we used aridity index, snow index
and the percentage of glacier area as well as the percentage of
area covered by each of several vegetation classes to classify
the 25 basins. Although 22 vegetation classes are deﬁned for
VIC-GL, we only considered the 4 vegetation classes listed
in Table 4 that are dominant in the study area. To evaluate
the impact of vegetation on informative parameter identiﬁ-
cation, watershed classiﬁcation was ﬁrst performed by using
the climatic attributes only and then by combining climatic
and vegetation class cover attributes.
To classify the 25 basins into homogenous groups, the
agglomerative hierarchical algorithm was used with the Eu-
clidean distance and Ward’s criterion (Roux, 2018). Agglom-
erative hierarchical clustering consists of a series of succes-
sive fusions of watersheds into groups according to their sim-
ilarity. It starts by considering each element x (i.e., water-
shed) as a cluster {x} and then continues by creating a new
cluster by merging the two closest clusters. The dendogram, a
tree diagram, illustrates the merging process of the agglom-
erative hierarchical clustering. The Ward method used here
aggregates clusters so that within-group inertia (i.e., multi-
dimensional variance) is minimal.
To test our hypothesis that parameter sensitivity can be
generalized using watershed classiﬁcation, we conducted
the following evaluation. Each subbasin was set as the tar-
get basin. For each target basin, informative parameters are
transferred using a number of donor basins of the same clus-
ter. Using multiple donor basins has been shown to provide
better results than a single donor basin (e.g., Oudin et al.,
2008; Bao et al., 2012). Let A be a target basin of cluster Ci.
We assume that informative parameters of basin A are the in-
tersection of informative parameters of x donor basins from
cluster Ci. For each target basin A, informative parameters
are transferred using all possible combinations of x donor
basins of cluster Ci not including A. This test aims at eval-
uating whether x donor basins could be used to generalize
informative parameters for each cluster.
The performance of watershed classiﬁcation in identifying
informative and noninformative parameters in a basin is eval-
uated using the F1 score. This score is often used to measure
the performance of a binary classiﬁcation (Chicco and Jur-
man, 2020). The F1 score is a weighted average of precision
and recall. Assuming two classes, positive (informative) and
negative (noninformative), the F1 score measures the ability
to correctly and incorrectly predict the two classes. Consider-
ing counts of TP (true positive, i.e., informative predicted as
informative), FP (false positive, i.e., informative predicted as
noninformative) and FN (false negative, i.e., noninformative
predicted as informative), we can obtain measures of preci-
sion, recall and the F1 score as follows:
Precision =
TP
TP + FP,
(2)
Recall =
TP
TP + FN,
(3)
F1 score = 2 · precision × recall
precision + recall.
(4)
The F1 score takes values between 0 and 1, where 0 means
that all positive (here informative parameters) are predicted
as negative (i.e., as noninformative) and 1 means perfect clas-
siﬁcation with FN = FP = 0.
For a given number of donor basins x, the F1 score is re-
ported for each target basin A as the average F1 score calcu-
lated between sensitive parameters of A and identiﬁed sensi-
tive parameters from all possible combinations of the x donor
basins. This is done for each classiﬁcation method as well
as climate-based and climate–land-cover-based clustering to
evaluate performance in identifying sensitive parameters by
watershed groupings provided by each clustering analysis.
Then, we use the Wilcoxon signed rank test to compare the
F1 scores for the 25 basins obtained using the two cluster-
ing methods so that we can determine whether incorporating
land cover into watershed classiﬁcation improves the ability
to predict informative parameters. The Wilcoxon signed rank
test tests the null hypothesis that the F1 scores resulting from
both clustering analyses are from the same distribution, i.e.,
https://doi.org/10.5194/hess-27-3241-2023
Hydrol. Earth Syst. Sci., 27, 3241–3263, 2023



<a id="pdf-page-10"></a>

## PDF page 10

3250
S. Larabi et al.: Towards reducing the high cost of parameter sensitivity analysis
that they have similar abilities to identify informative param-
eters.
3
Results
The sensitivity analysis using the EEE method was per-
formed independently with respect to three model out-
puts: streamﬂow, evapotranspiration and snow water equiv-
alent. Figure 2 presents the number of occurrences of in-
formative parameters over the 25 selected subbasins for
the three outputs. From this ﬁgure, we can identify the
three parameter categories invariant-informative, invariant-
noninformative and variant-informative for each hydrologic
process. Table 5 summarizes the three parameter categories
per model output. Amongst the 44 VIC-GL parameters,
only 9 parameters are invariant-informative for streamﬂow,
13 are invariant-informative for evapotranspiration and 4 are
invariant-informative for snow water equivalent. A large
percentage of parameters are variant-informative for these
ﬂuxes, with 29 parameters for streamﬂow, 25 parameters for
evapotranspiration and 14 parameters for snow water equiva-
lent. We ﬁrst examine the sensitive parameters and their spa-
tial variability per model output in Sect. 3.1 to 3.3. We fur-
ther analyze the performance of the physical similarity ap-
proach for transferring sensitivity analysis information and
the attributes that are informative for each model output
(Sect. 3.5).
3.1
Informative parameters for streamﬂow
The soil parameters ds, dsmax, ws, depth3 and depth1 are
consistently identiﬁed as sensitive to streamﬂow (e.g., De-
maria et al., 2007; Bennett et al., 2018; Gou et al., 2020), and
this reﬂects the empirical nature of the runoff and baseﬂow
processes that are fundamental in the VIC family of models.
In addition to these parameters, the soil parameters soil bulk
density (bd), soil particle density (sdens) and residual mois-
ture (resid_moist) are also identiﬁed as invariant-informative
on streamﬂow in the study area.
Figure 3 presents the sensitivity of the 29 variant-sensitive
parameters with respect to streamﬂow (Table 5). These pa-
rameters include the remaining soil parameters, climate,
snow and most of the vegetation parameters. The climate
parameters TEMP_TH_1 and TEMP_TH_2 (i.e., the rain–
snow temperature threshold parameters 1 and 2) have dif-
ferent sensitivity patterns. The parameter TEMP_TH_1 is
found to be informative across all the basins except in
the arid basin BruneauR, which has the lowest snow in-
dex (0.38). The parameter TEMP_TH_2 is informative only
in subbasins located in the interiors of the Fraser and Peace
basins. T_LAPSE is informative in the snow-dominated
basins of the Fraser and Columbia rivers. The snow-related
parameters show different spatial sensitivities. For instance,
SNOW_ROUGH is sensitive over all the basins except for
some snow-dominated basins of the Fraser and Columbia
rivers. NEW_SNOW_ALB and SNOW_ALB_THAW_A,
which control snowmelt, are sensitive across all the basins
except the semiarid basins of the Peace River (northeast of
the study region). Snowmelt in the study area contributes sig-
niﬁcantly to runoff, which explains the sensitivity of these
parameters for streamﬂow. These results are consistent with
the results found by Houle et al. (2017), who evaluated the
sensitivity of these parameters to snow water equivalent us-
ing the Sobol’ method (Sobol’, 1990).
In the semiarid and arid basins, the exponent in Camp-
bell’s equation for hydraulic conductivity (watn), the sat-
urated hydrologic conductivity (ks) and the fractional soil
moisture content at the wilting point (wpwp) are informa-
tive for streamﬂow. The wpwp parameter dictates baseﬂow
estimation with the ARNO model formulation (Francini and
Pacciani, 1991) used in VIC (Gao et al., 2009, unpublished).
Given the limited precipitation in these basins, baseﬂow may
be a signiﬁcant streamﬂow source that explains the impor-
tance of this parameter in these basins. The root depth of the
third layer (root_depth) is sensitive in the northern semiarid
basins (NAUTL, HRNFC). The root fraction of the ﬁrst layer
(root_fract1) is sensitive in the Columbia basins and the non-
glacierized basins of the Fraser and Peace rivers. The root
fraction in the second layer (root_fract2) is sensitive only in
the semiarid and arid basins. The sensitivity of the LAI pa-
rameters is seasonal, with springtime LAI being sensitive in
almost all the basins.
For the glacierized headwater catchments, the albedo of
the glacier surface (GLAC_ALB) is informative for stream-
ﬂow. The importance of this parameter increases with the
basin glacier area, and this parameter is inﬂuential in the
four basins CLEAO, KWRNW, DONAL and TASEK with
the largest glacier area (between 115 and 194 km2, i.e., be-
tween 7 % and 11 % of the watershed area). The remaining
glacierized basins have much smaller glacier areas (less than
1.5 % of the watershed area). The GLAC_REDF parameter
is also informative for streamﬂow in the western-glaciated
basins TASEK and KWRNW, where the average annual tem-
perature is negative. Glaciers behave as natural water reser-
voirs that provide streamﬂow through ice melt and tempo-
rary meltwater storage within the glacier during late summer
(Marshall et al., 2011). For instance, in the upper Columbia
River, glaciers contribute up to 25 % and 35 % of stream-
ﬂow in August and September, respectively, and up to 6 % to
the annual streamﬂow (Jost et al., 2012; Jiskoot and Mueller,
2012).
3.2
Informative parameters for evapotranspiration
There are 13 invariant-informative parameters that affect
evapotranspiration in the study region (see Fig. 2 and Ta-
ble 5). These include parameters that control soil drainage
(wcr, wpwp and resid_moist) and soil storage capacity
(bd, depth1 and depth2). The invariant-informative param-
Hydrol. Earth Syst. Sci., 27, 3241–3263, 2023
https://doi.org/10.5194/hess-27-3241-2023



<a id="pdf-page-11"></a>

## PDF page 11

S. Larabi et al.: Towards reducing the high cost of parameter sensitivity analysis
3251
Figure 2. Number of occurrences of informative parameters for streamﬂow (a), evapotranspiration (b) and snow water equivalent (c) over
the 25 studied subbasins. Parameters are considered invariant-informative if the count of basins in which they are informative equals 25,
invariant-noninformative if that count is 0, and variant-informative if the count is between 1 and 24.
Table 5. VIC-GL parameter importance regarding streamﬂow, evapotranspiration (ET) and snow water equivalent (SWE).
Process
Invariant-informative
Invariant-noninformative
Variant-informative parameters
parameters
parameters
Streamﬂow
ds, dsmax, ws, depth3,
PGRAD, GLAC_ROUGH,
c, T_LAPSE, watn, ks, depth2, wcr, wpwp,
INFIL, depth1, bd, sdens,
alb_mam, alb_jja, alb_son, RGL
SNOW_ROUGH, NEW_SNOW_ALB,
resid_moist
SNOW_ALB_ACCUM_A,
SNOW_ALB_ACCUM_B,
SNOW_ALB_THAW_A,
SNOW_ALB_THAW_B, TEMP_TH_1,
TEMP_TH_2, GLAC_ALB, GLAC_REDF,
root_depth, root_fract1, root_fract2, lai_djf,
lai_mam, lai_jja, lai_son, alb_dja, Rarc,
Rmin, Sol_Atn, Trunk_ratio
ET
depth1, depth2, bd, wcr,
SNOW_ALB_THAW_B,
ds, dsmax, ws, c, depth3, INFIL, PGRAD,
wpwp, resid_moist,
GLAC_ALB, GLAC_ROUGH,
T_LAPSE, watn, ks, sdens,
TEMP_TH1, TEMP_TH2,
GLAC_REDF, alb_dja, alb_son
SNOW_ROUGH, NEW_SNOW_ALB,
root_fract1, root_fract2,
SNOW_ALB_ACCUM_A,
lai_mam, lai_jja, Rmin
SNOW_ALB_ACCUM_B,
SNOW_ALB_THAW_A, root_depth,
lai_djf, lai_son, alb_mam, alb_jja, Rarc,
RGL, Sol_Atn, Trunk_ratio
SWE
SNOW_ROUGH,
ds, dsmax, ws, c, depth3, INFIL,
PGRAD, T_LAPSE, depth1,
NEW_SNOW_ALB,
watn, ks, depth2, bd, sdens, wcr,
SNOW_ALB_ACCUM_A,
SNOW_ALB_THAW_A,
wpwp, resid_moist, GLAC_ALB,
SNOW_ALB_ACCUM_B,
TEMP_TH1
GLAC_ROUGH, GLAC_REDF,
SNOW_ALB_THAW_B, TEMP_TH_2,
root_depth, root_fract1,
lai_djf, lai_mam, lai_jja, lai_son, alb_mam,
root_fract2, alb_dja, alb_jja,
Sol_Atn, Trunk_ratio
alb_son, Rarc, Rmin, RGL,
https://doi.org/10.5194/hess-27-3241-2023
Hydrol. Earth Syst. Sci., 27, 3241–3263, 2023



<a id="pdf-page-12"></a>

## PDF page 12

3252
S. Larabi et al.: Towards reducing the high cost of parameter sensitivity analysis
Figure 3. The spatial sensitivity of the 29 streamﬂow variant-informative parameters, with red being informative and blue noninformative
over the 25 selected basins. The nine invariant-informative and six invariant-noninformative parameters are not included.
eters also include the climate parameters (TEMP_TH_1,
EMP_TH_2), vegetation parameters seasonal leaf area
indices (lai_mam, lai_jja), minimum stomatal resistance
(Rmin) and root fractions (root_fract1, root_fract2). The
VIC-GL model computes evapotranspiration as the sum of
four types of evaporation: evaporation from the canopy layer,
transpiration from all three soil layers, soil evaporation from
the top soil layer and evaporation or sublimation from the
snow or glacier surface (Liang et al., 1994). The soil param-
eters affect the bare soil evaporation that occurs in the top
thin layer. The leaf area index parameters govern the amount
of water intercepted by the canopy, which controls canopy
evaporation. Leaf area index and Rmin inﬂuence the estima-
tion of vegetation transpiration, and the root fraction dictates
the amount of transpiration from each soil layer (Gao et al.,
2009, unpublished). These parameters are deﬁned for each
land cover type in the vegetation library. They are typically
ﬁxed based on observed values, which ignores the large es-
timation and scaling uncertainties around their values (Men-
doza et al., 2015). In this paper, the sampling of LAI and
Rmin values is based on a perturbation of observed values
(see Table 3; type “Multiplicative factor”). The sensitivity
of evapotranspiration to this perturbation illustrates the need
to obtain accurate values for these parameters or to consider
their uncertainty in the model calibration process. The rain–
snow temperature thresholds (TEMP_TH_1, TEMP_TH_2)
are likely to impact the throughfall (water that penetrates a
plant canopy) and rainfall–snow interception (rain captured,
stored and evaporated from the vegetation surface) (Levia et
al., 2019).
Table 5 lists the six invariant-noninformative parameters
for evapotranspiration, which are the glacier parameters, fall
and winter vegetation albedo as well as the albedo decay
exponent during the thaw period SNOW_ALB_THAW_B.
Figure 4 presents the spatial sensitivity of the 25 variant-
informative parameters with respect to evapotranspiration.
Hydrol. Earth Syst. Sci., 27, 3241–3263, 2023
https://doi.org/10.5194/hess-27-3241-2023



<a id="pdf-page-13"></a>

## PDF page 13

S. Larabi et al.: Towards reducing the high cost of parameter sensitivity analysis
3253
Figure 4. The spatial sensitivity of the 25 evapotranspiration variant-informative parameters, with red being informative and blue noninfor-
mative over the 25 selected basins. The 13 invariant informative and 6 invariant-noninformative parameters are not included. For the number
of occurrences of informative parameters, see Fig. 2.
Some parameters show a clear spatial pattern of sensitiv-
ity that is related to basin physical characteristics. For in-
stance, T_LAPSE is sensitive in snow-dominated basins,
whereas INFIL and sdens are sensitive in semiarid and arid
basins. The baseﬂow parameters (ds, dsmax) are informative
in most basins, while the parameter ws is only informative
in humid subbasins. The surface roughness of the snowpack
(SNOW_ROUGH), the architectural resistance of vegetation
(Rarc, which affects the vertical wind proﬁle) and the fall leaf
area index (lai_son) are also inﬂuential in evapotranspiration
in most basins.
3.3
Informative parameters for snow water equivalent
Amongst
the
six
snow
parameters,
only
three
(SNOW_ROUGH,
NEW_SNOW_ALB,
SNOW_ALB_THAW_A)
are
invariant-informative
for
snow water equivalent. The climate parameter TEMP_TH_1
is also invariant-informative for snow water equivalent. The
https://doi.org/10.5194/hess-27-3241-2023
Hydrol. Earth Syst. Sci., 27, 3241–3263, 2023



<a id="pdf-page-14"></a>

## PDF page 14

3254
S. Larabi et al.: Towards reducing the high cost of parameter sensitivity analysis
Figure 5. The spatial sensitivity of the 14 snow water equivalent variant-informative parameters, with red being informative and blue non-
informative over the 25 selected basins. The 4 invariant informative and 26 invariant-noninformative parameters are not included. For the
number of occurrences of informative parameters, see Fig. 2.
parameter TEMP_TH_2 is informative in the majority of
the basins, except in the semiarid basins of the Peace River.
The sensitivity of the remaining three snow parameters
(SNOW_ALB_ACCUM_A,
SNOW_ALB_ACCUM_B,
SNOW_ALB_THAW_B) and the two climate parameters
(PGRAD, T_LAPSE) varies within the study region. Fig-
ure 5 presents the sensitivity of the 14 variant-informative
parameters for snow water equivalent. T_LAPSE and
PGRAD are sensitive in the high-altitude basins. The
parameter SNOW_ALB_ACCUM_B is informative in the
basins of the Columbia and Peace rivers and in the semiarid
basins of the Fraser River. The sensitivities of the seasonal
leaf area index (lai_djf, lai_mam, lai_jja, lai_son), the ratio
of total tree height that is trunk (Trunk_ratio) and the solar
attenuation factor (Sol_Atn) show a clear spatial pattern.
These parameters are informative in basins where forest is
the dominant land cover (i.e., the Fraser and Peace rivers).
The springtime vegetation albedo (alb_mam) is sensitive
over the snow-dominated basins. The sensitivity of snow
water equivalent for vegetation parameters can be explained
by the impact of forest cover on snow accumulation and
ablation processes, mainly by snowfall interception and
modiﬁcation of incoming radiation and wind speed below
the forest canopy (Andreadis et al., 2009). These ﬁndings
are consistent with those of Houle et al. (2017) and Bennett
et al. (2018).
3.4
Watershed classiﬁcation
Figure 6 presents the dendogram, a diagram tree of clusters
resulting from the agglomerative hierarchical clustering us-
ing climate indices and the combination of climate indices
and vegetation class cover. Clustering based on climate in-
dices yields four clusters, whereas clustering based on cli-
mate indices and vegetation cover results in ﬁve clusters.
Figure 7 shows the results of the hierarchical clustering
analyses, and Figs. 8 and 9 present the attribute statistics for
each cluster. The clusters produced using climatic attributes
can be described as follows. Cluster no. 1 consists of dry
basins located in the southern Columbia, eastern Peace and
central Fraser basins. Cluster no. 2 contains glacierized wa-
tersheds along the Coast Mountains and the Rocky Moun-
tains. Cluster no. 3 contains semiarid basins in the interior
Fraser and eastern Columbia basins, and Cluster no. 4 con-
tains snow-dominated basins with a very low glacier area
(less than 4 % of the watershed area) compared to Clus-
ter no. 2. Clusters obtained using both climatic and vege-
tation attributes correspond to clusters based on climate that
were merged or divided based on vegetation class cover dom-
inance. Cluster no. 1 contains all glaciered watersheds and
Hydrol. Earth Syst. Sci., 27, 3241–3263, 2023
https://doi.org/10.5194/hess-27-3241-2023



<a id="pdf-page-15"></a>

## PDF page 15

S. Larabi et al.: Towards reducing the high cost of parameter sensitivity analysis
3255
Figure 6. Watershed classiﬁcation dendogram using climate indices and the combination of climate and vegetation indices. The height of
each node represents the distance between its branches, and the dashed line represents the cutoff threshold to distinguish the four clusters in
the case of climate-based classiﬁcation and ﬁve clusters in the case of climate–land-cover-based classiﬁcation. The threshold is chosen as a
tradeoff between cluster dissimilarity and within-cluster variance.
Figure 7. Map of clusters obtained using only climatic attributes (a) and using both vegetation and climatic attributes (b).
Figure 8. Boxplots of the climate attributes for each cluster produced by climate-based classiﬁcation.
corresponds to Cluster nos. 2 and 4 obtained with climatic-
based clustering. Cluster no. 2 consists of dry basins dom-
inated by land cover 11 (temperate or subpolar shrubland)
that are located in the southern Columbia basin. Cluster no. 3
consists of dry basins dominated by land cover 9 (i.e.,
mixed forest) located in the eastern Peace River basin. Clus-
ter no. 4 represents arid basins in the interior Fraser and up-
per Columbia rivers dominated by land cover 2 (i.e., temper-
ate or subpolar needleleaf forest – high elevation), and Clus-
ter no. 5 consists of wet basins dominated by land cover 4
(i.e., temperate or subpolar needleleaf forest – coastal, hu-
mid or dense).
3.5
Watershed classiﬁcation as a way to transfer
parameter sensitivity
The distribution of F1 scores obtained by transferring in-
formative parameters for streamﬂow, evaporation and snow
water equivalent using both clustering analyses and a range
of donor basins is presented in Fig. 10. The F1 scores
calculated for transferring streamﬂow-informative parame-
ters based on climatic attributes range between 0.66 (using
nine donor basins) and 0.98 (using between three and seven
donor basins), whereas this score ranges between 0.65 (us-
ing six donor basins) and 0.96 (using six donor basins) when
using both climate and vegetation attributes. For evapotran-
https://doi.org/10.5194/hess-27-3241-2023
Hydrol. Earth Syst. Sci., 27, 3241–3263, 2023



<a id="pdf-page-16"></a>

## PDF page 16

3256
S. Larabi et al.: Towards reducing the high cost of parameter sensitivity analysis
Figure 9. Boxplots of attributes of each cluster produced by climate- and vegetation-based classiﬁcation.
Figure 10. F1 score distribution obtained by transferring informative parameters over the 25 basins.
spiration, the F1 scores are obtained by climatic-based clus-
tering ranging between 0.63 (using six donor basins) and
0.96 (using three to six donor basins). The scores range be-
tween 0.7 (using two donor basins) and 0.95 (using a sin-
gle donor basin) when using both climatic and land cover
attributes for clustering analysis. The F1 scores for snow wa-
ter equivalent range between 0.83 (using four to nine donor
basins) and 1 (using one to two donor basins) when transfer-
ring informative parameters based on climatic attributes and
the combination of climatic attributes and vegetation.
Transferring informative parameters based on more than a
single donor basin improves the F1 score except when trans-
ferring evapotranspiration informative parameters using cli-
matic and vegetation clustering analysis. Overall, the results
show that two donor basins would be sufﬁcient to gener-
alize informative parameters to each cluster. Therefore, for
each model output, we compare the F1 distributions using
two donor basins based on both clustering analyses with the
Wilcoxon test. The p value of the test applied to F1 score
distributions obtained by transferring streamﬂow informative
Hydrol. Earth Syst. Sci., 27, 3241–3263, 2023
https://doi.org/10.5194/hess-27-3241-2023



<a id="pdf-page-17"></a>

## PDF page 17

S. Larabi et al.: Towards reducing the high cost of parameter sensitivity analysis
3257
parameters is 0.49, and by transferring evapotranspiration in-
formative parameters, it is 0.48. Hence, the F1 score distri-
butions using climatic clustering analysis and climatic–land
cover analysis are not signiﬁcantly different. Therefore, us-
ing only climatic attributes would be sufﬁcient to transfer in-
formative parameters to streamﬂow and evapotranspiration.
These ﬁndings are consistent with other VIC studies (De-
maria et al., 2007) and other hydrologic models (e.g., Rosero
et al., 2010) showing that parameter sensitivity for stream-
ﬂow can be transferred based predominantly on climate sim-
ilarity.
The Wilcoxon test statistic applied to the F1 distribution
resulting from transferring snow water equivalent informa-
tive parameters is 31 with a p value of 0.0006. This suggests
that there is a signiﬁcant improvement when using both cli-
matic and land cover attributes to transfer snow water equiv-
alent parameter sensitivity. The importance of land cover and
vegetation properties as a control on snow accumulation and
ablation is consistent with previous studies (e.g., Bennett et
al., 2018).
4
Discussion
In this work, we have examined the sensitivity of an exten-
sive list of VIC parameters to streamﬂow, evapotranspiration
and snow water equivalent over 25 basins spanning a range of
hydroclimatic conditions. We found that informative param-
eters vary spatially with climate and land cover depending
on the model output considered. The ﬁndings are in line with
previous VIC sensitivity analysis studies (e.g., Demaria et
al., 2007; Bennett et al., 2018; Gou et al., 2020; Sepúlveda,
2022). In addition, the two climate parameters temperature
lapse rate (T_LAPSE) and precipitation gradient (PGRAD)
omitted in previous studies have been found to be informative
on headwater glacierized watersheds and snow-dominated
non-glacierized watersheds. The T_LAPSE parameter is typ-
ically ﬁxed when developing gridded meteorological data.
For instance, Bohn and Vivoni (2016) used a gridded temper-
ature corrected with a lapse rate of 6.5◦K km−1 to force VIC
over the southwestern US and northwestern Mexico. How-
ever, several studies have indicated that the often-used con-
stant lapse rates 6–6.5 ◦C km−1 are not representative of the
surface conditions over different mountainous regions and
may differ for each slope within the same mountain (Bland-
ford et al., 2008; Minder et al., 2010, Córdova et al., 2016).
In this study, we showed that watershed classiﬁcation
helps identify spatial patterns of informative parameters at
a reduced cost. Hence, it reduces the cost of performing sen-
sitivity analysis at the same scale of large-scale land surface
models. In our case, watershed classiﬁcation based on cli-
matic attributes (snow index and aridity index) and percent-
age of glacier area was sufﬁcient to transfer parameter sensi-
tivity between basins of similar attributes. However, incorpo-
rating vegetation class cover signiﬁcantly improved the iden-
Figure 11. Climatic-based classiﬁcation of the 158 subbasins of the
Peace River, Fraser River and Columbia River basins.
tiﬁcation of sensitive parameters for snow water equivalent.
The results show that two donor basins per cluster are suf-
ﬁcient to identify sensitive parameters. These results imply
that the cost of running a sensitivity analysis over a large do-
main encompassing N clusters of basins would be reduced
to the cost of running 2N sensitivity analyses. The infor-
mation gained can then be extrapolated to a large domain
based on subwatershed membership to the N clusters. Thus,
candidate parameters for model calibration can be identi-
ﬁed at a substantially reduced computational cost as com-
pared to running a large-domain sensitivity analysis. For ex-
ample, climatic-based classiﬁcation of the 158 basins that
covers the entire domain results in four watershed clusters
(see Fig. 11) as follows. Cluster no. 1 consists of glaciered
basins along the Coast Mountains and the Rocky Mountains.
Cluster no. 2 groups dry basins located in the interior and
southern Columbia, eastern Peace and upper Fraser basins.
Cluster no. 3 contains snow-dominated basins in the north-
ern Peace River basin and the eastern Columbia River basin,
whereas Cluster no. 4 contains rainfall-dominated basins in
the western Columbia River basin. These clusters are consis-
tent with the clusters obtained by classifying the 25 basins
(except for Cluster no. 4) because the sample of the stud-
ied basins does not include any rainfall-dominated basins.
Hence, the cost of performing a sensitivity analysis across
the 158 basins is reduced to the cost of evaluating parameter
sensitivity over eight basins (i.e., two basins for each basin
cluster).
It has been argued in the literature that calibration based
solely on streamﬂow is not sufﬁcient to ensure model accu-
racy and ﬁdelity (Rakovec et al., 2016). To improve model
realism, recent calibration strategies follow a process-based
approach. This approach relies either on adjusting model
parameters against hydrological signatures extracted from
https://doi.org/10.5194/hess-27-3241-2023
Hydrol. Earth Syst. Sci., 27, 3241–3263, 2023



<a id="pdf-page-18"></a>

## PDF page 18

3258
S. Larabi et al.: Towards reducing the high cost of parameter sensitivity analysis
Figure 12. Informative parameters (blue) for at least one of simulated streamﬂow, evapotranspiration and snow water equivalent. A basin ID
description is provided in Table 1.
streamﬂow time series that link to the underlying model pro-
cesses (Yilmaz et al., 2008; Euser et al., 2013; Shaﬁi and
Tolson, 2015; Rakovec et al., 2016), against measurements
of different model outputs such as evapotranspiration, snow
cover and baseﬂow (e.g., Isenstein et al., 2015; Ismail et al.,
2020), or on hydrograph decomposition (e.g., He et al., 2015;
Shaﬁi et al., 2017; Larabi et al., 2018). However, we rec-
ognize that the effort to constrain multiple hydrologic pro-
cesses will require a substantial increase in the size of the
parameter domain during model calibration. For instance,
our sensitivity analysis results from Table 5 and Fig. 12 sug-
gest that calibrating VIC-GL in a multi-objective or multi-
variable framework would require a high number of parame-
ters in the calibration process (30 to 38 parameters depending
on the subbasin if one is to consider all informative param-
eters for each output considered here). Across the 25 sub-
basins, an average of 77 % of the parameters (34 of the 44 pa-
rameters analyzed) are informative to at least one of simu-
lated streamﬂow, evapotranspiration or snow water equiva-
lent (see Fig. 12). This contrasts with previous studies that
typically calibrate fewer than 12 VIC parameters (e.g., Troy
et al., 2008; Isenstein et al., 2015; Mizukami et al., 2017;
Rakovec et al., 2019; Ismail et al., 2020). Options to tackle
this more complex calibration problem are not evaluated here
but could include suitable one-step multi-objective optimiza-
tion algorithms such as the Pareto Archived Dynamically
Dimensioned Search (PA-DDS) (Asadzadeh et al., 2014) or
a stepwise multi-objective calibration approach where each
set of informative parameters for a speciﬁc ﬂux is adjusted
separately (Larabi et al., 2018). Another approach to reduce
the complexity of the calibration problem would be to use a
smaller parameter range, which could speed the convergence
rate of the search algorithm to the optimal solution. How-
ever, this would have to be done carefully, possibly utilizing
expert knowledge, in order to ensure the narrower range still
contains the optimal solution (Mai, 2023).
In previous VIC applications, the same parameters are ad-
justed over large domains to ﬁt the model to streamﬂow (e.g.,
Nijssen et al., 2001; Oubeidillah et al., 2014; Xue et al., 2016;
Mizukami et al., 2017) and against other model output (Isen-
stein et al., 2015; Ismail et al., 2020), ignoring both the spa-
tial variability of parameter sensitivity and the dependence of
parameter sensitivity on the hydrological processes. To ac-
count for this spatial variability, a multi-site cascading ap-
proach (Xue et al., 2016) where calibration parameter selec-
tion varies depending on the site can be used. Overall, there
remains a need to study how information regarding the spa-
tial variability and process dependence of parameter sensitiv-
ity is best integrated into a multi-variable parameter estima-
tion framework.
In this study, the low-cost EEE sequential screening
method (Cuntz et al., 2105) was used to identify informa-
tive parameters. However, this method does not quantita-
tively rank the importance of these informative parameters.
Hydrol. Earth Syst. Sci., 27, 3241–3263, 2023
https://doi.org/10.5194/hess-27-3241-2023



<a id="pdf-page-19"></a>

## PDF page 19

S. Larabi et al.: Towards reducing the high cost of parameter sensitivity analysis
3259
In situations where it is desirable to reduce the number of cal-
ibration parameters below the counts identiﬁed by EEE anal-
yses, a quantitative approach such as variance-based methods
(e.g., Sobol’, 1990; Saltelli, 2002) or a qualitative approach
that provides parameter groupings based on their sensitivity
could be considered (Sheikholeslami et al., 2019; Mai et al.,
2020a, 2022). However, future work is required to determine
the conditions under which a reduction in the number of cal-
ibrated parameters (i.e., by not calibrating some parameters
that are informative) could potentially yield better calibration
results, particularly in a multi-objective context.
5
Conclusions
Land surface models tend to have large numbers of parame-
ters, many of which cannot be measured directly. Sensitivity
analysis is therefore often employed to identify parameters
with a signiﬁcant impact on model output variance. Perform-
ing sensitivity analysis for large-scale land surface models is,
however, computationally demanding. In this study, we con-
sider whether computational cost can be reduced by using
watershed classiﬁcations to transfer information on which
parameters sensitively affect streamﬂow, evapotranspiration
and snow water equivalent between basins that have similar
climatic and vegetation land cover attributes.
The study was performed using a large-domain implemen-
tation of a hydrologic model as an example. Speciﬁcally,
we used an updated version of the VIC model (Schnorbus,
2018) that was coupled to a regional glacier model and im-
plemented across a very large domain in the Paciﬁc North-
west region of North America. A wide range of VIC model
parameters was evaluated that includes 5 baseﬂow param-
eters, 1 runoff parameter, 9 drainage parameters, 4 climate
parameters, 6 snow-related parameters, 3 glacier parameters
and 17 vegetation-related parameters. The sensitivity analy-
sis was performed over 25 basins spanning a range of hy-
droclimatic conditions to understand the spatial variability of
parameter sensitivities with regard to streamﬂow, evapotran-
spiration and snow water equivalent. Parameter sensitivities
for each model output were found to vary in a predictable
way with basin climate and land cover characteristics.
Watershed classiﬁcation was employed to classify the
25 basins into homogenous groups based on climatic at-
tributes (aridity and snow index) and percentage of glacier
area and vegetation land cover. This classiﬁcation was used
to transfer sensitive parameters to each basin based on its
group membership. This approach was shown to be able
to efﬁciently identify sensitive parameters with median F1
scores of 0.87 for streamﬂow, 0.83 for evapotranspiration and
0.95 for snow water equivalent. These ﬁndings suggest that
parameter sensitivity can be performed by classifying water-
sheds into broad groups and then analyzing sensitivity for
only a subset of the basins in each group. In our large do-
main example, we found that it would likely be sufﬁcient to
perform sensitivity analysis in 4 % (or fewer) of the basins
contained within the domain. This would substantially re-
duce the cost of the sensitivity analyses that are used to deter-
mine the model calibration strategy or, for a given computing
budget, would enable the consideration of a broader range of
parameters than could be considered if a sensitivity analysis
were to be performed across the entire domain.
The parameter classiﬁcation based on parameter sensitivi-
ties informs which parameters should be adjusted (invariant-
informative and variant-informative) depending on the cali-
bration variables that are considered and the local climatic
conditions. We found that, for a multi-variable calibration
approach targeting streamﬂow, evapotranspiration and snow
water equivalent, an average of 77 % of the VIC parame-
ters (i.e., 34 of the 44 parameters analyzed) were identiﬁed
as calibration candidates. These parameters include not only
those that control runoff and baseﬂow generation, but also
parameters that control snow processes and describe vegeta-
tion properties. The ﬁndings of this study highlight the need
to explore efﬁcient ways of decreasing the complexity of
multi-process-based calibration of land surface models aris-
ing from the increased dimensionality of both the parameter
and objective function spaces.
Finally, we note that more speciﬁc modeling objectives,
such as the skillful representation of peak ﬂows (for ﬂood
forecasting purposes) or low ﬂows (for predicting summer
drought impacts), could also be considered using the ap-
proach that has been proposed. Similarly, the results and
methods are applicable to other land surface models.
Code availability. Code of the efﬁcient elementary effects (EEE)
method is freely available with documentation and examples at
https://doi.org/10.5281/zenodo.3620895 (Mai and Cuntz, 2020).
Data availability. The data used in this paper are public and may
be requested directly from the corresponding author.
Author contributions. SL, MS and FZ conceptualized the analysis.
JM conceptualized the sensitivity analysis method and handled re-
lated code. MS provided resources. FZ and BAT secured funding
and administered the project. SL performed formal analysis, visual-
ization and writing of original draft. All the authors contributed to
the writing, review and editing of the manuscript.
Competing interests. The contact author has declared that none of
the authors has any competing interests.
Disclaimer. Publisher’s note: Copernicus Publications remains
neutral with regard to jurisdictional claims in published maps and
institutional afﬁliations.
https://doi.org/10.5194/hess-27-3241-2023
Hydrol. Earth Syst. Sci., 27, 3241–3263, 2023



<a id="pdf-page-20"></a>

## PDF page 20

3260
S. Larabi et al.: Towards reducing the high cost of parameter sensitivity analysis
Acknowledgements. The authors thank Chiyuan Miao and the
anonymous reviewer for their constructive feedback and Roberto
Greco for handling the paper.
Financial support. This research was supported by Canada First
Research Excellence Fund and the Global Water Futures (GWF)
Program.
Review statement. This paper was edited by Roberto Greco and re-
viewed by Chiyuan Miao and one anonymous referee.
References
Andreadis,
K.,
Storck,
P.,
and
Lettenmaier,
D.
P.:
Mod-
eling
snow
accumulation
and
ablation
processes
in
forested environments, Water Resour. Res., 45, W05429,
https://doi.org/10.1029/2008WR007042, 2009.
Asadzadeh,
M.,
Tolson,
B.
A.,
and
Burn,
D.
H.:
A
new
selection
metric
for
multiobjective
hydrologic
model
calibration,
Water
Resour.
Res.,
50,
7082–7099,
https://doi.org/10.1002/2013WR014970, 2014.
Bao, Z., Zhang, J., Liu, J., Fu, G., Wang, G., He, R., Yan, X., Jin, J.,
and Liu, H.: Comparison of regionalization approaches based on
regression and similarity for predictions in ungauged catchments
under multiple hydro-climatic conditions, J. Hydrol., 466–467,
37–46, 2012.
Beck, H. E., Van Dijk, A. I. J. M., De Roo, A., Mi-
ralles, D. G., McVicar, T. R., Schellekens, J., and Brui-
jnzeel,
L.
A.:
Global-scale
regionalization
of
hydrologic
model
parameters,
Water
Resour.
Res.,
52,
3599–3622,
https://doi.org/10.1002/2015WR018247, 2016.
Bennett, K. E., Urrego Blanco, J. R., Jonko, A., Bohn, T. J., Atch-
ley, A. L., Urban, N. M., and Middleton, R. S.: Global sensi-
tivity of simulated water balance indicators under future climate
change in the Colorado Basin, Water Resour. Res., 54, 132–149,
https://doi.org/10.1002/2017WR020471, 2018.
Blandford,
T.,
Humes,
K.,
Harshburger,
B.,
Moore,
B.,
Walden, V., and Ye, H.: Seasonal and synoptic variations
in
near-surface
air
temperature
lapse
rates
in
a
moun-
tainous
basin,
J.
Appl.
Meteorol.
Clim.,
47,
249–261,
https://doi.org/10.1175/2007JAMC1565.1, 2008.
Bohn, T. J. and Vivoni, E. R.: Process-based characteriza-
tion of evapotranspiration sources over the North Amer-
ican monsoon region, Water Resour. Res., 52, 358–384,
https://doi.org/10.1002/2015WR017934, 2016.
Boscarello,
L.,
Ravazzani,
G.,
Cislaghi,
A.,
and
Mancini,
M.:
Regionalization
of
Flow-Duration
Curves
through
Catchment Classiﬁcation with Streamﬂow Signatures and
Physiographic-Climate Indices, J. Hydrol. Eng., 21, 05015027,
https://doi.org/10.1061/(ASCE)HE.1943-5584.0001307, 2016.
Campolongo,
F.,
Cariboni,
J.,
and
Saltelli,
A.:
An
ef-
fective
screening
design
for
sensitivity
analysis
of
large
models,
Environ.
Model.
Softw.,
22,
1509–1518,
https://doi.org/10.1016/j.envsoft.2006.10.004, 2007.
Cherkauer, K. A. and Lettenmaier, D. P.: Hydrologic effects of
frozen soils in the upper Mississippi River basin, J. Geophys.
Res., 104, 19599–1961, 1999.
Cherkauer, K. A., Bowling, L. C., and Lettenmaier, D. P.: Vari-
able inﬁltration capacity cold land process model updates, Global
Planet. Change, 38, 151–159, https://doi.org/10.1016/S0921-
8181(03)00025-0, 2003.
Chicco, D. and Jurman, G.: The advantages of the Matthews
correlation coefﬁcient (MCC) over F1 score and accuracy
in binary classiﬁcation evaluation, BMC Genomics, 21, 6,
https://doi.org/10.1186/s12864-019-6413-7, 2020.
Choudhury, B. J. and Monteith, J. L.: A four-layer model for the
heat budget of homogeneous land surfaces, Q. J. Roy. Meteorol.
Soc., 114, 373–398, https://doi.org/10.1002/qj.49711448006,
1988.
Compo, G. P., Whitaker, J. S., Sardeshmukh, P. D., Matsui, N., Al-
lan, R. J., Yin, X., Gleason, B. E., Vose, R. S., Rutledge, G.,
Bessemoulin, P., Brönnimann, S., Brunet, M., Crouthamel, R. I.,
Grant, A. N., Groisman, P. Y., Jones, P. D., Kruk, M. C., Kruger,
A. C., Marshall, G. J., Maugeri, M., Mok, H. Y., Nordli, Ø., Ross,
T. F., Trigo, R. M., Wang, X. L., Woodruff, S. D., and Worley, S.
J.: The Twentieth Century Reanalysis Project, Q. J. Roy. Meteo-
rol. Soc., 137, 1–28, https://doi.org/10.1002/qj.776, 2011.
Córdova, M., Célleri, R., Shellito, C. J., Orellana-Alvear, J., Abril,
A., and Carrillo-Rojas, G.: Near-surface air temperature lapse
rate over complex terrain in the Southern Ecuadorian Andes: im-
plications for temperature mapping, Arct. Antarct. Alp. Res., 48,
673–684, https://doi.org/10.1657/AAAR0015-077, 2016.
Cuntz, M., Mai, J., Zink, M., Thober, S., Kumar, R., Schäfer,
D.,
Schrön,
M.,
Craven,
J.,
Rakovec,
O.,
Spieler,
D.,
Prykhodko, V., Dalmasso, G., Musuuza, J., Langenberg, B.,
Attinger, S., and Samaniego, L.: Computationally inexpen-
sive identiﬁcation of noninformative model parameters by
sequential screening, Water Resour. Res., 51, 6417–6441,
https://doi.org/10.1002/2015WR016907, 2015.
Cuntz, M., Mai, J., Samaniego, L., Clark, M., Wulfmeyer, V.,
Branch, O., Attinger, S., and Thober, S.: The impact of standard
and hard-coded parameters on the hydrologic ﬂuxes in the Noah-
MP land surface model, J. Geophys. Res.-Atmos., 121, 10676–
10700, https://doi.org/10.1002/2016JD025097, 2016.
Demaria, E. M., Nijssen, B., and Wagener, T.: Monte Carlo sen-
sitivity analysis of land surface parameters using the Variable
Inﬁltration Capacity model, J. Geophys. Res., 112, D11113,
https://doi.org/10.1029/2006JD007534, 2007.
Demirel, M. C., Mai, J., Mendiguren, G., Koch, J., Samaniego, L.,
and Stisen, S.: Combining satellite data and appropriate objec-
tive functions for improved spatial pattern performance of a dis-
tributed hydrologic model, Hydrol. Earth Syst. Sci., 22, 1299–
1315, https://doi.org/10.5194/hess-22-1299-2018, 2018.
Devak, M. and Dhanya, C. T.: Sensitivity analysis of hydrological
models: review and way forward, J. Water Clim. Change, 8, 557–
575, https://doi.org/10.2166/wcc.2017.149, 2017.
Euser, T., Winsemius, H. C., Hrachowitz, M., Fenicia, F., Uhlen-
brook, S., and Savenije, H. H. G.: A framework to assess the re-
alism of model structures using hydrological signatures, Hydrol.
Earth Syst. Sci., 17, 1893–1912, https://doi.org/10.5194/hess-17-
1893-2013, 2013.
Francini, M. and Pacciani, M.: Comparative-analysis of several con-
ceptual rainfall runoff models, J. Hydrol., 122, 161–219, 1991.
Hydrol. Earth Syst. Sci., 27, 3241–3263, 2023
https://doi.org/10.5194/hess-27-3241-2023



<a id="pdf-page-21"></a>

## PDF page 21

S. Larabi et al.: Towards reducing the high cost of parameter sensitivity analysis
3261
Gao, H., Tang, Q., Shi, X., Zhu, C., Bohn, T., Su, F., Shefﬁeld, J.,
Pan, M., Lettenmaier, D., and Wood, E. F.: Water Budget Record
from Variable Inﬁltration Capacity (VIC) Model, in: Algorithm
Theoretical Basis Document for Terrestrial Water Cycle Data
Records, unpublished, 2009.
Göhler, M., Mai, J., and Cuntz, M.: Use of eigen decom-
position in a parameter sensitivity analysis of the Commu-
nity Land Model, J. Geophys. Res.-Biogeo., 118, 904–921,
https://doi.org/10.1002/jgrg.20072, 2013.
Gou, J., Miao, C., Duan, Q., Tang, Q., Di, Z., Liao, W., Wu,
J., and Zhou, R.: Sensitivity analysis-based automatic param-
eter calibration of the VIC model for streamﬂow simula-
tions over China, Water Resour. Res., 56, e2019WR025968,
https://doi.org/10.1029/2019WR025968, 2020.
Hamlet, A. F. and Lettenmaier, D. P.: Effects of climate
change on hydrology and water resources in the Columbia
River Basin, J. Am. Water Resour. Assoc., 35, 1597–1623,
https://doi.org/10.1111/j.1752-1688.1999.tb04240.x, 1999.
He, R. and Pang, B.: Sensitivity and uncertainty analysis of the Vari-
able Inﬁltration Capacity model in the upstream of Heihe River
basin, Proc. IAHS, 368, 312–316, https://doi.org/10.5194/piahs-
368-312-2015, 2015.
He, Z. H., Tian, F. Q., Gupta, H. V., Hu, H. C., and Hu, H. P.: Di-
agnostic calibration of a hydrological model in a mountain area
by hydrograph partitioning, Hydrol. Earth Syst. Sci., 19, 1807–
1826, https://doi.org/10.5194/hess-19-1807-2015, 2015.
Houle, E. S. Livneh, B., and Kasprzyk, J. R.: Exploring snow model
parameter sensitivity using Sobol’ variance decomposition, Env-
iron. Model. Softw., 89, 144–158, 2017.
Isenstein, E. M., Wi, S. Yang, Y. C., and Brown, C.: Cali-
bration of a Distributed Hydrologic Model Using Stream-
ﬂow
and
Remote
Sensing
Snow
Data,
in:
World
En-
vironmental
and
Water
Resources
Congress,
973–982,
https://doi.org/10.1061/9780784479162.093, 2015.
Islam, S. U., Déry, S., and Werner, A. T.: Future Climate
change Impacts on Snow and Water Resources of the Fraser
River Basin, British Columbia, J. Hydrometeorol., 18, 473–496,
https://doi.org/10.1175/JHM-D-16-0012.1, 2017.
Ismail, M. F., Naz, B. S., Wortmann, M., Disse, M., Bowling, L.
C., and Bogacki, W.: Comparison of two model calibration ap-
proaches and their inﬂuence on future projections under climate
change in the Upper Indus Basin, Climatic Change, 163, 1227–
1246, https://doi.org/10.1007/s10584-020-02902-3, 2020.
Jafarzadegan, K. Merwade, V., and Moradkhani, H.: Combining
clustering and classiﬁcation for the regionalization of environ-
mental model parameters: Application to ﬂoodplain mapping
in data-scarce regions, Environ. Model. Softw., 125, 104613,
https://doi.org/10.1016/j.envsoft.2019.104613, 2020.
Jiskoot, H. and Mueller, M. S.: Glacier fragmentation effects on
surface energy balance and runoff: ﬁeld measurements and dis-
tributed modelling, Hydrol. Process., 26, 1861–1875, 2012.
Jost, G., Moore, R. D., Menounos, B., and Wheate, R.: Quantify-
ing the contribution of glacier runoff to streamﬂow in the up-
per Columbia River Basin, Canada, Hydrol. Earth Syst. Sci., 16,
849–860, https://doi.org/10.5194/hess-16-849-2012, 2012.
Kanishka, G. and Eldho, T. I.: Streamﬂow estimation in un-
gauged basins using watershed classiﬁcation and region-
alization
techniques,
J.
Earth
Syst.
Sci.,
129,
129–186,
https://doi.org/10.1007/s12040-020-01451-8, 2020.
Kienzle, S. W.: A new temperature based method to sep-
arate
rain
and
snow,
Hydrol.
Process.,
22,
5067–5085,
https://doi.org/10.1002/hyp.7131, 2008.
Kuhn, M.: Redistribution of snow and glacier mass balance
from a hydrometeorological model, J. Hydrol., 282, 95–103,
https://doi.org/10.1016/S0022-1694(03)00256-7, 2003.
Larabi, S., St-Hilaire, A., Chebana, F., and Latraverse, M.:
Multi-Criteria Process-Based Calibration Using Functional Data
Analysis to Improve Hydrological Model Realism, Water Re-
sour. Manage., 32, 195–211, https://doi.org/10.1007/s11269-
017-1803-6, 2018.
Levia, D. F., Nanko, K., Amasaki, H., Giambelluca, T. W., Hotta,
N., Iida, S., Mudd, R. G., Nullet, M. A., Sakai, N., Shinohara,
Y., Sun, X., Suzuki, M., Tanaka, N., Tantasirin, C., and Yamada,
K.: Throughfall partitioning by trees, Hydrol. Process., 33, 1698–
1708, 2019.
Liang, X., Lettenmaier, D. P., Wood, E. F., and Burges, S. J.: A sim-
ple hydrologically based model of land-surface water and energy
ﬂuxes for general-circulation models, J. Geophys. Res.-Atmos.,
99, 14415–14428, https://doi.org/10.1029/94JD00483, 1994.
Liang, X., Wood, E. F., and Lettenmaier D. P.: Surface soil
moisture parameterization of the VIC-2L model: Evalua-
tion and modiﬁcation, Global Planet. Change, 13, 195–206,
https://doi.org/10.1016/0921-8181(95)00046-1, 1996.
Lohmann, D., Raschke, E., Nijssen, B., and Lettenmaier, D. P.: Re-
gional scale hydrology: II. Application of the VIC-2L model
to the Weser River, Germany, Hydrolog. Sci. J., 43, 143–158,
https://doi.org/10.1080/02626669809492108, 1998.
Mai,
J.:
Ten
strategies
towards
successful
calibration
of
environmental
models,
J.
Hydrol.,
620,
129414,
https://doi.org/10.1016/j.jhydrol.2023.129414, 2023.
Mai, J. and Cuntz, M.: Computationally inexpensive identiﬁca-
tion of noninformative model parameters by sequential screen-
ing: Efﬁcient Elementary Effects (EEE) (v1.0), Zenodo [code],
https://doi.org/10.5281/zenodo.3620895, 2020.
Mai, J., Craig, J. R., and Tolson, B. A.: Simultaneously
determining global sensitivities of model parameters and
model structure, Hydrol. Earth Syst. Sci., 24, 5835–5858,
https://doi.org/10.5194/hess-24-5835-2020, 2020a.
Mai, J., Craig, J. R., Tolson, B. A., and Arsenault, R.: The
sensitivity of simulated streamﬂow to individual hydrologic
processes across North America, Nat. Commun., 13, 455,
https://doi.org/10.1038/s41467-022-28010-7, 2022.
Marshall, S. J., White, E. C., Demuth, M. N., Bolch, T.,
Wheate, R., Menounos, B., Beedle, M. J., and Shea, J. M.:
Glacier Water Resources on the Eastern Slopes of the Cana-
dian Rocky Mountains, Can. Water Resour. J., 36, 109–134,
https://doi.org/10.4296/cwrj3602823, 2011.
Matheussen, B., Kisrschbaum, R. L., Goodman, I. A., O’Donnell,
G. M., and Lettenmaier, D. P.: Effects of land cover change
on streamﬂow in the interior Columbia River Basin (USA and
Canada), Hydrol. Process, 14, 867–885, 2000.
Melsen, L., Teuling, A., Torfs, P., Zappa, M., Mizukami, N., Clark,
M., and Uijlenhoet, R.: Representation of spatial and temporal
variability in large-domain hydrological models: case study for a
mesoscale pre-Alpine basin, Hydrol. Earth Syst. Sci., 20, 2207–
2226, https://doi.org/10.5194/hess-20-2207-2016, 2016.
Mendoza,
P.
A.,
Clark,
M.
P.,
Barlage,
M.,
Rajagopalan,
B., Samaniego, L., Abramowitz, G., and Gupta, H.: Are
https://doi.org/10.5194/hess-27-3241-2023
Hydrol. Earth Syst. Sci., 27, 3241–3263, 2023



<a id="pdf-page-22"></a>

## PDF page 22

3262
S. Larabi et al.: Towards reducing the high cost of parameter sensitivity analysis
we
unnecessarily
constraining
the
agility
of
complex
process-based models?, Water Resour. Res., 51, 716–728,
https://doi.org/10.1002/2014WR015820, 2015.
Minder, J. R., Mote, P. W., and Lundquist, J. D.: Surface
temperature lapse rates over complex terrain: Lessons from
the Cascade Mountains, J. Geophys. Res., 115, D14122,
https://doi.org/10.1029/2009JD013493, 2010.
Mizukami, N., Clark, M. P., Newman, A. J., Wood, A. W,
Gutmann, E. D., Nijssen, B., Rakovec, O., and Samaniego,
L.:
Towards
seamless
large-domain
parameter
estimation
for hydrologic models, Water Resour. Res. 53, 8020–8040,
https://doi.org/10.1002/2017WR020401, 2017.
Morris,
M.
D.:
Factorial
sampling
plans
for
preliminary
computational
experiments,
Technometrics,
33,
161e174,
https://doi.org/10.2307/1269043, 1991.
Nasanova, O. N., Gusev, M. Y., and Kovalev, Y.: Investigating
the Ability of a Land Surface Model to Simulate Streamﬂow
with the Accuracy of Hydrological Models: A Case Study
Using MOPEX Materials, J. Hydrometeorol., 10, 1128–1150,
https://doi.org/10.1175/2009JHM1083.1, 2009.
Natural Resources Canada/Canadian Centre for Remote Sensing
(NRCan/CCRS), United States Geological Survey (USGS); In-
situto Nacional de Estadística y Geografía (INEGI), Comisión
Nacional para el Conocimiento y Uso de la Biodiversidad
(CONABIO) and Comisión Nacional Forestal (CONAFOR),
2005 North American Land Cover at 250 m spatial reso-
lution, http://www.cec.org/north-american-environmental-atlas/
land-cover-2005-modis-250m, last access: 26 June 2013.
Nijssen, B., O’Donnell, G. M., Lettenmaier, D. P., Lohmann, D.,
and Wood, E. F.: Predicting the discharge of global rivers, J. Cli-
mate, 14, 3307–3323, 2001.
Oubeidillah, A. A., Kao, S. C., Ashfaq, M., Naz, B. S., and
Tootle, G.: A large-scale, high-resolution hydrological model
parameter data set for climate change impact assessment for
the conterminous US, Hydrol. Earth Syst. Sci., 18, 67–84,
https://doi.org/10.5194/hess-18-67-2014, 2014.
Oudin, L., Andréassian, V., Perrin, C., Michel, C., and Le Moine,
N.: Spatial proximity, physical similarity, regression and ungaged
catchments: A comparison of regionalization approaches based
on 913 French catchments, Water Resour. Res., 44, W03413,
https://doi.org/10.1029/2007WR006240, 2008.
Payne, J. T., Wood, A. W., Hamlet, A. F., Palmer, R. N., and Let-
tenmaier, D. P.: Mitigating the effects of climate change on the
water resources of the Columbia River basin, Climatic Change,
62, 233–256, 2004.
Rakovec, O., Kumar, R., Attinger, S., and Samaniego, L.: Improving
the realism of hydrologic model functioning through multivari-
ate parameter estimation, Water Resour. Res., 52, 7779–7792,
https://doi.org/10.1002/2016WR019430, 2016.
Rakovec, O., Mizukami, N., Kumar, R., Newman, A. J., Thober, S.,
Wood, A. W., Clark, M. P., and Samaniego, L.: Diagnostic eval-
uation of large-domain hydrologic models calibrated across the
contiguous United States, J. Geophys. Res.-Atmos., 124, 13991–
14007, https://doi.org/10.1029/2019JD030767, 2019.
Rosero, E., Yang, Z. L., Wagener, T., Gulden, L. E., Yatheen-
dradas, S., and Niu, G. Y.: Quantifying parameter sensitivity,
interaction, and transferability in hydrologically enhanced ver-
sions of the Noah land surface model over transition zones
during the warm season, J. Geophys. Res., 115, D03106,
https://doi.org/10.1029/2009JD012035, 2010.
Roux, M.: A Comparative Study of Divisive and Agglomerative
Hierarchical Clustering Algorithms, J. Classiﬁcat., 35, 345–366,
https://doi.org/10.1007/s00357-018-9259-9, 2018.
Saltelli, A.: Making best use of model valuations to compute
sensitivity indices, Comput. Phys. Commun., 145, 280–297,
https://doi.org/10.1016/S0010-4655(02)00280-1, 2002.
Sarrazin, F. Pianosi, F., and Wagener, T.: Global Sensitivity Analy-
sis of environmental models: Convergence and validation, Envi-
ron. Model. Softw., 79, 135–152, 2016.
Sawicz, K., Wagener, T., Sivapalan, M., Troch, P. A., and
Carrillo, G.: Catchment classiﬁcation: empirical analysis of
hydrologic similarity based on catchment function in the
eastern
USA,
Hydrol.
Earth
Syst.
Sci.,
15,
2895–2911,
https://doi.org/10.5194/hess-15-2895-2011, 2011.
Schnorbus,
M.
A.:
VIC-Glacier
(VIC-GL):
Description
of
VIC
Model
Changes
and
Upgrades,
VIC
Generation
2
Deployment
Report,
Vol.
1,
Paciﬁc
Climate
Impacts
Consortium, University of Victoria, Victoria, BC, 40 pp.,
https://www.paciﬁcclimate.org/sites/default/ﬁles/publications/
VIC-Gen2-DR-V1_Schnorbus_2018_VICGL_updates.pdf (last
access: 15 January 2023), 2018.
Schnorbus, M. A., Werner, A., and Bennett, K.: Impacts of
climate
change
in
three
hydrologic
regimes
in
British
Columbia,
Canada,
Hydrol.
Process.,
28,
1170–1189,
https://doi.org/10.1002/hyp.9661, 2014.
Shaﬁi, M. and Tolson, B. A.: Optimizing hydrological con-
sistency by incorporating hydrological signatures into model
calibration objectives, Water Resour. Res., 51, 3796–3814,
https://doi.org/10.1002/2014WR016520, 2015.
Shaﬁi, M., Basu, N., Craig, J. R., Schiff, S. L., and Van Cap-
pellen, P.: A diagnostic approach to constraining ﬂow par-
titioning in hydrologic models using a multiobjective op-
timization framework, Water Resour Res., 53, 3279–3301,
https://doi.org/10.1002/2016WR019736, 2017.
Sepúlveda, U. M., Mendoza, P. A., Mizukami, N., and Newman, A.
J.: Revisiting parameter sensitivities in the variable inﬁltration
capacity model across a hydroclimatic gradient, Hydrol. Earth
Syst. Sci., 26, 3419–3445, https://doi.org/10.5194/hess-26-3419-
2022, 2022.
Sheikholeslami, R., Razavi, S., Gupta, H. V., Becker, W., and Hagh-
negahdar, A.: Global sensitivity analysis for high-dimensional
problems: How to objectively group factors and measure robust-
ness and convergence while reducing computational cost, Envi-
ron. Model. Softw., 111, 282–299, 2019.
Shrestha, R. R., Schnorbus, M. A., Werner, A. T., and Berland, A. J.:
Modelling spatial and temporal variability of hydrologic impacts
of climate change in the Fraser River basin, British Columbia,
Canada, Hydrol. Process., 26, 1840–1860, 2012.
Sobol’, I. M.: Sensitivity estimates for nonlinear mathematical mod-
els, Matematicheskoe Modelirovanie 2, 112–118 (in Russian),
translated in English (1993), in: Mathematical Modelling and
Computational Experiments, 107–414, 1990.
Troy,
T.
J.,
Wood,
E.
F.,
and
Shefﬁeld,
J.:
An
efﬁ-
cient
calibration
method
for
continental-scale
land
surface
modelling,
Water
Resour.
Res.,
44,
W09411,
https://doi.org/10.1029/2007WR006513, 2008.
Hydrol. Earth Syst. Sci., 27, 3241–3263, 2023
https://doi.org/10.5194/hess-27-3241-2023



<a id="pdf-page-23"></a>

## PDF page 23

S. Larabi et al.: Towards reducing the high cost of parameter sensitivity analysis
3263
USACE: Snow hydrology: Summary report of the snow investiga-
tions, North Paciﬁc Division, US Army Corps of Engineers, Port-
land, US, 1956.
Van Griensven, A., Meixner, T., Grunwald, S., Bishop, T., Diluzio,
M., and Srinivasan, R.: A global sensitivity analysis tool for the
parameters of multi-variable catchment models, J. Hydrol., 324,
10–23, 2006.
Waheed, S. Q., Grigg, N. S., and Ramirez, J. A.: Vari-
able
Inﬁltration-Capacity
Model
Sensitivity,
Parame-
ter
Uncertainty,
and
Data
Augmentation
for
the
Diyala
River
Basin
in
Iraq,
J.
Hydrol.
Eng.,
25,
04020040,
https://doi.org/10.1061/(ASCE)HE.1943-5584.0001975, 2020.
Wenger, S. J., Luce, C. H., Hamlet, A. F., Isaak, D. J., and
Neville, H. M.: Macroscale hydrologic modeling of ecologi-
cally relevant ﬂow metrics, Water Resour. Res., 46, W09513,
https://doi.org/10.1029/2009WR008839, 2010.
Werner, A. T., Schnorbus,
M.
A.,
Shrestha,
R.
R.,
Can-
non, A. J., Zwiers, F. W., Dayon, G., and Anslow, F.: A
long-term, temporally consistent, gridded daily meteorological
dataset for northwestern North America, Sci. Data, 6, 180299,
https://doi.org/10.1038/sdata.2018.299, 2019.
Woods,
R.
A.:
Analytical
model
of
seasonal
cli-
mate
impacts
on
snow
hydrology:
Continuous
snowpacks,
Adv.
Water
Resour.,
32,
1465–1481,
https://doi.org/10.1016/j.advwatres.2009.06.011, 2009.
Xie Z. and Yuan, F.: A parameter estimation scheme of the land sur-
face model VIC using the MOPEX databases, in: Large Sample
Basin Experiments for Hydrological Model Parameterization:
Results of the Model Parameter Experiment–MOPEX, edited by:
Andréassian, V., Hall, A., Chahinian, N., and Schaake, J., IAHS
Press, Wallingford, UK, 169–179, ISBN 19781901502732,
2006.
Xue, X., Zhang, K., Hong, Y., Gourley, J. J., Kellogg, W., McPher-
son, R. A., Wan, Z., and Austin, B. N.: New Multisite Cas-
cading Calibration Approach for Hydrological Models: Case
Study in the Red River Basin Using the VIC Model, J. Hydrol.
Eng., 21, 05015019, https://doi.org/10.1061/(ASCE)HE.1943-
5584.0001282, 2016.
Yadav, M., Wagener, T., and Gupta, H.: Regionalization of con-
straints on expected watershed response behavior for improved
predictions in ungauged basins, Adv. Water Resour., 30, 1756–
1774, 2007.
Yanto, L., Rajagopalan, B., and Kasprzyk, J.: Hydrological
model application under data scarcity for multiple watersheds,
Java Island, Indonesia, J. Hydrol.: Reg. Stud., 9, 127–139,
https://doi.org/10.1016/j.ejrh.2016.09.007, 2017.
Yilmaz, K. K., Gupta, H. V., and Wagener, T.: A process-based di-
agnostic approach to model evaluation: Application to the NWS
distributed hydrologic model, Water Resour. Res., 44, W09417,
https://doi.org/10.1029/2007WR006716, 2008.
https://doi.org/10.5194/hess-27-3241-2023
Hydrol. Earth Syst. Sci., 27, 3241–3263, 2023

