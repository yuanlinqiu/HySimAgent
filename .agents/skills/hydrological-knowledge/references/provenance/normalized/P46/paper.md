---
source_id: P46
language: en
status: page_anchored_extraction_not_scientific_verification
---

# An open-source Python framework for the flexible deployment and advanced applications of the Variable Infiltration Capacity (VIC) model

DOI: https://doi.org/10.5194/gmd-19-10503-2026

Reading aid extracted from the retained PDF. PDF page numbers include cover pages. Equations and tables require checking against the original PDF.


<a id="pdf-page-01"></a>

## PDF page 1

Geosci. Model Dev., 19, 10503–10531, 2026
https://doi.org/10.5194/gmd-19-10503-2026
© Author(s) 2026. This work is distributed under
the Creative Commons Attribution 4.0 License.
Development and technical paper
An open-source Python framework for the ﬂexible deployment and
advanced applications of the Variable Inﬁltration Capacity (VIC)
model
Xudong Zheng1, Dengfeng Liu1, Qiuhong Tang2, Qiang Li3, Haoyu Liao4, and Hao Wang5
1State Key Laboratory of Water Engineering Ecology and Environment in Arid Area, Xi’an University of Technology,
Xi’an, 710048, China
2Department of Earth System Science, Tsinghua University, 100084, Beijing, China
3College of Forestry, Northwest A&F University, Yangling, 712100, China
4Shaanxi Provincial Water Conservancy and Hydropower Development Center, Department of Water Resources of Shaanxi
Province, Xi’an, 710004, China
5State Key Laboratory of Simulation and Regulation of Water Cycle in River Basin, China Institute of Water Resources
and Hydropower Research, Beijing, 100038, China
Correspondence: Dengfeng Liu (liudf@xaut.edu.cn)
Received: 1 August 2026 – Discussion started: 12 August 2026
Revised: 9 October 2026 – Accepted: 22 October 2026 – Published: 5 November 2026
Abstract. The development of the Variable Inﬁltration Ca-
pacity (VIC) model to version 5 has endowed it with en-
hanced land-surface-modelling features, establishing it as
a modern and cutting-edge tool for hydrological research.
However, its adoption is limited by challenges in com-
plex data processing and parameter preparation. To address
this issue, this study proposes the Easy VIC Build (EVB)
framework, an open-source Python package with an object-
oriented, modular design, developed for efﬁcient and ﬂexible
VIC deployment. The Multiscale Parameter Regionalization
(MPR) and the General Unit Hydrograph (GUH) provide the
underlying approaches for spatial parameter estimation and
routing parameterization, forming the methodological ba-
sis for VIC model deployment within EVB. Two real-world
basin setups were selected for model application to validate
the efﬁciency and effectiveness of the EVB framework. The
results indicate that the estimated spatial parameters were
transferable across spatial scales, with transfers from coarser-
to ﬁner-resolution models resulting in KGE degradation of
less than 0.1, while their spatial patterns were consistent
with those of simulated runoff and reference soil parameter
datasets, supporting their physical plausibility. The capabil-
ity for multi-objective calibration and simulation was also
demonstrated. Under three-objective calibration, the model
captured the seasonal variations of multiple hydrological
variables well, with KGE values exceeding 0.7 for stream-
ﬂow and 0.8 for actual evapotranspiration, and a soil mois-
ture correlation coefﬁcient above 0.85 against observations.
Overall, The EVB framework provides a well-suited work-
bench for advanced applications of the VIC model, promis-
ing to further leverage the value of VIC-5 in hydrology and
related ﬁelds.
1
Introduction
Enhancements in computational capabilities have alleviated
the restrictions on the granularity with which natural pro-
cesses can be depicted. The development of hydrological
models, from conceptual lumped models to physical dis-
tributed models, over the last decade reﬂects this trend
(Beven, 2002). As a result, the new generation of distributed
hydrological models broadens the range of their application,
evolving from a basic rainfall-runoff response analysis to
roles in water resource management, ﬂood risk management,
and serving as the land surface models (LSMs) in the cou-
pling framework with the general circulation models (GCMs)
(Sun et al., 2023; Wang et al., 2023). Typically, the Variable
Inﬁltration Capacity (VIC) large-scale distributed hydrolog-
Published by Copernicus Publications on behalf of the European Geosciences Union.



<a id="pdf-page-02"></a>

## PDF page 2

10504
X. Zheng et al.: Easy VIC Build: a Python framework for VIC
ical model has been reﬁned from version 4 to 5 in the re-
cent period. This development enhanced its LSM features,
including the separation of the physical core, the division of
four types of drivers (i.e., Classic, Image, CESM, and Python
drivers), and its ability to use the more universal NetCDF for-
mat data for model data transfers (Hamman et al., 2018). Al-
though the core physical mechanisms remain unchanged, this
restructuring is historically signiﬁcant. It prolongs the lifecy-
cle of the VIC model, making it more suitable for modern
applications and better equipped for deployment in various
ofﬂine or coupled environments (Wang et al., 2024; Broman
et al., 2024).
However, deploying VIC entails a series of laborious and
technically complex tasks, including model conﬁguration, in-
put data preparation, and parameter calibration. These re-
quirements can limit its broader use and the development
of more advanced applications. The widespread adoption of
the Soil and Water Assessment Tool (SWAT) illustrates the
value of accessible deployment tools: its intuitive interface
and integration with geographic information systems (GIS)
have helped users overcome practical implementation chal-
lenges (Qiu et al., 2017). VIC presents a different situation.
It is distributed primarily as source code, leaving users to
preprocess data themselves and rely on external tools to ex-
tract spatial information. As a result, conﬁguring VIC across
computing environments and spatial scales remains a largely
manual process.
Workﬂow-based deployment provides a structured and
transparent means of enhancing the reproducibility of hy-
drological modelling studies, while also improving mod-
elling efﬁciency by reducing the effort required for otherwise
cumbersome deployment procedures (Knoben et al., 2022).
These beneﬁts, which are particularly valuable for experi-
ments spanning multiple research domains or spatiotempo-
ral scales, allow researchers to devote more attention to pro-
cess understanding and scientiﬁc questions rather than im-
plementation details (Tang et al., 2025). However, workﬂow-
based deployment frameworks speciﬁcally designed for VIC
remain scarce. One notable exception is the VIC-Automated
Setup Toolkit (VIC-ASSIST), developed by Wi et al. (2017)
in the MATLAB environment. Through a carefully designed
graphical user interface, VIC-ASSIST enables users with
limited programming and modelling experience to deploy
the VIC model rapidly for a speciﬁed study region. De-
spite its ease of use, the tool relies on proprietary third-
party software, such as MATLAB and ArcGIS, uses sev-
eral ﬁxed conﬁguration settings, including a restriction to
three soil layers, and supports only VIC-4. These limita-
tions reduce its portability, ﬂexibility, and applicability for
advanced modelling applications based on the more recent
VIC-5 version. Another example is TONIC, a Python-based
processing toolbox developed by the VIC development group
(https://github.com/UW-Hydro/tonic, last access: 2 Novem-
ber 2026). TONIC was intended to provide a broader set of
tools for VIC, but its available functionality remains limited
to a small number of tasks, such as plotting and data format
conversion, and the toolbox has not been updated for several
years. It therefore does not currently provide a useful work-
ﬂow for reproducible VIC deployment.
More recently, CyberWater has attracted attention as a
general graphical workﬂow environment for VIC applica-
tions (Salas et al., 2020; Bieger et al., 2025). Developed as an
open data and open model cyberinfrastructure, CyberWater
uses the visual workﬂow system VisTrails to integrate het-
erogeneous data sources and models through conﬁgurable
graphical modules. Users can construct VIC workﬂows by
connecting data and model agents, with minimal program-
ming required. It is among the most fully developed VIC de-
ployment frameworks currently available and has been intro-
duced through several training workshops, which has helped
establish a user base within the VIC community. However,
the high level of encapsulation inherent in this software-
based design can constrain extensions for more advanced
modelling applications, such as spatial parameter estimation
through regionalization. Under its current design, users can
modify or extend CyberWater only by inserting individual
pieces of Python code through the PythonSource module,
with limited access to the underlying deployment compo-
nents and workﬂow structure. The need to install and main-
tain the CyberWater environment may also impose additional
learning and storage requirements. A complementary code
based framework would therefore remain useful, particularly
for advanced users who require direct control over deploy-
ment components or prefer to work without installing an ad-
ditional software platform.
In the absence of a shared workﬂow for ﬂexible and repro-
ducible VIC deployment, differences in data processing and
ﬁle organization can hinder the effective application of the
model and make it difﬁcult for users to exchange and build
on one another’s work. To address this need, we introduce
Easy VIC Build (EVB), an open-source Python framework
for deploying VIC-5 that integrates data preparation, model
conﬁguration, and ﬁle organization within a common work-
ﬂow. It is implemented entirely in Python, requires no pro-
prietary software, and can be extended through the broader
Python ecosystem, for example, by incorporating packages
that implement various optimization algorithms. EVB adopts
a loosely coupled, object-oriented design based on the sepa-
ration of concerns (SoC) principle, consistent with the work-
ﬂow blueprint proposed by Knoben et al. (2022). By preserv-
ing the modularity of individual components, this design pro-
vides ﬂexibility to extend the framework further by modify-
ing or replacing any step in the deployment workﬂow without
disrupting the overall architecture. It also enables EVB to ac-
commodate data from diverse sources and in a wide range
of formats. Furthermore, EVB incorporates two advanced
model deployment methods, namely Multiscale Parameter
Regionalization (MPR; Samaniego et al., 2010; Mizukami
et al., 2017) and the General Unit Hydrograph (GUH; Guo,
2022). These capabilities broaden the applicability of EVB
Geosci. Model Dev., 19, 10503–10531, 2026
https://doi.org/10.5194/gmd-19-10503-2026



<a id="pdf-page-03"></a>

## PDF page 3

X. Zheng et al.: Easy VIC Build: a Python framework for VIC
10505
and provide a basis for more advanced VIC modelling appli-
cations. We evaluate EVB across modelling applications of
varying complexity and basin conﬁgurations, focusing on its
deployment efﬁciency and adaptability. The resulting reduc-
tion in model deployment effort may lower technical barri-
ers to VIC use and promote greater consistency in modelling
practices within the VIC community. In this respect, EVB
responds to the CWARHM (Community Workﬂows to Ad-
vance Reproducibility in Hydrologic Modelling) initiative by
translating its principles into a VIC speciﬁc framework for
reproducible model deployment (Knoben et al., 2022).
The remainder of this paper is organized as follows. Sec-
tion 2 describes the design and architecture of the EVB
framework, together with its environmental requirements.
Section 3 presents its main functionalities and the workﬂow
of VIC model deployment. Section 4 provides a description
of the case basins and data collection, while Sect. 5 demon-
strates several modelling applications based on EVB. Sec-
tion 6 discusses the opportunities and challenges of spatial
parameter estimation in distributed hydrological models and
examines the positioning and scope of EVB. Finally, Sect. 7
presents the conclusions.
2
Framework design and environmental requirements
In this section, we present the design philosophy and basic
architecture of the Easy VIC Build (EVB) framework. The
required runtime environment will also be described in this
section to help users with conﬁguration.
2.1
Architecture of the EVB
Figure 1 shows the architecture of the EVB framework. In
brief, it is built on the following premises: (a) the tools
subpackage, which provides foundational functions to sup-
port the core operations of other modules; (b) the workﬂow
for VIC model deployment, along with the associated seven
modules; and (c) the Evb_dir class for managing the direc-
tory structure of the generated ﬁles. Through this architec-
ture, the EVB framework enables users to deploy the VIC
model with ﬂexibility across diverse conﬁgurations.
Here, we highlight the advantages of this architectural
design, speciﬁcally its object-oriented programming and
loosely coupled structure. This is achieved by decompos-
ing various functionalities into separate classes, functions,
modules, and subpackages, allowing the users to modify and
extend the framework as needed at any time. For example,
the addition of a new forcing data source can be accommo-
dated by overriding the relevant methods of the data process-
ing class, without modifying other components. These design
choices are consistent with the principles of reproducibility,
grouping, isolation, and sharing highlighted by Hamman et
al. (2018) and Knoben et al. (2022). Below, we introduce sev-
eral classes that constitute the core of the EVB architecture,
along with the underlying concepts.
2.1.1
Two fundamental classes for geographic
information: Grids and Basins
Each deployed hydrological model is intrinsically linked to a
speciﬁc region (or basin) and a corresponding horizontal dis-
cretization, both of which embed spatial information that can
be mapped to other information, such as soil properties. Typ-
ically, the region is represented by a shapeﬁle within a GIS,
either supplied by the user or derived through a relevant basin
delineation method. Meanwhile, horizontal discretization is
commonly achieved using a structured array of rectangular
grids.
To enable an object-oriented representation within this
framework, we constructed two subclasses, termed Basins
and Grids, which inherit from the GeoDataFrame class pro-
vided by the GeoPandas package (Jordahl et al., 2020). In
this way, they inherit the advantages and functionality of their
parent class, such as convenient plotting and I/O (i.e., input
and output) capabilities. These two subclasses provide a uni-
ﬁed representation of the two types of geographic informa-
tion mentioned above, and they act as proxies for regions and
grids while sharing their geographic information throughout
the model deployment workﬂow. From an architectural de-
sign perspective, they serve as the foundation for data pro-
cessing classes (hereafter dpc classes), thereby enabling in-
terfaces for interaction with other information or data.
2.1.2
Information level division of modelling scale and
the data processing classes
A hydrological model is an integration of information from
multiple scales. For the VIC model, information from both
ﬁner scales (e.g., land surface information at the kilometer
level) and coarser scales (e.g., meteorological forcing infor-
mation at tens-of-kilometers level) must be uniﬁed to a pre-
deﬁned, singular modelling scale. It is essential for modelers
to clearly distinguish between the scales of different infor-
mation. Here, we adopt the concept proposed by Samaniego
et al. (2010), who divided the spatial scales into three levels:
level-0, level-1, and level-2. In brief, information at level-0
is used to describe sub-grid variability of basin characteris-
tics at ﬁner scales, such as topography and soil properties.
Level-1 is associated with the modelling scale and represents
the scale at which the primary hydrological processes are
focused. Finally, level-2 corresponds to the meteorological
forcing scale. Here, we further introduce a level-3 represen-
tation to capture basin scale information, such as watershed
characteristics and outlet runoff. This multiscale classiﬁca-
tion facilitates the integration of information across different
spatial scales and provides a basis for implementing the Mul-
tiscale Parameter Regionalization (MPR) technique. Build-
ing on the information level division, we established an ab-
https://doi.org/10.5194/gmd-19-10503-2026
Geosci. Model Dev., 19, 10503–10531, 2026



<a id="pdf-page-04"></a>

## PDF page 4

10506
X. Zheng et al.: Easy VIC Build: a Python framework for VIC
Figure 1. The architecture of the Easy VIC Build (EVB) framework. (a) The tools subpackage, along with its structure, forms the essential
foundation that underpins the functionality and operation of other modules. (b) The workﬂow for VIC model deployment and related modules.
(c) The ﬁle tree structure generated by the EVB framework, which is managed by the Evb_dir class, contains the information for the
deployment of the VIC model. The core modules or classes are marked in red.
stract base class for data processing and subsequently imple-
mented several VIC-speciﬁc subclasses, collectively refer to
as dpc classes (Fig. 1a). They share a similar structure but
encompass different information at diverse scales. Each dpc
class contains a Basins and a Grids instance as attributes to
represent geographic information at their respective scale.
2.2
Environmental requirements
The EVB framework is fully developed in Python and entails
certain basic environmental requirements. All the required
environments are open-source and easily accessible. To assist
users in conﬁguration, we grouped the required environments
into three categories based on their functionality: (a) basic
computation and visualization, (b) geospatial data process-
ing, and (c) optimization. Table 1 lists the names and sources
of these Python packages. We also provide a pyproject.toml
ﬁle in the source code, aligned with the latest Python stan-
dards, to simplify the environment setup.
3
Functionalities of the EVB
To make this study self-contained and easy to follow, ba-
sic descriptions, where necessary, of the functionalities of
the EVB are provided in this section. Prior to describing the
workﬂow of VIC deployment in the EVB, it is important to
ﬁrst introduce two related techniques.
3.1
Multiscale Parameter Regionalization technique
The Multiscale Parameter Regionalization (MPR) technique
was pioneered by Samaniego et al. (2010), with the aim
of proposing a method for the parameter estimation of dis-
tributed hydrological models at multiple scales. A distinctive
feature of MPR is the combination of the transfer function
and scaling operator. Following the information level divi-
sion approach described earlier, at level-0, basin characteris-
tics such as soil properties are transferred into effective pa-
rameters via the transfer function, after which the scaling op-
erator is applied to scale these parameters to level-1. During
this process, a set of spatially invariant, quasi-scale indepen-
dent, scalar global parameters is used (hereafter referred to
Geosci. Model Dev., 19, 10503–10531, 2026
https://doi.org/10.5194/gmd-19-10503-2026



<a id="pdf-page-05"></a>

## PDF page 5

X. Zheng et al.: Easy VIC Build: a Python framework for VIC
10507
Table 1. A summary of the EVB framework environmental requirements.
Category
Package
Name
Functionality
Reference
Source (last access: 2 November
2026)
Basic computation
and visualization
NumPy
Arrays and operations
Harris et al. (2020)
https://numpy.org/
Pandas
Data frames and operations
McKinney (2011)
https://pandas.pydata.org/
Matplotlib
Plotting
Hunter (2007)
https://matplotlib.org/
SciPy
Scientiﬁc computing
Virtanen et al. (2020)
https://github.com/scipy/scipy
tqdm
Progress bar
Da Costa-Luis (2019)
https://github.com/tqdm/tqdm
Geospatial data
processing
GeoPandas
Geospatial data processing
and geometric operations
Jordahl et al. (2020)
https://geopandas.org/
netCDF4
Processing NetCDF format
data
Rew and Davis
(1990)
https://github.com/Unidata/
netcdf4-python
Xarray
Processing
multidimensional arrays
and NetCDF format data
Hoyer and Hamman
(2017)
https://github.com/pydata/xarray
Rasterio
Processing gridded raster
datasets
Gillies (2013)
https://github.com/rasterio/rasterio
Cartopy
Spatial plotting and spatial
reference
Met Ofﬁce
(2010–2015)
https://github.com/SciTools/cartopy
Whitebox-
Workﬂows
Hydrological analysis
Lindsay and Wu
(2021)
https://www.whiteboxgeo.com/
products-wbw.html
Optimization
DEAP
Evolutionary computation
framework
Fortin et al. (2012)
https://github.com/deap/deap
as g-parameters), making calibration possible and enhancing
its applicability.
Notably, the feasible ranges of the g-parameters are con-
strained based on previous transfer-function studies, ensuring
physically meaningful parameter bounds rather than arbitrary
assignments. For example, according to the work of Cosby et
al. (1984), the relationship between saturated hydraulic con-
ductivity (KS) and soil texture can be expressed as follows:
logKs = 0.0126fsand −0.0064fclay −0.6,
(1)
where fsand denotes the sand content fraction and fclay de-
notes the clay content fraction. Using this empirical relation-
ship as prior knowledge, a transfer function incorporating the
g-parameters can be established, allowing KS to be inferred
from soil texture:
Ks = 10g1+g2fsand+g3fclay,
(2)
where g represents the g-parameters, and their feasible
ranges (Table A1) can be obtained by proportionally scaling
the coefﬁcients from the original equation. Here, g1, g2, and
g3 correspond to g6, g7, and g8 in Table A1, respectively.
Additionally, we extended the transfer functions to include
parameters of the routing-module. Speciﬁcally, the ﬂow ve-
locity and diffusion coefﬁcient were regionalized based on
grid-level river network information using mapping relation-
ships reported in previous studies (Chen et al., 2019; Yang et
al., 2016), resulting in spatially distributed parameter ﬁelds
as formulated below:
v = g1accg2Sg3,
(3)
D = g4dv,
(4)
where acc is the accumulated upstream area, and S denotes
the mean slope angle, d is the ﬂow distance within each grid.
The MPR technique has been successfully applied to pa-
rameter estimation in various distribution hydrological mod-
els, including but not limited to the VIC and mHM models
(Rakovec et al., 2016; Zink et al., 2017). All these studies
have consistently demonstrated that the parameters estimated
by MPR exhibit a certain degree of transferability. A recent
study by Mizukami et al. (2017) is an important starting point
for this study. They implemented the MPR technique for the
VIC model using Fortran and generated parameter estimates
for a large sample of basins across the CONUS. The EVB
framework proposed here partially builds upon the transfer
functions they used, with one improvement being its imple-
mentation in Python and in a modular, object-oriented man-
ner rather than the original Fortran functional programming
approach. The transfer functions used for the VIC model-
speciﬁc parameterization in this study are detailed in Ta-
ble A2 in the Appendix.
Within the EVB framework, the MPR method serves as
a core module for VIC parameter estimation during the
model deployment process. It offers the following advan-
tages: (1) a user-friendly parameter estimation approach,
https://doi.org/10.5194/gmd-19-10503-2026
Geosci. Model Dev., 19, 10503–10531, 2026



<a id="pdf-page-06"></a>

## PDF page 6

10508
X. Zheng et al.: Easy VIC Build: a Python framework for VIC
with all parameter-related knowledge aggregated within the
transfer function; (2) some extent of parameter transferability
across scales and regions; and (3) the consideration of the in-
ﬂuence of basin characteristics on parameters, making them
more physically meaningful.
3.2
General Unit Hydrograph technique
The Unit Hydrograph (UH) concept is a classical concept in
hydrology, ﬁrst introduced by Sherman (1932). Fundamen-
tally, the rainfall–streamﬂow transformation is represented
using a convolution-based transfer function model (TFM).
Owing to its simple structure and computational efﬁciency,
it can serve as an effective black-box routing approach. The
RVIC routing model integrated within the VIC source code
is a variant of the UH (Lohmann et al., 1996), which requires
a grid UH for its parameter derivation.
Over the past decades, various forms of UH have been
developed, such as the Nash UH based on a two-parameter
Gamma distribution and the Soil Conservation Service (SCS)
dimensionless UH. Among these forms, a General UH
(GUH) introduced by Guo (2022) has a particular appeal as
it has explicit analytical expressions:
u(t) = dg
dt = µ
tp
x(1 + mx)−(1+1/m),
(5)
g(t) = 1 −(1 + mx)−1/m,
(6)
x(t) = exp

µ
 t
tp
−1

,
(7)
where tp is the peak ﬂow time; m is a dimensionless recessing
coefﬁcient determined by downstream water surface condi-
tions; and µ is the rising coefﬁcient related to the basin char-
acteristics. This analytical expression provides high ﬂexibil-
ity to the GUH and has been demonstrated to exhibit high
consistency with traditional methods (Guo, 2022). In this
study, the GUH is employed as the default grid UH to derive
the RVIC parameters. Its shape is controlled by the above
three parameters, which are treated as free parameters to be
calibrated. To enhance ﬂexibility and user conﬁgurability, the
Nash UH is also implemented as an optional alternative.
3.3
Workﬂow for VIC model deployment
Figure 1b presents the VIC model deployment workﬂow
within the EVB framework, which consist of seven se-
quential steps. This deployment process follows the guide-
lines outlined in the ofﬁcial VIC documentation (https://vic.
readthedocs.io/, last access: 2 November 2026) and focuses
on the image driver version of VIC-5. The workﬂow is de-
scribed in detail below, with all ﬁles involved in the de-
ployment process managed through EVB’s built-in Evb_dir
class. This class provides uniﬁed path management for the
deﬁnition, modiﬁcation, and transfer of ﬁle and directory
paths, thereby ensuring consistent and efﬁcient ﬁle handling
throughout the deployment.
The workﬂow ﬁrst processes the required spatial and at-
tribute data according to the selected modelling domain and
spatial discretization. Users construct Grids and Basins in-
stances and provide them to the corresponding dpc instances,
where data source-speciﬁc extraction and processing are per-
formed. The resulting basin- and grid-level information is
stored as instance attributes for subsequent deployment steps.
Based on the processed level-1 data, the build_Domain util-
ity then generates the VIC domain ﬁle in NetCDF format,
including grid area, basin fraction, and grid-edge informa-
tion.
VIC parameter ﬁles are subsequently generated using the
MPR-based parameterization scheme embedded in EVB.
The scheme maps level-0 basin characteristics to spatially
distributed parameters at the selected modelling scale, while
the g-parameters can be calibrated to account for basin-
speciﬁc conditions. Meteorological forcing is generated from
the processed dpc instances using the buildMeteForcing
function. The required VIC forcing variables are prepared
and converted when necessary, for example, deriving va-
por pressure from speciﬁc humidity and wind speed from
its zonal and meridional components. The resulting forcing
ﬁles are stored in NetCDF format and can be directly used
by VIC.
For runoff routing, EVB uses the Python implementation
of RVIC to generate routing parameter ﬁles. This proce-
dure ﬁrst derives the hydrological topology from the level-1
DEM and then generates the required routing inputs, includ-
ing the pour point and unit hydrograph. Users can select ei-
ther the Nash or GUH unit hydrograph, while ﬂow velocity
and diffusion parameters can be regionalized using the MPR
scheme and calibrated when required. A global parameter ﬁle
is ﬁnally generated and managed through the GlobalParam-
Parser, which facilitates the speciﬁcation and modiﬁcation of
model input/output paths and runtime options.
The ﬁnal step is VIC model calibration. Although MPR
provides spatially distributed parameter estimates, calibra-
tion remains necessary to account for uncertainties in region-
alized parameters and their scaling across spatial resolutions.
EVB provides both the Covariance Matrix Adaptation Evolu-
tion Strategy (CMA-ES; Hansen and Ostermeier, 2001) and
the Non-dominated Sorting Genetic Algorithm II (NSGA-
II; Deb et al., 2002) through the DEAP library for single-
and multi-objective calibration, respectively, allowing users
to calibrate selected model parameters against streamﬂow
and, where available, additional hydrological observations.
4
Case basins and data collection
To illustrate the efﬁcacy of the EVB framework in facilitat-
ing the ﬂexible deployment of the VIC model, we designed
two basin setups, each representing a typical research sce-
nario. The former exempliﬁes the increasingly popular large-
sample basin research paradigm (Yeste et al., 2024), whereas
Geosci. Model Dev., 19, 10503–10531, 2026
https://doi.org/10.5194/gmd-19-10503-2026



<a id="pdf-page-07"></a>

## PDF page 7

X. Zheng et al.: Easy VIC Build: a Python framework for VIC
10509
the latter corresponds to the more traditional site-speciﬁc ap-
proach in hydrological studies. Then, these two basin setups
were used as test cases to assess the performance and efﬁ-
ciency of the EVB-VIC modelling framework across multi-
ple hydrological applications. The subsequent section delin-
eates the basin setups and the requisite data for model imple-
mentation.
4.1
Basin setup A: case basin from large-sample
dataset
In response to the call for large-sample hydrological research
highlighted by Gupta et al. (2014), we assess whether the
EVB framework can contribute to this research direction.
To this end, we selected a case basin from the widely used
Catchment Attributes and Meteorology for Large-sample
Studies (CAMELS) dataset (Newman et al., 2015; Addor
et al., 2017) to demonstrate the implementation of VIC
modelling within the EVB framework. Employing a simple
model setup with streamﬂow-only calibration, we investi-
gated the parameter transferability to evaluate the efﬁciency
of applying EVB in large-sample basin contexts. The case
basin is located within Missouri, USA, and is known as the
Gasconade River Basin (GRB; USGS gauge ID: 06934000),
with a total drainage area of approximately 8268 km2. Fig-
ure 2 provides an illustrative map of the basin, showcasing
the topography, outlet, and land surface properties in the area.
The local temperate continental climate is typical and char-
acterized by distinct seasonal variations. Under the combined
effects of climate, topography, and vegetation, streamﬂow in
this area exhibits pronounced seasonal variability, with the
peak ﬂow occurring in the spring and a low ﬂow observed in
the late summer and autumn. Notably, the current EVB im-
plementation, once demonstrated in this case basin, can be
seamlessly extended to the entire CAMELS basin collection.
4.2
Basin setup B: single site-speciﬁc basin
Beyond large-sample applications, we further assess the
adaptability of the EVB to the single site-speciﬁc basin setup,
a typical case in which researchers deﬁne or customize their
own study domain. Within this setup, a more complex multi-
objective calibration was employed, alongside an in-depth
examination of the physical plausibility of the spatial pa-
rameter distributions. Here, we selected the Jing River Basin
(hereafter referred to as JRB), with a drainage area of ap-
proximately 45 400 km2, as the case basin. It represents a
markedly different hydroclimatic setting compared to GRB,
characterized by a typical arid to semi-arid climate and land
use condition representative of northern China (Fig. 3).
4.3
Data collection
4.3.1
Datasets used in basin setup A
The extracted information on daily streamﬂow, basin bound-
aries, and outlet location of GRB from the CAMELS dataset
provides essential input for deploying the VIC model. Other
distributed data are also required. First, the hourly forc-
ing, including precipitation, downward longwave radiation,
downward shortwave radiation, surface pressure, speciﬁc hu-
midity, air temperature, and wind speed, was acquired from
Phase 2 of the North American Land Data Assimilation Sys-
tem (NLDAS-2) forcing dataset with a spatial resolution of
0.125° and covering the period from 1998 to 2010 (Xia et al.,
2012). This dataset was originally developed to force sev-
eral LSMs, including VIC, and it is derived from the anal-
ysis ﬁelds of NCEP North American Regional Reanalysis
(NARR). It has been validated in a range of hydrological
modelling studies, demonstrating robust applicability (Sun et
al., 2021; Yan et al., 2023).
Second, several datasets were collected to describe the
static features of the underlying surface (i.e., soil, topogra-
phy, land cover type, and vegetation). Speciﬁcally, the soil
texture (i.e., the proportions of sand, loam, and clay) and the
bulk density of 11 soil layers (ranging from 0 to 2.5 m in
depth) were obtained from the conterminous United States
(CONUS-SOIL) dataset (Miller and White, 1998). The data
from the Shuttle Radar Topography Mission (SRTM) Dig-
ital Elevation Model (DEM) V4.1 (90 m) were used to de-
scribe the topography (Jarvis et al., 2008). The 1 km grid-
ded global land cover dataset from the University of Mary-
land (UMD Land Cover) provides information on 14 land
cover classes (Hansen et al., 2021). Vegetation information
includes monthly data on the partial vegetation cover fraction
(fcanopy), the leaf area index (LAI), and the albedo. Follow-
ing previous studies, the fcanopy can be derived from the
Normalized Difference Vegetation Index (NDVI) using the
following formula (Bohn and Vivoni, 2019):
fcanopy =
 NDVI −NDVImin
NDVImax −NDVImin
2
.
(8)
On
this
basis,
multi-year
data
for
albedo,
NDVI,
and LAI were extracted from several derived Moderate
Resolution Imaging Spectroradiometer (MODIS) products
(MCD43D51.061, MOD13A3.061, and MOD15A2H.061)
and mosaicked into monthly values. Finally, the four-layer
soil temperature from the ERA5 Land product is extracted
and averaged to serve as the bottom boundary condition for
the soil heat ﬂux in the VIC model.
4.3.2
Datasets used in basin setup B
For site-speciﬁc VIC modelling application, we incorpo-
rated additional datasets applicable to the JRB, alongside the
aforementioned global datasets. These include SoilGrids1km
https://doi.org/10.5194/gmd-19-10503-2026
Geosci. Model Dev., 19, 10503–10531, 2026



<a id="pdf-page-08"></a>

## PDF page 8

10510
X. Zheng et al.: Easy VIC Build: a Python framework for VIC
Figure 2. Overview of the Gasconade River Basin. (a) Location within Missouri, USA. (b) Topography, river network, and outlet location.
(c) Dominant land cover classes according to the University of Maryland Global Land Cover dataset (Hansen et al., 2021). (d) Averaged
NDVI from the MOD13A3.061 dataset (Didan, 2021). (e) Watershed grid discretization at modelling scale (i.e., 12km × 12km).
for detailed soil property information (Hengl et al., 2014;
Poggio et al., 2021) and the China Meteorological Forcing
Dataset (CMFD) for localized meteorological forcing (He et
al., 2020). The latter provides high spatiotemporal resolu-
tion (0.1°, 3 hourly) data for seven essential variables across
China, making it well-suited for constructing meteorologi-
cal forcing inputs required by the VIC hydrological model in
JRB.
As mentioned above, we considered different complemen-
tary objectives during the calibration process. On the one
hand, we evaluated the model’s ability to reproduce the tem-
poral dynamics of streamﬂow by comparing the simulated re-
sults with in situ observations from the Zhangjiashan hydro-
logical station (108.60° E, 34.63° N; Fig. 3a). On the other
hand, we assessed its capability to capture the patterns of
actual evaporation and soil moisture. The reference data of
these two variables were obtained from the Global Land
Evaporation Amsterdam Model (GLEAM) dataset (Martens
et al., 2017). Since the GLEAM dataset employs a concep-
tual water balance soil module, the surface (0–10 cm) and
root-zone (10–100 cm) soil moisture were aggregated to es-
timate total soil moisture, so as to allow a comparison with
the VIC model outputs. In this context, analyzing the patterns
consistency between the simulated and reference data proves
more meaningful than direct magnitude comparisons.
The datasets listed above are publicly available and
widely used in hydrological modelling. An overview of these
datasets is provided in Table 2.
5
Modelling Applications based on the EVB
5.1
VIC Model deployment
The VIC model instances were deployed via the EVB frame-
work at multiple spatial resolutions (i.e., 6, 8, and 12 km) in
basin setup A, and at a ﬁxed resolution (i.e., 13.8 km) in basin
setup B. The spatial resolutions of level-0 and level-2 are de-
termined based on the data availability and are set to 1 km
and 0.125°, respectively. The data listed in Table 2 were re-
sampled to the corresponding spatial resolutions, and the in-
put ﬁles required for running VIC were generated following
the deployment workﬂow described above.
To provide a full narrative of the VIC deployment, there
are two conﬁgurations that need to be clariﬁed – data par-
Geosci. Model Dev., 19, 10503–10531, 2026
https://doi.org/10.5194/gmd-19-10503-2026



<a id="pdf-page-09"></a>

## PDF page 9

X. Zheng et al.: Easy VIC Build: a Python framework for VIC
10511
Table 2. An overview of the datasets used for deploying the VIC model.
Datasets
Description
Resolution
Reference
CAMELS
Large-sample basin datasets providing streamﬂow
observations and basin boundaries
Basin scale
Newman et al. (2015);
Addor et al. (2017)
GLEAM
Actual evaporation and soil moisture dataset
0.25° × 0.25°
Martens et al. (2017)
NLDAS-2
Meteorological forcing dataset
0.125° × 0.125°
Xia et al. (2012)
CMFD
Meteorological forcing dataset
0.1° × 0.1°
He et al. (2020)
CONUS-SOIL
Soil properties dataset
30′′ × 30′′
Miller and White (1998)
SoilGrids1km
Soil properties dataset
1km × 1km
Hengl et al. (2014);
Poggio et al. (2021)
SRTM DEM
Digital elevation dataset
90m × 90m
Jarvis et al. (2008)
UMD Land Cover
Land cover dataset
1km × 1km
Hansen et al. (2021)
MCD43D51.061 BSA
MODIS black sky albedo dataset
1km × 1km
Schaaf and Wang (2021)
MOD13A3.061 NDVI
MODIS NDVI dataset
1km × 1km
Didan (2021)
MOD15A2H.061 LAI
MODIS LAI dataset
500m × 500m
Myneni et al. (2021)
ERA5 Land ST
ERA5 Land soil temperature dataset for four layers
0.1° × 0.1°
Muñoz Sabater (2019)
Figure 3. Overview of the Jing River Basin. (a) Topography,
river network, and outlet location. (b) Watershed grid discretiza-
tion at modelling scale (i.e., 13.8km×13.8km). (c) Dominant land
cover classes according to the University of Maryland Global Land
Cover dataset (Hansen et al., 2021). (d) Averaged NDVI from the
MOD13A3.061 dataset (Didan, 2021).
titioning and parameter calibration. For basin setup A, the
period from 1998 to 1999 served as a warm-up period to en-
sure stable initial conditions. The model was then calibrated
using daily streamﬂow records from 2000 to 2007 to de-
rive the optimal parameter set, with the remaining 3 years
reserved for validation. For the objective function, we use
the KGE metric on streamﬂow, which is a widely recognized
measure of model performance that integrates bias, variance,
and correlation (Gupta et al., 2009). Further evaluation met-
rics, including NSE and PBIAS, are employed to compre-
hensively evaluate model performance during the validation
period (Mizukami et al., 2019). Formally, these metrics can
be calculated using the following formulas:
KGE = 1 −
s
(r −1)2 +
σsim
σobs
−1
2
+
µsim
µobs
−1
2
, (9)
NSE = 1 −
Pn
i=1
 V i
obs −V i
sim
2
Pn
i=1
 V i
obs −Vobs
2 ,
(10)
PBIAS =
Pn
i=1
 V i
obs −V i
sim

Pn
i=1V i
obs
× 100%,
(11)
where σ is the standard deviation; and µ is the mean; V i is
the target variable (i.e., streamﬂow) at time step i; and n is the
length of the sequence. The subscripts sim and obs denote the
simulated and observed values. Both KGE and NSE are for-
mulated such that higher values indicate better model perfor-
mance, with a value of 1 representing the optimal simulation
for each metric. The ﬁnal metric, PBIAS, is used to evaluate
whether the model overestimates (PBIAS < 0) or underesti-
mates (PBIAS > 0) the observed values.
In the case of basin setup B, the years 2008–2009 were al-
located for model warm-up, 2010–2015 for calibration, and
2016–2018 for validation. A special setting in this setup is
that multiple objective functions were formulated to improve
the simulation performance with respect to various aspects of
https://doi.org/10.5194/gmd-19-10503-2026
Geosci. Model Dev., 19, 10503–10531, 2026



<a id="pdf-page-10"></a>

## PDF page 10

10512
X. Zheng et al.: Easy VIC Build: a Python framework for VIC
the VIC model during the calibration process. Besides using
KGE to evaluate streamﬂow and actual evaporation simula-
tion, the model capability to reproduce the patterns of soil
moisture was assessed via the Pearson correlation coefﬁcient
(R), which is formulated as follows (Wambura et al., 2018):
R =
Pn
i=1
 V i
obs −Vobs
 V i
sim −Vsim

qPn
i=1
 V i
obs −Vobs
2qPn
i=1
 V i
sim −Vsim
2 ,
(12)
where V i is the target variable at time step i and the overbar
indicates the average.
Both basin setups used a two-year warm-up period to al-
low the model states, particularly soil moisture, to reach sta-
ble initial conditions. This period length was guided by previ-
ous studies and established modelling practice. For example,
Miao and Wang (2020) found that soil moisture at nine rep-
resentative grid cells had largely reached equilibrium after
two years when developing a VIC based land surface hydro-
logical dataset for China. Several other studies have likewise
used warm-up periods of one to three years (Nicolle et al.,
2014; Qiu et al., 2017; Mei et al., 2023). Drawing on this ev-
idence and considering data availability, we selected a two-
year warm-up period to maintain a practical balance among
the warm-up, calibration, and validation periods. Simulated
runoff remained relatively stable during the early part of the
subsequent simulation period, with no pronounced extreme
values, further supporting this choice.
In this study, parameter calibration was performed using
the CMA-ES and NSGA-II algorithm implemented in the
EVB, as described in Sect. 3.3. The CMA-ES algorithm is
conﬁgured with a population size of 40, and the initial global
step size (σ) is set to 0.4. The NSGA-II algorithm is conﬁg-
ured with a population size of 20, a crossover probability of
0.7, and a mutation probability of 0.2. Polynomial mutation
and simulated crossover are employed. To mitigate potential
identiﬁability issues arising from a large number of free pa-
rameters, we ﬁxed some of the physical parameters and intro-
duced a simpliﬁed calibration set, reducing the free parame-
ters from 44 to 15. A substantial body of research (Liang et
al., 1994; Gou et al., 2020; Gu et al., 2021; Cortés-Salazar
et al., 2023; Yeste et al., 2024), together with widespread
VIC modelling practice, supports the selection of this re-
duced parameter set as comprising parameters commonly
identiﬁed as sensitive. All 15 free parameters (Table A3) are
treated equivalently within a parameter pool and sampled by
Latin hypercube sampling (LHS) to partition the parameter
space into equiprobable regions with representative samples,
thereby ensuring efﬁcient coverage of entire parameter range
(McKay et al., 1979).
The optimization was performed for a maximum of 200
generations and stopped upon convergence, with the optimal
parameters selected according to the maximum KGE in basin
setup A. For the multi-objective calibration in basin setup B,
a best Pareto front comprising multiple non-dominated op-
timal solutions was generated, from which a solution ex-
hibiting a relatively balanced trade-off among objectives was
manually selected as the ﬁnal parameter set. The conver-
gence process of the single-objective calibration and the
Pareto front curves from the multi-objective calibration are
provided in Figs. B1 and B2, respectively.
Noteworthily, all experiments in this study were performed
on a laptop with 32.0 GB of RAM, with an AMD Ryzen
7 8845H 3.80 GHz processor, and running Ubuntu 20.04.1
LTS (virtual machine). To illustrate the computational efﬁ-
ciency of EVB, we used the built-in Logger class to record
the average time required for each deployment step across
the three spatial resolutions considered in the ﬁrst case ap-
plication (i.e., GRB), as described later; the results are re-
ported in Table 3. The Logger class automatically records the
execution time of each step and generates messages at pre-
deﬁned logging levels, providing traceability throughout the
model deployment process. Building dpc instances (57 % of
the total runtime) and processing meteorological forcing data
(41 %) are the primary time-consuming steps, but both need
to be executed only once for each modelling application and
can thereafter be saved to persistent storage for convenient
reuse. Because these operations are performed on a grid-cell
basis, their computational costs increase approximately lin-
early with the number of grid cells as the spatial resolution
becomes ﬁner.
5.2
Modelling application in basin setup A
5.2.1
Parameter transferability across different spatial
scales
Proceeding from the simplest case, we examined the capa-
bility of the coarsest-resolution (i.e., 12 km) VIC conﬁgura-
tion to simulate daily streamﬂow. As shown in Fig. 4, the
seasonal and event-based variations in streamﬂow are gener-
ally well reproduced, although some ﬂuctuations remain in
the simulated time series. The evaluation metrics also indi-
cate a satisfactory performance, with KGE, NSE, and PBIAS
values of 0.60 %, 0.61 %, and −28.67 % for the calibration
period. The corresponding values for the validation period
(0.60 %, 0.63 %, and −5.92 %) indicate no substantial degra-
dation in performance. We further evaluated model perfor-
mance separately for low-ﬂow (< 30th percentile) and high-
ﬂow (> 70th percentile) regimes, deﬁned based on the total
streamﬂow range. In this way, a consistent pattern in model
behaviour emerged across different periods, dominated by a
pronounced overestimation during low-ﬂow conditions and
a slight underestimation during high-ﬂow conditions (right
panels in Fig. 4). Such behaviour was also appreciated in the
detailed analyses of previous studies (Wenger et al., 2010;
Lehmann et al., 2022). Overall, the above analysis indicates
that the streamﬂow simulation performance is acceptable.
We next evaluate the transferability of parameters across
spatial scales – a key feature of EVB’s deployment potential
to support VIC applications under different spatial conﬁgu-
Geosci. Model Dev., 19, 10503–10531, 2026
https://doi.org/10.5194/gmd-19-10503-2026



<a id="pdf-page-11"></a>

## PDF page 11

X. Zheng et al.: Easy VIC Build: a Python framework for VIC
10513
Table 3. Time consumption for EVB deployment workﬂow.
Step
Deployment Step
Description
Time Spent (s)
No.
12 km
8 km
6 km
1
Build dpc instances
Initialize data processing classes for handling input data
3251
7230
12 700
2
Build domain ﬁle
Generate domain ﬁle
9
22
36
3
Build VIC parameter ﬁles
Generate parameter ﬁles at level-0 and level-1 scales
5
11
20
4
Build meteorological forcing ﬁles
Process and format meteorological data inputs
2315
5190
9200
5
Build RVIC parameter ﬁles
Prepare parameter ﬁles required by the RVIC routing model
18
39
71
6
Build global parameter ﬁle
Generate global parameters to control the VIC model run
1
1
1
7
Run VIC-RVIC coupled model
Perform one run of the VIC-RVIC coupled model
8
16
28
8
Sample and regenerate parameter ﬁles
Perform one round of parameter sampling and regeneration during
calibration
5
8
12
Figure 4. Comparison of daily simulated streamﬂow from the 12 km-resolution VIC model against observations during the calibration period
(top two panels) and validation period (bottom two panel). Low-ﬂow and high-ﬂow thresholds are deﬁned as 30th and 70th percentiles of the
total ﬂow range, respectively.
rations. To this end, the 15-parameter set calibrated at 12 km
resolution was transferred to 6 and 8 km models (hereafter
denoted as VIC-6, VIC-8, and VIC-12). The resulting sim-
ulations were then compared to access parameter transfer-
ability. Figure 5 provides an intuitive comparison of model
performance in streamﬂow simulation through Taylor dia-
gram analysis. Both panels of the ﬁgure suggest that pa-
rameters transfer from a coarser resolution (12 km) to ﬁner
resolutions (6 and 8 km) preserves model performance, as
evidenced by the close clustering of three points in Tay-
lor diagram space. Figures C1 and C2 present the simu-
lated hydrographs and corresponding evaluation metrics for
the VIC-8 and VIC-6 models. Although calibration-period
performance of transferred models declined relative to VIC-
12, it remained within acceptable thresholds (KGE > 0.50,
NSE > 0.58). Importantly, no degradation occurred during
the validation period, with both KGE and NSE of transferred
models exceeding 0.62. Such parameter transferability was
achieved through the MPR technique, which links different
spatial scales using the same underlying input data at level-0
and the corresponding transferred g-parameters.
5.2.2
Distributed simulations of surface runoff and
baseﬂow
Surface runoff and baseﬂow are recognized as the domi-
nant hydrological components governing high-ﬂow and low-
https://doi.org/10.5194/gmd-19-10503-2026
Geosci. Model Dev., 19, 10503–10531, 2026



<a id="pdf-page-12"></a>

## PDF page 12

10514
X. Zheng et al.: Easy VIC Build: a Python framework for VIC
Figure 5. Taylor diagrams of daily simulated streamﬂow from the VIC model at three spatial scales (6, 8, and 12 km). Both simulated and
observed values are standardized, with the observed values (REF point) having a standard deviation of 1.0. Blue dashed contours indicate
root mean square error (RMSE) relative to observed benchmarks.
ﬂow conditions, respectively, and are often conceptualized
as rapid response and slow response processes within water-
shed systems (Liu et al., 2012a; Singh et al., 2018). From this
perspective, the analysis presented in the preceding section
raised a critical question: given that the model has demon-
strated scale transferability in hydrograph simulation, does
it also reproduce consistent spatial distributions of runoff
generation processes across different scales? To address this
issue, we selected a representative single-peak ﬂood event
spanning the period of 1 February 2001 to 31 March 2001,
to examine the runoff generation processes across varying
scales. Speciﬁcally, we focus on the distributed simulations
of particular components – namely, the surface runoff dur-
ing the rising period and the baseﬂow during the recession
period.
The event-based simulation results are presented in Fig. 6,
showcasing the streamﬂow hydrographs alongside the spatial
distribution of the two runoff components. A clear observa-
tion is that the three simulated hydrographs exhibit remark-
able consistency. The spatial distribution of surface runoff
during the rising phase illustrates the runoff generation pro-
cesses, peaking on 24 February, coinciding with the timing
of the peak rainfall (Fig. 6b), while the routed ﬂow took ap-
proximately two days to reach the hydrograph peak at the
outlet (Fig. 6a). This pattern is consistent across resolutions
without signiﬁcant magnitude variations. In terms of the dis-
tributed simulation of baseﬂow, all models consistently pro-
duced only a minor decrease in the central part of the basin
during the recession period. This indicates that the model in-
terprets this ﬂood event as primarily dominated by surface
runoff, whereas baseﬂow maintaining the multi-year baseline
discharge in the river channel. Another ﬁnding from Fig. 6
is the pronounced underestimation of peak ﬂows, which our
analysis suggests stems from inadequate surface runoff gen-
eration. This could potentially be improved in future calibra-
tions by including peak-ﬂow-focused signature metrics in the
objective function (Mizukami et al., 2019).
5.3
Modelling application in basin setup B
5.3.1
Multi-objective simulation performance
Relying solely on single-objective calibration using outlet
streamﬂow is increasingly considered insufﬁcient to address
the growing demands of the hydrological modelling commu-
nity (Beven, 2024). To support the goal of producing the right
results for the right reasons and to improve model credibil-
ity, it is essential to integrate multiple data sources into the
calibration process. In this section, we explore this potential
application in the JRB basin.
Figure 7 shows the VIC simulation results obtained with
the optimal parameter set derived from a three-objective cali-
bration against streamﬂow, actual evaporation, and soil mois-
ture. It can be seen that streamﬂow performance is acceptable
in both the calibration and validation periods, with KGE ex-
ceeding 0.7 and absolute PBIAS below 3 %, indicating good
simulation of total streamﬂow. However, NSE values below
0.5 indicate that the VIC model performs relatively poorly
in capturing peak ﬂows in the JRB basin, as NSE is partic-
ularly sensitive to high ﬂows (Mizukami et al., 2019; Zhong
et al., 2023). Such behaviour has been documented in ear-
lier VIC modelling studies, especially for arid basins simi-
lar to the JRB (Gou et al., 2020; Lehmann et al., 2022). In
terms of evaporation, the VIC model reproduces the seasonal
variation pattern well (KGE > 0.8), but it tends to overesti-
mate certain summer peaks, as indicated by the red dots for
Geosci. Model Dev., 19, 10503–10531, 2026
https://doi.org/10.5194/gmd-19-10503-2026



<a id="pdf-page-13"></a>

## PDF page 13

X. Zheng et al.: Easy VIC Build: a Python framework for VIC
10515
Figure 6. Scatterplots of daily simulated streamﬂow from the VIC model at three spatial scales (6, 8, and 12 km) against observations.
The total sample is partitioned into low-ﬂow and high-ﬂow subsets for comparative evaluation, with the thresholds set at the 30th and 70th
percentiles of the total ﬂow range.
May–August in this ﬁgure. As the soil depth is adjusted dur-
ing the calibration process, comparing the temporal corre-
lation between simulated and GLEAM SM is more mean-
ingful than compare absolute values at ﬁxed depths, thus
effectively avoiding the conceptual mismatch issue (Liu et
al., 2012b; Chagas et al., 2024). The comparison of stan-
dardized SM values shown in the last row of Fig. 8 indi-
cates good agreement between simulated and observed val-
ues (R > 0.85). Complementing the results presented above,
our previous study (Zheng et al., 2026) also demonstrated the
capability of the EVB-deployed VIC model to support multi-
objective applications through calibration against runoff ob-
servations from multiple gauging stations. Collectively, these
ﬁndings indicate that the EVB framework provides a robust
foundation for ﬂexible and comprehensive hydrological sim-
ulations.
5.3.2
Physical plausibility of spatial parameter patterns
A central concern in hydrological modelling is the reliability
of spatial parameters, which are estimated from MPR in this
study. Interpreting key VIC parameters in physically mean-
ingful term is essential for establishing model credibility and
ensuring “right results for right reason”. Here, we designed
a synthetic single-peak rainfall event lasting two days with
a total precipitation of 100 mm (Table 4), applied uniformly
as the forcing input to the previously calibrated VIC model.
The initial soil moisture was set to 70 % of the basin-average
ﬁeld capacity (θfc) for the upper two soil layers and 80 % of
θfc for the bottom layer, to ensure consistent initial condi-
tions across all grid cells. In this experiment, spatial variabil-
ity arises solely from the model parameters ﬁelds. We there-
fore assess their physical plausibility by examining whether
the resulting parameter-driven runoff patterns are consistent
with general hydrological expectations.
We ﬁrst examined the relationship between total surface
runoff and the abstract variable inﬁltration curve parame-
ter (binﬁlt), which has been identiﬁed in previous studies as
a highly sensitive parameter in the VIC model (Gou et al.,
2020). As shown in Fig. 8, the the spatial distribution of slope
is strongly reﬂected in the runoff map, with areas character-
ized by lower terrain slopes exhibiting reduced runoff gener-
ation, such as the central part of the basin, the northwestern
and southeastern corner. This pattern is physically plausible,
as the general understanding of hillslope hydrological pro-
cesses suggests that relatively ﬂat areas tend to produce less
runoff than steeper mountainous regions. From a computa-
tional perspective, this correspondence arises from the ap-
https://doi.org/10.5194/gmd-19-10503-2026
Geosci. Model Dev., 19, 10503–10531, 2026



<a id="pdf-page-14"></a>

## PDF page 14

10516
X. Zheng et al.: Easy VIC Build: a Python framework for VIC
Figure 7. Daily simulated versus observed values under three-objective calibration, including streamﬂow, actual evaporation (ET), and
standardized soil moisture. The left panels represent the calibration period, and the right panels represent the validation period.
Figure 8. Spatial distribution of (a) total surface runoff, (b) binﬁlt parameter at level-1 scale, (c) binﬁlt parameter at level-0 scale, and
(d) terrain slope.
plication of the MPR technique, in which slope is explicitly
incorporated as an input for estimating the binﬁlt at the level-
0 scale (Fig. 8c). During the subsequent upscaling from the
level-0 to the level-1, binﬁlt governs the partitioning of rainfall
between inﬁltration and surface runoff, with higher values re-
ducing inﬁltration and enhancing surface runoff (Carvalho et
al., 2022). Compared with spatially uniform parameters, the
MPR-based estimates appear to be more physically plausi-
ble.
Next, we focus on the baseﬂow process. As presented in
Fig. 9a, the inﬂuence of topography on runoff is also re-
ﬂected in the total baseﬂow, with low values observed in the
central basin. Moreover, a north–low to south–high gradi-
ent is apparent around 36.375° N, which is in line with the
runoff yield distribution previously simulated using the Wa-
ter and Energy Transfer Processes (WEP) model (Zhang et
al., 2023) and aligns with the regional north–south transition
from semi-arid to semi-humid climatic conditions (Jia et al.,
2015). Computationally, this behaviour is governed by WS –
Geosci. Model Dev., 19, 10503–10531, 2026
https://doi.org/10.5194/gmd-19-10503-2026



<a id="pdf-page-15"></a>

## PDF page 15

X. Zheng et al.: Easy VIC Build: a Python framework for VIC
10517
Table 4. Meteorological conditions of the synthetic single-peak rainfall event.
Time
PRE
TMP
WIND
LWD
SWD
VP
PRS
(LT)
(mm)
(°C)
(ms−1)
(Wm−2)
(Wm−2)
(kPa)
(kPa)
1 Jan 2025 00:00
0
20
3.0
300
600
1.0
101.0
1 Jan 2025 03:00
0
21
3.0
310
650
1.1
101.2
1 Jan 2025 06:00
5
20
2.5
305
500
1.2
101.1
1 Jan 2025 09:00
10
19
2.0
295
300
1.4
100.9
1 Jan 2025 12:00
20
18
1.5
290
200
1.6
100.7
1 Jan 2025 15:00
30
17
1.0
285
100
1.8
100.5
1 Jan 2025 18:00
20
18
1.5
290
200
1.6
100.7
1 Jan 2025 21:00
10
19
2.0
295
300
1.4
100.9
2 Jan 2025 00:00
5
20
2.5
300
500
1.3
101.0
2 Jan 2025 03:00
0
21
3.0
310
600
1.1
101.2
2 Jan 2025 06:00
0
21
3.0
310
600
1.0
101.3
2 Jan 2025 09:00
0
21
3.0
310
600
1.0
101.3
2 Jan 2025 12:00
0
22
3.0
315
650
1.0
101.4
2 Jan 2025 15:00
0
22
3.0
315
650
1.0
101.4
2 Jan 2025 18:00
0
22
3.0
315
650
1.0
101.4
2 Jan 2025 21:00
0
22
3.0
315
650
1.0
101.4
Note: PRE, precipitation; TMP, air temperature; WIND, wind speed; LWD, downward longwave radiation; SWD,
downward shortwave radiation; VP, vapor pressure; PRS, surface pressure.
the proportion at which nonlinear baseﬂow begins (Yeste et
al., 2024) – derived from D3 (Nijssen et al., 2001). In the
drier northern regions with weaker soil water retention, soil
texture leads to lower ﬁeld capacity (θs) values (Fig. 9c–f),
which in turn result in larger estimated WS values, thereby
reducing baseﬂow generation (Fig. 9a and b). This spatial
variability of WS agrees with the expected role of soil wa-
ter availability in controlling nonlinear baseﬂow activation,
highlighting the physical interpretability of the calibrated pa-
rameter.
Finally, the plausibility of the estimated parameters was
assessed through comparison with reference datasets from
prior study. Speciﬁcally, two physically meaningful vari-
ables, ﬁeld capacity (θs) and wilting point (θwp) were evalu-
ated against the Soil Hydraulic Parameters for China released
by Dai et al. (2013), which has been widely adopted in hydro-
logical and land surface modeling applications (Miao et al.,
2020; Gou et al., 2021). The corresponding spatial distribu-
tions are shown in Fig. 10. Clearly, both θs and θwp preserve
the spatial patterns of the reference values after calibration,
with a pronounced south-to-north decreasing gradient that re-
ﬂects the higher soil water retention capacity in the south-
ern JRB. In terms of magnitude, the calibrated θs values fall
within nearly the same range as the reference values, while
the θwp values are slightly higher; considering differences in
soil layer conceptualization and potential scale effects, these
discrepancies are deemed acceptable.
In summary, the above results support the physical plausi-
bility of the estimated parameters, as reﬂected in their con-
sistency with runoff processes and reference dataset. Further-
more, the coherence between the underlying input data (soil
properties and topography) and the highly abstract parame-
ters underscores the rationality of MPR-based parameter es-
timation, which is facilitated by the use of transfer functions
(Mizukami et al., 2017).
6
Discussion
6.1
Opportunities and challenges of spatial parameter
estimation in distributed hydrological models
The rapid growth of hydrological big data has enabled sub-
stantial advances in hydrological modelling, particularly in
the development of increasingly sophisticated distributed
models (Argentin et al., 2025). By explicitly representing the
spatial variability of hydrological processes, distributed mod-
els can resolve the spatial patterns of hydrological states and
ﬂuxes that are unavailable from their lumped counterparts,
offering valuable insights for water resources management
and ﬂood and drought risk assessment. For example, in this
study we found that baseﬂow was generally more abundant
in the southern part of the JRB, indicating potentially greater
hydrological capacity to support afforestation in these areas
(Fig. 9c). In contrast, the relatively lower baseﬂow in the
northern part suggests that afforestation need to be imple-
mented more cautiously to avoid increasing pressure on lo-
cal water availability. In this context, integrating the increas-
ingly available data sources for spatial parameter estimation
presents new opportunities for fully realizing the potential of
distributed hydrological modelling.
Several fundamental challenges hinder the effective esti-
mation of spatially distributed parameters. First, the histori-
cal reliance on the concept of “effective parameters” in hy-
https://doi.org/10.5194/gmd-19-10503-2026
Geosci. Model Dev., 19, 10503–10531, 2026



<a id="pdf-page-16"></a>

## PDF page 16

10518
X. Zheng et al.: Easy VIC Build: a Python framework for VIC
Figure 9. Spatial distribution of (a) total baseﬂow, (b) WS parameter, (c) ﬁeld capacity (θs), and (d–f) soil texture components: sand, silt,
and clay fractions, respectively.
Figure 10. Spatial distribution of ﬁeld capacity (θs) and wilting point (θwp). Panels (a) and (c) show parameters estimated through model
calibration, while panels (b) and (d) are derived from Dai et al. (2013).
drological modelling has resulted in many models retaining a
large number of free parameters that require calibration and
are implicitly assumed to be spatially homogeneous, limiting
their ability to explicitly represent spatial heterogeneity. Sec-
ond, introducing spatially varying parameters into traditional
calibration frameworks substantially increases the dimen-
sionality of the optimization problem, while the available
observations are often insufﬁcient to constrain such high-
dimensional parameter spaces, leading to equiﬁnality and ill-
posedness. Finally, direct parameter estimation approaches
generally require extensive prior information describing the
relationships between parameters and environmental charac-
teristics, while establishing such relationships requires ex-
tensive experimental investigations and coordinated efforts
Geosci. Model Dev., 19, 10503–10531, 2026
https://doi.org/10.5194/gmd-19-10503-2026



<a id="pdf-page-17"></a>

## PDF page 17

X. Zheng et al.: Easy VIC Build: a Python framework for VIC
10519
across multiple disciplines. Against this background, many
distributed hydrological models still use spatially uniform
parameters to maintain the number of free parameters at a
level that can be reliably constrained through calibration, im-
posing substantial limitations on their capability to represent
spatial heterogeneity. Our previous studies have shown that
such simpliﬁcations create spatial trade-offs that undermine
the physical realism of simulations and limit predictive per-
formance (Zheng et al., 2026).
To address these challenges, several strategies have been
proposed for estimating spatially distributed parameters. A
straightforward approach is to aggregate the modelling do-
main into spatial units, such as sub-basins, and indepen-
dently calibrate parameters for each unit while assuming
spatial homogeneity within it. This provides an interme-
diate representation between fully lumped and grid-based
parameterizations, with implementations including spatial
clustering (Huynh et al., 2024), representative grid sam-
pling (Sun et al., 2021), and hydrological response units
(HRUs). Nevertheless, the number of calibration parameters
still increases with the number of spatial units, leaving the
parameter-dimensionality problem largely unresolved. An-
other class of approaches can be broadly termed scaling
methods, which infer parameter values at one spatial scale
and relate them to hydrological processes or parameters at
another through scale-invariant or explicitly scale-dependent
relationships (Viney and Sivapalan, 2004). For example, Bar-
rios and Frances (2012) demonstrated the feasibility of esti-
mating mesoscale effective parameters by aggregating mi-
croscale simulation outputs and solving the inverse problem.
Regionalization approaches further extend this concept and
exploit similarity principles (Bao et al., 2012), establishing
relationships between catchment characteristics and param-
eters in data-rich regions (donors) and transferring them to
data-scarce or ungauged regions (receptors). More impor-
tantly, if such relationships are applied consistently across
all modelling grids, they can provide an effective pathway
for spatial parameter estimation.
Within the regionalization framework, MPR offers several
advantages over conventional approaches. As mentioned in
Sect. 3.1, MPR establishes environment–parameter relation-
ships using transfer functions informed by existing litera-
ture. Compared with standard regionalization (SR) methods
based on empirical regression or similarity measures derived
from spatial distance or physical attributes, this approach al-
lows prior knowledge from multiple disciplines to be explic-
itly incorporated into parameter estimation, thereby improv-
ing the plausibility and reliability of spatial parameter esti-
mates (Mizukami et al., 2017). Meanwhile, the limited num-
ber of adjustable parameters in transfer functions maintains
the parameter dimensionality within a practically calibrat-
able range. In terms of cross-scale issues, MPR ﬁrst derives
high-resolution parameter ﬁelds and then aggregates them to
the target modelling scale, shifting the scale transformation
from environmental inputs to parameters across different res-
olutions. This provides the beneﬁt of minimizing uncertain-
ties associated with environmental data aggregation and im-
proving the representation of subgrid parameter heterogene-
ity. As evidenced by Samaniego et al. (2010), MPR exhib-
ited superior performance to SR in maintaining water bal-
ance and preserving the spatial patterns of simulated vari-
ables, whereas the latter introduced larger deviations during
the upscaling process. Given these advantages, MPR was se-
lected as the default spatial parameter estimation approach in
EVB. Beyond this implementation, we envision that future
developments of EVB should further investigate scale-aware
parameterization by incorporating scaling factor into transfer
functions, allowing nonlinear upscaling relationships to be
integrated into the spatial parameter estimation procedure. In
our view, advancing spatial parameter estimation approaches
in this direction represents one of the key priorities for hy-
drological model development over the coming decade.
6.2
The positioning and scope of EVB
Positioning EVB within the existing VIC deployment
ecosystem helps clarify its role and scope. Given the lim-
ited number of deployment tools available for VIC, we se-
lected three representative examples, VIC-ASSIST, TONIC,
and CyberWater, each brieﬂy introduced in the Introduc-
tion, for comparison with EVB. We compiled a feature ma-
trix covering supported VIC versions, implementation lan-
guages and distribution forms, approaches to parameter spec-
iﬁcation and regionalization, workﬂow reproducibility, and
extensibility (Table 5). All three tools in the comparison
are freely available, and several are distributed under open-
source licenses (e.g. MIT license). This accessibility is con-
sistent with the recommendation of Knoben et al. (2022) to
use permissively licensed workﬂow components that support
reuse and extension. However, free access to a deployment
tool does not eliminate software dependencies. As noted ear-
lier, VIC-ASSIST depends on MATLAB and ArcGIS, whose
commercial licensing requirements may limit its use where
these software packages are unavailable.
Functionally, TONIC has the narrowest scope among the
four tools. It provides a small set of utility scripts, mainly
for NetCDF and ASCII conversion and data visualization. It
therefore does not constitute an integrated deployment work-
ﬂow. VIC-ASSIST focuses on the rapid deployment of VIC
4 and simpliﬁes operation by ﬁxing several model choices,
such as data sources and parameter calibration settings. This
design is more suitable for new users and educational appli-
cations (Wi et al., 2017). By comparison, CyberWater com-
bines a graphical interface with data and model agents, of-
fering a practical balance between ease of use and functional
breadth. It is accessible to users with limited programming
experience and provides more conﬁguration options than
VIC-ASSIST. However, its encapsulated software architec-
ture makes the workﬂow less straightforward to extend. For
example, incorporating a new optimization algorithm may
https://doi.org/10.5194/gmd-19-10503-2026
Geosci. Model Dev., 19, 10503–10531, 2026



<a id="pdf-page-18"></a>

## PDF page 18

10520
X. Zheng et al.: Easy VIC Build: a Python framework for VIC
Table 5. Feature comparison of EVB with existing VIC deployment tools.
Feature
VIC-ASSIST
TONIC
CyberWater
EVB
Supported VIC version
VIC-4.2
VIC-4
VIC-4 and VIC-5
VIC-5
Implementation language
Matlab and Python
Python
Python (VisTrails); external
model executables
Python
Distribution or access form
MATLAB GUI
Python package
Installable graphical workﬂow
platform
Python package
Software required
MATLAB, ArcGIS,
Cygwin
Python
Python, VisTrails, Java,
GRASS GIS or Docker
Python
License
Not speciﬁed
MIT license
Installer license agreement
required
MIT license
Supported data source
Limited predeﬁned sources
(bundled subfolders)
Not speciﬁed
Data agents for sources
including NASA, ERA5,
USGS, and HydroShare
Any source (extensible
through overridden class
methods)
Supported data formats
ASCII and NetCDF
ASCII and NetCDF
NetCDF, text-based tables,
and raster data; format
support varies by module
Any format (extensible
through overridden class
methods)
Spatially explicit parameter
ﬁelds/regionalization
Optional semi-distributed
(uniform within each
subbasin)
Not supported
Not documented
Multiscale parameter
regionalization
Free parameter
Fixed 15 runoff generation,
snow, and routing
parameters
Not speciﬁed
Under development (user
deﬁned)
Any VIC parameter
(extensible through dedicated
modules)
Parameter calibration
Single-objective GA (outlet
streamﬂow NSE/KGE;
optional multi-site pooling)
Not supported
Under development
Single- and multi-objective
calibration; user deﬁned
objectives
Workﬂow reproducibility
Limited (GUI-driven
execution; few shareable
intermediate ﬁles)
Standalone scripts
(no integrated
deployment
workﬂow)
Tracked and shareable
(requires local
reconﬁguration)
Tracked and shareable
(modular Python workﬂow
with explicit intermediate ﬁles
and logging)
Flexibility/Extensibility
Not documented; likely
requires manual MATLAB
source edits
Individual scripts
modiﬁable
Limited (small Python
snippets via PythonSource
module)
High (modular classes and
methods can be modiﬁed or
replaced)
Parallel computing
VIC and RVIC
parallelization
Not supported
Local or remote HPC
execution
Any deployment component
can be parallelized
Note: GUI, graphical user interface; GA, genetic algorithm; MIT, Massachusetts Institute of Technology License; HPC, high performance computing; GRASS GIS, Geographic Resources Analysis
Support System Geographic Information System; Docker, a containerization platform.
leave users or developers to adapt or reimplement the algo-
rithm in the format expected by the workﬂow, rather than
directly reusing an existing implementation from the broader
Python ecosystem. EVB places greater demands on users’
Python programming experience. In return, it provides di-
rect control over every stage of the deployment workﬂow,
from data preparation and parameter speciﬁcation to calibra-
tion and parallel execution, supporting a broader range of
advanced modelling applications (Table 5). Given the rapid
development of large language model based programming
tools, such as Codex, we believe that this programming re-
quirement is unlikely to constitute a major barrier to the use
of EVB.
Knoben et al. (2022) developed a workﬂow blueprint for
the coupled SUMMA and mizuRoute modelling system as
part of the CWARHM initiative. The blueprint has provided
a reference for workﬂow based modelling in the Earth sys-
tem science community by setting out guidelines for improv-
ing reproducibility through four key properties: separability,
clarity, modularity, and traceability. Within this broader con-
text, several aspects of the EVB design are consistent with
the guidelines. First, EVB follows the separation of concerns
(SoC) principle through a modular, loosely coupled, object-
oriented design, allowing individual components to be mod-
iﬁed or replaced independently. For example, the two basin
setups examined here use CONUS SOIL and SoilGrids1km,
respectively. The two datasets represent soil proﬁles using 11
layers spanning 0–250 cm and 6 layers spanning 0–200 cm.
During parameter generation, EVB calls the same buildPa-
rameter function with two subclasses of SoilLayerResam-
Geosci. Model Dev., 19, 10503–10531, 2026
https://doi.org/10.5194/gmd-19-10503-2026



<a id="pdf-page-19"></a>

## PDF page 19

X. Zheng et al.: Easy VIC Build: a Python framework for VIC
10521
pler, one for each dataset. Each subclass requires only min-
imal overrides of selected methods, allowing the same func-
tion to accommodate both layer schemes without separate
construction functions. This degree of component ﬂexibil-
ity is not readily available in the other three tools. Consis-
tent module interfaces also support workﬂow reproducibil-
ity. When Model A and Model B use the same data source,
the dpc class can reuse the relevant modules within extract-
Data_func without creating conﬂicts with other methods.
Second, a structured directory design facilitates the exchange
of workﬂows within the modelling community. Applications
deployed with EVB follow a common directory structure
managed by the Evb_dir class (Fig. 1c), allowing users to
inspect and rapidly reuse existing studies. This design pro-
vides transparency while retaining ﬂexibility for user deﬁned
extensions, a combination that is often difﬁcult to achieve
in graphical workﬂow systems. Third, EVB provides ﬂexi-
bility at two levels: runtime conﬁguration of model options
and extension beyond the original application scope. Its abil-
ity to combine alternative modelling decisions was demon-
strated in our previous study (Zheng et al., 2026), in which
ﬂexible deployment enabled eight cases with different com-
binations of spatial discretization and calibration conﬁgura-
tion. By contrast, deployment frameworks that do not expose
their underlying code may offer only limited scope for exten-
sion, with further development often depending primarily on
the original developers. Taken together, these features posi-
tion EVB to improve transparency within the VIC modelling
community, facilitate the exchange of computational prac-
tices, and reduce duplicated effort across the broader scien-
tiﬁc community. By making deployment procedures easier to
inspect, reproduce, and extend, EVB may also accelerate the
iterative development and reﬁnement of VIC.
Last but not least, the current scope of EVB warrants fur-
ther consideration. Its reliance on GeoDataFrame structures
may become inefﬁcient for very large domains at continen-
tal or global scales, where chunked and parallel process-
ing with Dask (https://docs.dask.org, last access: 2 Novem-
ber 2026) or comparable tools may be needed. In addition,
the transferability of MPR derived parameter estimates has
so far been evaluated over a limited range of spatial scales,
and broader testing is therefore needed. Future development
will focus on four directions: (1) introducing a standardized
data layer between preprocessing stages, thereby allowing
framework speciﬁc intermediate ﬁles to be replaced with in-
teroperable formats, notably GeoTIFF and NetCDF; (2) de-
veloping interfaces for conversion between VIC versions to
improve backward compatibility; (3) implementing vector-
based modelling units to provide more ﬂexible spatial rep-
resentations; and (4) maintaining consistency with ongoing
VIC development, particularly its Python driver, which is
currently experimental and remains under development. Fu-
ture integration with this driver could broaden the scope of
EVB, improve compatibility with VIC, and contribute to the
continued development of the VIC modelling ecosystem.
7
Conclusion
This study was motivated by the need for a standardized and
reproducible approach to VIC model deployment. Although
the restructuring of VIC-5 has improved the model’s ﬂexi-
bility and maintainability, it has also increased the technical
complexity of its implementation. To address this challenge,
we developed Easy VIC Build (EVB), an open source Python
framework that supports ﬂexible and efﬁcient automated de-
ployment of VIC-5. EVB adopts a modular object-oriented
architecture and integrates advanced deployment techniques,
including the Multiscale Parameter Regionalization (MPR)
and the General Unit Hydrograph (GUH). Through the im-
plementation of several core classes – such as Grids and
Basins for storing and processing geographic information,
dpc for managing forcing and general input data, and Evb_dir
for organizing ﬁle paths – together with a layered abstraction
strategy based on information-level division, EVB enables
efﬁcient data management and seamless information transfer
throughout the model deployment workﬂow.
The efﬁciency of the EVB framework was evaluated
through several real-world modelling applications involving
two distinct basin setups. In the ﬁrst setup, parameters es-
timated with EVB transferred robustly across spatial reso-
lutions. Transfers from the 12 km resolution to the 8 and
6 km resolutions reduced KGE values by less than 0.1 while
largely preserving the spatial patterns of simulated runoff.
In the second setup, VIC models deployed with EVB sup-
ported multi-objective calibration and simulation, yielding
KGE values above 0.7 for streamﬂow and 0.8 for actual
evapotranspiration. The correlation coefﬁcients between sim-
ulated and observed soil moisture also exceeded 0.85. The re-
sults further support the effectiveness and physical plausibil-
ity of the spatial parameter ﬁelds estimated with MPR. These
ﬁelds were consistent with both the spatial distribution of
simulated runoff and an independent reference dataset of soil
parameters. Regarding deployment efﬁciency, data prepro-
cessing and meteorological forcing generation were the most
time-consuming steps. However, because each step needs to
be performed only once, the associated computational costs
remained acceptable. Overall, these results indicate that EVB
can facilitate broader applications of VIC by improving com-
patibility with VIC-5 and providing a ﬂexible, reproducible
and efﬁcient deployment framework that extends the capa-
bilities of existing tools.
https://doi.org/10.5194/gmd-19-10503-2026
Geosci. Model Dev., 19, 10503–10531, 2026



<a id="pdf-page-20"></a>

## PDF page 20

10522
X. Zheng et al.: Easy VIC Build: a Python framework for VIC
Appendix A: Free parameters calibrated in the Easy
VIC Build framework
Table A1. Full set of 44 free parameters for calibration (Guo, 2022; Lohmann et al., 1996; Mizukami et al., 2017).
Category
Parameters
Unit
Related parameters and description
Feasible range
Lower
Upper
g-parameters
g1
[1]
Total depth
0.1
4.0
g2, g3
[1]
The number of the top two soil layers
in the CONUS 11-layer soil proﬁle
1, 4
3, 9
g4, g5
[1]
binﬁlt, variable inﬁltration curve
parameter
−2.0, 0.8
1.0, 1.2
g6, g7, g8
[1]
Ks, saturated hydrologic conductivity
−0.66, 0.0113, −0.0070
−0.54, 0.0139, −0.0058
g9, g10, g11
[1]
θs, saturated water content
45.5, −0.3, −0.1
55.5, −0.01, −0.01
g12, g13, g14
[1]
ψs, saturation matric potential
1.0, −0.01, 0.006
2.0, −0.009, 0.0066
g15, g16, g17
[1]
bret, the slope of Campbell’s retention
curve in log space
2.5, 0.1, −0.005
3.6, 0.2, −0.001
g18, g19
[1]
b, the exponent in Campbell’s
equation for hydraulic conductivity
2.8, 1.5
3.2, 2.5
g20
[1]
θfc, ﬁeld capacity
0.8
1.2
g21
[1]
D4, the exponent of the nonlinear part
of the outﬂow curve
1.5
2.5
g22
[1]
D1, the linear reservoir coefﬁcient
1.75
3.5
g23
[1]
D2, the nonlinear reservoir coefﬁcient
1.75
3.5
g24
[1]
D3, soil moisture at which baseﬂow
transition occurs from linear to
nonlinear
0.001
2.0
g25
[1]
dp, soil thermal damping depth
0.9
1.1
g26, g27
[1]
ψb, bubbling pressure of soil
0.1, 0.0
0.8, 10.0
g28
[1]
fquartz, quartz content of soil
0.7
0.9
g29
[1]
ρb, bulk density of soil layer
0.9
1.1
g30, g31, g32
[1]
ρs, soil particle density
0.9, 0.9, 0.9
1.1, 1.1, 1.1
g33
[1]
θc, fractional soil moisture content at
the critical point
0.8
1.2
g34
[1]
θwp, wilting point
0.8
1.2
g35
[1]
fwp, fractional soil moisture content at
the wilting point
0.8
1.2
g36
[1]
z0s, surface roughness of bare soil
0.9
1.1
g37
[1]
z0,snow, surface roughness of
snowpack
0.9
1.1
UH parameters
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
[1]
Recessing coefﬁcient
0.5
6.0
Routing
parameters
g38, g39, g40
[1]
v, Flow velocity
0.01, 0.1, 0.2
0.5. 0.3, 0.4
g41
[1]
D, Flow diffusivity
0.01
0.5
Geosci. Model Dev., 19, 10503–10531, 2026
https://doi.org/10.5194/gmd-19-10503-2026



<a id="pdf-page-21"></a>

## PDF page 21

X. Zheng et al.: Easy VIC Build: a Python framework for VIC
10523
Table A2. Summary of the transfer functions and their formulation sources for VIC-speciﬁc parameterization in EVB.
Parameter
Description
Unit
Predictors
Transfer function
Reference
binﬁlt
The exponent of the
variable inﬁltration
capacity curve
[1]
Standard deviation of
elevation (σele), g4, g5
binﬁlt =
logσele−g4
logσele+10g5
Dümenil and Todini
(1992); van den Hurk
and Viterbo (2003);
Balsamo et al. (2009)
Ks
Saturated hydrologic
conductivity
[mmd−1]
Sand content fraction
(fsand), clay content
fraction (fclay), g6, g7,
g8
Ks = 10g6+g7fsand+g8fclay × 25.4 × 24
Cosby et al. (1984)
θs
Saturated water
content
[m3 m−3]
fsand, fclay, g9, g10, g11
θs = (g9 + g10fsand + g11fclay)/100
Cosby et al. (1984)
ψs
Saturation matric
potential
[kPa]
fsand, clay content
fraction (fsilt), g12, g13,
g14
ψs = −10g12+g13fsand+g14fsilt × 0.0980665
Cosby et al. (1984)
bret
Slope of Campbell’s
retention curve in log
space
[1]
fsand, fclay, g15, g16,
g17
bret = g15 + g16fclay + g17fsand
Cosby et al. (1984)
b
Exponent in
Campbell’s equation
for hydraulic
conductivity
[1]
bret, g18, g19
b = g18 + g19bret
Campbell (1974)
θfc
Field capacity
[m3 m−3]
θs, ﬁeld-capacity matric
potential (ψfc), ψs, bret,
g20
θfc = g20θs
 ψfc
ψs
−1
bret
Campbell (1974)
D4
Exponent of the
nonlinear part of the
outﬂow curve
[1]
g21
D4 = g21
Mizukami et al.
(2017)
D1
Linear reservoir
coefﬁcient
[d−1]
Ks, mean slope angle
(S), normalization factor
of soil moisture (Sf) set
to one, g22
D1 =
KsS
10g22×Sf
Mizukami et al.
(2017)
D2
Nonlinear reservoir
coefﬁcient
[d−D4]
Ks, S, Sf, g23
D2 =
KsS
10g23×S2
f
Mizukami et al.
(2017)
D3
Soil moisture at
which baseﬂow
transition occurs from
linear to nonlinear
[mm]
θfc, layer thickness of
the third soil layer (h3),
g24
D3 = g24θfch3
Mizukami et al.
(2017)
dp
Soil thermal damping
depth
[m]
g25
dp = 4g25
VIC documentation
ψb
Bubbling pressure of
soil
[cm]
b, g26, g27
ψb = g26b + g27
Schaperow et al.
(2021)
fquartz
Quartz content of soil
[1]
fsand, g28
fquartz = g28fsand/100
Peters-Lidard et al.
(1998)
ρb
Bulk density of soil
layer
[kgm−3]
Reference bulk density
in soil dataset (ρb, ref),
g29
ρb = g29ρb, ref
Empirical adjustment
ρs
Soil particle density
[kgm−3]
g30, g31, g32
ρs,i = 2685g3i, i = 0,1,2
VIC documentation
https://doi.org/10.5194/gmd-19-10503-2026
Geosci. Model Dev., 19, 10503–10531, 2026



<a id="pdf-page-22"></a>

## PDF page 22

10524
X. Zheng et al.: Easy VIC Build: a Python framework for VIC
Table A2. Continued.
Parameter
Description
Unit
Predictors
Transfer function
Reference
θc
Fractional soil moisture content
at the critical point
[1]
θfc, θs, g33
θc = g33θfc
θs
Empirical adjustment
θwp
Wilting point
[m3 m−3]
θs, bret, ψs, g34
θwp = g34θs
 −1500
ψs
−1
bret
Campbell (1974);
Mizukami et al. (2017)
fwp
Fractional soil moisture content
at the wilting point
[1]
θwp, θs, g35
fwp = g35θwp
θs
Mizukami et al. (2017)
z0s
Surface roughness of bare soil
[m]
g36
z0s = 0.001g36
Schaperow et al. (2021)
z0,snow
Surface roughness of snowpack
[m]
g37
z0,snow = 0.0005g37
Schaperow et al. (2021)
v
Average ﬂow velocity within
each grid
[LT−1]
Accumulated upstream area
(acc), S, g38, g39, g40
g38accg39Sg40
Schulze et al. (2005);
Ngo-Duc et al. (2007);
Chen et al. (2019)
D
Average diffusion coefﬁcient
within each grid
[L2 T−1]
Flow distance within each grid
(d), v, g41
g41dv
Yang et al. (2016)
Note: Units are S (%), h3 (m), acc (km2), and d (m). ψfc is set to −33, −20, and −10 kPa when fsand ≤50 %, 50 % < fsand ≤70 %, and fsand > 70 %, respectively. The source of VIC documentation is:
https://vic.readthedocs.io/en/master/ (last access: 2 November 2026).
Table A3. Simpliﬁed set of 15 free parameters for calibration.
Category
Parameters
Unit
Related parameters and description
Feasible range
Lower
Upper
g-parameters
g1
[1]
Total depth
0.1
4.0
g2, g3
[1]
The number of the top two soil layers in the
CONUS 11-layer soil proﬁle
1, 4
3, 9
g4, g5
[1]
binﬁlt, variable inﬁltration curve parameter
−2.0, 0.8
1.0, 1.2
g6
[1]
D1
1.75
3.5
g7
[1]
D2
1.75
3.5
g8
[1]
D3
0.001
2.0
UH parameters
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
[1]
Recessing coefﬁcient
0.5
6.0
Routing parameters
g9, g10, g11
[1]
v, Flow velocity
0.01, 0.1, 0.2
0.5, 0.3, 0.4
g12
[1]
D, Flow diffusivity
0.01
0.5
Geosci. Model Dev., 19, 10503–10531, 2026
https://doi.org/10.5194/gmd-19-10503-2026



<a id="pdf-page-23"></a>

## PDF page 23

X. Zheng et al.: Easy VIC Build: a Python framework for VIC
10525
Appendix B: Model calibration process under single
and multiple objective settings
Figure B1. Convergence curve obtained from the single-objective calibration for Basin Setup A, with the Kling–Gupta efﬁciency (KGE) of
streamﬂow (Q) as the objective. The maximum ﬁtness shows convergence after around 20 generations, whereas population-level convergence
is observed after approximately 50 generations.
Figure B2. Pareto front curves obtained from the multi-objective calibration for Basin Setup B, with three objectives including the Kling–
Gupta efﬁciency (KGE) of streamﬂow (Q), the KGE of actual evapotranspiration (ET), and the correlation coefﬁcient (R) of standardized
soil moisture (SM). A certain degree of trade-off is observed between KGE (ET) and KGE (Q) as well as KGE (ET) and KGE (SM), while
KGE (Q) and R (SM) tend to show a more synergistic behaviour.
https://doi.org/10.5194/gmd-19-10503-2026
Geosci. Model Dev., 19, 10503–10531, 2026



<a id="pdf-page-24"></a>

## PDF page 24

10526
X. Zheng et al.: Easy VIC Build: a Python framework for VIC
Appendix C: VIC streamﬂow simulations at 8 and 6 km
using parameter transferred from 12 km calibration
Figure C1. Comparison of daily simulated streamﬂow from the 8 km-resolution VIC model against observations during the calibration period
(top two panels) and validation period (bottom two panels). Low-ﬂow and high-ﬂow thresholds are deﬁned as the 30th and 70th percentiles
of the total ﬂow range, respectively.
Figure C2. Comparison of daily simulated streamﬂow from the 6 km-resolution VIC model against observations during the calibration period
(top two panels) and validation period (bottom two panels). Low-ﬂow and high-ﬂow thresholds are deﬁned as the 30th and 70th percentiles
of the total ﬂow range, respectively.
Geosci. Model Dev., 19, 10503–10531, 2026
https://doi.org/10.5194/gmd-19-10503-2026



<a id="pdf-page-25"></a>

## PDF page 25

X. Zheng et al.: Easy VIC Build: a Python framework for VIC
10527
Code and data availability. The source code of Easy VIC Build
(EVB) used in this study (EVB v1.0.0) is archived in Zenodo and
is available at https://doi.org/10.5281/zenodo.21738705 (Zheng,
2026a). The primary datasets associated with this study, including
the modelling ﬁles for the Gasconade River Basin (GRB) and
Jing River Basin (JRB) case studies, are archived in Zenodo
and
are
available
at
https://doi.org/10.5281/zenodo.21771543
(Zheng, 2026b). All datasets used in this study are publicly
available through open-source platforms. The basin charac-
teristics and daily runoff records were obtained from the
Catchment Attributes and Meteorology for Large-sample Stud-
ies (CAMELS) dataset (Addor et al., 2017), accessible at
https://ncar.github.io/hydrology/datasets/CAMELS_attributes
(last
access:
2
November
2026).
The
NLDAS-2
forc-
ing
product
(https://doi.org/10.1029/2011JD016048,
Xia
et
al., 2012) is available at the NASA Goddard Earth Sci-
ences
Data
and
Information
Services
Center
(GES
DISC)
(https://doi.org/10.5067/THUF4J1RLSYG, NLDAS project, 2021),
while the CONUS-SOIL dataset (Miller and White, 1998) can be
accessed at http://www.soilinfo.psu.edu/ (last access: 2 November
2026). Topographic data were derived from the STRM DEM dataset
(Jarvis et al., 2008), available at http://srtm.csi.cgiar.org/srtmdata/
(last access: 2 November 2026), and land cover information was
obtained from the UMD Land Cover product (Hansen et al.,
2021), accessible at https://iridl.ldeo.columbia.edu/SOURCES/
.UMD/.GLCF/.GLCDS/ (last access: 2 November 2026). Re-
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
Active Archive Center (LP DAAC) (https://lpdaac.usgs.gov/, last
access: 2 November 2026). Additionally, soil temperature data
were obtained from the ERA5 Land dataset (Muñoz Sabater,
2019), available at https://doi.org/10.24381/cds.68d2bb30. The
SoilGrids1km dataset is publicly available from the ofﬁcial website:
https://soilgrids.org (last access: 2 November 2026) (Poggio et
al., 2021). The CMFD and Soil Hydraulic Parameters for China
datasets are provided by National Tibetan Plateau/Third Pole
Environment Data Center (http://data.tpdc.ac.cn, last access: 2
November 2026).
Author contributions. XZ: Conceptualization, Methodology, Soft-
ware, Writing – original draft, Writing – review and editing, Visu-
alization. DL: Conceptualization, Methodology, Writing – review
and editing, Funding acquisition. QT: Writing – review and editing.
QL: Validation. HL: Validation. HW: Supervision.
Competing interests. The contact author has declared that none of
the authors has any competing interests.
Disclaimer. Publisher’s note: Copernicus Publications remains
neutral with regard to jurisdictional claims made in the text, pub-
lished maps, institutional afﬁliations, or any other geographical rep-
resentation in this paper. The authors bear the ultimate responsibil-
ity for providing appropriate place names. Views expressed in the
text are those of the authors and do not necessarily reﬂect the views
of the publisher.
Acknowledgements. This study was performed as part of the PhD
project of Xudong Zheng and ﬁnancially supported by the National
Key R&D Program of China [Grant no. 2022YFF1302200] and Na-
tional Natural Science Foundation of China [Grant no. 52279025].
We thank the handling topic editor, Charles Onyutha, for oversee-
ing the review process, and the two anonymous referees for their
constructive comments and suggestions, which helped improve the
manuscript. We also thank the GMD editorial support team, includ-
ing Mario Ebel and Svenja Lange, for their assistance throughout
the submission and editorial process.
Financial support. This research has been supported by the Na-
tional Key Research and Development Program of China (grant no.
2022YFF1302200) and the National Natural Science Foundation of
China (grant no. 52279025).
Review statement. This paper was edited by Charles Onyutha and
reviewed by two anonymous referees.
References
Addor, N., Newman, A. J., Mizukami, N., and Clark, M. P.: The
CAMELS data set: catchment attributes and meteorology for
large-sample studies, Hydrol. Earth Syst. Sci., 21, 5293–5313,
https://doi.org/10.5194/hess-21-5293-2017, 2017.
Argentin, A.-L., Horton, P., Schaeﬂi, B., Shokory, J., Pitscheider,
F., Repnik, L., Gianini, M., Bizzi, S., Lane, S. N., and Comiti,
F.: Scale dependency in modeling nivo-glacial hydrological sys-
tems: the case of the Arolla basin, Switzerland, Hydrol. Earth
Syst. Sci., 29, 1725–1748, https://doi.org/10.5194/hess-29-1725-
2025, 2025.
Balsamo, G., Beljaars, A., Scipal, K., Viterbo, P., van den Hurk,
B., Hirschi, M., and Betts, A. K.: A revised hydrology for the
ECMWF model: Veriﬁcation from ﬁeld site to terrestrial water
storage and impact in the Integrated Forecast System, J. Hydrom-
eteorol., 10, 623–643, https://doi.org/10.1175/2008JHM1068.1,
2009.
Bao, Z., Zhang, J.-Y., Liu, J., Fu, G., Wang, G., He, R., Yan, X., Jin,
J., and Liu, H.: Comparison of regionalization approaches based
on regression and similarity for predictions in ungauged catch-
ments under multiple hydro-climatic conditions, J. Hydrol., 466–
467, 37–46, https://doi.org/10.1016/j.jhydrol.2012.07.048, 2012.
Barrios, M. and Frances, F.: Spatial scale effect on the upper soil
effective parameters of a distributed hydrological model, Hy-
drol. Process., 26, 1022–1033, https://doi.org/10.1002/hyp.8193,
2012.
Beven, K.: Towards an Alternative Blueprint for a Physically Based
Digitally Simulated Hydrologic Response Modelling System,
Hydrol. Process., 16, 189–206, https://doi.org/10.1002/hyp.343,
2002.
https://doi.org/10.5194/gmd-19-10503-2026
Geosci. Model Dev., 19, 10503–10531, 2026



<a id="pdf-page-26"></a>

## PDF page 26

10528
X. Zheng et al.: Easy VIC Build: a Python framework for VIC
Beven, K.: A brief history of information and disinforma-
tion in hydrological data and the impact on the evalua-
tion of hydrological models, Hydrolog. Sci. J., 69, 519–527,
https://doi.org/10.1080/02626667.2024.2332616, 2024.
Bieger, D., Sheba, A., Hassan, A., Aly, S., Chen, R., Liang, X.,
and Liang, Y.: Sustaining CyberWater-VisTrails: A Case Study
in Software Upgrades and Reengineering, Information, 16, 988,
https://doi.org/10.3390/info16110988, 2025.
Bohn, T. J. and Vivoni, E. R.: MOD-LSP, MODIS-based param-
eters for hydrologic modelling of North American land cover
change, Sci. Data, 6, 144, https://doi.org/10.1038/s41597-019-
0150-2, 2019.
Broman, D., Voisin, N., Kao, S.-C., Fernandez, A., and Ghimire, G.:
Multi-scale impacts of climate change on hydropower for long-
term water-energy planning in the contiguous United States, En-
viron. Res. Lett., 19, https://doi.org/10.1088/1748-9326/ad6ceb,
2024.
Campbell, G.: A Simple Method for Determining Unsaturated
Conductivity From Moisture Retention Data, Soil Sci., 117,
https://doi.org/10.1097/00010694-197406000-00001, 1974.
Carvalho, V. S. O., da Cunha, Z. A., Alvarenga, L. A., Beskow,
S., de Mello, C. R., Martins, M. A., and de Oliveira, C. de M.
M.: Assessment of land use changes in the Verde River basin us-
ing two hydrological models, J. S. Am. Earth Sci., 118, 103954,
https://doi.org/10.1016/j.jsames.2022.103954, 2022.
Chagas, V., Chaffe, P., and Blöschl, G.: Regional Low Flow Hydrol-
ogy: Model Development and Evaluation, Water Resour. Res.,
60, https://doi.org/10.1029/2023WR035063, 2024.
Chen, Y., Shi, P., Ji, X., Qu, S., Zhao, L., and Dong, F.: New
method to calculate the dynamic factor–ﬂow velocity in Geo-
morphologic instantaneous unit hydrograph, Sci. Rep.-UK, 9,
https://doi.org/10.1038/s41598-019-50723-x, 2019.
Cortés-Salazar, N., Vásquez, N., Mizukami, N., Mendoza, P. A.,
and Vargas, X.: To what extent does river routing matter in hy-
drological modeling?, Hydrol. Earth Syst. Sci., 27, 3505–3524,
https://doi.org/10.5194/hess-27-3505-2023, 2023.
Cosby Jr., B., Hornberger, G., Clapp, R., and Ginn, T.: A Statistical
Exploration of Relationships of Soil Moisture Characteristics to
the Physical Properties of Soils, Water Resour. Res., 20, 682–
690, https://doi.org/10.1029/WR020i006p00682, 1984.
Da Costa-Luis, C.: tqdm: A Fast, Extensible Progress Meter for
Python and CLI, Journal of Open Source Software, 4, 1277,
https://doi.org/10.21105/joss.01277, 2019.
Dai, Y., Shangguan, W., Duan, Q., Liu, B., Fu, S., and Niu, G.: De-
velopment of a China Dataset of Soil Hydraulic Parameters Us-
ing Pedotransfer Functions for Land Surface Modelling, J. Hy-
drometeorol., https://doi.org/10.1175/JHM-D-12-0149.1, 2013.
Deb, K., Pratap, A., Agarwal, S., and Meyarivan, T.: A fast and eli-
tist multiobjective genetic algorithm: NSGA-II, IEEE T. Evolut.
Comput., 6, https://doi.org/10.1109/4235.996017, 2002.
Didan,
K.:
MODIS/Terra
Vegetation
Indices
Monthly
L3
Global 1 km SIN Grid V061 (V061), NASA Land Pro-
cesses
Distributed
Active
Archive
Center
[data
set],
https://doi.org/10.5067/MODIS/MOD13A3.061, 2021.
Dümenil, L. and Todini, E.: A rainfall–runoff scheme for use in the
Hamburg climate model, in: Advances in Theoretical Hydrol-
ogy, Chapter 9, edited by: O’Kane, J. P., Elsevier, Amsterdam,
129–157, https://doi.org/10.1016/B978-0-444-89831-9.50016-8,
1992.
Fortin, F.-A., De Rainville, F.-M., Gardner, M. A., Parizeau, M., and
Gagné, C.: DEAP: Evolutionary algorithms made easy, J. Mach.
Learn. Res., 13, 2171–2175, 2012.
Gillies, S.: Rasterio: geospatial raster I/O for Python programmers,
Mapbox [code], https://github.com/rasterio/rasterio (last access:
2 November 2026), 2013.
Gou, J., Miao, C., Duan, Q., Tang, Q., Di, Z., Liao, W., Wu,
J., and Zhou, R.: Sensitivity analysis-based automatic parame-
ter calibration of the variable inﬁltration capacity (VIC) model
for streamﬂow simulations over China, Water Resour. Res., 56,
https://doi.org/10.1029/2019WR025968, 2020.
Gou, J., Miao, C., Samaniego, L., Xiao, M., Wu, J., and Guo, X.:
CNRD v1.0: A High-Quality Natural Runoff Dataset for Hydro-
logical and Climate Studies in China, B. Am. Meteorol. Soc.,
102, E929–E947, https://doi.org/10.1175/BAMS-D-20-0094.1,
2021.
Gu, H. T., Liu, L., Bai, Z. X., Pan, S. L., and Xu, Y. P.:
A stepwise surrogate model for parameter calibration of the
Variable Inﬁltration Capacity model: the case of the upper
Brahmaputra, Tibet Plateau, J. Hydroinform., 23, 171–191,
https://doi.org/10.2166/hydro.2020.010, 2021.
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
Gupta, H., Kling, H., Yilmaz, K., and Martinez, G.: Decomposi-
tion of the Mean Squared Error and NSE Performance Criteria:
Implications for Improving Hydrological Modelling, J. Hydrol.,
377, 80–91, https://doi.org/10.1016/j.jhydrol.2009.08.003, 2009.
Gupta, H. V., Perrin, C., Blöschl, G., Montanari, A., Kumar, R.,
Clark, M., and Andréassian, V.: Large-sample hydrology: a need
to balance depth with breadth, Hydrol. Earth Syst. Sci., 18, 463–
477, https://doi.org/10.5194/hess-18-463-2014, 2014.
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
Harris, C., Millman, K., Walt, S., Gommers, R., Virtanen, P.,
Cournapeau, D., Wieser, E., Taylor, J., Berg, S., Smith, N.,
Kern, R., Picus, M., Hoyer, S., Kerkwijk, M., Brett, M., Hal-
dane, A., Río, J., Wiebe, M., Peterson, P., and Oliphant,
T.: Array programming with NumPy, Nature, 585, 357–362,
https://doi.org/10.1038/s41586-020-2649-2, 2020.
He, J., Yang, K., Tang, W., Lu, H., Qin, J., Chen, Y., and Li,
X.: The ﬁrst high-resolution meteorological forcing dataset
for land process studies over China, Sci. Data, 7, 25,
https://doi.org/10.1038/s41597-020-0369-y, 2020.
Hengl, T., Mendes de Jesus, J., Macmillan, R. A., Batjes, N.,
Heuvelink, G., Ribeiro, E., Samuel-Rosa, A., Kempen, B.,
Leenaars, J. G. B., Walsh, M., and Gonzalez, M.: SoilGrids1km –
Global Soil Information Based on Automated Mapping, Plos
Geosci. Model Dev., 19, 10503–10531, 2026
https://doi.org/10.5194/gmd-19-10503-2026



<a id="pdf-page-27"></a>

## PDF page 27

X. Zheng et al.: Easy VIC Build: a Python framework for VIC
10529
One, 9, e105992, https://doi.org/10.1371/journal.pone.0105992,
2014.
Hoyer, S. and Hamman, J.: xarray: N-D labeled Arrays and
Datasets in Python, Journal of Open Research Software, 5,
https://doi.org/10.5334/jors.148, 2017.
Hunter, J.: Matplotlib: A 2D Graphics Environment, Comput. Sci.
Eng., 9, 90–95, https://doi.org/10.1109/MCSE.2007.55, 2007.
Huynh, N. N. T., Garambois, P.-A., Colleoni, F., Renard, B., Roux,
H., Demargne, J., Jay-Allemand, M., and Javelle, P.: Learning
Regionalization Using Accurate Spatial Cost Gradients Within
a Differentiable High-Resolution Hydrological Model: Applica-
tion to the French Mediterranean Region, Water Resour. Res., 60,
https://doi.org/10.1029/2024WR037544, 2024.
Jarvis, A., Reuter, H., Nelson, A., and Guevara, E.: Hole-ﬁlled
seamless SRTM data V4. Tech. rep., International Centre for
Tropical Agriculture (CIAT), Cali, Columbia, https://srtm.csi.
cgiar.org/srtmdata/ (last access: 2 November 2026), 2008.
Jia, X., Shao, M. A., Zhang, C., and Zhao, C.: Regional
temporal persistence of dried soil layer along south-north
transect
of
the
Loess
Plateau,
China,
J.
Hydrol.,
528,
https://doi.org/10.1016/j.jhydrol.2015.06.025, 2015.
Jordahl, K., Van den Bossche, J., Fleischmann, M., Wasserman, J.,
McBride, J., Gerard, J., Tratner, J., Perry, M., Badaracco, A. G.,
Farmer, C., Hjelle, G. A., Snow, A. D., Cochran, M., Gillies,
S., Culbertson, L., Bartos, M., Eubank, N., maxalbert, Bilogur,
A., Rey, S., Ren, C., Arribas-Bel, D., Wasser, L., Wolf, L. J.,
Journois, M., Wilson, J., Greenhall, A., Holdgraf, C., Filipe,
and Leblanc, F.: geopandas/geopandas: v0.8.1, Zenodo [code],
https://doi.org/10.5281/zenodo.3946761, 2020.
Knoben, W., Clark, M., Bales, J., Bennett, A., Gharari, S., Marsh,
C., Nijssen, B., Pietroniro, A., Spiteri, R., Tang, G., Tar-
boton, D., and Wood, A.: Community Workﬂows to Advance
Reproducibility in Hydrologic Modeling: Separating Model-
Agnostic and Model-Speciﬁc Conﬁguration Steps in Applica-
tions of Large-Domain Hydrologic Models, Water Resour. Res.,
58, https://doi.org/10.1029/2021WR031753, 2022.
Lehmann, F., Vishwakarma, B. D., and Bamber, J.: How well are
we able to close the water budget at the global scale?, Hydrol.
Earth Syst. Sci., 26, 35–54, https://doi.org/10.5194/hess-26-35-
2022, 2022.
Liang, X., Lettenmaier, D., Wood, E., and Burges, S.: A
Simple hydrologically Based Model of Land Surface Wa-
ter and Energy Fluxes for GSMs, J. Geophys. Res., 99,
https://doi.org/10.1029/94JD00483, 1994.
Lindsay, J. and Wu, Q.: Whitebox Workﬂows for Python (v1.0),
Python Package Index (PyPI) [code], https://pypi.org/project/
whitebox-workﬂows/ (last access: 2 November 2026), 2021.
Liu, D., Tian, F., Hu, H., and Hu, H.: The role of run-on
for overland ﬂow and the characteristics of runoff genera-
tion in the Loess Plateau, China, Hydrolog. Sci. J., 57, 1–11,
https://doi.org/10.1080/02626667.2012.695870, 2012a.
Liu, Y., Weerts, A. H., Clark, M., Hendricks Franssen, H.-J., Kumar,
S., Moradkhani, H., Seo, D.-J., Schwanenberg, D., Smith, P., van
Dijk, A. I. J. M., van Velzen, N., He, M., Lee, H., Noh, S. J.,
Rakovec, O., and Restrepo, P.: Advancing data assimilation in
operational hydrologic forecasting: progresses, challenges, and
emerging opportunities, Hydrol. Earth Syst. Sci., 16, 3863–3887,
https://doi.org/10.5194/hess-16-3863-2012, 2012b.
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
Martens, B., Miralles, D. G., Lievens, H., van der Schalie, R., de
Jeu, R. A. M., Fernández-Prieto, D., Beck, H. E., Dorigo, W. A.,
and Verhoest, N. E. C.: GLEAM v3: satellite-based land evapora-
tion and root-zone soil moisture, Geosci. Model Dev., 10, 1903–
1925, https://doi.org/10.5194/gmd-10-1903-2017, 2017.
McKay, M., Beckman, R., and Conover, W.: A Comparison of
Three Methods for Selecting Values of Input Variables in the
Analysis of Output from a Computer Code, Technometrics, 21,
239–245, https://doi.org/10.2307/1268522, 1979.
McKinney, W.: pandas: a Foundational Python Library for Data
Analysis and Statistics, Python High Performance Science Com-
puter, https://pandas.pydata.org/ (last access: 2 November 2026),
2011.
Mei, Y., Mai, J., Do, H., Gronewold, A., Reeves, H., Eberts, S., Nis-
wonger, R., Regan, R., and Hunt, R.: Can Hydrological Models
Beneﬁt From Using Global Soil Moisture, Evapotranspiration,
and Runoff Products as Calibration Targets?, Water Resour. Res.,
59, https://doi.org/10.1029/2022WR032064, 2023.
Met Ofﬁce: Cartopy: a cartographic python library with a Mat-
plotlib interface, https://scitools.org.uk/cartopy/ (last access: 2
November 2026), 2010–2015.
Miao,
Y.
and
Wang,
A.:
A
daily
0.25° × 0.25°
hydro-
logically
based
land
surface
ﬂux
dataset
for
conter-
minous
China,
1961–2017,
J.
Hydrol.,
590,
125413,
https://doi.org/10.1016/j.jhydrol.2020.125413, 2020.
Miller,
D.
A.
and
White,
R.
A.:
A
Conterminous
United
States
Multilayer
Soil
Characteristics
Dataset
for
Regional
Climate
and
Hydrology
Modeling,
Earth
Interact,
2,
1–26,
https://doi.org/10.1175/1087-
3562(1998)002<0001:ACUSMS>2.3.CO;2, 1998.
Mizukami, N., Clark, M., Newman, A., Wood, A., Gutmann, E.,
Nijssen, B., Rakovec, O., and Samaniego, L.: Toward seamless
large domain parameter estimation for hydrologic models, Water
Resour. Res., 53, https://doi.org/10.1002/2017wr020401, 2017.
Mizukami, N., Rakovec, O., Newman, A. J., Clark, M. P.,
Wood, A. W., Gupta, H. V., and Kumar, R.: On the choice
of calibration metrics for “high-ﬂow” estimation using hy-
drologic models, Hydrol. Earth Syst. Sci., 23, 2601–2614,
https://doi.org/10.5194/hess-23-2601-2019, 2019.
Muñoz Sabater, J.: ERA5-Land monthly averaged data from 1950 to
present, Copernicus Climate Change Service (C3S) Climate Data
Store (CDS) [data set], https://doi.org/10.24381/cds.68d2bb30,
2019.
Myneni, R., Knyazikhin, Y., and Park, T.: MODIS/Terra Leaf Area
Index/FPAR 8-Day L4 Global 500m SIN Grid V061 (V061),
NASA Land Processes Distributed Active Archive Center [data
set], https://doi.org/10.5067/MODIS/MOD15A2H.061, 2021.
Newman, A. J., Clark, M. P., Sampson, K., Wood, A., Hay, L.
E., Bock, A., Viger, R. J., Blodgett, D., Brekke, L., Arnold, J.
R., Hopson, T., and Duan, Q.: Development of a large-sample
watershed-scale hydrometeorological data set for the contiguous
USA: data set characteristics and assessment of regional variabil-
ity in hydrologic model performance, Hydrol. Earth Syst. Sci.,
19, 209–223, https://doi.org/10.5194/hess-19-209-2015, 2015.
https://doi.org/10.5194/gmd-19-10503-2026
Geosci. Model Dev., 19, 10503–10531, 2026



<a id="pdf-page-28"></a>

## PDF page 28

10530
X. Zheng et al.: Easy VIC Build: a Python framework for VIC
Ngo-Duc, T., Oki, T., and Kanae, S.: A variable streamﬂow velocity
method for global river routing model: model description and
preliminary results, Hydrol. Earth Syst. Sci. Discuss., 4, 4389–
4414, https://doi.org/10.5194/hessd-4-4389-2007, 2007.
Nicolle, P., Pushpalatha, R., Perrin, C., François, D., Thiéry, D.,
Mathevet, T., Le Lay, M., Besson, F., Soubeyroux, J.-M., Viel,
C., Regimbeau, F., Andréassian, V., Maugis, P., Augeard, B.,
and Morice, E.: Benchmarking hydrological models for low-ﬂow
simulation and forecasting on French catchments, Hydrol. Earth
Syst. Sci., 18, 2829–2857, https://doi.org/10.5194/hess-18-2829-
2014, 2014.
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
NLDAS project: NLDAS Primary Forcing Data L4 Hourly
0.125 × 0.125 degree V2.0, edited by: Mocko, D. M., NASA/GS-
FC/HSL, Greenbelt, Maryland, USA, Goddard Earth Sciences
Data and Information Services Center (GES DISC) [data set],
https://doi.org/10.5067/THUF4J1RLSYG, 2021.
Peters-Lidard, C., Blackburn, E., Liang, X., and Wood, E.:
The
Effect
of
Soil
Thermal
Conductivity
Parameteriza-
tion on Surface Energy Fluxes and Temperatures, J. At-
mos.
Sci.,
55,
1209–1224,
https://doi.org/10.1175/1520-
0469(1998)055<1209:TEOSTC>2.0.CO;2, 1998.
Poggio, L., de Sousa, L. M., Batjes, N. H., Heuvelink, G. B. M.,
Kempen, B., Ribeiro, E., and Rossiter, D.: SoilGrids 2.0: pro-
ducing soil information for the globe with quantiﬁed spatial un-
certainty, SOIL, 7, 217–240, https://doi.org/10.5194/soil-7-217-
2021, 2021.
Qiu, L., Wu, Y., Wang, L., Lei, X., Liao, W., Hui, Y., and
Meng, X.: Spatiotemporal response of the water cycle to
land use conversions in a typical hilly–gully basin on the
Loess Plateau, China, Hydrol. Earth Syst. Sci., 21, 6485–6499,
https://doi.org/10.5194/hess-21-6485-2017, 2017.
Rakovec, O., Kumar, R., Attinger, S., and Samaniego, L.: Im-
proving the realism of hydrologic model functioning through
multivariate parameter estimation, Water Resour. Res., 52,
https://doi.org/10.1002/2016WR019430, 2016.
Rew,
R.
and
Davis,
G.:
NetCDF:
An
interface
for
sci-
entiﬁc
data
access,
IEEE
Comput.
Graph.,
10,
76–82,
https://doi.org/10.1109/38.56302, 1990.
Salas, D., Liang, X., Navarro, M., Liang, Y., and Luna, D.: An open-
data open-model framework for hydrological models’ integra-
tion, evaluation and application, Environ. Modell. Softw., 126,
104622, https://doi.org/10.1016/j.envsoft.2020.104622, 2020.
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
Schaaf, C. and Wang, Z.: MODIS/Terra+Aqua BRDF/Albedo Black
Sky Albedo Shortwave Daily L3 Global 30ArcSec CMG V061
(V061), NASA Land Processes Distributed Active Archive Cen-
ter [data set], https://doi.org/10.5067/MODIS/MCD43D51.061,
2021.
Schaperow, J., Li, D., Margulis, S., and Lettenmaier, D.: A
near-global, high resolution land surface parameter dataset for
the variable inﬁltration capacity model, Sci. Data, 8, 216,
https://doi.org/10.1038/s41597-021-00999-4, 2021.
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
Sherman, L. K.: Streamﬂow from rainfall by unit-graph method,
Eng. News-Rec., 108, 501–505, 1932.
Singh,
S.,
Pahlow,
M.,
Booker,
D.,
Shankar,
U.,
and
Chamorro,
A.:
Towards
baseﬂow
index
characterisa-
tion at national scale in New Zealand, J. Hydrol., 568,
https://doi.org/10.1016/j.jhydrol.2018.11.025, 2018.
Sun, R., Duan, Q., and Huo, X.: Multi-Objective Adaptive Sur-
rogate Modelling-Based Optimization for Distributed Environ-
mental Models Based on Grid Sampling, Water Resour. Res., 57,
https://doi.org/10.1029/2020WR028740, 2021.
Sun,
R.,
Pan,
B.,
and
Duan,
Q.:
A
surrogate
modelling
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
Tang, G., Clark, M., Knoben, W., Liu, H., Gharari, S., Arnal, L.,
Wood, A., Newman, A., Freer, J., and Papalexiou, S. M.: Un-
certainty Hotspots in Global Hydrologic Modeling: The Im-
pact of Precipitation and Temperature Forcings, B. Am. Mete-
orol. Soc., 106, E146–E166, https://doi.org/10.1175/BAMS-D-
24-0007.1, 2025.
van den Hurk, B. and Viterbo, P.: The Torne-Kalix PILPS 2(e)
experiment as a test bed for modiﬁcations to the ECMWF
land surface scheme, Global Planet. Change, 38, 165–173,
https://doi.org/10.1016/S0921-8181(03)00027-4, 2003.
Viney, N. and Sivapalan, M.: A framework for scaling of
hydrologic conceptualizations based on a disaggregation–
aggregation
approach,
Hydrol.
Process.,
18,
1395–1408,
https://doi.org/10.1002/hyp.1419, 2004.
Virtanen, P., Gommers, R., Oliphant, T., Haberland, M., Reddy,
T., Cournapeau, D., Burovski, E., Peterson, P., Weckesser,
W., Bright, J., Walt, S., Brett, M., Wilson, J., Millman, K.,
Mayorov, N., Nelson, A., Jones, E., Kern, R., Larson, E.,
and Vázquez-Baeza, Y.: SciPy 1.0: fundamental algorithms
for scientiﬁc computing in Python, Nat. Methods, 17, 1–12,
https://doi.org/10.1038/s41592-019-0686-2, 2020.
Wambura, F. J., Dietrich, O., and Lischeid, G.: Improving
a distributed hydrological model using evapotranspiration-
related
boundary
conditions
as
additional
constraints
in
a data-scarce river basin, Hydrol. Process., 32, 759–775,
https://doi.org/10.1002/hyp.11453, 2018.
Wang, J., Zhuo, L., Han, D., Liu, Y., and Rico-Ramirez,
M.: Hydrological model adaptability to rainfall inputs of
varied quality, Water Resour. Res., 59, e2022WR032484,
https://doi.org/10.1029/2022WR032484, 2023.
Wang, Z., Vivoni, E., Whitney, K., Xiao, M., and Mascaro, G.: On
the Sensitivity of Future Hydrology in the Colorado River to the
Selection of the Precipitation Partitioning Method, Water Resour.
Res., 60, https://doi.org/10.1029/2023WR035801, 2024.
Wenger, S. J., Luce, C. H., Hamlet, A. F., Isaak, D. J., and
Neville, H. M.: Macroscale hydrologic modelling of ecologi-
cally relevant ﬂow metrics, Water Resour. Res., 46, W09513,
https://doi.org/10.1029/2009wr008839, 2010.
Wi, S., Ray, P., Demaria, E. M. C., Steinschneider, S., and
Brown, C.: A user-friendly software package for VIC hydro-
logic model development, Environ. Modell. Softw., 98, 35–53,
https://doi.org/10.1016/j.envsoft.2017.09.006, 2017.
Geosci. Model Dev., 19, 10503–10531, 2026
https://doi.org/10.5194/gmd-19-10503-2026



<a id="pdf-page-29"></a>

## PDF page 29

X. Zheng et al.: Easy VIC Build: a Python framework for VIC
10531
Xia, Y., Mitchell, K., Ek, M., Shefﬁeld, J., Brian, C., Wood, E.,
Luo, L., Alonge, C., Wei, H., Meng, J., Livneh, B., Letten-
maier, D., Koren, V., Duan, Q., Mo, K., Fan, Y., and Mocko,
D.: Continental-Scale Water and Energy Flux Analysis and Val-
idation for the North American Land Data Assimilation System
Project Phase 2 (NLDAS-2): 1. Intercomparison and Applica-
tion of Model Products, J. Geophys. Res.-Atmos., 117, 3109,
https://doi.org/10.1029/2011JD016048, 2012.
Yan, H., Sun, N., Eldardiry, H., Thurber, T., Reed, P., Malek,
K., Gupta, R., Kennedy, D., Swenson, S., Hou, Z., Cheng,
Y., and Rice, J.: Large Ensemble Diagnostic Evaluation of
Hydrologic Parameter Uncertainty in the Community Land
Model Version 5 (CLM5), J. Adv. Model. Earth Sy., 15,
https://doi.org/10.1029/2022MS003312, 2023.
Yang, Y., Endreny, T. A., and Nowak, D. J.: Application of
advection-diffusion routing model to ﬂood wave propagation:
A case study on Big Piney River, Missouri USA, J. Earth
Sci.-China, 27, 9–14, https://doi.org/10.1007/s12583-016-0626-
3, 2016.
Yeste, P., García-Valdecasas Ojeda, M., Gámiz-Fortis, S. R., Castro-
Díez, Y., Bronstert, A., and Esteban-Parra, M. J.: A large-sample
modelling approach towards integrating streamﬂow and evapora-
tion data for the Spanish catchments, Hydrol. Earth Syst. Sci., 28,
5331–5352, https://doi.org/10.5194/hess-28-5331-2024, 2024.
Zhang,
Z.,
Chen,
Y.,
Zhang,
G.,
and
Zhang,
X.:
Sim-
ulation
of
Hydrological
Processes
in
the
Jing
River
Basin Based on the WEP Model, Water-Sui, 15, 2989,
https://doi.org/10.3390/w15162989, 2023.
Zheng, X.: Easy VIC Build v0.2.0, Zenodo [computer software],
https://doi.org/10.5281/zenodo.21738705, 2026a.
Zheng, X.: Data for “An Open-Source Python Framework for the
Flexible Deployment and Advanced Applications of the Vari-
able Inﬁltration Capacity (VIC) Model”, Zenodo [data set],
https://doi.org/10.5281/zenodo.21771543, 2026b.
Zheng, X., Liu, D., Wang, H., Ma, C., Liu, H., Ming, G., Li, Q.,
Khan, M. Y. A., and Hussain, F.: What can hydrological mod-
elling gain from spatially explicit parameterization and multi-
gauge calibration?, Hydrol. Earth Syst. Sci., 30, 2493–2521,
https://doi.org/10.5194/hess-30-2493-2026, 2026.
Zhong, L., Lei, H., and Gao, B.: Developing a Physics-Informed
Deep Learning Model to Simulate Runoff Response to Cli-
mate Change in Alpine Catchments, Water Resour. Res., 59,
https://doi.org/10.1029/2022wr034118, 2023.
Zink, M., Kumar, R., Cuntz, M., and Samaniego, L.: A high-
resolution dataset of water ﬂuxes and states for Germany ac-
counting for parametric uncertainty, Hydrol. Earth Syst. Sci., 21,
1769–1790, https://doi.org/10.5194/hess-21-1769-2017, 2017.
https://doi.org/10.5194/gmd-19-10503-2026
Geosci. Model Dev., 19, 10503–10531, 2026

