---
source_id: P42
language: en
status: page_anchored_extraction_not_scientific_verification
---

# What can hydrological modelling gain from spatially explicit parameterization and multi-gauge calibration?

DOI: https://doi.org/10.5194/hess-30-2493-2026

Reading aid extracted from the retained PDF. PDF page numbers include cover pages. Equations and tables require checking against the original PDF.


<a id="pdf-page-01"></a>

## PDF page 1

Hydrol. Earth Syst. Sci., 30, 2493–2521, 2026
https://doi.org/10.5194/hess-30-2493-2026
© Author(s) 2026. This work is distributed under
the Creative Commons Attribution 4.0 License.
What can hydrological modelling gain from spatially explicit
parameterization and multi-gauge calibration?
Xudong Zheng1, Dengfeng Liu1, Hao Wang2, Chuanhui Ma1, Hui Liu2, Guanghui Ming3, Qiang Li4,
Mohd Yawar Ali Khan5, and Fiaz Hussain6
1State Key Laboratory of Water Engineering Ecology and Environment in Arid Area, School of Water Resources and
Hydropower, Xi’an University of Technology, Xi’an, 710048, China
2State Key Laboratory of Water Cycle and Water Security, China Institute of Water Resources and Research,
Beijing, 100038, China
3Key Laboratory of Water Management and Water Security for Yellow River Basin (Ministry of Water Resources),
Yellow River Engineering Consulting Co., Ltd., Zhengzhou 450003, China
4State Key Laboratory of Soil and Water Conservation and Desertiﬁcation Control, College of Forestry,
Northwest A&F University, Yangling 712100, China
5Department of Hydrogeology, Faculty of Earth Sciences, King Abdulaziz University, Jeddah 21589, Saudi Arabia
6Department of Land and Water Conservation Engineering, Faculty of Agricultural Engineering and Technology,
PMAS-Arid Agriculture University Rawalpindi, Rawalpindi 46300, Pakistan
Correspondence: Dengfeng Liu (liudf@xaut.edu.cn)
Received: 30 December 2025 – Discussion started: 2 February 2026
Revised: 30 March 2026 – Accepted: 16 April 2026 – Published: 29 April 2026
Abstract. Traditional hydrological modelling is facing trans-
formative pressures from the rise of data-driven approaches
and increasing demands for modelling realism. With improv-
ing data availability, spatially explicit parameterization and
multi-gauge calibration offers a promising pathway to en-
hancing both the predictive capability and the realism of
physically based distributed hydrological models. However,
current understanding remains largely conﬁned to their broad
effects on aggregated simulated responses, while the un-
derlying mechanisms and interactions through which these
approaches beneﬁt hydrological modelling remain poorly
understood. To bridge this knowledge gap, this study de-
velops an Experiment Framework to evaluate the effect
of Spatially explicit Parameterization and Multi-gauge cal-
ibration, termed EF-SPM. Implemented through the Vari-
able Inﬁltration Capacity (VIC) model combined with the
multiscale parameter regionalization technique, the frame-
work is applied to the Upper Han River Basin, a represen-
tative nested catchment, via intensive comparative calibra-
tion experiments. Results indicate that, compared to sim-
pler conﬁgurations, considering both spatially explicit pa-
rameterization with multi-gauge calibration leads to consis-
tent improvements in streamﬂow simulations across all sub-
basins. Controlled experiments isolating individual effects
further show that spatially explicit parameterization is par-
ticularly effective in improving simulations under moderate-
ﬂow to high-ﬂow conditions (with an 18 % improvement in
%BiasFHV1), yet at the cost of degraded performance during
low-ﬂow periods. On the other hand, multi-gauge calibra-
tion markedly enhances parameter identiﬁability by impos-
ing stronger constraints on spatially shared parameters. This
effectively mitigates information-gap-induced uncertainties,
thereby enabling robust parameter transfer to ungauged up-
stream sub-basins. Importantly, their combined application
yields a clear cross-beneﬁt in the multidimensional calibra-
tion objective space by substantially alleviating the trade-offs
among gauge-speciﬁc objectives observed under uniform pa-
rameterization. This study integrates two promising direc-
tions in contemporary hydrological modelling, highlighting
the importance of pursuing more expressive parameteriza-
tion and stronger calibration constraints in parallel, rather
than prioritizing one over the other. In doing so, it provides
a steppingstone for advancing distributed hydrological mod-
elling toward a modern Model–Data Infusion framework.
Published by Copernicus Publications on behalf of the European Geosciences Union.



<a id="pdf-page-02"></a>

## PDF page 2

2494
X. Zheng et al.: Gains from spatial parameterization and multi-gauge calibration
1
Introduction
Many ﬁelds in hydrology rely on simulation-based methods
to support decision-masking, assess system behaviour, and
advance scientiﬁc understanding. Consequently, hydrologi-
cal models present a promising avenue for accurately es-
timating states and ﬂuxes of terrestrial water systems (Tu-
daji et al., 2025). By providing a quantitative and process-
based representation of hydrological dynamics, these models
– when combined with advances in measurement technolo-
gies – form a foundational component of emerging model-
data infusion frameworks (Li et al., 2024). Our previous
work, which promoted water budget closure by integrat-
ing multi-source data through physical-hydrological process
modelling, serves as a pertinent example (Zheng et al., 2025).
A recent trend in the hydrological modelling community is
the growing expectation for hydrological models to achieve
higher realism and credibility (Heuer et al., 2025). This emer-
gence is fuelled by the expanding availability of Earth sys-
tem data and, concurrently, by the demonstrated success of
deep learning frameworks, encouraging advocates of phys-
ical models to further highlight their inherent advantages
(Feng et al., 2022). Within this context, there is a general
consensus that both model structures and parameters should
be more explicitly characterized and constrained, as much as
possible, drawing on available data and prior knowledge to
reduce uncertainty (Pool et al., 2025).
Considerable attention has been directed toward these ef-
forts, including the integration of spatially distributed prior
information to strengthen spatial representation and facili-
tate parameter transferability (Luo and Shao, 2022), together
with the incorporation of additional observations and multi-
objective calibration strategies to enhance parameter identi-
ﬁability (Széles et al., 2020; Mei et al., 2023; Yeste et al.,
2024). The rationale behind the former approach is rooted
in a prevailing perception within the Earth system sciences
that increased spatial explicitness tends to yield more realis-
tic simulations. Driven by recent advances in remote sensing
and Earth observation products, a growing number of suc-
cessful applications further highlight the substantial potential
of spatially explicit approaches (Wambura et al., 2018; Feni-
cia and Kavetski, 2021; Nasta et al., 2025). A particularly il-
lustrative example is the reﬁnement of the melt submodule by
Argentin et al. (2025), where explicitly distinguishing debris-
covered from debris-free glacier areas enhanced spatial het-
erogeneity and led to notable improvements in model per-
formance over alpine catchments. However, such enhance-
ments in spatial parameterization inevitably expand the pa-
rameter space and exacerbate equiﬁnality, which may para-
doxically undermine model realism, as right results can arise
from wrong reasons (Beven, 2024).
Of particular concern, the pathway poses a major chal-
lenge in estimating spatially explicit parameters and ensuring
their transferability across scales, notably for distributed hy-
drological models such as the Variable Inﬁltration Capacity
(VIC) model (Sun et al., 2023). Despite the widespread de-
velopment and application of such models, this challenge re-
mains unresolved, with many modelling studies – even recent
ones – still rely on spatially uniform parameters derived from
calibration (YouseﬁSohi et al., 2024; Shrestha et al., 2025).
Addressing this challenge requires approaches that can sys-
tematically and explicitly resolve spatial heterogeneity while
maintaining physical consistency across observational and
modelling scales. Among the approaches proposed, one of
the most promising approaches is the transfer function-based
regionalization technique, which links hydrological parame-
ters to readily available soil and topographic features, pro-
viding theoretically grounded physical plausibility (Gupta et
al., 2014).
Building on this idea, Samaniego et al. (2010) introduced
the multiscale parameter regionalization (MPR) technique
to capture the cross-scale relationships between hydrolog-
ical parameters and morphological variables. Comparative
modelling experiments demonstrate that the MPR framework
markedly outperforms standard regionalization while main-
taining parameter transferability, achieving superior perfor-
mance in both streamﬂow simulations and the reproduction
of spatial patterns. A key feature underpinning this perfor-
mance is the use of scale-independent global parameters
(hereafter g-parameters) to ﬁne-tune the predeﬁned transfer
functions, thereby substantially improving their generality.
Taking advantage of the model-independence and high ﬂexi-
bility, researchers have successfully applied the MPR frame-
work across numerous hydrological and land surface models,
including mHM (Guse et al., 2024; Kholis et al., 2025), VIC
(Mizukami et al., 2017; Gou et al., 2021; Sun et al., 2024),
Noah-MP (Schweppe et al., 2022), and Structure for Unify-
ing Multiple Modelling Alternatives (SUMMA) modelling
framework (Clark et al., 2015). Leveraging this broad appli-
cability, MPR provides a versatile workbench for investigat-
ing the role of spatially explicit parameterizations in shaping
model responses.
Although MPR has been implemented in a series of dis-
tributed hydrological models, the VIC model is adopted as
the modelling framework in this study. This choice is mo-
tivated by the long-standing challenges in estimating spa-
tially distributed parameters of VIC, which remain an ac-
tive research topic. Recent studies have explored different
strategies, including surrogate-based approaches (e.g., Sun
et al. 2023) and MPR-based parameter estimation (e.g.,
Gou et al. 2021). In this context, the increasing use of
spatially distributed parameters in VIC applications mir-
rors a broader shift towards spatially explicit parameteri-
zations in modern hydrological modelling. In addition, re-
cent developments in VIC, particularly the transition to ver-
sion 5, enable all model parameters to be handled through
a uniﬁed NetCDF-based I/O framework, thereby facilitat-
ing spatial parameter estimation (Hamman et al., 2018).
To support the MPR-based spatial parameter estimation us-
ing distributed information (e.g., soil and vegetation prop-
Hydrol. Earth Syst. Sci., 30, 2493–2521, 2026
https://doi.org/10.5194/hess-30-2493-2026



<a id="pdf-page-03"></a>

## PDF page 3

X. Zheng et al.: Gains from spatial parameterization and multi-gauge calibration
2495
erties), our team has developed an open-source Python-
based deployment framework for VIC-5 (https://github.com/
XudongZhengSteven/easy_vic_build, last access: 25 April
2026). The framework integrates a range of transfer functions
and offers an object-oriented, modular workﬂow for param-
eter estimation, thereby enabling the systematic comparison
of spatially explicit and uniform parameterizations within a
uniﬁed experimental setting and establishing the experimen-
tal basis for the present study.
Returning to the broader aim of improving model credi-
bility, multi-objective strategies have increasingly attracted
attention as a means to strengthen calibration constraints. In
essence, the calibration of hydrological model parameters is
an inverse problem that is underdetermined and ill-posed in
most cases, a situation that becomes particularly pronounced
when dealing with complex distributed models. The resulting
issue of parameter equiﬁnality has been widely discussed and
recognized by the hydrological community over the past two
decades (Beven, 2001; Clark et al., 2021). This means that
the interactions among parameters can offset one another, so
that parameter combinations with differing physical interpre-
tations produce similar model behaviour, generating an arti-
ﬁcial consistency that departs from the true physical system.
Adopting multiple variables as objective functions for cali-
bration, as convincingly demonstrated by Gupta et al. (1998),
constitutes a viable strategy and has gradually become a new
paradigm in hydrological model calibration (Gupta et al.,
2008; Brunner et al., 2021). However, this also exposes a pit-
fall for the unwary, whereby the incorporation of external ob-
servations can introduce systematic mismatches with model
outputs, including scale and representativeness inconsisten-
cies (e.g. differences in soil depth) (Liu et al., 2012; Chagas
et al., 2024).
In practice, streamﬂow is often used as a reliable and in-
formative calibration target, as it integrates both surface and
subsurface hydrological response over the entire basin. The
presence of multi-gauge in nested catchment systems, mea-
suring streamﬂow from different sub-basins, thus provides a
suitable setting for multi-objective calibration of hydrolog-
ical models (Liu et al., 2024). Such strategy offers two ad-
vantages. First, neighbouring sub-basins constitute compa-
rable (often paired) units that support parameter estimation
and comparative analyses (Vinogradov et al., 2011; Argentin
et al., 2025). Second, the implied hydrological connections
among sub-basins motivates joint calibration, which provides
a broader, system-wide view and allows spatial relationships
across the network to constrain shared parameters and im-
prove identiﬁability. For example, parameter sets that repro-
duce outlet streamﬂow equally well can differ substantially
at interior gauges, helping to discriminate among competing
solutions. Quantifying the extent to which multi-gauge cali-
bration improves model realism is therefore particularly rele-
vant for models with spatially explicit parameters, where the
nested structure reﬂects hierarchical hydrological responses.
Prompted by pressing issues in contemporary hydrologi-
cal modelling, we examine two modelling strategies – spa-
tially explicit parameterization and multi-gauge calibration –
against a baseline of spatially uniform parameterization and
single-gauge calibration. Speciﬁcally, this study aims to ad-
dress three critical questions: (1) How spatially explicit pa-
rameterization, compared with spatially uniform parameteri-
zation, can enhance the realism of hydrological models while
introducing additional equiﬁnality; (2) To what extent multi-
gauge calibration strategies in nested catchments can better
constrain parameter identiﬁability; and (3) Whether cross-
beneﬁts exist between these two strategies and, if so, in what
form. Notably, most previous studies have focus on individ-
ual strategies, potentially overlooking the cross-beneﬁts that
may emerge from their combination. We stress that relying
on a single strategy alone may impose a practical limit on
model improvement; for example, simply increasing model
complexity without complementary constraints can lead to
under-constrained parameter estimation, a limitation that is
expected to be alleviated through the introduction of multi-
gauge calibration. Here, we design an Experiment Frame-
work to evaluate the effect of Spatially explicit Parameter-
ization and Multi-gauge calibration, termed EF-SPM. This
framework is implemented using the VIC model integrated
with the MPR technique and applied to the Upper Han River
basin, a representative catchment comprising ﬁve sub-basins.
As the source area of the South-to-North Water Transfer
Project, the basin is of particular strategic importance, mak-
ing hydrological simulation in this region highly relevant
for water resources management and hydraulic engineering
planning (Zhang et al., 2021). Within this framework, we
conduct intensive calibration experiments under different pa-
rameterization and calibration conﬁgurations, and systemati-
cally evaluate model realism from multiple aspects. Through
a combination of exploratory and comparative investigations,
this study seeks to provide insights into both the shift from
lumped to spatially explicit parameterization and the calibra-
tion practices of cutting-edge distributed hydrological mod-
els.
2
Study area and data
2.1
Upper Han River basin
The Han River is the largest tributary of the Yangtze River
and ﬂows through Shaanxi and Hubei provinces in China. Its
main channel stretches 1577 km, draining a basin of approx-
imately 159 000 km2, with average annual water resources
of 56.6 billion m3 (Fig. 1a). More than 2700 reservoirs have
been constructed along the river, including Shiquan, Ankang,
and Danjiangkou reservoirs (Zhao et al., 2021). In order to
minimize the inﬂuence of anthropogenic activities, this study
focuses on the Upper Han River Basin (UHRB) above Shi-
quan Hydrological Station (Sun et al., 2013), located be-
https://doi.org/10.5194/hess-30-2493-2026
Hydrol. Earth Syst. Sci., 30, 2493–2521, 2026



<a id="pdf-page-04"></a>

## PDF page 4

2496
X. Zheng et al.: Gains from spatial parameterization and multi-gauge calibration
tween 105°59′–108°38′ E and 32°20′–34°16′ N (Fig. 1b). To
illustrate, land use in the UHRB was analysed using the
2008 data from the China multi-period land use remote sens-
ing monitoring dataset (CNLUCC; Xu et al., 2018) and the
Global Dam Watch (GDW; Lehner et al., 2024) dataset, as
shown in Fig. S1. The land use pattern in the basin is clearly
dominated by forest, grassland, and cropland. Forested areas
are mainly distributed along the northern and southern moun-
tain slopes, whereas irrigated paddy ﬁelds are concentrated
in the low-lying central plains along the Han River. Over-
all, natural land use types dominate the UHRB (∼75 %),
while anthropogenic components account for only ∼25 %.
Anthropogenic hydraulic structures are generally scarce: Shi-
men and Nanshahe reservoirs, located in the upper and mid-
reaches, have maximum storage capacities of only 110 and
43 MCM (million cubic meters), respectively, which are neg-
ligible for hydrological modelling. The Shiquan Reservoir,
with a maximum storage of 412 MCM, located upstream of
the Shiquan hydrological station, represents the only poten-
tial source of uncertainty in the simulations. Nevertheless,
it operates on a daily regulation scheme and is primarily
used for hydropower generation and ﬂood control. As the
model aims to simulate daily streamﬂow, its operational ef-
fects are expected to be minimal. This is further supported
by the large annual runoff at the station (∼10.8 billion cu-
bic meters), which far exceeds the reservoir storage capacity.
In light of these considerations, the reservoir is not explicitly
represented in the model, and its inﬂuence is assumed to be
negligible.
The basin is characterized by a predominantly mountain-
ous landscape, with hills, plains, and platforms comprising
the remainder. Spatially, the elevation distribution deﬁnes a
saddle-shaped topography that exerts a controlling inﬂuence
on the river network, giving rise to a well-developed dendritic
drainage pattern throughout the region. A monitoring net-
work comprising ﬁve stations was deployed (Fig. 1b): three
along the main channel (Hanzhong, Yangxian, Shiquan), and
two on the headwater tributaries (Youshui, Lianghekou). This
conﬁguration establishes a well-monitored nested basin (ﬁve
sub-basins, Fig. 1c), which provides the basis for this study
to evaluate the impacts of spatially explicit parameteriza-
tion and multi-gauge calibration on hydrological modelling.
Furthermore, the UHRB experiences a subtropical monsoon
climate, with annual precipitation of 800–1200 mm largely
concentrated from July to September, which yields abun-
dant runoff and rendering it highly suitable for the VIC
model predicated on the Xinanjiang formula (Li et al., 2022;
Lehmann et al., 2022).
2.2
Dataset
The modelling exercises of this study require a wide vari-
ety of data products, which fall into three categories: me-
teorological forcings, land surface characteristics, and in-
situ streamﬂow observations. The meteorological forcings
were sourced from the China Meteorological Forcing Dataset
(CMFD), selected for its 3-hourly temporal resolution, which
satisﬁes the VIC-5 image driver (hereinafter VIC-5) time-
stepping scheme requirement of at least four steps per day.
This dataset offers seven key meteorological variables across
China at a 0.1° × 0.1° spatial resolution (1979–2018), has
been widely adopted in various hydrological modelling ap-
plications (He, 2020; Sun et al., 2023).
In addition, several datasets were collected to describe the
land surface characteristics (i.e., soil, topography, land cover
type, and vegetation). Speciﬁcally, the soil texture (i.e., the
proportions of sand, loam, and clay) and the bulk density
of six soil layers at depths between 0 and 200 cm were ob-
tained from the SoilGrids1km dataset (Poggio et al., 2021).
Topography was characterized using the Shuttle Radar To-
pography Mission (SRTM) Digital Elevation Model (DEM)
V4.1 (90 m resolution) (Jarvis et al., 2008) and land cover
(14 classes) was derived from the University of Maryland’s
1 km global dataset (UMD Land Cover; Hansen et al., 2021).
Furthermore, monthly vegetation information – including the
leaf area index (LAI), albedo, and partial vegetation cover
fraction (fcanopy) – was calculated from multi-year data
of several Moderate Resolution Imaging Spectroradiome-
ter (MODIS) products (MCD43D51.061, MOD13A3.061,
and MOD15A2H.061). Following established methodolo-
gies, fcanopy can be derived from the Normalized Differ-
ence Vegetation Index (NDVI) using the formula provided
by Bohn and Vivoni (2019):
fcanopy =
NDVI −NDVImin
(NDVImax −NDVImin)2
(1)
Then, the four-layer soil temperature from the ERA5 Land
product is extracted and averaged to serve as the bottom
boundary condition for the soil heat ﬂux in the VIC model
(Muñoz Sabater et al., 2021). Collectively, the land surface
characteristics are integrated into a standalone parameter ﬁle
for VIC-5 model execution. This parameterization entails the
conversion of land surface variables into model-speciﬁc pa-
rameters, as detailed in the following section.
Finally, for model calibration and evaluation, we retrieved
the observed daily streamﬂow records from the ﬁve hydro-
logical stations (Fig. 1b), as published in the China Hydro-
logical Yearbooks, and stored them in units of m3 s−1. The
datasets utilized in this study have varying temporal cover-
ages; a common overlap period from 2003 to 2018 was there-
fore deﬁned to ensure consistency in the modeling exercises,
spanning the time during which all required model input data
and streamﬂow records were available. Table 1 lists all the
datasets used for deploying the VIC-5 model in this study.
Hydrol. Earth Syst. Sci., 30, 2493–2521, 2026
https://doi.org/10.5194/hess-30-2493-2026



<a id="pdf-page-05"></a>

## PDF page 5

X. Zheng et al.: Gains from spatial parameterization and multi-gauge calibration
2497
Figure 1. (a) Location of the Upper Han River Basin in China. (b) Elevation, hydrological stations, basin boundary, and river network. (c)
Model domain discretized at 6 km × 6 km and the delineated ﬁve sub-basins. The background map is derived from the ESRI Ocean Basemap
(Esri | Powered by Esri).
Table 1. An overview of the datasets used for deploying the VIC-5 model.
Datasets
Description
Resolution
Reference
CMFD
Meteorological forcing dataset
0.1° × 0.1°
He et al. (2020)
SoilGrids1km
Soil properties dataset
1 km × 1 km
Hengl et al. (2014);
Poggio et al. (2021)
SRTM DEM
Digital elevation dataset
90 m × 90 m
Jarvis et al. (2008)
UMD Land Cover
Land cover dataset
1 km × 1 km
Hansen et al. (2021)
MCD43D51.061 BSA
MODIS black sky albedo dataset
1 km × 1 km
Schaaf and Wang (2021)
MOD13A3.061 NDVI
MODIS NDVI dataset
1 km × 1 km
Didan (2021)
MOD15A2H.061 LAI
MODIS LAI dataset
500 m × 500 m
Myneni et al. (2021)
ERA5 Land ST
ERA5 Land soil temperature dataset for four layers
0.1° × 0.1°
Muñoz Sabater et al. (2021)
3
Methodology
3.1
Hydrological modelling
The VIC model used for the hydrological simulation in this
study was originally developed by Liang et al. (1994) as
a land surface scheme within general circulation models
(GCMs). As a physically based, spatially distributed hydro-
logical model, it represents one of the most archetypal imple-
mentations of the FH69 blueprint (Freeze and Harlan, 1969),
capable of simulating water and energy balances while ac-
counting for the physical exchanges among the atmosphere,
https://doi.org/10.5194/hess-30-2493-2026
Hydrol. Earth Syst. Sci., 30, 2493–2521, 2026



<a id="pdf-page-06"></a>

## PDF page 6

2498
X. Zheng et al.: Gains from spatial parameterization and multi-gauge calibration
vegetation, and soil. The model is extensively used world-
wide in studies of ﬂoods (Brunner et al., 2021), droughts (Lin
et al., 2022), and broader water resource management (Nan-
ditha and Mishra, 2022). For brevity, a concise overview of
the VIC model is presented here, highlighting the compo-
nents most pertinent to the spatially distributed parameters
considered in this study, with full details available elsewhere
(Melsen et al., 2016; Hamman et al., 2018; Gou et al., 2020).
The VIC model employs a structured rectangular grid for
spatial discretization, with each grid cell treated as an in-
dependent runoff generation unit without lateral interactions
and assigned a distinct set of parameters to reﬂect land sur-
face characteristics (i.e., land cover and soil). To represent
sub-grid heterogeneity, the fractional coverage of each land
cover type within a cell is modelled as a separate tile and
the grid-scale response is derived by aggregating the con-
tributions of all tiles using an area-weighted average. This
stochastic, non-distributed modelling approach is sometimes
referred to in the literature as the variability approach (Wen
et al., 2012). Through the designed structure, the parame-
ters in the VIC model possess a naturally capacity to repre-
sent spatial variability, allowing them to be physically linked
to pre-compiled information such as topography, vegetation,
and soil properties. As an illustration, the saturated hydro-
logic conductivity can be estimated from soil texture, fol-
lowing the empirical formulations proposed by Cosby et al.
(1984), as given below:
logKs = 0.0126x −0.0064y −0.6
(2)
where x denotes the sand content and y denotes the clay con-
tent. Overall, such transfer functions provide the conceptual
foundation for regionalization approaches such as MPR.
In the VIC model, total runoff (Qt) is partitioned into sur-
face runoff (R) and baseﬂow (Qb). Under the standard three-
layer vertical soil structure (VIC-3L), surface runoff is gen-
erated from the thin top layer and the upper layer according
to the variable inﬁltration capacity curve, as shown below
(Liang et al., 1994):
R =



PE −(Wm −W0),
PE + i0 ≥im
PE −(Wm −W0) + Wm

1 −PE+i0
im
1+b
,
PE + i0 < im
(3)
where PE denotes the effective precipitation; Wm represents
the mean inﬁltration capacity of the grid cell; im is the max-
imum inﬁltration capacity at a point within the grid cell; W0
is the initial soil moisture and i0 is the corresponding initial
inﬁltration capacity; and b is the shape parameter of the vari-
able inﬁltration capacity curve. All of these quantities refer
to the upper two soil layers. The VIC model does not ex-
plicitly represent soil drainage processes, such as interﬂow,
or groundwater storage above the water table. Instead, these
components are treated in a conceptual lumped manner and
represented as baseﬂow from the bottom soil layer by a single
term, Qb, which is parameterized using the Arno baseﬂow
scheme, as follows (Liang et al., 1994):
Qb =



DsDm
Wsθs
b · θb,
0 ≤θb < Wsθs
b
DsDm
Wsθs
b · θb + (Dm −DsDm
Ws )( θb−Wsθs
b
θs
b−Wsθs
b )c,
θb ≥Wsθs
b
(4)
where θs
b is the maximum soil moisture of the bottom layer;
Dm is the maximum baseﬂow; Ds is the fraction of Dm at
which nonlinear baseﬂow begins; Ws is the fraction of θs
b at
which nonlinear baseﬂow begins; and c is the exponent of
the nonlinear part of the Arno baseﬂow curve, which is usu-
ally set to 2. All of these quantities refer to the bottom soil
layer. The Arno baseﬂow equation can be equivalently refor-
mulated as a coupled linear reservoir and a nonlinear reser-
voir, and can thus be expressed in the following form, thereby
alleviating parameter interactions (Nijssen et al., 2001):
Qb =
 D1θb,
0 ≤θb < D3
D1θb + D2(θb −D3)D4,
θb ≥D3
(5)
where D1 is the linear reservoir coefﬁcient; D2 is the nonlin-
ear reservoir coefﬁcient; D3 denotes soil moisture at which
baseﬂow transition occurs from linear to nonlinear; and D4
has the same conceptual meaning as c. This formulation is
also known as the Nijssen form of the Arno model, has been
incorporated into the ofﬁcial VIC model and can be speciﬁed
through the global parameter ﬁle.
The complete rainfall-runoff process comprises both
runoff generation and routing stages. The RVIC model was
proposed as a post-processor of the VIC model, designed to
trace river channel ﬂow by a pre-deﬁned Unit Hydrograph
(UH) and generate hydrographs at speciﬁed outlet points
(Lohmann et al., 1996). The principle of RVIC can be brieﬂy
described as the solution of the linear Saint-Venant equations
within a linear time-invariant system. Its primary parameters,
ﬂow velocity and diffusion coefﬁcient, are generally treated
either as spatially uniform free parameters to be calibrated
or as ﬁxed constants in the absence of observations. To date,
RVIC remains the ofﬁcial extension of the VIC-5 and its ear-
lier version, and has seen broad application (Shrestha et al.,
2025).
Here, the VIC-5 image driver version and RVIC are con-
sistently deployed at 6 km × 6 km spatial resolution (Fig. 1c)
with a 3-hourly timestep, and the simulated output are aggre-
gated to the daily timestep for calibration and evaluation. For
the parameter estimation and calibration procedures, detailed
descriptions are provided in the following sections.
3.2
Multiscale parameter regionalization with
VIC-speciﬁc reﬁnement
Samaniego et al. (2010) introduced a hierarchy of spatial
scales to distinguish information across different resolu-
tion, which provides a basis for MPR implementation. Fol-
lowing this concept, we deﬁne the observational resolution
Hydrol. Earth Syst. Sci., 30, 2493–2521, 2026
https://doi.org/10.5194/hess-30-2493-2026



<a id="pdf-page-07"></a>

## PDF page 7

X. Zheng et al.: Gains from spatial parameterization and multi-gauge calibration
2499
describing land-surface characteristics as the level-0 scale
(i.e., 1 km), while modelling resolution is represented by
the level-1 scale (i.e., 6 km), reﬂecting the principal pro-
cess scale resolved by the model. As introduced before, the
MPR technique is model-independent, and its application to
the VIC model requires speciﬁc reﬁnement. Speciﬁcally, for
each VIC parameter, we identify applicable prior transfer
functions from literature and generalize them into a scale-
independent form by incorporating the g-parameters. Using
Eq. (2) as an example, we generalize it into the following
form:
Ks = 10g1x+g2y+g3
(6)
where gi constitutes a set of g-parameters to be calibrated.
For clarity and tractability, reﬁnement is applied exclusively
to several sensitive parameters (Gou et al., 2020), while the
coefﬁcients in the transfer functions of all other parameters
are retained at their prior values (Mizukami et al., 2017), thus
mitigating the issues arising from the curse of dimensional-
ity. Table 2 summarizes the VIC-speciﬁc reﬁnement of MPR.
It is worth noting that VIC supports two equivalent base-
ﬂow parameterizations. Following Mizukami et al. (2017),
we adopt the Nijssen formulation (i.e., D1, D2 and D3) to
avoid the parameter interactions present in the original Arno
formulation (Eq. 5). Namely, calibration of D1, D2 and D3
is equivalent to calibrating Ds, Dm and Ws, which have been
identiﬁed as sensitive parameters in previous studies (Wen et
al., 2012; Gou et al., 2021).
Besides the spatially explicit parameterization of soil
hydraulic-related parameters (b, D1, D2, and D3), two addi-
tional reﬁnements were made to parameters that exert strong
control on runoff generation and concentration. First, it is
widely recognized among the VIC users that the vertically
discretized soil depth is a key determinant of runoff gener-
ation. In the classic VIC-3L (i.e., VIC three-layer) conﬁgu-
ration, the upper two soil layers respond rapidly to precipi-
tation, generating surface ﬂow according to the Xinanjiang
formulation, whereas the bottom layer governs baseﬂow, re-
sulting in a slower runoff response (Eqs. 3 and 5). Different
soil layer thicknesses produce signiﬁcantly different runoff
responses; consequently, these thicknesses (h1, h2, and h3)
are typically treated as free parameters during calibration to
ﬁne-tune the VIC behavior (Gou et al., 2020). In addition,
the original soil dataset (i.e., SoilGrids1km) provides six soil
layers, each characterized by distinct properties (e.g., soil
texture), whereas VIC-3L adopts a three-layer soil structure.
In order to feed original soil data into the transfer function,
it is necessary to reconcile its soil-layer structure with the
VIC vertical structure. As shown in Fig. 2, a two-step mech-
anism is applied here, involving aggregation and scaling. In
the ﬁrst step, the original soil data are aggregated into a stan-
dard three-layer structure deﬁned by the layering numbers
z1 and z2, with the corresponding layer thicknesses summed
and the soil properties averaged within each standard layer.
In the second step, the original thickness (h0) is scaled by
g10 to allow ﬂexible adjustment of the ﬁnal computational
layer thickness. This mechanism is applicable to most soil-
column-based hydrological models and has been validated
in Mizukami et al. (2017). However, previous implementa-
tions used domain-wide uniform values of z1, z2, and g10,
a simpliﬁcation that diminished the representation of spatial
heterogeneity in soil layer depths and reﬂected the limited
availability of spatially grounded information on vertical soil
structure. In this study, we compare simulations using uni-
form depths with those employing subbasin-unique depths
(i.e., subbasin-speciﬁc values of z1, z2, and g10), analogous
to a semi-distributed scheme, to examine how spatially ex-
plicit parameterization alter model behavior.
Second, the reﬁnement is applied to the RVIC param-
eters, velocity (v) and diffusion (D), respectively. In pre-
vious studies, these two parameters were generally con-
sidered constant or spatially uniform free parameters to
be calibrated (Shrestha et al., 2025; YouseﬁSohi et al.,
2024). The ofﬁcial VIC documentation also recommends
a diffusivity of 800 m2 s−1 and a velocity of 1.5 m s−1
as acceptable values (https://vic.readthedocs.io/en/vic.4.2.
d/Documentation/Calibration, last access: 25 April 2026).
Nonetheless, we use the MPR technique here to enhance
the spatial representation of these two parameters by link-
ing them to topography (Fig. S2). This enhancement is then
assessed for its impact on model behavior, which is partic-
ularly relevant for applications with limited prior informa-
tion on channel routing, such as Manning’s coefﬁcients or
channel morphology. Additionally, RVIC relies on UH as the
impulse response function to convert runoff into streamﬂow,
requiring them to be predeﬁned. While various types of UH
exist, such as the dimensionless SCS UH and the Nash UH
(Roy and Thomas, 2016), the general UH (GUH) has drawn
our attention due to its analytical formulation (Guo, 2022),
with its expression presented as follows:
u(t) = dg
dt = µ
tp
x(1 + mx)−(1+1/m)
(7)
g (t) = 1 −(1 + mx)−1/m
(8)
x (t) = exp

µ
 t
tp
−1

(9)
where tp is the peak ﬂow time; m is a dimensionless recessing
coefﬁcient that is determined by the downstream water sur-
face condition; and µ is the rising coefﬁcient related to the
basin characteristics. By calibrating the three parameters, the
shape of the GUH can be freely adjusted, thereby providing
ﬂexibility in model representation when prior knowledge is
limited. The GUH also demonstrate several advantages, in-
cluding a solid theoretical and mathematical foundation (i.e.,
the solution of Chow’s linear hydrologic systems equations),
the ability to reproduce typical ﬂood responses with high ac-
curacy, and, under certain conditions, the capacity to closely
approximate traditional unit hydrographs. Based on this, we
https://doi.org/10.5194/hess-30-2493-2026
Hydrol. Earth Syst. Sci., 30, 2493–2521, 2026



<a id="pdf-page-08"></a>

## PDF page 8

2500
X. Zheng et al.: Gains from spatial parameterization and multi-gauge calibration
Table 2. VIC-speciﬁc reﬁnement of MPR, detailing the transfer functions and the sources of the corresponding formulations.
Parameter
Description
Predictors
Transfer function
Reference
b
The exponent of the variable inﬁltration
capacity curve
Standard deviation of elevation (σele)
logσele−g1
logσele+10·g2
Dumenil and Todini (1992);
Hurk and Viterbo (2003);
Balsamo et al. (2009)
D1
Linear reservoir coefﬁcient [T−1]
Saturated hydrologic conductivity (Ks);
mean slope angle (S); normalization
factor of soil moisture (Sf) set to one
Ks·S
10g3·Sf
Mizukami et al. (2017)
D2
Nonlinear reservoir coefﬁcient
[L−2 T−1]
Ks; S; Sf
Ks·S
10g4·S2
f
Mizukami et al. (2017)
D3
Soil moisture at which baseﬂow transi-
tion occurs from linear to nonlinear [L]
Field capacity (θfc); layer thickness of
the third soil layer (h3)
g5 · θfc · h3
Mizukami et al. (2017)
v
Average ﬂow velocity within each grid
[L T−1]
Accumulated upstream area (acc); S
g6 · accg7 · Sg8
Schulze et al. (2005);
Ngo-Duc et al. (2007);
Chen et al. (2019)
D
Average diffusion coefﬁcient within
each grid [L2 T−1]
Flow distance within each grid (d);
velocity
g9 · d · v
Yang et al. (2016)
∗Note: Units are Ks (mm s−1), S (%), θfc (m3 m−3), h3 (m), acc (km2), and d (m).
select it as the engine for RVIC, which acts as grid UH over
the domain.
3.3
Experiment framework for spatially explicit
parameterization and multi-gauge calibration
For this study, we design an Experiment Framework to eval-
uate the effect of Spatially explicit Parameterization and
Multi-gauge calibration, termed EF-SPM. The eight calibra-
tion cases, differing in their conﬁgurations of parameteriza-
tion and calibration objectives, are summarized in Table 3.
By grouping and comparing these cases, we can derive seven
experiments with clearly deﬁned objectives (Table 4), and
can organize them into the following four main experimental
setups. The EF-SPM experimental framework is illustrated
in Fig. 3. For clarity and ease of understanding, the terms
“distributed” and “spatially explicit” are used interchange-
ably below, unless otherwise noted.
– Experiment 1. The added value of spatially explicit pa-
rameterization.
This experiment compares the calibration process and
simulations between the fully spatially explicit (dis-
tributed) and spatial uniform parameter conﬁgurations
to identify the effects of spatially explicit parameteri-
zation on model behaviour. Here, the calibration objec-
tive was treated as the controlled condition. Cases 7 and
8 were compared under the single-gauge calibration,
while Cases 1 and 5 were compared under the multi-
gauge calibration.
– Experiment 2. The role of multi-gauge calibration.
With the parameterization scheme (Distributed vs. Uni-
form) as a controlled variable, this experiment assesses
the advantage of multi-gauge calibration for parameter
identiﬁcation and model improvement, via comparisons
between Case 5 and Case 8 (distributed) and between
Case 1 and Case 7 (uniform). Note that Exp. 1 and 2
are orthogonally designed to decouple the independent
and interactive effects of spatial complexity and cali-
bration strategy, which thus ensures a distinct and non-
redundant comparison within a rigorous 2 × 2 frame-
work and thereby facilitates our exploration of the po-
tential cross-beneﬁts between these two methodological
dimensions.
– Experiment 3. Beneﬁt of the additional MPR reﬁne-
ments.
As outlined in the previous section, additional reﬁne-
ments were applied to the soil layer depths and RVIC
parameters to enhance their spatial representativeness.
This experiment evaluates the impact of this reﬁnement
strategy on model behaviour. Under controlled condi-
tions, the contrast between Case 4 and Case 5 isolates
the effect of spatially explicit soil layer depths (specif-
ically, values assigned per the sub-basin delineation in
Fig. 1c), while the progression from Case 3 to Case 2 to
Case 4 quantiﬁes the impact of progressively increased
RVIC complexity.
– Experiment 4. Performance Evolution from Baseline to
Full-Complexity setup.
Finally, the joint effects of these conﬁgurations are eval-
uated by comparing the simplest conﬁguration (Case 6)
against the most complex one (Case 5).
As detailed in Table 5, the parameter count for the fully
distributed parameterization is over double that of the
Hydrol. Earth Syst. Sci., 30, 2493–2521, 2026
https://doi.org/10.5194/hess-30-2493-2026



<a id="pdf-page-09"></a>

## PDF page 9

X. Zheng et al.: Gains from spatial parameterization and multi-gauge calibration
2501
Figure 2. Schematic of the two-step mechanism for reconciling soil data with VIC three-layer (VIC-3L) vertical structure. In the aggregation
step, the original soil layers are merged into three VIC soil layers based on the layering numbers z1 and z2. The scaling step then applies a
scaling factor (g10) to the original total thickness (ho) to obtain the model-prepared layer thicknesses h1, h2, and h3.
fully uniform one. We anticipate that reﬁning spatial
representation of parameters will enhance model per-
formance, yet also compromise parameter identiﬁabil-
ity. Whether this can be paired with better calibration to
enhance model realism is the key question we seek to
answer. The parameters to be calibrated in the EF-SPM
experimental framework, along with their descriptions
and feasible ranges, are summarized in Table 6.
3.4
Optimization algorithms and evaluation metrics
Different algorithms were employed for single-objective and
multi-objective calibration. For the former, we used the Co-
variance Matrix Adaptation Evolution Strategy (CMA-ES;
Hansen and Ostermeier, 2001), a global, single-objective
optimizer based on a generate-and-update paradigm that
has demonstrated robust performance in hydrological model
calibration (Knoben et al., 2020; Aerts et al., 2024). For
multi-objective calibration, we likewise adopted an evolu-
tion strategy, the Non-dominated Sorting Genetic Algorithm
II (NSGA-II), to ensure a fair comparison by minimizing al-
gorithmic bias. We implemented all optimization algorithms
with the DEAP Python package (De Rainville et al., 2012;
Fortin et al., 2012). In addition, both optimizers were con-
ﬁgured with an identical population size of 20 and shared the
same objective function: the modiﬁed Kling-Gupta efﬁciency
(KGE) of the streamﬂow, with the only difference being the
number of gauges considered in each case, as given below
(Aerts et al., 2022):
KGE = 1 −
s
(r −1)2 +
µsim
µobs
−1
2
+
σsim/µsim
σobs/µobs
−1
2
(10)
where r is the linear correlation coefﬁcient between ob-
served (obs) and simulated ﬂow (sim), while σand µ de-
note their respective stand deviations and means. The three
terms in Eq. (10) represent, respectively, the correlation
between observations and simulations (r), the bias in the
mean (β), and the bias in the variability (γ ). For both the
KGE and its individual components, a value closer to 1 de-
notes better model performance, with 1 representing perfect
agreement. Under the two optimization algorithms, CMA-
ES optimizes the KGE at the basin outlet (Shiquan) as the
single-objective function (KGEQ5), whereas NSGA-II per-
forms multi-objective optimization in the multi-dimensional
Pareto space, considering the KGE of streamﬂow at the ﬁve
subbasin gauges as separate objectives (KGEQ1, KGEQ2,
KGEQ3, KGEQ4, KGEQ5).
To further support a comprehensive evaluation, we addi-
tionally considered several signature metrics, as highlighted
in the diagnostic evaluation framework (Gupta et al., 2008).
Unlike aggregated performance metrics, hydrologic signa-
tures offer a quantitative measure of speciﬁc hydrograph
properties or behavior (e.g., total volume, ﬂow peaks, and
recession limbs). This allows for a more reﬁned character-
ization of the temporal dynamics inherent in hydrography
and helps pinpoint speciﬁc discrepancies in simulated ﬂow
https://doi.org/10.5194/hess-30-2493-2026
Hydrol. Earth Syst. Sci., 30, 2493–2521, 2026



<a id="pdf-page-10"></a>

## PDF page 10

2502
X. Zheng et al.: Gains from spatial parameterization and multi-gauge calibration
Table 3. Overview of the calibration cases with different conﬁgurations.
No.
VIC parameters
Soil layer depths
RVIC parameters
Calibration objective
Case 1
Uniform
Uniform
Uniform
Multi-gauge
Case 2
Distributed
Uniform
Uniform
Multi-gauge
Case 3
Distributed
Uniform
Fixed constant
Multi-gauge
Case 4
Distributed
Uniform
Distributed
Multi-gauge
Case 5
Distributed
Distributed
Distributed
Multi-gauge
Case 6
Uniform
Uniform
Fixed constant
Single-gauge
Case 7
Uniform
Uniform
Uniform
Single-gauge
Case 8
Distributed
Distributed
Distributed
Single-gauge
Table 4. Summary of experiments within the EF-SPM framework, showing the cases considered, the conﬁgurations compared, and their
purposes.
Experiment
Cases
Deﬁned purpose
Alias
Exp. 1-1
Case 1 and Case 5
Uniform vs. fully distributed parameterization
(under multi-gauge calibration)
UD-MG
Exp. 1-2
Case 7 and Case 8
Uniform vs. fully distributed parameterization
(under single-gauge calibration)
UD-SG
Exp. 2-1
Case 5 and Case 8
Multi-gauge vs. single-gauge calibration (under
distributed parameterization)
MS-DP
Exp. 2-2
Case 1 and Case 7
Multi-gauge vs. single-gauge calibration (under
uniform parameterization)
MS-UP
Exp. 3-1
Case 4 and Case 5
Uniform vs. spatially explicit soil layer depths
parameterization (under multi-gauge calibra-
tion)
UD-MG: Depth
Exp. 3-2
Case 3, Case 2 and Case 4
Fixed vs. uniform vs. distributed RVIC param-
eterization (under multi-gauge calibration)
FUD-MG: RVIC
Exp. 4
Case 6 and Case 5
Simplest baseline setup vs. Full-Complexity
setup
Baseline-Complex
∗Alias abbreviation: UD = uniform vs. distributed parameterization; MS = multi-gauge vs. single-gauge calibration; FUD = ﬁxed vs. uniform vs.
distributed parameterization; MG = multi-gauge calibration; SG = single-gauge calibration; DP = distributed parameterization; Depth = soil layer
depths; RVIC = RVIC-speciﬁc parameterization; Baseline-Complex = Simplest baseline setup vs. Full-Complexity setup.
patterns. Following Yilmaz et al. (2008) and Casper et al.
(2012), a suite of ﬂow duration curve (FDC)-based bias met-
rics was adopted. Speciﬁcally, %PBias was used to charac-
terize overall water volume differences; %BiasFHV quanti-
ﬁes discrepancies in the high-ﬂow segment; %BiasFLV rep-
resents differences in the low-ﬂow segment; %BiasFMS de-
scribes deviations in the slope of the middle segment; and
%BiasFMM measures the percentage differences in mid-
range ﬂow levels. The corresponding formulations are given
below:
%PBias =
PN
i=1(Qi
sim −Qi
obs)
Pn
i=1Qi
obs
× 100%
(11)
%BiasFHV =
PH
h=1(Qh
sim −Qh
obs)
PH
h=1Qh
obs
× 100%
(12)
%BiasFLV =
PL
l=1
h
log

Ql
sim

−log

Qmin
sim
i
−PL
l=1
h
log

Ql
obs

−log

Qmin
obs
i
PL
l=1
h
log

Ql
obs

−log

Qmin
obs
i × 100%
(13)
%BiasFMS =

log
 Qm1
sim

−log
 Qm2
sim

−

log
 Qm1
obs

−log
 Qm2
obs


log
 Qm1
obs

−log
 Qm2
obs
 × 100%
(14)
%BiasFMM = Median(Qsim) −Median(Qobs)
Median(Qobs)
× 100%
(15)
where Q denotes the streamﬂow; i = 1, 2, ... , N, h = 1, 2,
... , H, and l = 1, 2, ... , L are the indices of ﬂow value in
the full record, the high-ﬂow segment (exceedance probabil-
ities of 0–0.02 for %BiasFHV2 and 0–0.01 for %BiasFHV1),
and low-ﬂow segment (deﬁned as 0.7–1.0) of the ﬂow dura-
tion curve, respectively. The middle-ﬂow segment is bounded
Hydrol. Earth Syst. Sci., 30, 2493–2521, 2026
https://doi.org/10.5194/hess-30-2493-2026



<a id="pdf-page-11"></a>

## PDF page 11

X. Zheng et al.: Gains from spatial parameterization and multi-gauge calibration
2503
Table 5. Total number of parameters for the uniform and distributed parameterization.
Spatial type
VIC parameters
Soil layer depths
RVIC parameters
Total number
of parameters
Uniform
b, D1, D2, D3
z1, z2, g10
tp, m, µ, v, D
12
Distributed
g1,g2,g3,g4,g5
z1, z2, g10 (each sub-basin)
tp, m, µ, g6, g7, g8, g9
27
∗Note: A total of ﬁve sub-basins are employed in this study.
Table 6. Description and feasible ranges of the free parameters subject to calibration.
Category
Parameters
Unit
Related parameters and description
Feasible range
Lower
Upper
VIC parameters
g1,g2
–
g-parameters for Variable inﬁltration curve pa-
rameter (Distributed)
−2.0,
0.8
1.0, 1.2
b
–
Variable inﬁltration curve parameter (Uniform)
0.001
0.5
g3
–
g-parameter for D1 (Distributed)
1.75
3.5
g4
–
g-parameter for D2 (Distributed)
1.75
3.5
g5
–
g-parameter for D3 (Distributed)
0.001
2.0
D1
–
Linear reservoir coefﬁcient (Uniform)
0.001
1.0
D2
–
Nonlinear reservoir coefﬁcient (Uniform)
0.001
1.0
D3
–
Percentile of the bottom soil layer thickness
(Uniform)
0.001
1.0
Soil layer depths
g10
–
Scaling factor of total depth
0.1
4.0
z1, z2
–
The layering number of the top two soil layers
in the SoilGrids 6-layer soil proﬁle
1, 3
2, 5
RVIC parameters
tp
[h]
Time of peak occurrence
1.0
24.0
µ
[h−1]
Rising coefﬁcient
2.0
10.0
m
–
Recessing coefﬁcient
0.5
6.0
g6, g7, g8
–
g-parameters for ﬂow velocity (Distributed)
0.01, 0.1, 0.2
0.5, 0.3, 0.4
g9
–
g-parameter for ﬂow diffusivity (Distributed)
0.01
0.5
v
[m s−1]
Flow velocity (Uniform)
0.01
3.0
D
[m2 s−1]
Flow diffusivity (Uniform)
10.0
4000.0
by two thresholds, m1 and m2, corresponding to exceedance
probabilities of 0.2 and 0.7, respectively. Note that the orig-
inal deﬁnitions were slightly modiﬁed here to ensure con-
sistent sign conventions across all metrics, where negative
values indicate an underestimation by the simulations.
The full period from 2003 to 2018 was allocated for
warm-up (2003–2004), calibration (2005–2014), and vali-
dation (2015–2018) in a 1 : 5 : 2 ratio. To ensure computa-
tional efﬁciency while maintaining calibration performance,
we conducted 40 calibration trials for each case (amount-
ing to 40 trials × 20 individuals = 800 model runs in to-
tal), a number we found sufﬁcient to ensure convergence
based on our preliminary tests. All cases implemented in this
study were deployed using the Easy VIC Build (EVB) open-
source Python framework developed by our team (https:
//github.com/XudongZhengSteven/easy_vic_build, last ac-
cess: 25 April 2026), which was designed to streamline the
deployment process of the VIC model.
4
Results and discussion
4.1
Comparative overview of model performance
In this section, we ﬁrst present an overview of the KGE-
based streamﬂow simulation performance across all cases
within the EF-SPM. To mitigate calibration uncertainty, the
ensemble-mean KGE derived from the ﬁve optimal solution
sets is reported, synthesizing results from multiple calibra-
tion trials (Table 7). As shown, Case 5 and 4 account for the
ﬁrst- and second-best performances in nearly all cases, for
both calibration and validation. This behavior is in line with
expectations, given that these cases involve a more explicit
representation of spatial parameters and tighter calibration
constraints. A comparable pattern of enhancement emerges
when transitioning from simpler to more complex conﬁgura-
tions (e.g., Case 6 to Case 8, and Cases 1–3 to Cases 4–5).
Notably, the most substantial performance gain was observed
when moving from the simplest (Case 6) to the most complex
https://doi.org/10.5194/hess-30-2493-2026
Hydrol. Earth Syst. Sci., 30, 2493–2521, 2026



<a id="pdf-page-12"></a>

## PDF page 12

2504
X. Zheng et al.: Gains from spatial parameterization and multi-gauge calibration
Figure 3. Schematic illustration of the Experiment Framework to evaluate the effect of Spatially explicit Parameterization and Multi-gauge
calibration (EF-SPM).
conﬁguration (Case 5), as anticipated in Exp. 4 (Baseline-
Complex). In addition, a spatial dimension to performance
differences was also observed, where upstream headwater
sub-basins (e.g., Hanzhong and Youshui) consistently under-
performed relative to downstream locations.
To further examine the statistical signiﬁcance of perfor-
mance differences across various cases, we conducted pair-
wise t-tests on the KGE at the Shiquan station (basin out-
let), as shown in Table S1. It is evident that, at a signiﬁcance
level of 0.05, Case 4 performs signiﬁcantly better than all
other cases, while Case 8 performs signiﬁcantly worse than
all other cases. Moreover, the patterns identiﬁed in the pre-
vious analysis are further conﬁrmed by this signiﬁcance test,
with the more complex conﬁgurations generally outperform-
ing the simpler ones. It is worth noting that this comparison
is conducted under a single-objective context, as Cases 6–
8 only consider streamﬂow at the basin outlet as objective
functions.
The initial analyses are encouraging, demonstrating that
improvements in spatial parameter explicitness and multi-
gauge calibration consistently lead to better streamﬂow re-
production. In particular, the overall simulation performance
is satisfactory at the basin outlet (Shiquan station), with cal-
ibration KGE exceeding 0.76 across all cases and valida-
tion KGE values remaining above 0.67. The results presented
here establish the context for analyzing the speciﬁc effects of
these conﬁguration.
4.2
Spatially explicit parameterization: impact and
trade-off analysis
The reﬁnement of spatial representation involves three pa-
rameter groups: VIC parameters, soil layer depths, and RVIC
parameters. To maintain analytical clarity, this section fo-
cuses solely on evaluating their combined effect on simu-
lation in Exp. 1 (Case 1 vs. Case 5 [UD-MG] and Case 7
vs. Case 8 [UD-SG]), leaving the analysis of their individual
effects from Exp. 3 to a subsequent section. Note that, for
robustness, all results herein represent the ensemble values
of the top ﬁve optimal solutions, consistent with the previous
section.
4.2.1
Hydrograph simulation
We ﬁrst sought to determine whether enhanced spatial pa-
rameterization alters the behavior of the hydrograph – i.e.,
the integrated hydrological response. A comparison of the
Hydrol. Earth Syst. Sci., 30, 2493–2521, 2026
https://doi.org/10.5194/hess-30-2493-2026



<a id="pdf-page-13"></a>

## PDF page 13

X. Zheng et al.: Gains from spatial parameterization and multi-gauge calibration
2505
Table 7. Overview of ensemble mean performance metrics (KGE) for all calibration cases. Best values are highlighted in bold, with second-
best values underlined.
No.
Calibration period (2005–2014)
Validation period (2015–2018)
Hanzhong
Yangxian
Youshui
Lianghekou
Shiquan
Hanzhong
Yangxian
Youshui
Lianghekou
Shiquan
Case 1
0.410
0.630
0.487
0.653
0.763
0.504
0.604
0.370
0.614
0.686
Case 2
0.414
0.634
0.482
0.644
0.762
0.508
0.605
0.362
0.595
0.681
Case 3
0.423
0.638
0.492
0.653
0.760
0.518
0.605
0.379
0.608
0.678
Case 4
0.418
0.657
0.533
0.715
0.787
0.521
0.637
0.446
0.730
0.689
Case 5
0.415
0.656
0.518
0.716
0.784
0.523
0.640
0.443
0.745
0.690
Case 6
0.406
0.632
0.476
0.641
0.763
0.501
0.607
0.352
0.593
0.679
Case 7
0.405
0.630
0.476
0.641
0.763
0.500
0.606
0.353
0.595
0.683
Case 8
0.377
0.621
0.499
0.661
0.769
0.456
0.596
0.408
0.658
0.685
overall simulation patterns for the four cases in Exp. 1 at
the Shiquan station during the validation period, presented in
the observed-simulated streamﬂow space in Fig. 4, indicates
a consistent systematic underestimation bias across all con-
ﬁgurations. Among these, the cases representing distributed
parameterization (Cases 5 and 8, shown in blue) visibly out-
perform those with uniform parameterization (shown in red),
as demonstrated by their closer alignment with the 1 : 1 line.
In terms of calibration strategy, the multi-gauge calibration
appears to be superior. This is exempliﬁed by Case 5, which
yields a regression slope of 0.74 – the highest among all cases
and closest to the ideal value of 1.
Next, we evaluated the simulation discrepancies across
different hydrological conditions based on the FDCs (Ma et
al., 2024), as presented in Fig. 5. A clear pattern is that, for
the shared target station (Shiquan), FDCs align more closely
under the same parameterization (i.e., Case 1 with Case 7,
and Case 5 with Case 8), suggesting that parameterization
exerts a greater inﬂuence on the simulation pattern than cal-
ibration conﬁguration. In general, spatially explicit parame-
terization (Cases 5 and 8) offer improved simulation of the
high-ﬂow segment, yielding higher peak values (as shown
in the box-and-scatter representation Fig. 5); however, this
comes at the expense of accurately capturing extreme low
ﬂows, namely, an overestimation of baseﬂow. This behaviour
is also evident in the scatter comparison on a logarithmic
scale (Fig. S3).
The signature metrics in Tables 8 and 9 provide quanti-
tative support for the above behaviour at the Shiquan sta-
tion: the shift from uniform to spatially explicit parame-
terization enhances %BiasFHV2 by 5 % and 7 % (absolute
change), and improves %BiasFHV1 even more substantially
(by 8 % and 18 %), while simultaneously worsening %Bias-
FLV by 0.6 % and 8.6 %, under both multi-gauge and single-
gauge calibration setups. Importantly, attention is drawn to
the nearly universal improvement in the mid-FDC segment
from Cases 1/7 to Cases 5/8. This consistent pattern across
all stations provides compelling evidence for the beneﬁts af-
forded by spatially explicit parameterization. Additionally,
single-gauge calibration shows a compensatory effect, where
increasing model complexity improves high-ﬂow simulation
at the target gauge but degrades performance at all other sites
(Table 9). This illustrates an under-constrained inverse prob-
lem, a limitation that is alleviated by multi-gauge calibration
and will be explored in detail in a later section.
4.2.2
Water balance simulation
We now examine the differences in simulated water balance
components at the watershed scale under the enhanced model
with spatially explicit parameterization. Here, four major
components (i.e., surface runoff, baseﬂow, evaporation, and
soil water storage change) in the VIC model are spatially
averaged over the entire watershed and aggregated over the
validation period, with soil water storage change summed in
absolute terms. This allows us to derive the relative contribu-
tions of each component, which are summarized as a nested
barchart in Fig. 6. A key ﬁnding in this synthesis is a marked
shift in runoff partitioning from Cases 1/7 to Cases 5/8, char-
acterized by a substantial decrease in baseﬂow and a con-
current, commensurate increase in surface runoff. This redis-
tribution is consistent with, and provides a process-based ex-
planation for, the previously noted improvement in high-ﬂow
simulation. It reveals the deﬁnitive inﬂuence of the spatially
explicit parameterization scheme, which affects runoff gen-
eration processes by integrating spatial soil and terrain data
into parameter estimation and provides greater ﬂexibility in
discretizing the vertical soil proﬁle.
4.2.3
Spatial pattern simulation
Having identiﬁed shifts in bulk runoff partitioning, we, as
a matter of course, proceed to examine their spatial mani-
festations. The central curiosity is the extent to which spa-
tially explicit parameterization regulates the representation
of spatial heterogeneity in hydrological processes compared
to a uniform method. This leads us to examine the differ-
ences in surface runoff and baseﬂow between the two con-
ﬁgurations, as shown in Fig. 7. Clearly, the improved spa-
https://doi.org/10.5194/hess-30-2493-2026
Hydrol. Earth Syst. Sci., 30, 2493–2521, 2026



<a id="pdf-page-14"></a>

## PDF page 14

2506
X. Zheng et al.: Gains from spatial parameterization and multi-gauge calibration
Figure 4. Scatterplots with least-squares regression lines comparing observed and simulated daily streamﬂow at the Shiquan station during
the validation period, under different case conﬁgurations. The grey dashed line represents the 1 : 1 line. Flows below 1000 m3 s−1 were
randomly thinned for clarity.
Figure 5. Comparison of observed and simulated ﬂow duration curves for different case conﬁgurations at the Shiquan station during the
validation period.
tial parameterization systematically increases surface runoff
and decreases baseﬂow across the entire modelling domain, a
result consistent with prior ﬁndings. More signiﬁcantly, this
shift exhibits a blended spatial pattern, driven by sub-basin
delineation according to soil layer depths (which enhances
modulation in mid- to upper-stream sub-basins), and modu-
lated by grid-scale variations in soil and topography (which
attenuate differences in the low-elevation valleys of the mid-
stream region). We argue that this spatially reﬁned modula-
Hydrol. Earth Syst. Sci., 30, 2493–2521, 2026
https://doi.org/10.5194/hess-30-2493-2026



<a id="pdf-page-15"></a>

## PDF page 15

X. Zheng et al.: Gains from spatial parameterization and multi-gauge calibration
2507
Table 8. Comparison of hydrologic signature metrics during the validation period under multi-gauge calibration: Case 1 versus Case 5. Bold
values indicate where Case 5 shows improved performance relative to Case 1.
Metrics
Case 1 (Uniform)
Case 5 (Distributed)
Hanzhong
Yangxian
Youshui
Lianghekou
Shiquan
Hanzhong
Yangxian
Youshui
Lianghekou
Shiquan
%PBias
−44.2
−25.6
−43.7
−8.0
−3.6
−41.4
−25.4
−45.9
−9.3
−4.8
%BiasFHV2
−47.5
−40.5
−39.2
−1.9
−11.3
−40.4
−33.8
−47.4
−12.1
4.2
%BiasFHV1
−53.5
−47.5
−44.1
−6.9
−25.5
−44.0
−38.3
−52.6
−17.3
−6.8
%BiasFLV
0.7
16.2
−60.0
−19.7
−54.8
41.1
18.5
−67.1
−14.3
−55.4
%BiasFMS
85.2
79.3
20.3
81.9
60.6
80.2
66.7
13.7
56.8
42.3
%BiasFMM
−55.4
−36.8
−75.1
−38.1
−30.6
−54.9
−35.8
−69.7
−24.1
−29.2
∗Note: %BiasFHV2 and %BiasFHV1 are deﬁned as the bias for the high-ﬂow segment at exceedance probabilities of 0.02 and 0.01, respectively.
Table 9. Comparison of hydrologic signature metrics during the validation period under single-gauge calibration: Case 7 versus Case 8. Bold
values highlight where Case 8 outperforms Case 7.
Metrics
Case 7 (Uniform)
Case 8 (Distributed)
Hanzhong
Yangxian
Youshui
Lianghekou
Shiquan
Hanzhong
Yangxian
Youshui
Lianghekou
Shiquan
%PBias
−44.2
−25.9
−43.6
−8.0
−3.7
−51.3
−29.4
−46.0
−13.0
−9.0
%BiasFHV2
−46.5
−39.9
−36.5
1.8
−10.2
−54.0
−43.3
−48.6
−17.6
−5.1
%BiasFHV1
−52.7
−46.8
−41.9
−3.3
−24.8
−59.0
−48.0
−54.0
−26.1
−16.8
%BiasFLV
18.0
37.2
−55.9
−9.6
−51.8
−37.9
−11.3
−69.6
−13.3
−60.4
%BiasFMS
106.4
92.5
31.0
95.1
74.6
57.7
64.0
17.9
61.9
46.7
%BiasFMM
−59.6
−42.1
−78.9
−47.9
−32.5
−55.9
−39.2
−72.4
−29.9
−33.3
tion of runoff generation is beneﬁcial, at least for simulating
medium to high ﬂows, supported by the preceding analysis.
To conclude, the spatially explicit parameterization ex-
erts a pronounced inﬂuence on hydrological simulations,
as reﬂected in outlet hydrographs, runoff partitioning, and
spatial distributions. This enhancement signiﬁcantly beneﬁts
medium-to-high ﬂow simulations but compromises extreme
low-ﬂow accuracy. Under single-gauge calibration, the po-
tential risk of parameter under-constraint increases, which
can in turn lead to degradation in runoff simulations for non-
target sub-basins, highlighting the nuanced trade-offs be-
tween model complexity and overall ﬁdelity. The following
section assesses whether spatially explicit parameterization
exacerbates equiﬁnality.
4.3
Revealed perspectives from multi-gauge calibration
This section delves into the parameter identiﬁability and cal-
ibration process to determine, via a comparative analysis
(Exp. 2-1 [MS-DP]: Case 5 vs. Case 8, Exp. 2-2 [MS-UP]:
Case 1 vs. Case 7), whether multi-gauge calibration confers
a distinct advantage over its single-site counterpart and to
investigate any cross-effect with the spatially explicit param-
eterization.
4.3.1
Identiﬁability of parameters
The inverse problem of hydrological model calibration is
often ill-posed due to insufﬁcient constraints. The under-
constrained condition gives rise to equiﬁnality, where dis-
tinct parameter sets yield nearly identical model responses,
thereby complicating the identiﬁcation of an optimal param-
eter set. A particularly concerning consequence of this equi-
ﬁnality is the problem of “right answers for all of the wrong
reasons”. This issue has prompted extensive discussion on
parameter identiﬁability within the hydrological community
(Kittel et al., 2018; Aerts et al., 2024; Talbot et al., 2025).
Parameter identiﬁability, simply put, refers to the ease
of isolating an optimal parameter set within the parameter
space. By examining the relative positions of the optimal pa-
rameters and the sampled candidate solutions across the en-
tire calibration process within the parameter space, we can
investigate how identiﬁability is shaped by model complex-
ity (i.e., spatial conﬁguration of parameters) and by the for-
mulation of the inverse problem (i.e., the calibration setup).
Our comparative analysis reveals that, in contrast to Case 7
(Fig. 8), Case 1 exhibits a more concentrated kernel density
distribution, with its optimal parameters consistently located
near the region of highest frequency (Fig. 9). A similar ﬁnd-
ing is also observed when comparing Case 8 to Case 5, as
detailed in Figs. S4 and S5 of the Supplement. Therefore, we
can reasonably conclude that multi-gauge calibration yields
better-constrained solutions, leading to a signiﬁcant enhance-
ment in model parameter identiﬁability. From a theoreti-
cal perspective, this pattern arises from the use of globally
shared free parameters (e.g., the b parameter under uniform
settings and the g parameter in the MPR scheme), whose spa-
https://doi.org/10.5194/hess-30-2493-2026
Hydrol. Earth Syst. Sci., 30, 2493–2521, 2026



<a id="pdf-page-16"></a>

## PDF page 16

2508
X. Zheng et al.: Gains from spatial parameterization and multi-gauge calibration
Figure 6. Relative contributions of four major water balance components for different case conﬁgurations during the validation period.
Figure 7. Spatial distribution of differences in (a, b) surface runoff and (c, d) baseﬂow volumes between the two parameterization schemes
over the validation period. Differences are calculated as spatially explicit minus uniform parameterization.
Hydrol. Earth Syst. Sci., 30, 2493–2521, 2026
https://doi.org/10.5194/hess-30-2493-2026



<a id="pdf-page-17"></a>

## PDF page 17

X. Zheng et al.: Gains from spatial parameterization and multi-gauge calibration
2509
tial compensation effects are mitigated through multi-gauge
calibration (Liu et al., 2012). Furthermore, a comparison of
Figs. 9 and S5 indicates a weakening in the clustering of
background contours for Case 5. This weakening suggests
that the spatially explicit parameterization, while enhancing
spatial representational capacity, also expands the parameter
set, reduces parameter identiﬁability, and consequently exac-
erbate model equiﬁnality.
4.3.2
Transferability of parameters
Multi-gauge calibration enhances parameter identiﬁability
and mitigates equiﬁnality by imposing joint constraints on
shared parameters. This mechanism is rooted in the intrin-
sic hydrological connectivity among sub-basins within a
closed water balance system. Physically, the hydrograph at
a downstream gauge integrates contributions from multiple
upstream sub-basins; conversely. upstream streamﬂow dy-
namics can be constrained – albeit implicitly – by down-
stream observations through the routing process. Within this
context, a challenge closely aligned with Prediction in Un-
gauged Basins (PUB) is parameter transferability. A critical
question arises: when upstream observations are unavailable,
can downstream gauges provide sufﬁciently informative con-
straints to facilitate the effective transfer of parameters to un-
gauged upstream sub-basins?
To answer this question, we established an experimental
setup based on Case 4 (Table 3). Speciﬁcally, VIC and RVIC
parameters were parameterized in a spatially explicit manner,
while soil-layer depth parameters were maintained as spa-
tially uniform, as only shared parameters across sub-basins
are amenable to transfer. The calibration employed a leave-
one-out multi-gauge strategy, optimizing streamﬂow KGE
across four gauges while holding out the single upstream
gauge for independent validation. To guarantee the robust-
ness of our ﬁndings, parameter transferability was evaluated
individually for the Hanzhong and Lianghekou sub-basins
(Fig. 1).
Table 10 presents a comparison of ensemble mean KGE
values for each sub-basin, contrasting the baseline Case 4
calibration with the transfer-based simulations using the ﬁve
best-performing parameter sets. It is evident that, despite
the absence of local upstream streamﬂow observations, the
runoff simulation performance for the transfer targets ex-
hibits only a marginal degradation compared to the baseline,
remaining well within an acceptable range. This is further
illustrated in Fig. S6, where the simulated hydrograph un-
der the transfer scenario closely mirrors the Case 4 baseline
– a consistency that becomes even more pronounced at the
monthly time scale (Fig. S7). These results lead to the in-
ference that, at least under the current model conﬁguration,
downstream gauges can provide sufﬁciently informative con-
straints to facilitate reliable runoff simulations in ungauged
upstream sub-basins. This inference is further corroborated
by the simulation results at the Lianghekou gauge, as shown
in Figs. S8 and S9.
As a supplementary analysis, a paired t-test was conducted
to compare the simulation performance at the Shiquan outlet
between the Case 4 baseline and the transfer scenario, using
the top 40 ranked optimization results (similar to the proce-
dure in Table S2). The results reveal no statistically signiﬁ-
cant difference (t-statistics of 0.454 and 0.487, respectively),
indicating that the current information deﬁciency in upstream
sub-basins does not exert a signiﬁcant impact on the simula-
tions at the basin outlet. Overall, the aforementioned ﬁndings
highlight the inherent advantages of multi-gauge calibration
in nested basins for reducing information-gap-induced uncer-
tainties. Furthermore, one can envision that as local observa-
tions are sequentially removed from the calibration process,
the global simulation accuracy may deteriorate, potentially
reaching a tipping point where the absence of a particular
gauge exerts a disproportionate impact. Such a gauge would
be deemed more informative in providing critical constraints
for regional hydrologic modelling. A systematic investiga-
tion into this phenomenon would provide valuable insights
for regional hydrologic simulation and monitoring network
design, ensuring that resources are prioritized for the most
strategically signiﬁcant locations (Nasta et al., 2025). While
such an exploration is beyond the scope of the present study,
it remains a compelling direction for future research.
4.3.3
Cross-beneﬁts of multi-gauge calibration and
spatially explicit parameterization
Following the demonstrated advantages of multi-gauge cal-
ibration, we now turn to a pivotal follow-up question: what
cross-beneﬁts does spatially explicit parameterization con-
fer, aside from its potential drawback of reduced identiﬁa-
bility? Addressing this is crucial for explaining the perfor-
mance advantage of Case 5 over Case 1 (Table 7), despite
the fact that they share the same calibration conﬁguration
and that Case 5 appears to pose greater calibration challenges
(Fig. S5). Note that, from an experimental design perspec-
tive, we have grouped this section into Exp. 1-1 (UD-MG)
for the sake of simpliﬁed categorization.
To answer the above question, we visualize the objective
space for Cases 1 and 5 using multi-objective scatter plot
matrices, as shown in Figs. 10 and 11. Interestingly, un-
der the uniform parameter conﬁguration (Case 1), the objec-
tives exhibit pronounced trade-offs, manifested by continu-
ous and convex arc-shaped Pareto fronts formed by the point
clouds. In particular, gains in streamﬂow performance at Shi-
quan station degraded simulations at other sites (last row of
Fig. 10). This phenomenon is consistent with our earlier ﬁnd-
ing of a compensatory effect under single-gauge calibration
(Table 9), an outcome that is clearly detrimental to model re-
alism. In contrast, when shifting to the spatially explicit pa-
rameterization in Case 5, the trade-off relationships were re-
markably alleviated, accompanied by a broader dispersion of
https://doi.org/10.5194/hess-30-2493-2026
Hydrol. Earth Syst. Sci., 30, 2493–2521, 2026



<a id="pdf-page-18"></a>

## PDF page 18

2510
X. Zheng et al.: Gains from spatial parameterization and multi-gauge calibration
Figure 8. Post-calibration parameter distributions for Case 7. The optimal parameters are shown as red dots and lines. The background
contours represent the standardized kernel density estimate derived from all candidate solutions, where yellow shading corresponds to high
probability density regions. The histograms along the diagonal represent the marginal distribution of each individual parameter.
Table 10. Comparison of ensemble mean KGE between the baseline Case 4 calibration and the leave-one-out transfer simulations.
No.
Calibration period (2005–2014)
Validation period (2015–2018)
Hanzhong
Yangxian
Youshui
Lianghekou
Shiquan
Hanzhong
Yangxian
Youshui
Lianghekou
Shiquan
Case 4
0.418
0.657
0.533
0.715
0.787
0.521
0.637
0.446
0.730
0.689
Hanzhong
0.418
0.649
0.521
0.698
0.787
0.516
0.628
0.440
0.709
0.699
Lianghekou
0.415
0.646
0.525
0.700
0.787
0.520
0.622
0.430
0.694
0.695
Hydrol. Earth Syst. Sci., 30, 2493–2521, 2026
https://doi.org/10.5194/hess-30-2493-2026



<a id="pdf-page-19"></a>

## PDF page 19

X. Zheng et al.: Gains from spatial parameterization and multi-gauge calibration
2511
Figure 9. Post-calibration parameter distributions for Case 1, following the same visualization conventions as Fig. 8. While the overall
structure is similar, Case 1 exhibits more concentrated posterior distributions and different optimal values.
solutions in the objective space (Fig. 11), which can be inter-
preted as indicative of a more exhaustive calibration search
that helps avoid entrapment in local optima.
Taken together, cross-beneﬁt from spatially explicit pa-
rameterization combined with multi-gauge calibration are
witnessed. This synergy indicates that enhancing spatial rep-
resentation and imposing stronger constraints are mutually
reinforcing. Improvements in either aspect alone exhibit
clear limitations. For example, enhancing spatial represen-
tation without sufﬁcient constraints can severely degrade pa-
rameter identiﬁability (as in Case 8). This provides a ratio-
nale for why, as hydrological models evolve from lumped
to increasingly complex distributed formulations, parame-
ter equiﬁnality has gained growing attention (Wambura et
al., 2018). Against this backdrop, multi-objective calibra-
tion is gradually emerging as a standard paradigm within the
contemporary hydrological community. Conversely, relying
solely on increased constraints while lacking adequate rep-
resentation may intensify undesirable trade-offs among ob-
jectives (as in Case 1). This phenomenon is also reﬂected
in prior literature, where studies have found that incorpo-
rating variables such as evaporation, soil moisture, or to-
tal water storage alongside streamﬂow in model calibration
can degrade streamﬂow simulation performance – a typi-
cal trade-off that highlights potential structural limitations
of model (Széles et al., 2020; Mei et al., 2023; Talbot et
al., 2025). While existing work has largely been diagnostic
in identifying this limitation, our study adopts a compara-
https://doi.org/10.5194/hess-30-2493-2026
Hydrol. Earth Syst. Sci., 30, 2493–2521, 2026



<a id="pdf-page-20"></a>

## PDF page 20

2512
X. Zheng et al.: Gains from spatial parameterization and multi-gauge calibration
tive framework (EF-SPM) to more explicitly reveal the con-
ditions and mechanisms underlying the trade-off and cross-
beneﬁt. Building on this, we contend that the next phase of
model development will undoubtedly involve deeper integra-
tion with data and an increased emphasis on realism. This
requires parallel advancements in both model representation
and observational constraints, culminating in a robust frame-
work for Model-Data Infusion.
4.4
Individual effects from additional MPR
reﬁnements
For completeness, this section investigates the individual ef-
fects of additional MPR reﬁnements (the focus of Exp. 3) on
hydrological simulations through speciﬁc case comparisons,
considering two aspects respectively: soil layer depths (Exp.
3-1 [UD-MG: Depth]: Case 4 vs. Case 5) and the RVIC pa-
rameter (Exp. 3-2 [FUD-MG: RVIC]: Case 2 vs. Case 3 vs.
Case 4). To ensure consistency between parameters and sim-
ulations, the top-ranked solution is adopted for analysis here
rather than the ensemble values.
4.4.1
Spatial discretization of soil layer depths at
sub-basin level
The spatial characterization of soil depth in the MPR-VIC
modelling framework was reﬁned via a sub-basin discretiza-
tion scheme, with independent parameter sets (i.e., z1, z2,
g10) allocated to each sub-basin. From Table 7, Case 4 shows
a slight advantage in the calibration period and Case 5 in the
validation period, although the distinction is minimal. It is
argued that the aggregated metrics encapsulate not only the
effect of soil layer depths but also the inﬂuence of the jointly
calibrated RVIC parameters (i.e., routing process). To dis-
entangle these effects, analysis is focused on the contrasting
runoff generation process between the two cases.
According to Fig. S10, Case 5 produces lower spatially
averaged soil moisture throughout the year in the upper and
middle layers compared to the Case 4, with only minor differ-
ences in runoff-related components at the basin scale. How-
ever, the heterogeneity in runoff generation resulting from
the parameterization of soil layer depths is clearly evident in
space. As can be observed in Fig. 12 (which shows the dif-
ferences for Case 5 vs. Case 4), the middle-upper sub-basins
(Hanzhong, Yangxian) experience a signiﬁcant increase in
surface runoff alongside a decrease in baseﬂow, whereas the
downstream sub-basins (Youshui, Lianghekou, Shiquan) dis-
play the reverse change. This can be intuitively explained
by the discrepancies in vertical discretization. In the two up-
per sub-basins, Case 5 maintains the same vertical layering
depths (z1, z2) as Case 4 but applies a signiﬁcantly reduced
scaling factor (g10), resulting in thinner soil layers (Table 11).
This reduction promotes greater surface runoff and dimin-
ished baseﬂow, a direct impact of soil thickness on hydro-
logical simulation that has been demonstrated in several pre-
vious studies (Gou et al., 2020; Yeste et al., 2024). As a re-
sult, the simulated mean streamﬂow at the two upstream sta-
tions showed distinct improvement, with the β component
of the KGE increasing from 0.447 and 0.704 to 0.463 and
0.705, respectively. For the Youshui sub-basin, the substan-
tially increase in scaling factor reduced both surface runoff
and baseﬂow, owing to the enhanced storage capacity of the
deepened third layer. The behaviour of the downstream sta-
tions differs most signiﬁcantly between Case 5 and Case 4.
Although the total soil thickness is reduced in Case 5, the
change in z2 reallocates the depth distribution, yielding a rel-
atively thicker middle layer (d2) and a thinner third layer (d3).
Consequently, surface runoff decreases whereas baseﬂow in-
creases, which contributes to an improved overall correlation
(γ ) in the streamﬂow time series (Table 11).
Several limitations of the current analysis should be noted.
First, the differences in vertical soil layering affect not only
the layer thicknesses but also the aggregated soil proper-
ties (Fig. 2). This, in turn, leads to variations in parameters
such as D1, D2, and D3, as these parameters depend on the
layer-speciﬁc soil hydraulic properties (e.g., Ks). Neverthe-
less, these secondary effects are not analysed further through
controlled variable comparisons, owing to their intricately
coupled nature. Second, the calibrated results for Case 5 are
not considered the deﬁnitive optimum, as the calibration was
limited to only 40 trials due to available computational re-
sources. Further optimization may yield more distinct ver-
tical layering conﬁgurations, which we reserve for future in-
vestigation. Finally, we avoid basing the superiority of Case 4
or Case 5 exclusively on outlet ﬂow performance. Such a sin-
gle metric is inadequate because it masks not only the equi-
ﬁnality inherent in the joint calibration of VIC parameters,
but also the complex interdependencies within the river net-
work – where improvements in upstream simulations may
compromise downstream accuracy. Nevertheless, the analy-
sis above provides a clear indication that Case 5 exhibits im-
proved spatial representativeness and ﬂexibility compared to
Case 4 at the sub-basin scale. In the absence of strong prior
knowledge, discretization of soil layer depths at the grid-cell
scale is nearly infeasible. A more pragmatic path forward,
however, would be to cluster grid cells based on salient land-
scape attributes (e.g., elevation), an approach which we in-
tend to explore in future work.
A further point that merits discussion is that current spa-
tial parameter estimation methods (e.g., MPR) rely heavily
on soil information. This reliance arises because many dis-
tributed hydrological models follow the FH69 blueprint and
adopt a bottom-up modelling paradigm in which the Darcy-
Richards equations are embedded in the representation of
runoff-generation processes, thereby providing the basis for
estimating model parameters from soil information (Freeze
and Harlan, 1969). However, such a widely adopted prac-
tice may involve substantial uncertainty and several assump-
tions that are not readily apparent. For example, the devel-
opment of transfer functions is associated with considerable
Hydrol. Earth Syst. Sci., 30, 2493–2521, 2026
https://doi.org/10.5194/hess-30-2493-2026



<a id="pdf-page-21"></a>

## PDF page 21

X. Zheng et al.: Gains from spatial parameterization and multi-gauge calibration
2513
Figure 10. Objective space scatter plot matrix for Case 1. The matrix depicts the trade-offs between calibration objectives, where each
axis corresponds to the Kling-Gupta Efﬁciency (KGE) of simulated streamﬂow for a sub-basin (gauge). Grey dots represent all candidate
solutions from the calibration process. The initial and ﬁnal Pareto fronts are highlighted in blue and red, respectively. Histograms along the
diagonal show the distribution of the KGE for each individual objective.
subjective prior uncertainty, given that many ﬁeld measure-
ments are often limited in sample size and by insufﬁcient
representativeness in terms of vertical depth or spatial ex-
tent. In addition, scale effects arising from the extrapola-
tion of microscale relationships to larger scales constitute
an important source of uncertainty. Furthermore, some soil
parameters may still lack a priori information and can only
be determined through calibration, which may compromise
model realism. A pertinent example in this study is soil
depth: under spatially uniform parameterization, soil depth
clearly cannot fully represent the differences in runoff gen-
eration processes among sub-basins in a physically realistic
manner (Fig. 12). On the other hand, the role of ecosystems
may be substantially underestimated in current hydrological
modelling. In the VIC model used here, vegetation is rep-
resented only through simpliﬁed descriptors such as LULC,
LAI, and NDVI, while the root zone is treated even more
simply through a priori vertical distributions prescribed by
LULC-based lookup tables, which may compromise model
realism. Increasing data availability creates new opportuni-
ties to more explicit incorporation of ecosystem constraints
into hydrological modelling, for example through the inte-
gration of spatially distributed root-zone information, with
the potential to further improve model physical realism (Gao
et al., 2024). The above discussion echoes the view advanced
by Gao et al. (2023) that soils may overrated in hydrology,
and perhaps even more so in hydrological modelling. Al-
though the foundations of bottom-up modelling may appear
deeply entrenched, their critical revision and improvement
remain an important direction for continued development
in the hydrological community. In this context, the present
study contributes by highlighting the importance of the com-
bined application of spatially explicit parameterization and
multi-gauge calibration.
4.4.2
Spatialization scheme for RVIC parameters at
the grid level
Cases 3, 2, and 4 – deﬁned by constant, uniform, and dis-
tributed parameters, respectively – form a gradient of in-
creasing complexity in RVIC model parameterization. We
assess the potential beneﬁts corresponding to this paramet-
ric reﬁnement. To factor out the effect of runoff generation,
all three cases were run with an identical set of runoff gen-
eration parameters from the simplest Case 3 conﬁguration,
altering only the runoff concentration parameters. Their per-
formance was then evaluated. Interestingly, this approach
yielded results that diverged from the established bench-
marks (Table 7). As shown in Table 12, a consistent per-
https://doi.org/10.5194/hess-30-2493-2026
Hydrol. Earth Syst. Sci., 30, 2493–2521, 2026



<a id="pdf-page-22"></a>

## PDF page 22

2514
X. Zheng et al.: Gains from spatial parameterization and multi-gauge calibration
Figure 11. Objective space scatter plot matrix for Case 5, following the same visualization conventions as Fig. 10. In contrast to uniform
parameter case, the trade-off relationships among objectives are substantially improved, and the solutions are more widely dispersed across
the objective space.
Table 11. Comparison of soil vertical layering parameters and signature metrics during the validation period: Case 4 versus Case 5. Bold
values indicate an increase in the parameter value or a performance improvement for Case 5 relative to Case 4.
Case 4
Case 5
Hanzhong
Yangxian
Youshui
Lianghekou
Shiquan
Hanzhong
Yangxian
Youshui
Lianghekou
Shiquan
g10
0.212
0.212
0.212
0.212
0.212
0.139
0.101
0.330
0.147
0.204
z1
1.000
1.000
1.000
1.000
1.000
1.000
1.000
1.000
1.000
1.000
z2
4.000
4.000
4.000
4.000
4.000
4.000
4.000
4.000
5.000
5.000
r
0.835
0.833
0.737
0.829
0.814
0.818
0.83
0.739
0.844
0.821
β
0.447
0.704
0.637
0.813
0.897
0.463
0.705
0.616
0.804
0.887
γ
1.076
0.954
0.868
0.869
1.011
1.142
0.991
0.872
0.865
1.039
formance ranking was observed across all sub-basins, with
Case 4 demonstrating superior performance, followed by
Case 3 and then Case 2. This ﬁnding provides two key in-
sights into the model behaviour. First, it highlights the effect
of joint calibration of runoff generation and concentration pa-
rameters. While a calibratable mechanism may underperform
a ﬁxed-parameter setup in isolation, it offers greater ﬂexibil-
ity. When jointly calibrated with runoff generation parame-
ters, its performance can surpass that of the ﬁxed-parameter
mechanism (as in Table 7). The importance of joint (i.e., hy-
drological and routing) parameter search strategies has also
been emphasized in previous research (Cortés-Salazar et al.,
2023). Second, the grid-level RVIC spatial parameterization
scheme based on predeﬁned transfer functions demonstrates
a clear advantage, despite incorporating only minimal river
network information (i.e., accumulation area and ﬂow dis-
tance). To test for robustness, the experiment was repeated
using the runoff generation parameters of the most complex
Case 4; this repetition conﬁrmed the consistency of the ﬁnd-
ings (Table S2).
For a more detailed analysis of the inter-case differences,
a comparison of their streamﬂow simulation residuals was
conducted (Fig. 13). The ﬁrst observation is that the residual
scatter points for Cases 2 and 3 cluster around the 1 : 1 line,
Hydrol. Earth Syst. Sci., 30, 2493–2521, 2026
https://doi.org/10.5194/hess-30-2493-2026



<a id="pdf-page-23"></a>

## PDF page 23

X. Zheng et al.: Gains from spatial parameterization and multi-gauge calibration
2515
Figure 12. Spatial distribution of differences in long-term mean simulated variables during the validation period and soil layer depths between
Case 4 and Case 5. Differences are shown for (a–c) surface runoff (R), baseﬂow (Qb), and total runoff (Qt), and (d–f) soil moisture in layers
1–3 (SM1, SM2, SM3), respectively. The bottom row presents the corresponding differences in the calibrated soil layer depths: (g–i) Depths
differences for soil layers 1–3 (1h1, 1h2, 1h3). Positive values indicate higher magnitudes in Case 5 relative to Case 4.
indicating no signiﬁcant difference in their simulation resid-
uals. This suggests that, by default, using the ofﬁcially rec-
ommended RVIC values is a viable approach. In contrast, a
comparison between Case 2 and Case 4 reveals a clear differ-
ence. Case 4 demonstrates reduced underestimation of high
ﬂows (Quadrant III), suggesting better peak performance, at
the cost of overestimating medium and low ﬂows (Quadrant
I). This behaviour is more pronounced at the Shiquan outlet
station. Likewise, the robustness of these ﬁndings was further
conﬁrmed through a repeated experiment based on the runoff
generation parameters of Case 4, as shown in Fig. S11.
In many previous hydrological modelling applications, re-
searchers have often focused considerable effort on improv-
ing the representation and calibration of runoff generation
processes (Wang et al., 2022), while seemingly paying less
attention to runoff concentration mechanisms. However, the
ﬁndings of this study suggest that even minimal reﬁnements
to the spatial parametrization of the RVIC model – such as
those implemented here – can lead to signiﬁcant improve-
ments in streamﬂow simulation, particularly for peak ﬂows
which are of critical concern. It should be acknowledged that
the transfer functions employed in this study are relatively
simple, incorporating only limited river network informa-
tion (i.e., accumulation area and ﬂow distance). Future work
could therefore explore more sophisticated parametrizations
in this direction, for example, by integrating hydraulic char-
acteristics such as channel geometry and roughness into
the transfer function, or by developing regionalized transfer
functions based on machine learning techniques (Kupzig et
al., 2024; Farahani et al., 2025; Ali et al., 2025). A meaning-
ful insight emerging from this work for the development of
next-generation distributed hydrological models is that ad-
vances in model parametrization should be pursued in tan-
dem with calibration strategies that explicitly account for the
resulting changes in parameter identiﬁability. This consid-
eration applies equally to future developments that seek to
enhance the complexity of runoff routing mechanisms.
5
Conclusion
This study evaluated the beneﬁts of spatially explicit param-
eterization and multi-gauge calibration for improving model
realism and further disentangled their respective contribu-
tions, as well as their cross-beneﬁts, through a dedicated ex-
perimental framework, termed EF-SPM. Built on the new-
generation Variable Inﬁltration Capacity (VIC-5) model in-
tegrated with the multiscale parameter regionalization tech-
https://doi.org/10.5194/hess-30-2493-2026
Hydrol. Earth Syst. Sci., 30, 2493–2521, 2026



<a id="pdf-page-24"></a>

## PDF page 24

2516
X. Zheng et al.: Gains from spatial parameterization and multi-gauge calibration
Table 12. Performance comparison of Cases 3, 2, and 4 during the validation period, with runoff generation parameters held constant as in
Case 3. Performance is quantiﬁed by the KGE metrics, with the best value for each sub-basin shown in bold.
Hanzhong
Yangxian
Youshui
Lianghekou
Shiquan
Case 3
0.518
0.605
0.379
0.608
0.678
Case 2
0.516
0.605
0.372
0.600
0.677
Case 4
0.534
0.646
0.450
0.726
0.682
Figure 13. Scatter plots of simulated streamﬂow residuals (1Q) for Cases 3, 2, and 4 during the validation period, using the runoff gener-
ation parameters from Case 3. Red and blue dots represent high ﬂows (exceedance probability < 2 %) and low ﬂows (exceedance probabil-
ity > 70 %), respectively. The dashed line indicates the 1 : 1 line.
nique, the framework was applied to the representative nested
Upper Han River Basin (UHRB) through intensive calibra-
tion experiments. Our key ﬁndings and conclusions are given
in the following.
Both spatially explicit parameterization and multi-gauge
strategy led to consistent gains in model performance across
all sub-basins. Spatially explicit parameterization strategy
mainly improved simulations under moderate-ﬂow and high-
ﬂow conditions and substantially enhanced peak-ﬂow repre-
sentation, as indicated by 18 % improvement in %BiasFHV1
at the main outlet; however, low-ﬂow performance deteri-
orated. The multi-gauge calibration strategy offers a dis-
tinct advantage over its single-gauge counterpart by signif-
icantly enhancing parameter identiﬁability, demonstrated in
the more clustered distribution of optimal and sampled candi-
date solutions within the parameter space. Furthermore, this
strategy effectively reduces information-gap-induced uncer-
tainties, thereby allowing for robust parameter transfer to un-
gauged upstream sub-basin.
The combined use of the two strategies yielded clear cross-
beneﬁts relative to their separate use. On the one hand, spa-
tially explicit parameterization increases parameter dimen-
sionality and thus poses a potential risk of reduced identiﬁa-
bility, whereas multi-gauge calibration strengthens observa-
tional constraints that help mitigate this issue. On the other
hand, under spatially uniform parameterization, multi-gauge
calibration appears to be subject to an optimization ceiling,
manifested by pronounced trade-offs among gauge-speciﬁc
objectives in the multidimensional objective space and by the
formation of continuous, convex, arc-shaped Pareto fronts.
By introducing spatially explicit parameterization, the fea-
sible solution space is expanded, thereby raising the upper
bound of achievable simulation accuracy.
Hydrol. Earth Syst. Sci., 30, 2493–2521, 2026
https://doi.org/10.5194/hess-30-2493-2026



<a id="pdf-page-25"></a>

## PDF page 25

X. Zheng et al.: Gains from spatial parameterization and multi-gauge calibration
2517
Collectively, our ﬁndings suggest that enhancements in
spatial representation and the strengthening of calibration
constraints should be pursued in parallel during the model
development. Focusing on either aspect in isolation is un-
likely to produce genuinely reliable improvements and may
result in right results for the wrong reasons. Looking ahead,
continued advances in observational technologies and com-
putational capacity are likely to move hydrological mod-
elling towards a Model-Data Infusion framework, with the
integration of increasingly informative data into the mod-
elling process representing a shared direction for improving
model realism.
Code availability. The
documentation
of
Easy
VIC
Build
(EVB)
is
provided
at
https://xudongzhengsteven.github.
io/easy_vic_build/
(last
access:
28
November
2025).
The
code used in this study is available through Zenodo via
https://doi.org/10.5281/zenodo.18076164 (Zheng, 2025).
Data availability. All data used in this study is freely available
through public open-source platforms, with the exception of
streamﬂow observations, which were obtained from the China Hy-
drological Yearbooks. The CMFD is provided by National Tibetan
Plateau/Third Pole Environment Data Center (http://data.tpdc.ac.cn,
last access: 25 April 2026). The SoilGrids1km dataset is publicly
available from the ofﬁcial website: https://soilgrids.org (last
access: 25 April 2026; Poggio et al., 2021). Topographic data
were derived from the STRM DEM dataset (Jarvis et al., 2008),
available at http://srtm.csi.cgiar.org/srtmdata/ (last access: 25
April 2026), and land cover information was obtained from
the UMD Land Cover product (Hansen et al., 2021), accessi-
ble
at
https://iridl.ldeo.columbia.edu/SOURCES/.UMD/.GLCF/
.GLCDS/datasetdataﬁles.html (last access: 25 April 2026). Re-
mote sensing data from MODIS, including MCD43D51.061
BSA
(https://doi.org/10.5067/MODIS/MCD43D51.061,
Schaaf
and
Wang,
2021),
MOD13A3.061
NDVI
(https://doi.org/10.5067/MODIS/MOD13A3.061,
Didan,
2021),
and
MOD15A2H.061
LAI
(https://doi.org/10.5067/MODIS/MOD15A2H.061,
Myneni
et
al., 2021), were downloaded from the Land Processes Distributed
Active Archive Center (LP DAAC) (https://lpdaac.usgs.gov/,
last access: 25 April 2026). Additionally, soil temperature data
were obtained from the ERA5 Land dataset (Muñoz Sabater,
2019),
available
at
https://doi.org/10.24381/cds.68d2bb30.
The China multi-period land use remote sensing monitoring
dataset (CNLUCC) is sourced from the Resource and Envi-
ronmental Science Data Registration and Publication System
(https://doi.org/10.12078/2018070201, Xu et al., 2018). The Global
Dam Watch (GDW) dataset is available from the ofﬁcial website
(https://www.globaldamwatch.org, last access: 25 April 2026). All
datasets were accessed between September 2024 and December
2025 and are freely available for research purposes. We sincerely
thank the data providers for their valuable contributions and for
providing open access to these datasets.
Supplement. The supplement related to this article is available on-
line at https://doi.org/10.5194/hess-30-2493-2026-supplement.
Author contributions. XZ was responsible for conceptualization,
data curation, formal analysis, and writing – original draft. DL con-
tributed to conceptualization, supervision, writing – review & edit-
ing, and funding acquisition. HW provided supervision. CM pro-
vided resources. HL and GM participated in conceptualization. QL,
MYAK, and FH assisted with writing – review & editing.
Competing interests. The contact author has declared that none of
the authors has any competing interests.
Disclaimer. Publisher’s note: Copernicus Publications remains
neutral with regard to jurisdictional claims made in the text, pub-
lished maps, institutional afﬁliations, or any other geographical rep-
resentation in this paper. The authors bear the ultimate responsibil-
ity for providing appropriate place names. Views expressed in the
text are those of the authors and do not necessarily reﬂect the views
of the publisher.
Acknowledgements. This work was performed as part of the PhD
project of Xudong Zheng. The authors are grateful to the Editor,
Hongkai Gao, and the reviewers, Brandi Gaertner and one anony-
mous reviewer, for their insightful comments and constructive sug-
gestions throughout the peer-review process. Their expertise and
guidance have signiﬁcantly improved the quality and depth of the
manuscript.
Financial support. This research has been supported by the Na-
tional Natural Science Foundation of China (grant no. 52279025)
and the National Key Research and Development Program of China
(grant no. 2022YFF1302200).
Review statement. This paper was edited by Hongkai Gao and re-
viewed by Brandi Gaertner and one anonymous referee.
References
Aerts, J. P. M., Hut, R. W., van de Giesen, N. C., Drost, N., van Ver-
seveld, W. J., Weerts, A. H., and Hazenberg, P.: Large-sample
assessment of varying spatial resolution on the streamﬂow esti-
mates of the wﬂow_sbm hydrological model, Hydrol. Earth Syst.
Sci., 26, 4407–4430, https://doi.org/10.5194/hess-26-4407-2022,
2022.
Aerts, J. P. M., Hoch, J. M., Coxon, G., van de Giesen,
N.
C.,
and
Hut,
R.
W.:
On
the
importance
of
dis-
charge observation uncertainty when interpreting hydrological
model performance, Hydrol. Earth Syst. Sci., 28, 5011–5030,
https://doi.org/10.5194/hess-28-5011-2024, 2024.
https://doi.org/10.5194/hess-30-2493-2026
Hydrol. Earth Syst. Sci., 30, 2493–2521, 2026



<a id="pdf-page-26"></a>

## PDF page 26

2518
X. Zheng et al.: Gains from spatial parameterization and multi-gauge calibration
Ali, A. M., Imhoff, R., and Weerts, A.: Machine Learning
for Predicting Spatially Variable Lateral Hydraulic Conduc-
tivity: A Step Toward Efﬁcient Hydrological Model Cali-
bration and Global Applicability, Water Resour. Res., 61,
https://doi.org/10.1029/2025WR040108, 2025.
Argentin, A.-L., Horton, P., Schaeﬂi, B., Shokory, J., Pitscheider,
F., Repnik, L., Gianini, M., Bizzi, S., Lane, S. N., and Comiti,
F.: Scale dependency in modeling nivo-glacial hydrological sys-
tems: the case of the Arolla basin, Switzerland, Hydrol. Earth
Syst. Sci., 29, 1725–1748, https://doi.org/10.5194/hess-29-1725-
2025, 2025.
Balsamo, G., Viterbo, P., Beljaars, A., Hurk, B., Hirschi, M., Betts,
A., and Scipal, K.: A Revised Hydrology for the ECMWF
Model: Veriﬁcation from Field Site to Terrestrial Water Storage
and Impact in the Integrated Forecast System, J. Hydrometeorol.,
10, 623, https://doi.org/10.1175/2008JHM1068.1, 2009.
Beven,
K.:
How
far
can
we
go
in
distributed
hydrolog-
ical
modelling?,
Hydrol.
Earth
Syst.
Sci.,
5,
1–12,
https://doi.org/10.5194/hess-5-1-2001, 2001.
Beven, K.: A brief history of information and disinforma-
tion in hydrological data and the impact on the evalua-
tion of hydrological models, Hydrolog. Sci. J., 69, 519-527,
https://doi.org/10.1080/02626667.2024.2332616, 2024.
Bohn, T. J. and Vivoni, E. R.: MOD-LSP, MODIS-based param-
eters for hydrologic modeling of North American land cover
change, Scientiﬁc Data, 6, 144, https://doi.org/10.1038/s41597-
019-0150-2, 2019.
Brunner, M. I., Melsen, L. A., Wood, A. W., Rakovec, O.,
Mizukami, N., Knoben, W. J. M., and Clark, M. P.: Flood
spatial coherence, triggers, and performance in hydrologi-
cal simulations: large-sample evaluation of four streamﬂow-
calibrated models, Hydrol. Earth Syst. Sci., 25, 105–119,
https://doi.org/10.5194/hess-25-105-2021, 2021.
Casper, M. C., Grigoryan, G., Gronz, O., Gutjahr, O., Heinemann,
G., Ley, R., and Rock, A.: Analysis of projected hydrologi-
cal behavior of catchments based on signature indices, Hydrol.
Earth Syst. Sci., 16, 409–421, https://doi.org/10.5194/hess-16-
409-2012, 2012.
Chagas, V., Chaffe, P., and Blöschl, G.: Regional Low Flow Hydrol-
ogy: Model Development and Evaluation, Water Resour. Res.,
60, https://doi.org/10.1029/2023WR035063, 2024.
Chen, Y., Shi, P., Ji, X., Qu, S., Zhao, L., and Dong, F.: New method
to calculate the dynamic factor–ﬂow velocity in Geomorpho-
logic instantaneous unit hydrograph, Scientiﬁc Reports, 9, 10.
1038/s41598-019-50723-x, 2019.
Clark, M., Lamontagne, J., Mizukami, N., Knoben, W., Tang,
G., Gharari, S., Freer, J., Whitﬁeld, P., Shook, K., and
Papalexiou,
S.
M.:
The
Abuse
of
Popular
Performance
Metrics in Hydrologic Modeling, Water Resour. Res., 57,
https://doi.org/10.1029/2020WR029001, 2021.
Clark, M., Nijssen, B., Lundquist, J., Kavetski, D., Rupp, D.,
Woods, R., Freer, J., Gutmann, E., Wood, A., Brekke, L., Arnold,
J., Gochis, D., and Rasmussen, R.: A uniﬁed approach for
process-based hydrologic modeling: 1. Modeling concept, Water
Resour. Res., 51, https://doi.org/10.1002/2015WR017198, 2015.
Cortés-Salazar, N., Vásquez, N., Mizukami, N., Mendoza, P. A.,
and Vargas, X.: To what extent does river routing matter in hy-
drological modeling?, Hydrol. Earth Syst. Sci., 27, 3505–3524,
https://doi.org/10.5194/hess-27-3505-2023, 2023.
Cosby Jr., B., Hornberger, G., Clapp, R., and Ginn, T.: A Statistical
Exploration of Relationships of Soil Moisture Characteristics to
the Physical Properties of Soils, Water Resour. Res., 20, 682–
690, https://doi.org/10.1029/WR020i006p00682, 1984.
De Rainville, F.-M., Fortin, F.-A., Gardner, M.-A., Parizeau, M., and
Gagné, C.: DEAP: A Python framework for Evolutionary Algo-
rithms, 85–92, https://doi.org/10.1145/2330784.2330799, 2012.
Didan,
K.:
MODIS/Terra
Vegetation
Indices
Monthly
L3
Global
1km
SIN
Grid
V061,
NASA
Land
Pro-
cesses
Distributed
Active
Archive
Center
[data
set],
https://doi.org/10.5067/MODIS/MOD13A3.061, 2021.
Dumenil, L. and Todini, E.: A rainfall-runoff scheme for use in the
Hamburg climate model, Advances in Theoretical Hydrology,
129–157, https://doi.org/10.1016/B978-0-444-89831-9.50016-8,
1992.
Farahani, M. A., Wood, A. W., Tang, G., and Mizukami, N.: Cali-
brating a large-domain land/hydrology process model in the age
of AI: the SUMMA CAMELS emulator experiments, Hydrol.
Earth Syst. Sci., 29, 4515–4537, https://doi.org/10.5194/hess-29-
4515-2025, 2025.
Feng, D., Liu, J., Lawson, K., and Shen, C.: Differentiable,
Learnable, Regionalized Process-Based Models With Mul-
tiphysical
Outputs
can
Approach
State-Of-The-Art
Hy-
drologic
Prediction
Accuracy,
Water
Resour.
Res.,
58,
https://doi.org/10.1029/2022WR032404, 2022.
Fenicia, F. and Kavetski, D.: Behind every robust result is a
robust method: Perspectives from a case study and publica-
tion process in hydrological modelling, Hydrol. Process., 35,
https://doi.org/10.1002/hyp.14266, 2021.
Fortin, F.-A., De Rainville, F.-M., Gardner, M. A., Parizeau, M., and
Gagné, C.: DEAP: Evolutionary algorithms made easy, Journal
of Machine Learning Research, Machine Learning Open Source
Software, 13, 2171–2175, 2012.
Freeze, R. A. and Harlan, R. L.: Blueprint for a physically-based,
digitally-simulated hydrologic response model, J. Hydrol., 9,
237–258, https://doi.org/10.1016/0022-1694(69)90020-1, 1969.
Gao, H., Fenicia, F., and Savenije, H. H. G.: HESS Opinions: Are
soils overrated in hydrology?, Hydrol. Earth Syst. Sci., 27, 2607–
2620, https://doi.org/10.5194/hess-27-2607-2023, 2023.
Gao, H., Hrachowitz, M., Wang-Erlandsson, L., Fenicia, F., Xi, Q.,
Xia, J., Shao, W., Sun, G., and Savenije, H. H. G.: Root zone
in the Earth system, Hydrol. Earth Syst. Sci., 28, 4477–4499,
https://doi.org/10.5194/hess-28-4477-2024, 2024.
Gou, J., Miao, C., Duan, Q., Tang, Q., di, Z., Liao, W., Wu,
J., and Zhou, R.: Sensitivity analysis-based automatic parame-
ter calibration of the variable inﬁltration capacity (VIC) model
for streamﬂow simulations over China, Water Resour. Res., 56,
https://doi.org/10.1029/2019WR025968, 2020.
Gou, J., Miao, C., Samaniego, L., Xiao, M., Wu, J., and Guo, X.:
CNRD v1.0: A High-Quality Natural Runoff Dataset for Hydro-
logical and Climate Studies in China, B. Am. Meteorol. Soc.,
102, 1–57, https://doi.org/10.1175/BAMS-D-20-0094.1, 2021.
Guo,
J.:
General
and
Analytic
Unit
Hydrograph
and
Its
Applications,
J.
Hydrol.
Eng.,
27,
https://doi.org/10.1061/(ASCE)HE.1943-5584.0002149, 2022.
Gupta, H., Sorooshian, S., and Yapo, P.: Toward improved cal-
ibration of hydrologic models: Multiple and noncommen-
surable measures of information, Water Resour. Res., 34,
https://doi.org/10.1029/97WR03495, 1998.
Hydrol. Earth Syst. Sci., 30, 2493–2521, 2026
https://doi.org/10.5194/hess-30-2493-2026



<a id="pdf-page-27"></a>

## PDF page 27

X. Zheng et al.: Gains from spatial parameterization and multi-gauge calibration
2519
Gupta, H., Wagener, T., and Liu, Y.: Reconciling Theory
with
Observations:
Elements
of
a
Diagnostic
Approach
to
Model
Evaluation,
Hydrol.
Process.,
22,
3802–3813,
https://doi.org/10.1002/hyp.6989, 2008.
Gupta, H. V., Perrin, C., Blöschl, G., Montanari, A., Kumar, R.,
Clark, M., and Andréassian, V.: Large-sample hydrology: a need
to balance depth with breadth, Hydrol. Earth Syst. Sci., 18, 463–
477, https://doi.org/10.5194/hess-18-463-2014, 2014.
Guse, B., Han, L., Kumar, R., Rakovec, O., Luedtke, S., Herzog,
A., Thober, S., Samaniego, L., and Wagener, T.: Spatio-Temporal
Consistency and Variability in Parameter Dominance on Sim-
ulated Hydrological Fluxes and State Variables, Water Resour.
Res., 60, https://doi.org/10.1029/2023WR036822, 2024.
Hamman, J. J., Nijssen, B., Bohn, T. J., Gergel, D. R., and
Mao, Y.: The Variable Inﬁltration Capacity model version
5 (VIC-5): infrastructure improvements for new applications
and reproducibility, Geosci. Model Dev., 11, 3481–3496,
https://doi.org/10.5194/gmd-11-3481-2018, 2018.
Hansen,
M.,
Defries,
R.,
Townshend,
J.,
and
Sohlberg,
R.:
Global
land
cover
classiﬁcation
at
1 km
resolu-
tion
using
a
decision
tree
classiﬁer,
J.
Remote
Sens.,
https://doi.org/10.1080/014311600210209, 2021.
Hansen, N. and Ostermeier, A.: Completely Derandomized Self-
Adaptation in Evolution Strategies, Evol. Comput., 9, 159–195,
https://doi.org/10.1162/106365601750190398, 2001.
He,
J.:
China
Meteorological
Forcing
Dataset
–
03-hourly
(Version
1),
FigShare
[data
set],
https://doi.org/10.6084/m9.ﬁgshare.9200753.v1, 2020.
He, J., Yang, K., Tang, W., Lu, H., Qin, J., Chen, Y., and Li,
X.: The ﬁrst high-resolution meteorological forcing dataset
for land process studies over China, Sci. Data, 7, 25,
https://doi.org/10.1038/s41597-020-0369-y, 2020.
Hengl, T., Mendes de Jesus, J., Macmillan, R. A., Batjes, N.,
Heuvelink, G., Ribeiro, E., Samuel-Rosa, A., Kempen, B.,
Leenaars, J. G. B., Walsh, M., and Gonzalez, M.: SoilGrids1km
– Global Soil Information Based on Automated Mapping, PLOS
One, 9, e105992, https://doi.org/10.1371/journal.pone.0105992,
2014.
Heuer, M. M., Mohajerani, H., and Casper, M. C.: Find-
ing process-behavioural parameterisations of a hydrological
model using a multi-step process-based calibration and eval-
uation scheme, Hydrol. Earth Syst. Sci., 29, 3503–3525,
https://doi.org/10.5194/hess-29-3503-2025, 2025.
Hurk, B. and Viterbo, P.: The Torne-Kalix PILPS 2(e) ex-
periment as a test bed for modiﬁcations to the ECMWF
land surface scheme, Global Planet. Change, 38, 165–173,
https://doi.org/10.1016/S0921-8181(03)00027-4, 2003.
Jarvis, A., Reuter, H., Nelson, A., and Guevara, E.: Hole-ﬁlled
seamless SRTM data V4. Tech. rep., International Centre for
Tropical Agriculture (CIAT), Cali, Columbia, https://srtm.csi.
cgiar.org/ (last access: 25 April 2026), 2008.
Kholis, A., Kalbacher, T., Rakovec, O., Boeing, F., Cuntz, M., and
Samaniego, L.: Evaluating Richards Equation and Inﬁltration
Capacity Approaches in Mesoscale Hydrologic Modeling, Water
Resour. Res., 61, https://doi.org/10.1029/2024WR039625, 2025.
Kittel, C. M. M., Nielsen, K., Tøttrup, C., and Bauer-Gottwein,
P.: Informing a hydrological model of the Ogooué with multi-
mission remote sensing data, Hydrol. Earth Syst. Sci., 22, 1453–
1472, https://doi.org/10.5194/hess-22-1453-2018, 2018.
Knoben, W., Freer, J., Peel, M., Fowler, K., and Woods, R.:
A Brief Analysis of Conceptual Model Structure Uncertainty
Using 36 Models and 559 Catchments, Water Resour. Res.,
56, e2019WR025975, https://doi.org/10.1029/2019WR025975,
2020.
Kupzig, J., Kupzig, N., and Flörke, M.: Regionalization in global
hydrological models and its impact on runoff simulations: a
case study using WaterGAP3 (v 1.0.0), Geosci. Model Dev., 17,
6819–6846, https://doi.org/10.5194/gmd-17-6819-2024, 2024.
Lehmann, F., Vishwakarma, B. D., and Bamber, J.: How well are
we able to close the water budget at the global scale?, Hydrol.
Earth Syst. Sci., 26, 35–54, https://doi.org/10.5194/hess-26-35-
2022, 2022.
Lehner, B., Beames, P., Mulligan, M., Zarﬂ, C., De Felice, L., van
Soesbergen, A., Thieme, M., Garcia de Leaniz, C., Anand, M.,
Belletti, B., Brauman, K. A., Januchowski-Hartley, S. R., Lyon,
K., Mandle, L., Mazany-Wright, N., Messager, M. L., Pavelsky,
T., Pekel, J.-F., Wang, J., Wen, Q., Wishart, M., Xing, T., Yang,
X., and Higgins, J.: The Global Dam Watch database of river bar-
rier and reservoir information for large-scale applications, Scien-
tiﬁc Data, 11, 1069, https://doi.org/10.1038/s41597-024-03752-
9, 2024.
Li, T., Liu, D., Han, S., Ming, G., Fan, J., Meng, X., and Huang, Q.:
Closing the Feedback of Evapotranspiration on the Atmospheric
Evaporation Demand Based on a Complementary Relationship,
Atmosphere, 13, https://doi.org/10.3390/atmos13091431, 2022.
Li, X., Liu, F., Ma, C., Hou, J., Zheng, D., Hanqing, M.,
Bai, Y., Han, X., Vereecken, H., Yang, K., Duan, Q., and
Huang, C.: Land Data Assimilation: Harmonizing Theory and
Data in Land Surface Process Studies, Rev. Geophys., 62,
https://doi.org/10.1029/2022RG000801, 2024.
Liang, X., Lettenmaier, D. P., Wood, E., and Burges, S.: A sim-
ple hydrologically based model of land-surface water and en-
ergy ﬂuxes for general-circulation models, J. Geophys. Res., 99,
14415–14428, https://doi.org/10.1029/94JD00483, 1994.
Lin, Q., Wu, Z., Liu, J., Singh, V., and Zuo, Z.: Hydrological
drought dynamics and its teleconnections with large-scale cli-
mate indices in the Xijiang River basin, South China, Theor.
Appl. Climatol., https://doi.org/10.1007/s00704-022-04153-x,
2022.
Liu, P., Liu, D., Khan, M. Y. A., Zheng, X., Hu, Y., Ming,
G., and Gao, M: Multivariate Validation at Multistation of
Distributed Watershed Hydrological Modeling Based on Mul-
tisource Data on Chinese Loess Plateau, Water, 16, 1823,
https://doi.org/10.3390/w16131823, 2024.
Liu, Y., Weerts, A. H., Clark, M., Hendricks Franssen, H.-J., Kumar,
S., Moradkhani, H., Seo, D.-J., Schwanenberg, D., Smith, P., van
Dijk, A. I. J. M., van Velzen, N., He, M., Lee, H., Noh, S. J.,
Rakovec, O., and Restrepo, P.: Advancing data assimilation in
operational hydrologic forecasting: progresses, challenges, and
emerging opportunities, Hydrol. Earth Syst. Sci., 16, 3863–3887,
https://doi.org/10.5194/hess-16-3863-2012, 2012.
Lohmann, D., Nolte-Holube, R., and Raschke, E.: A large-
scale
horizontal
routing
model
to
be
coupled
to
land
surface parametrization schemes, Tellus A, 48, 708–721,
https://doi.org/10.3402/tellusa.v48i5.12200, 1996.
Luo, Z. and Shao, Q.: A modiﬁed hydrologic model for
examining the capability of global gridded PET products
in improving hydrological simulation accuracy of surface
https://doi.org/10.5194/hess-30-2493-2026
Hydrol. Earth Syst. Sci., 30, 2493–2521, 2026



<a id="pdf-page-28"></a>

## PDF page 28

2520
X. Zheng et al.: Gains from spatial parameterization and multi-gauge calibration
runoff, streamﬂow and baseﬂow, J. Hydrol., 610, 127960,
https://doi.org/10.1016/j.jhydrol.2022.127960, 2022.
Ma, L., Liu, D., Luan, J., Guanghui, M., Meng, X., and Huang,
Q.: Connecting ﬂow duration curve and precipitation duration
curve based on the relationship deduced from machine learning
in the watersheds of northern China, J. Hydrol., 635, 131235,
https://doi.org/10.1016/j.jhydrol.2024.131235, 2024.
Mei, Y., Mai, J., Do, H., Gronewold, A., Reeves, H., Eberts, S., Nis-
wonger, R., Regan, R., and Hunt, R.: Can Hydrological Models
Beneﬁt From Using Global Soil Moisture, Evapotranspiration,
and Runoff Products as Calibration Targets?, Water Resour. Res.,
59, https://doi.org/10.1029/2022WR032064, 2023.
Melsen, L., Teuling, A., Torfs, P., Zappa, M., Mizukami, N., Clark,
M., and Uijlenhoet, R.: Representation of spatial and temporal
variability in large-domain hydrological models: case study for a
mesoscale pre-Alpine basin, Hydrol. Earth Syst. Sci., 20, 2207–
2226, https://doi.org/10.5194/hess-20-2207-2016, 2016.
Mizukami, N., Clark, M., Newman, A., Wood, A., Gutmann, E.,
Nijssen, B., Rakovec, O., and Samaniego, L.: Toward seamless
large domain parameter estimation for hydrologic models, Water
Resour. Res., 53, https://doi.org/10.1002/2017wr020401, 2017.
Muñoz Sabater, J.: ERA5-Land monthly averaged data from 1950 to
present, Copernicus Climate Change Service (C3S) Climate Data
Store (CDS) [data set], https://doi.org/10.24381/cds.68d2bb30,
2019.
Muñoz-Sabater, J., Dutra, E., Agustí-Panareda, A., Albergel, C.,
Arduini, G., Balsamo, G., Boussetta, S., Choulga, M., Harri-
gan, S., Hersbach, H., Martens, B., Miralles, D. G., Piles, M.,
Rodríguez-Fernández, N. J., Zsoter, E., Buontempo, C., and
Thépaut, J.-N.: ERA5-Land: a state-of-the-art global reanalysis
dataset for land applications, Earth Syst. Sci. Data, 13, 4349–
4383, https://doi.org/10.5194/essd-13-4349-2021, 2021.
Myneni, R., Knyazikhin, Y., and Park, T.: MODIS/Terra Leaf Area
Index/FPAR 8-Day L4 Global 500m SIN Grid V061, NASA
Land Processes Distributed Active Archive Center [data set],
https://doi.org/10.5067/MODIS/MOD15A2H.061, 2021.
Nanditha, J. S. and Mishra, V.: Multiday Precipitation Is a Promi-
nent Driver of Floods in Indian River Basins, Water Resour. Res.,
58, https://doi.org/10.1029/2022WR032723, 2022.
Nasta, P., Blöschl, G., Bogena, H. R., Zacharias, S., Baatz, R., De
Lannoy, G., Jensen, K. H., Manfreda, S., Pﬁster, L., Tarquis,
A. M., van Meerveld, I., Voltz, M., Zeng, Y., Kustas, W., Li,
X., Vereecken, H., and Romano, N.: HESS Opinions: Towards a
common vision for the future of hydrological observatories, Hy-
drol. Earth Syst. Sci., 29, 465–483, https://doi.org/10.5194/hess-
29-465-2025, 2025.
Ngo-Duc, T., Oki, T., and Kanae, S.: A variable streamﬂow velocity
method for global river routing model: model description and
preliminary results, Hydrol. Earth Syst. Sci. Discuss., 4, 4389–
4414, https://doi.org/10.5194/hessd-4-4389-2007, 2007.
Nijssen,
B.,
Lettenmaier,
D.,
Lohmann,
D.,
and
Wood,
E.:
Predicting
the
Discharge
of
Global
Rivers,
J.
Cli-
mate,
14,
3307–3323,
https://doi.org/10.1175/1520-
0442(2001)014<3307:PTDOGR>2.0.CO;2, 2001.
Poggio, L., de Sousa, L. M., Batjes, N. H., Heuvelink, G. B. M.,
Kempen, B., Ribeiro, E., and Rossiter, D.: SoilGrids 2.0: pro-
ducing soil information for the globe with quantiﬁed spatial un-
certainty, SOIL, 7, 217–240, https://doi.org/10.5194/soil-7-217-
2021, 2021.
Pool,
S.,
Fowler,
K.,
Gardiya
Weligamage,
H.,
and
Peel,
M.: Multivariate calibration can increase simulated discharge
uncertainty and model equiﬁnality, EGUsphere [preprint],
https://doi.org/10.5194/egusphere-2025-1598, 2025.
Roy, A. and Thomas, R.: A Comparative Study on the Derivation
of Unit Hydrograph for Bharathapuzha River Basin, Proc. Tech.,
24, 62–69, https://doi.org/10.1016/j.protcy.2016.05.010, 2016.
Samaniego,
L.,
Kumar,
R.,
and
Attinger,
S.:
Multi-
scale
parameter
regionalization
of
a
grid-based
hydro-
logic model at the mesoscale, Water Resour. Res., 46,
https://doi.org/10.1029/2008WR007327, 2010.
Schaaf, C. and Wang, Z.: MODIS/Terra+Aqua BRDF/Albedo
Black Sky Albedo Shortwave Daily L3 Global 30ArcSec CMG
V061, NASA Land Processes Distributed Active Archive Cen-
ter [data set], https://doi.org/10.5067/MODIS/MCD43D51.061,
2021.
Schulze,
K.,
Hunger,
M.,
and
Döll,
P.:
Simulating
river
ﬂow velocity on global scale, Adv. Geosci., 5, 133–136,
https://doi.org/10.5194/adgeo-5-133-2005, 2005.
Schweppe, R., Thober, S., Müller, S., Kelbling, M., Kumar, R., At-
tinger, S., and Samaniego, L.: MPR 1.0: a stand-alone multiscale
parameter regionalization tool for improved parameter estima-
tion of land surface models, Geosci. Model Dev., 15, 859–882,
https://doi.org/10.5194/gmd-15-859-2022, 2022.
Shrestha, R. R., Cannon, A. J., Hoffman, S., Whibley, M., and
Lima, A.: Benchmarking historical performance and future pro-
jections from a large-scale hydrologic model with a watershed
hydrologic model, Hydrol. Earth Syst. Sci., 29, 2881–2900,
https://doi.org/10.5194/hess-29-2881-2025, 2025.
Sun,
R.,
Pan,
B.,
and
Duan,
Q.:
A
surrogate
modeling
method
for
distributed
land
surface
hydrological
mod-
els
based
on
deep
learning,
J.
Hydrol.,
624,
129944,
https://doi.org/10.1016/j.jhydrol.2023.129944, 2023.
Sun, R., Pan, B., and Duan, Q.: Learning Distributed Pa-
rameters
of
Land
Surface
Hydrologic
Models
Using
a
Generative Adversarial Network, Water Resour. Res., 60,
https://doi.org/10.1029/2024WR037380, 2024.
Sun, Y., Tian, F., Yang, L., and Hu, H.: Exploring the spa-
tial variability of contributions from climate variation and
change in catchment properties to streamﬂow decrease in a
mesoscale basin by three different methods, J. Hydrol., 508,
https://doi.org/10.1016/j.jhydrol.2013.11.004, 2013.
Széles, B., Parajka, J., Hogan, P., Silasari, R., Pavlin, L., Strauss,
P., and Blöschl, G.: The Added Value of Different Data
Types for Calibrating and Testing a Hydrologic Model in a
Small Catchment, Water Resour. Res., 56, e2019WR026153,
https://doi.org/10.1029/2019WR026153, 2020.
Talbot, F., Sylvain, J.-D., Drolet, G., Poulin, A., and Arsenault, R.:
Enhancing physically based and distributed hydrological model
calibration through internal state variable constraints, Hydrol.
Earth Syst. Sci., 29, 6549–6576, https://doi.org/10.5194/hess-29-
6549-2025, 2025.
Tudaji, M., Nan, Y., and Tian, F.: Assessing the value of
high-resolution rainfall and streamﬂow data for hydrolog-
ical
modeling:
an
analysis
based
on
63
catchments
in
southeast China, Hydrol. Earth Syst. Sci., 29, 1919–1937,
https://doi.org/10.5194/hess-29-1919-2025, 2025.
Vinogradov, Y. B., Semenova, O., and Vinogradova, T.: An ap-
proach to the scaling problem in hydrological modelling: the de-
Hydrol. Earth Syst. Sci., 30, 2493–2521, 2026
https://doi.org/10.5194/hess-30-2493-2026



<a id="pdf-page-29"></a>

## PDF page 29

X. Zheng et al.: Gains from spatial parameterization and multi-gauge calibration
2521
terministic modelling hydrological system, Hydrol. Process., 25,
1055–1073, 2011.
Wambura, F. J., Dietrich, O., and Lischeid, G.: Improving a
distributed hydrological model using evapotranspiration-related
boundary conditions as additional constraints in a data-scarce
river basin, Hydrol. Process., 32, 759–775, 2018.
Wang, Z., Tang, Q., Wang, D., Xiao, P., Xia, R., Sun, P., and
Feng, F.: Attributing trend in naturalized streamﬂow to tempo-
rally explicit vegetation change and climate variation in the Yel-
low River basin of China, Hydrol. Earth Syst. Sci., 26, 5291–
5314, https://doi.org/10.5194/hess-26-5291-2022, 2022.
Wen, Z. Q., Liang, X., and Yang, S. T.: A new multi-
scale routing framework and its evaluation for land sur-
face modeling applications, Water Resour. Res., 48, W08528,
https://doi.org/10.1029/2011WR011337, 2012.
Xu, X., Liu, J., Zhang, S., Li, R., Yan, C., and Wu, S.: China multi-
period land use remote sensing monitoring dataset (CNLUCC),
Resource and Environmental Science Data Registration and Pub-
lication System [data set], https://doi.org/10.12078/2018070201,
2018.
Yang, Y., Endreny, T. A., and Nowak, D. J.: Application of
advection-diffusion routing model to ﬂood wave propagation:
A case study on Big Piney River, Missouri USA, 27, 9–14,
https://doi.org/10.1007/s12583-016-0626-3, 2016.
Yeste, P., García-Valdecasas Ojeda, M., Gámiz-Fortis, S. R., Castro-
Díez, Y., Bronstert, A., and Esteban-Parra, M. J.: A large-sample
modelling approach towards integrating streamﬂow and evapora-
tion data for the Spanish catchments, Hydrol. Earth Syst. Sci., 28,
5331–5352, https://doi.org/10.5194/hess-28-5331-2024, 2024.
Yilmaz, K., Gupta, H., and Wagener, T.: A process-based di-
agnostic approach to model evaluation: Application to the
NWS distributed hydrologic model, Water Resour. Res., 44,
https://doi.org/10.1029/2007WR006716, 2008.
YouseﬁSohi, H., Zahraie, B., Dolatabadi, N., and Zebar-
jadian,
F.:
Application
of
VIC-WUR
model
for
assess-
ing the spatiotemporal distribution of water availability in
anthropogenically-impacted basins, J. Hydrol., 637, 131365,
https://doi.org/10.1016/j.jhydrol.2024.131365, 2024.
Zhang, J., Zhang, Y., Sun, G., Song, C., Dannenberg, M. P., Li, J.,
Liu, N., Zhang, K., Zhang, Q., and Hao, L.: Vegetation green-
ing weakened the capacity of water supply to China’s South-
to-North Water Diversion Project, Hydrol. Earth Syst. Sci., 25,
5623–5640, https://doi.org/10.5194/hess-25-5623-2021, 2021.
Zhao, X., Liu, D., Wei, X., Ma, L., Lin, M., Meng, X., and Huang,
Q.: Analysis of Socio-Hydrological Evolution Processes Based
on a Modeling Approach in the Upper Reaches of the Han River
in China, Water, 13, https://doi.org/10.3390/w13182458, 2021.
Zheng, X., Liu, D., Huang, S., Wang, H., and Meng, X.: Achiev-
ing water budget closure through physical hydrological pro-
cess modelling: insights from a large-sample study, Hydrol.
Earth Syst. Sci., 29, 627–653, https://doi.org/10.5194/hess-29-
627-2025, 2025.
Zheng,
X.:
Code
for
the
paper
“What
can
Hydrologi-
cal
Modelling
gain
from
Spatially
Explicit
Parameter-
ization
and
Multi-gauge
Calibration?”,
Zenodo
[code],
https://doi.org/10.5281/zenodo.18076164, 2025.
https://doi.org/10.5194/hess-30-2493-2026
Hydrol. Earth Syst. Sci., 30, 2493–2521, 2026

