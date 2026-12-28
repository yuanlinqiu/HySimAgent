# P01: page-aware paper text

- Original SHA-256: `7400e85186f410680005bf756da50c96c0889171880f94546453f6240d8e7f6b`
- Status: extracted reading aid. Physical PDF pages are authoritative locators; printed page labels are not inferred.
- Mathematical notation and central tables require explicit visual review before rule extraction.

<a id="pdf-page-01"></a>
## Physical PDF page 1

[Original page image](../../index.md#p01)

Geosci. Model Dev., 11, 3481–3496, 2018
https://doi.org/10.5194/gmd-11-3481-2018
© Author(s) 2018. This work is distributed under
the Creative Commons Attribution 4.0 License.
The Variable Infiltration Capacity model version 5 (VIC-5):
infrastructure improvements for new applications and
reproducibility
Joseph J. Hamman1,a, Bart Nijssen1, Theodore J. Bohn2, Diana R. Gergel1, and Yixin Mao1
1Department of Civil & Environmental Engineering, University of Washington, Seattle, WA, USA
2School of Earth and Space Exploration, Arizona State University, Tempe, AZ, USA
anow at: Hydrometeorological Applications Program, Research Applications Laboratory, National Center for Atmospheric
Research, Boulder, Colorado, USA
Correspondence: Bart Nijssen (nijssen@uw.edu)
Received: 9 February 2018 – Discussion started: 22 March 2018
Revised: 5 July 2018 – Accepted: 21 July 2018 – Published: 30 August 2018
Abstract. The Variable Infiltration Capacity (VIC) model is
a macroscale semi-distributed hydrologic model. VIC devel-
opment began in the early 1990s and the model has since
been used extensively for basin- to global-scale applications
that include hydrologic dataset construction, trend analysis
of hydrologic fluxes and states, data evaluation and assim-
ilation, forecasting, coupled climate modeling, and climate
change impact assessment. Ongoing operational applications
of the VIC model include the University of Washington’s
drought monitoring and forecasting systems and NASA’s
Land Data Assimilation System. This paper documents the
development of VIC version 5 (VIC-5), which includes a ma-
jor reconfiguration of the legacy VIC source code to support
a wider range of modern hydrologic modeling applications.
The VIC source code has been moved to a public GitHub
repository to encourage participation by the broader user
and developer communities. The reconfiguration has sepa-
rated the core physics of the model from the driver source
code, whereby the latter is responsible for memory alloca-
tion, preprocessing and post-processing, and input–output
(I–O). VIC-5 includes four drivers that use the same core
physics modules, but which allow for different methods for
accessing this core to enable different model applications.
Finally, VIC-5 is distributed with robust test infrastructure,
components of which routinely run during development us-
ing cloud-hosted continuous integration. The work described
here provides an example to the model development com-
munity for extending the life of a legacy model that is being
used extensively. The development and release of VIC-5 rep-
resents a significant step forward for the VIC user commu-
nity in terms of support for existing and new model applica-
tions, reproducibility, and scientific robustness.
1
Introduction
The Variable Infiltration Capacity (VIC) model (Liang et al.,
1994) is a semi-distributed macroscale hydrologic model
(MHM) that has been applied in a broad set of use cases. The
model has been used for numerous water and energy balance
studies in the US (Abdulla and Lettenmaier, 1997; Nijssen
et al., 1997), the Arctic (Adam and Lettenmaier, 2008; Su
et al., 2005; Tan et al., 2011; Hamman et al., 2016), and
globally (Nijssen et al., 2001a, b, c; Sheffield et al., 2009).
One result of these studies has been refinement of the model
to better represent key hydrological processes (Andreadis
et al., 2009; Cherkauer et al., 2003; Liang et al., 1996, 1999).
Ongoing real-time applications of the VIC model include
the University of California, Los Angeles’ drought moni-
toring and forecasting systems (http://www.hydro.ucla.edu/
SurfaceWaterGroup/forecast/monitor/index.shtml, last ac-
cess: 20 August 2018), and NASA’s Land Data Assimila-
tion System (LDAS; https://ldas.gsfc.nasa.gov, last access:
20 August 2018). Table 1 provides additional examples of
the use of VIC for hydrological, water resources, and water
and energy budget applications.
Published by Copernicus Publications on behalf of the European Geosciences Union.


<a id="pdf-page-02"></a>
## Physical PDF page 2

[Original page image](../../index.md#p01)

3482
J. J. Hamman et al.: VIC-5: infrastructure improvements
Table 1. Examples of VIC applications.
Dataset construction
US
Maurer et al. (2002)
Global
Nijssen et al. (2001a, c), Sheffield et al. (2006)
Arctic
Hamman et al. (2017)
Historic trend analysis
Snow
Hamlet et al. (2005), Shi et al. (2011), Mote et al. (2005)
Land use and/or land cover change
Matheussen et al. (2000)
Streamflow
Hamlet and Lettenmaier (2007), Hamlet et al. (2007), Tan et al. (2011)
Drought
Gao et al. (2011), Sheffield and Wood (2007, 2008), Sheffield et al. (2009),
Wang et al. (2011), Nijssen et al. (2014)
Data evaluation
Satellite precipitation
Nijssen and Lettenmaier (2004), Pan et al. (2010), Su et al. (2008)
Reanalysis
Maurer et al. (2001)
Data assimilation
Snow
Andreadis and Lettenmaier (2006)
Soil moisture
Pan and Wood (2006)
Forecasting and nowcasting
Droughts
Shukla et al. (2011), Sheffield et al. (2014)
Streamflow
Hamlet and Lettenmaier (1999), Li et al. (2009), Wood et al. (2002)
Predictability
Gebregiorgis and Hossain (2011), Maurer and Lettenmaier (2003)
Climate change impact analysis
Hydrology
Barnett et al. (2005), Beyene et al. (2010), Nijssen et al. (2001b),
Schewe et al. (2014), Gergel et al. (2017)
Water resources
Christensen and Lettenmaier (2007), Das et al. (2011), Hamlet and Lettenmaier (1999)
Coupled land–atmosphere modeling
US
Zhu et al. (2009)
Arctic
Hamman et al. (2016)
Although the motivation for the development of VIC, as
documented in the original VIC publication (Liang et al.,
1994), was as a land surface scheme for coupled land–
atmosphere models and earth system models (ESMs), the
VIC model has been applied predominantly in uncoupled
modeling studies in which there is no feedback from the
land surface to the atmosphere. VIC and other uncoupled
MHMs have continued to exist alongside fully coupled land
surface schemes and have developed a large user community
for a number of reasons: (a) their focus on the representa-
tion of hydrological processes often resulted in simulations
that were hydrologically more credible than the land surface
schemes typically used in coupled land–atmosphere models
(as shown, for instance, in the Project for Intercomparison
of Land Surface Parameterizations, PILPS; Bowling et al.,
2003; Wood et al., 1998); (b) their ability to simulate vari-
ables that are directly relevant for water resources manage-
ment, such as streamflow, makes them useful for planning
and impact studies; and (c) their lower demand for compu-
tational resources (compared with coupled models) allows
research groups that do not have access to supercomputers
to perform large-scale simulations. Most of these uncoupled
MHMs can, for most applications, be run on single proces-
sors or small computer clusters.
Because VIC was traditionally operated as a stand-alone
land surface scheme, there were no requirements for the
model code to communicate with other model components
in a coupled environment. In other words, there was no
requirement for the model to “play well with others”. In-
stead, the model run-time environment focused on simplic-
ity with the goal that VIC could run without the need for
specific machine architectures, compilers, or third-party li-
braries. Model development prior to version 5 did not follow
a well-defined development track and was directed primarily
by the needs of specific model experiments. Relatively lit-
tle attention was paid to improvements of the model infras-
tructure, which had remained essentially unchanged since its
initial release in the early 1990s, including input–output (I–
Geosci. Model Dev., 11, 3481–3496, 2018
www.geosci-model-dev.net/11/3481/2018/


<a id="pdf-page-03"></a>
## Physical PDF page 3

[Original page image](../../index.md#p01)

J. J. Hamman et al.: VIC-5: infrastructure improvements
3483
O) formats. As a consequence, model implementation typi-
cally required extensive preprocessing and post-processing,
including reformatting and processing of model input and
output files. The few VIC applications within multi-model
frameworks (e.g., NASA LIS; Kumar et al., 2006) required
significant customized reconfiguration of the model inter-
face. While VIC model source code was version controlled
and publicly available since the early 1990s, model develop-
ment was not always transparent. The source code repository
of record resided on a private machine at the University of
Washington, where most of the development was conducted.
Although the ability to run MHMs such as VIC in un-
coupled mode has been one of their strengths, earth system
science has reached a point at which the inability of some
MHMs to be used in both coupled and uncoupled mode is a
serious shortcoming. While a few previous efforts have been
made to couple VIC to both atmospheric and fully coupled
earth system models (e.g., Zhu et al., 2009; Hamman et al.,
2016), these methods have been ad hoc and required signif-
icant rewriting of the model infrastructure. In effect, this re-
sulted in a version of the model code that was coupled, but
which would rapidly become obsolete relative to the uncou-
pled VIC version, which was the main path for model en-
hancement and improvement.
Interest in and advocacy for the use of established software
development methods has grown in recent years in the fields
of hydrology and the earth sciences to promote reproducibil-
ity of model and analysis results (e.g., Wilson et al., 2014;
Ceola et al., 2015; Fienen and Bakker, 2016; Gil et al., 2016;
Hutton et al., 2016). Opinions differ with respect to the best
workflows to promote reproducibility. For example, an active
discussion ensued in response to the paper by Hutton et al.
(2016), not so much about the need for improved workflows,
but about implementation details and the required level of
rigor (Anel, 2017; Melsen et al., 2017; Hut et al., 2017; Hut-
ton et al., 2017a, b). This debate takes place within a broader
academic discussion of the need for open-source computer
programs to increase scientific transparency in the model de-
velopment and application process (Ince et al., 2012). Im-
proved model source code maintenance, standardized test se-
tups, and transparency comprise only part of this drive to-
wards greater reproducibility. Other aspects include model
and workflow documentation, versioning of datasets, and
inclusion and standardization of metadata. It is with these
points in mind that many of the new process and infrastruc-
ture improvements discussed in this paper were developed.
This paper documents the development of VIC version 5,
hereafter referred to as VIC-5, a new major release of the
VIC model. The motivation for the development of VIC-5
is to extend the usefulness of VIC by adding the necessary
infrastructure to allow the model to operate in a number of
coupled and uncoupled modes, while relying on the same
underlying physics implementations, and to ensure that up-
grades to the physics routines are automatically available to
all model configurations. In this paper we describe the soft-
ware, infrastructure, and associated improvements in VIC-5
and provide baseline model diagnostics in terms of compu-
tational performance. The initial VIC-5 release does not add
new or improved physical process representations compared
to the last release of the VIC-4 development track (version
4.2.d). Instead, the development of VIC-5 focused on recon-
figuring the legacy VIC source code to support a wider range
of modeling applications, to better integrate VIC with other
applications, and to enhance reproducibility and source code
maintenance. Therefore, this paper does not attempt to pro-
vide a scientific benchmarking of the VIC model. We have,
however, provided a summary table of the key improvements
to the VIC model since the original Liang et al. (1994) paper
in Appendix A.
This paper is organized as follows. Section 2 briefly out-
lines the VIC legacy infrastructure in the model versions be-
fore VIC-5, details our design objectives, and discusses the
major infrastructure changes implemented to meet those ob-
jectives. Section 3 includes results from test simulations with
the new model code. The results and discussion from these
test simulations are presented in Sect. 4. Concluding remarks
are provided in Sect. 5 along with a discussion of our efforts
to create and cultivate a VIC user community and to share
the model source code.
2
VIC infrastructure
2.1
Legacy implementation
Although VIC was originally intended to function as a land
surface component in ESMs (Liang et al., 1994), its early
development as a stand-alone model led to a model infras-
tructure that was poorly suited to coupling with atmospheric
models. Most importantly, because model physics did not ac-
count for fluxes between adjacent grid cells (as was and re-
mains common among land surface components of ESMs),
VIC used a time-before-space computation order in which
all time steps for a given model grid cell were completed
before the model moved to the next location. We will re-
fer to the time-before-space configuration as vector mode.
This scheme is in direct conflict with atmospheric models,
which use a space-before-time computation order in which
all grid cells in the entire model domain are simulated for
a single time step before advancing to the next time step.
We will refer to the space-before-time configuration as im-
age mode. In addition, consistent with the vector mode im-
plementation, VIC’s inputs and outputs consisted of one or
more (ASCII or binary) files per grid cell, each containing
the entire time series of a cell’s fluxes and states. While this
kept VIC’s memory requirements relatively low, it led to an
unwieldy number of files as domain size and grid resolution
increased. Furthermore, analyzing, plotting, and publishing
results from these files often required a time-consuming con-
version to more flexible formats such as Unidata’s Network
www.geosci-model-dev.net/11/3481/2018/
Geosci. Model Dev., 11, 3481–3496, 2018


<a id="pdf-page-04"></a>
## Physical PDF page 4

[Original page image](../../index.md#p01)

3484
J. J. Hamman et al.: VIC-5: infrastructure improvements
Common Data Form (NetCDF; Rew and Davis, 1990). The
challenge presented by separate files for each model grid cell
is insidious. While it makes it easy to examine time series
for individual grid cells, it makes it more difficult to examine
time series of domain-wide model output and can hide er-
rors in spatial model inputs and outputs that may be readily
apparent upon inspection of a time series of spatial output.
While VIC’s original infrastructure may have made cou-
pling within ESMs difficult, it also contributed to the model’s
wide uptake throughout the hydrologic modeling commu-
nity. Previous versions of VIC were very portable, required
no third-party libraries, were easy to run in single-point mode
for testing or comparison with point observations, and were
trivial to parallelize across many processors and machines
by manually subdividing the domain and running each sub-
domain on a separate processor. It was this simple infras-
tructure, combined with the inclusion of built-in convenience
tools such as the meteorological variable disaggregator based
on the Mountain Climate Simulator (MT-CLIM) algorithms
(Thornton and Running, 1999; Bohn et al., 2013), publicly
available regional and global forcing and parameter datasets,
and publicly available source code, that greatly contributed
to VIC’s wide adoption in the hydrologic modeling commu-
nity.
2.2
Design goals for VIC-5
The VIC-5 release includes a complete refactor of the model
source code. The design goals of the refactor included the
following:
– separation of the model physical core from the driver
code;
– multiple model drivers to support a range of modeling
applications;
– parallel processing to facilitate efficient large domain
simulations;
– machine-independent and self-documenting I–O for-
mats such as NetCDF;
– model extensions framework to facilitate coupling of
sub-model components;
– comprehensive test suite to guide future model use and
development;
– source code availability and version control via an
online platform to enable community participation in
model maintenance and development and to promote
transparency; and
– improved model documentation.
The implementation details for each of these topics are dis-
cussed in the following sections.
Figure 1. The reconfigured VIC-5 source code structure. The
“physical core” includes the scientific modules of VIC (e.g., rou-
tines that simulate the fluxes and states of the model) and is used
by each of the four drivers. The remainder of the VIC source code
structure is considered driver-level code. Each driver uses compo-
nents of the shared driver to minimize code duplication at the driver
level. Likewise, the shared image driver includes source code that is
used by both the image and CESM drivers (e.g., MPI and NetCDF
utilities). Finally, the “extensions” constitute optional and driver-
specific sub-models.
A practical motivating factor in the development of VIC-5
was to enable coupling of VIC within the Regional Arctic
System Model (RASM; Hamman et al., 2016), a regional
implementation of the Community Earth System Model
(CESM; Hurrell et al., 2013), while maintaining usability
as a stand-alone model. In RASM, VIC-5 is directly cou-
pled to CESM’s flux coupler (CPL7; Craig et al., 2012) via
the Model Coupling Toolkit interface (MCT; Larson et al.,
2005). As implemented within RASM, this interface allows
VIC to be coupled to the Weather Research and Forecast-
ing (WRF) atmospheric model (Skamarock, 2008) and the
RVIC streamflow routing model (Hamman et al., 2017) com-
ponents, while maintaining the legacy and stand-alone model
infrastructure, which have a large existing user base. The suc-
cessful coupling of VIC-5 within RASM is a key demonstra-
tion of the benefits of the source code refactor. The new in-
frastructure will facilitate VIC to be coupled more readily to
other modeling systems in the future.
2.3
Drivers
The most significant change in the model reconfiguration was
the separation of the physical model core from the model
drivers, which are responsible for memory allocation, prepro-
cessing and post-processing, and input and output (I–O). The
VIC-5 source code structure is depicted in Fig. 1. The ini-
tial VIC-5 release includes four drivers, each using the same
physical model core.
Geosci. Model Dev., 11, 3481–3496, 2018
www.geosci-model-dev.net/11/3481/2018/


<a id="pdf-page-05"></a>
## Physical PDF page 5

[Original page image](../../index.md#p01)

J. J. Hamman et al.: VIC-5: infrastructure improvements
3485
1. The classic driver supports legacy VIC configurations
and runs in the traditional time-before-space or vector
mode. It uses ASCII and flat-binary file formats for I–
O. With the exceptions of the removal of the forcing
disaggregator and minor changes to the formatting and
naming of input options, the classic driver is backwards
compatible with VIC version 4.2.d. More discussion on
the removal of the forcing disaggregator from the classic
driver is provided in Sect. 2.6.
2. The image driver includes a stand-alone space-before-
time configuration, NetCDF I–O, and uses the mes-
sage passing interface (MPI; Gropp et al., 1996) and
OpenMP (Dagum and Menon, 1998) standards for par-
allel processing. The parallel processing functionality
combined with NetCDF I–O has significantly stream-
lined VIC simulations over large spatial domains. This
configuration also facilitates the direct coupling within
VIC of streamflow routing, reservoir, and irrigation pro-
cesses, all of which require spatial knowledge of hydro-
logic conditions as the model advances in time.
3. The CESM driver couples VIC to the Community Earth
System Model’s (CESM; Hurrell et al., 2013) flux cou-
pler (CPL7; Craig et al., 2012) and a prognostic at-
mosphere. The current application of the CESM driver
is within the Regional Arctic System Model (RASM;
Hamman et al., 2016), a regional implementation of
CESM. Future applications of the CESM driver could
be applied within the global version of CESM. Further-
more, the CESM driver may serve as a template for
other coupled model applications as it provides the in-
frastructure necessary to couple VIC, which is written in
C, to libraries and model components written in Fortran
via a standardized interface. The CESM driver shares
much of its foundational infrastructure with the image
driver. In particular, they share common source code for
their parallelization and I–O layers. See Fig. 1 for an il-
lustration of the shared infrastructure between the image
driver and the CESM driver.
4. The Python driver provides Python bindings to the func-
tions and data structures of VIC’s physical core. These
functions are made available as Python functions us-
ing the C Foreign Function Interface for Python (CFFI;
http://cffi.readthedocs.io, last access: 20 August 2018).
Although the Python driver is currently only used for
testing, this driver is uniquely suited for future interac-
tive classroom sessions, data assimilation, or large en-
semble applications.
Additionally, VIC includes a set of general “shared driver
utilities” that may be used by the individual drivers. These
utilities perform driver-level tasks, such as logging and allo-
cating memory, that are shared among all drivers. Grouping
these common utilities eliminated the duplication of source
code among the individual drivers.
2.4
Extensions
In VIC-5, we have introduced a model extensions frame-
work to facilitate the coupling of sub-model components.
Previous versions of VIC have added extended functional-
ity to the model such as streamflow routing (Lohmann et al.,
1996; Hamman et al., 2017), reservoirs, irrigation (Hadde-
land et al., 2006), glaciers and ice sheets, and dynamic vege-
tation and crops (Adam et al., 2015). These extensions were
added either as stand-alone post-processing options or via
highly customized interfaces. The motivating factor for de-
veloping a model extensions framework was to allow for the
optional coupling of existing sub-models that are beyond the
scope of core VIC applications or that are not feasible to add
for all drivers.
The updated model configuration facilitates the direct cou-
pling of new and existing subcomponents to VIC. Many of
the previously developed sub-model components required in-
formation from neighboring grid cells or upstream processes
(e.g., reservoir operations, irrigation). Leveraging the new
functionality within the image driver, VIC is now able to
provide information on storages and states from anywhere
in the model domain to these sub-models. As of VIC version
5.1, only the streamflow routing extension, which couples the
RVIC streamflow routing model (Hamman et al., 2017) to the
image driver, is complete.
A key concept in the design of the VIC extensions frame-
work is to allow for modular use and development of specific
extensions. Therefore, each extension is enabled via compile-
time options with the requirement that the model be able to
run with or without the extension turned on. When turned
off, each extension provides stub or no operation functions
that allow the model to run without impacting the simulation.
When turned on, each extension may use or modify state and
flux variables from the core VIC model.
2.5
Parallel computing
The VIC model does not include horizontal exchange be-
tween grid cells. In the past, this feature has allowed users to
manually parallelize their VIC applications by running VIC
simulations for different grid cells on separate cores or com-
puters (a technique referred to as poor man’s parallelization).
While this approach generally worked well for increasing the
throughput of model simulations, it required laborious and
time-intensive post-processing of the model output. Often-
times, the time required to post-process these VIC simula-
tions exceeded the model run time. In the image and CESM
drivers in VIC-5, we have added formal parallel processing
support by utilizing the MPI standard and shared memory
threading via OpenMP. The parallel scaling performance of
the VIC-5 image driver is discussed in detail in Sect. 3.
Because VIC model grid cells do not exchange water or
energy with their neighbors, each grid cell can be modeled
independently. Our MPI parallelization strategy is to use MPI
www.geosci-model-dev.net/11/3481/2018/
Geosci. Model Dev., 11, 3481–3496, 2018


<a id="pdf-page-06"></a>
## Physical PDF page 6

[Original page image](../../index.md#p01)

3486
J. J. Hamman et al.: VIC-5: infrastructure improvements
only to facilitate I–O operations. Thus, all I–O is performed
by the master process. Inputs are read and scattered to the
individual processors, while outputs are gathered and written
out by the master process. The default domain decomposition
uses a simple round-robin approach in which each grid cell in
the model domain is sequentially distributed to another pro-
cessor. For example, in the case of four MPI processes and
20 model grid cells, the first MPI process would handle grid
cells 1, 5, 9, 13, and 17; the second would handle 2, 6, 10, 14,
and 18 and so forth. In practice, this ensures a similar com-
putational load for each MPI process for the most common
VIC spatial configuration (a regular 2-D grid).
We have also implemented an alternative parallelization
strategy using OpenMP threading that may be used for con-
current simulation of multiple grid cells within a node or pro-
cess. As opposed to the full MPI parallelization, OpenMP
avoids some of the overhead inherent in MPI (e.g., com-
munication, data transfer). On some machines, the use of
hyper-threading with OpenMP may result in better scaling
than with MPI. Finally, the addition of OpenMP allows for
hybrid OpenMP-MPI parallelism wherein OpenMP and MPI
are used in concert. This advanced form of parallelism uti-
lizes MPI for inter-node communication and OpenMP for
shared-memory threading on-node.
2.6
Input and output
The image and CESM drivers use Unidata’s NetCDF library
for all I–O related to input parameters, meteorological forc-
ings, and model output. NetCDF is a software library that
reads and writes self-describing array-oriented scientific data
with its metadata. It has been widely adopted among the geo-
scientific modeling community and provides a convenient
self-describing machine-independent data format. Interfaces
to the NetCDF library are available in many scripting lan-
guages including Python, R, Matlab, and Julia. Output files
from the image and CESM drivers are formatted such that
they meet the NetCDF Climate and Forecast (CF) metadata
conventions version 1.6 (Eaton et al., 2009).
All drivers share a common logging module that greatly
improves VIC’s ability to self-document each model exper-
iment. This logging module records the model version, in-
put files, model settings, and performance statistics from key
parts of the model source code. The verbosity of the logging
module is controlled by a compile-time option. During model
development, the logging module also facilitates debugging
by providing full stack traces and line numbers when the
model exits unexpectedly. When using MPI for paralleliza-
tion, the logging module provides MPI task granularity when
logging messages.
The classic driver continues to support the legacy ASCII
and raw binary input and output file formats. We have also
added additional metadata to the header of the ASCII file
format but it has basically remained the same since VIC-4.
VIC previously included a meteorological forcing proces-
sor that made use of the MT-CLIM algorithms to estimate
radiation and humidity from daily inputs of precipitation and
temperature and which created sub-daily forcings from daily
inputs. In VIC-5, this forcing processor has been removed
from the model to facilitate a number of key enhancements
that are described below.
1. Exact restarts. In the versions of VIC that included the
MT-CLIM meteorological disaggregator, exact restarts
were not possible due to a rolling time average in the
MT-CLIM algorithm. By removing MT-CLIM in VIC-
5, it is now possible to end a run, save the model state
at that time step, and then start a new model run with
exactly the same model state. This improvement has
widespread applicability in hydrologic modeling and is
particularly important for forecasting and climate mod-
eling applications.
2. Identical treatment of forcings between drivers. The de-
velopment of the image driver, which runs in a space-
before-time loop order, was not compatible with MT-
CLIM’s loop order, which requires a time-before-space
order.
3. Improved transparency in the forcing generation pro-
cess. While VIC’s core function is as a hydrologic
model, specific modeling decisions were made when
MT-CLIM was chosen as VIC’s meteorological prepro-
cessor and those decisions were abstracted deep within
the model source code. As a result, the implications of
forcing VIC with only minimum and maximum temper-
ature and precipitation were abstracted away from and
mostly invisible to the user. Removing the preprocessor
from VIC enhances the transparency of the model by
forcing users to make specific choices about the source
of the model forcings.
A result of this change is that the input forcings must
now have the same time step length as the model simula-
tion. Consequently, for offline simulations based on widely
used gridded daily observations (e.g., Livneh et al., 2015),
forcing disaggregation must occur outside the model as a
preprocessing step. A Python-based stand-alone disaggrega-
tion tool, MetSim (http://metsim.readthedocs.io, last access:
20 August 2018), has been developed for this purpose.
VIC-5 has also eliminated all hard-coded model parame-
ters (e.g., emissivity of snow and the temperature lapse rate)
from the body of the source code and collected physical
constants into a single header file. Users may now specify
an optional “parameters” configuration file to override de-
fault model constants that were previously hard-coded val-
ues. These changes follow a push in the hydrologic modeling
community for hydrologic models to expose constant param-
eters (e.g., Mendoza et al., 2015) and greatly improves the
transparency, flexibility, and accessibility of the model.
Geosci. Model Dev., 11, 3481–3496, 2018
www.geosci-model-dev.net/11/3481/2018/


<a id="pdf-page-07"></a>
## Physical PDF page 7

[Original page image](../../index.md#p01)

J. J. Hamman et al.: VIC-5: infrastructure improvements
3487
2.7
Testing
VIC-5 introduces a comprehensive test suite, now distributed
with the model source code. The VIC test suite was de-
signed to serve three primary purposes: (1) automated diag-
nostics and benchmarking of model performance, following
Luo et al. (2012); (2) continuous integration providing au-
tomated build and unit tests to ensure reproducibility; and
(3) the enabled development of contributions from a broader
user community by facilitating consistency between model
developers. As the VIC developer community continues to
grow, this test suite will be an important tool in maintaining
the function of the supported drivers.
The test suite is made up of seven components.
1. Build. The build tests ensure that VIC may be compiled
and linked using a variety of different libraries and com-
pilers. Given the increased complexity of the software
stack supporting VIC, these tests are important to en-
sure portability of the model.
2. Unit. The unit tests check function-level source code be-
havior. Using the same C-to-Python bindings used in the
Python driver, many of the individual functions in VIC
are tested using the “pytest” unit test framework (http:
//doc.pytest.org, last access: 20 August 2018). These
tests target individual functions in the physical core of
the model and the shared driver. Specific tests for each
driver are handled in the system tests.
3. System. The system tests check the behavior of the in-
dividual drivers. Examples of these tests include checks
for exact restarts using model-generated state files, bi-
nary equivalence for simulations run with and without
parallel processing, and comparisons between drivers.
4. Science. The science tests utilize the classic driver to
run point simulations at a selection of observation loca-
tions (e.g., SNOTEL or AmeriFlux sites). We describe
the types of datasets that are used for these tests in Sect.
3.1. Analysis figures and summary statistics are made
as part of the automated test framework. Results from
these point simulations are quantitatively and qualita-
tively compared to observations and also to simulation
results from previous VIC versions. Figures 2 and 3 pro-
vide examples of aggregated output from the science
test suite. Additional discussion related to these figures
is provided in Sect. 4.
5. Examples. A set of short example VIC configurations
and inputs (parameters and forcings) are provided to
users for the classic and image drivers. The examples
tests check that the example data continue to run such
that new users can quickly and easily get started with
the VIC model.
6. Release. The release tests are longer, full domain (e.g.,
North America, global), image driver simulations per-
formed prior to each model release. These tests demon-
strate the current model behavior and are compared to
previous releases to evaluate the changes in the model
physics. These tests are archived for each model release
to allow for retrospective model comparison.
7. Performance. With the addition of parallel processing
to the image and CESM drivers, a set of tools for as-
sessing the parallel performance was needed. The per-
formance tests assess timing and memory statistics of
the VIC model. Results from these tests are highlighted
in Sect. 4.
The Build, Unit, System, and Examples tests are routinely
run using the Travis CI continuous integration system (https:
//about.travis-ci.com/, https://travis-ci.org/UW-Hydro/VIC,
last access: 20 August 2018) in which the VIC test suite is
executed using multiple compilers (GNU and Clang), MPI
libraries (MPICH and Open-MPI), and computational archi-
tectures (Linux and OS X). VIC’s Travis CI workflow in-
cludes the following steps: (1) selection of virtual machine
with preinstalled environments, (2) download of VIC source
code and test datasets from GitHub, (3) compilation of spe-
cific driver along with Python unit tests, and (4) execution of
test simulations for the specific driver implementation (e.g.,
image). If any of the tests in these steps fail for any part of the
test matrix, Travis CI returns a failed test status to the VIC
GitHub page. This functionality is routinely used in evaluat-
ing VIC modifications that are suggested on GitHub via pull
requests. VIC-5 has also been tested with the PGI, Intel, and
Cray compilers; however, they are not used by default in the
Travis CI test system.
2.8
Model distribution and documentation
Beginning in 2013, the VIC source code has been pub-
licly available on GitHub (https://github.com/UW-Hydro/
VIC, last access: 20 August 2018). GitHub is a web-hosting
service built on top of the Git version control system and
is meant to facilitate collaborative software development.
VIC development uses many of the features available from
GitHub including user and administrator controls, code re-
view tools, and a bug and issue tracker. The ability to pro-
vide detailed, line-by-line code reviews has been particularly
useful in the process of developing VIC-5 with multiple de-
velopers who have varying familiarity with the VIC source
code.
We have adopted the widely used “GitFlow” branching
model and workflow for managing the VIC Git repository.
The workflow provides guidance for managing development
branches and releases. Key features of the workflow are the
separation of the master branch from development, feature,
support, and bug-fix branches. This workflow is described in
detail as part of VIC’s online documentation.
www.geosci-model-dev.net/11/3481/2018/
Geosci. Model Dev., 11, 3481–3496, 2018


<a id="pdf-page-08"></a>
## Physical PDF page 8

[Original page image](../../index.md#p01)

3488
J. J. Hamman et al.: VIC-5: infrastructure improvements
Figure 2. Example summary figure from the VIC-5 SNOTEL science tests. Panels (a) and (b) compare observed snow water equivalent
(SWE) from SNOTEL sites to simulated SWE from VIC-4 (a) and VIC-5 (b). Panel (c) compares the results from the two VIC versions.
Figure 3. Example summary output from the VIC-5 science testing package comparing the annual cycle of latent heat (a) and sensible heat (b)
for four sample locations for VIC-4 (red) and VIC-5 (blue) to FLUXNET observations (gray). The shaded range represents the interannual
variability ( ± 0.5 SD). The r2 statistic shown in the upper left corner is calculated using the hourly time series from the observations and
model output from VIC-4 and VIC-5. The r2 statistic comparing VIC-4 and VIC-5 is 1.00 for all sites and is not shown in this figure.
Finally, VIC has adopted the semantic versioning sys-
tem (Preston-Werner, 2018) for determining new release
names. In short, beginning with VIC version 5.0.0, ver-
sion numbers follow a pattern of “MAJOR.MINOR.PATCH”
in which MAJOR versions represent when changes are in-
cluded that are not backward compatible, MINOR versions
represent when features and new functionality are added in a
backwards-compatible manner, and PATCH versions repre-
sent when backwards-compatible bug fixes are made.
As part of the development of VIC-5, we have imple-
mented an updated, comprehensive documentation website
for VIC (http://vic.readthedocs.io, last access: 20 August
2018). While previous versions of the VIC model did have a
documentation website, edits were only possible by the VIC
administrator, and the documentation was maintained sepa-
rately from the model source code. In VIC-5, the documen-
tation content is part of the VIC source code repository and
is hosted on ReadTheDocs (https://readthedocs.org/, last ac-
cess: 20 August 2018), a public documentation hosting ser-
vice. A key benefit of the updated documentation is the abil-
ity to provide versioned documentation that matches specific
model releases. This website is a particularly valuable tool
for new users as it combines tutorials for how to set up and
run VIC with a detailed description of the model itself.
3
VIC-5 simulations
The science, release, and performance tests described above
were performed prior to the release of VIC-5. The tests were
used to evaluate the final model version and were archived for
future comparisons during the model development process.
Geosci. Model Dev., 11, 3481–3496, 2018
www.geosci-model-dev.net/11/3481/2018/


<a id="pdf-page-09"></a>
## Physical PDF page 9

[Original page image](../../index.md#p01)

J. J. Hamman et al.: VIC-5: infrastructure improvements
3489
Table 2. Summary of tests and datasets.
Test type
Driver
Domain
Grid cells
Resolution
Time step
Forcings
Parameters
On
Travis
Build
Classic, image,
–
–
–
–
–
–
yes
CESM, Python
Unit
Python
–
–
–
–
–
–
yes
System
Classic, image,
Stehekin
16
1/8◦
1 h
Maurer et al. (2002)
Maurer et al. (2002)
yes
CESM,
Science
Classic
SNOTEL
448 point locations
point
1 h
in situ observations
Maurer et al. (2002)
no
FLUXNET
66 point locations
Examples
Classic, image
Stehekin
16
1/8◦
1 h
Maurer et al. (2002)
Maurer et al. (2002)
yes
Global
61 345
1/2◦
6 h
CRU-NCEP
Adam et al. (2006)
Release
Image
N. America
333 579
1/16◦
3 h
Livneh et al. (2015)
Livneh et al. (2015)
no
RASM
25 996
50 km
3 h
Sheffield et al. (2006)
Hamman et al. (2016)
Performance
Image
RASM
25 996
50 km
3 h
Sheffield et al. (2006)
Hamman et al. (2016)
no
Table 3. Hardware used in VIC image driver parallel scaling performance tests.
Thunder
Operated by
Air Force Research Laboratory (AFRL)
System
SGI ICE X
Peak PFLOPs
5.62
Parallel disk storage (PB)
12.2
Total nodes
3216
Cores per node
36
Core type
Intel Xeon E5-2699v3
Core speed (GHz)
2.3
Memory and node (GB)
128
Memory model
Shared on node, distributed across cluster
Interconnect type
FDR 14x InfiniBand or enhanced LX hypercube
This section, along with Table 2, describes the specifics of
the test simulations.
3.1
Science tests
The scientific verification of the VIC-5 release included point
comparisons of VIC simulations with 66 AmeriFlux sites
(Baldocchi et al., 1996, 2001; Bohn and Vivoni, 2016) and
448 SNOTEL sites. These sites cover a range of hydrocli-
mates across North America, providing a sufficiently large
collection of environments for testing purposes. For the VIC-
5 release, these datasets were used to ensure that the refac-
tor did not significantly modify the model behavior relative
to VIC-4. Future model development will use these archived
test outcomes to motivate and evaluate scientific changes to
the physical core of the model.
3.2
Release tests
We have designed a series of release tests that may be used
to benchmark the VIC model during the development and
release process. The release tests are continental-scale do-
main simulations performed using typical model settings.
The specifics of the release test simulations for the VIC-5
release are described in Table 2.
3.3
Performance tests
We tested the parallel scaling performance of the image
driver using a series of model simulations on the 50 km near
an equal-area pan-Arctic domain used as the standard config-
uration in RASM. This model domain is shown in Fig. 4 and
is detailed in Table 2. Here we demonstrate the scaling per-
formance of the parallelization scheme applied in VIC-5 for
which model throughput, defined as simulated model years
divided by wall time in units of days, is shown as a function
of the number of processors used. Two RASM image driver
model configurations were tested on the Thunder supercom-
puter at the US Air Force Research Laboratory (AFRL) De-
partment of Defense (DoD) Supercomputing Resource Cen-
ter (DSRC). Table 3 provides details on the hardware speci-
fications of this machine. The different model configurations
represent two ends of the complexity spectrum available in
the VIC model. Configuration A was run in water balance
www.geosci-model-dev.net/11/3481/2018/
Geosci. Model Dev., 11, 3481–3496, 2018


<a id="pdf-page-10"></a>
## Physical PDF page 10

[Original page image](../../index.md#p01)

3490
J. J. Hamman et al.: VIC-5: infrastructure improvements
Figure 4. The 50 km near the equal-area Regional Arctic System
Model (RASM) domain. The model domain is comprised of 25 996
grid cells. Shading denotes mean annual evapotranspiration from
a test simulation run with model configuration (B) as described in
Sect. 3.
mode, in which the energy balance is not explicitly closed,
resulting in a computationally less expensive model. Con-
versely, configuration B represents a much more complex
model, in which the energy and water budgets are solved
together using an iterative solver. Both configurations were
run over the same model domain with the same meteorologi-
cal forcings, with differences only in the model configuration
settings as described above. Both model configurations were
also tested using a hybrid OpenMP-MPI configuration with
a combination of shared memory threading and parallel pro-
cesses. Because memory requirements are modest for VIC,
we do not include any memory profiling of the VIC paral-
lelization schemes.
4
Results and discussion
The inclusion of a comprehensive science testing framework
within the VIC-5 repository, as introduced in Sect. 2.7, fa-
cilitates continuous and repeatable validation of the model
throughout the development process. Figure 2 shows a sum-
mary graphic from the SNOTEL component of the science
testing package. This figure demonstrates that VIC-4 and
VIC-5 are producing basically identical (r2 > 0.99) results
for snow water equivalent (SWE) and that the two model ver-
sions have similar performance statistics when compared to
observations. Figure 3 demonstrates an example comparison
of latent and sensible heat from the FLUXNET component of
the science testing package, showing a comparison between
VIC-5 and flux tower observations for a subset of the sites
included in the dataset. These automated diagnostics are par-
ticularly important throughout the model development and
evaluation process to ensure that changes to the core physics
of the model do not result in unintentional outcomes in other
Figure 5. Model throughput for the two model configurations de-
scribed in Sect. 3 run on the Thunder (SGI Ice X) supercom-
puter. The MPI-only simulations are shown in blue and the hybrid
OpenMP-MPI simulations are shown in orange.
parts of the code. Additionally, these tests help provide base-
line diagnostics for future VIC releases.
Improving the scaling performance of VIC-5 by adding
parallel processing functionality enables VIC-5 to be used for
more computationally expensive applications, such as high-
resolution modeling studies, sensitivity analyses, and cou-
pled earth system models (e.g., RASM) that have shorter
coupling intervals (e.g., 20 min) than the time steps that have
traditionally been used in VIC (hourly to daily). Figure 5
demonstrates the scaling performance for the two model con-
figurations. For the simpler model configuration (A), VIC run
with MPI shows high throughput, but extending paralleliza-
tion beyond four to eight nodes (144 to 288 cores) provides
little speedup. This behavior is indicative of a program that is
I–O limited. For the more complex model configuration (B),
VIC has significantly lower throughput, but scales efficiently
beyond 32 nodes (1152 cores). In this case, the physics code
is much more time intensive than the I–O code of the model.
For example, a comparison of the timing logs for two sim-
ulations that each use 144 MPI tasks shows that configura-
tion A spends 48 % on I–O operations, while configuration
B spends only 28 %. In practice, the scaling performance for
most parallel VIC applications is predominantly a function
of a computer’s interconnect and disk speeds. We expect that
VIC’s scaling performance would therefore be improved on
machines with more performant file systems (e.g., solid-state
disks) or faster interconnects.
We also evaluated the scaling performance of the hybrid
OpenMP-MPI parallelization in VIC and found that these
simulations do not perform as well as the pure MPI im-
plementation. Figure 5 also includes the hybrid OpenMP-
Geosci. Model Dev., 11, 3481–3496, 2018
www.geosci-model-dev.net/11/3481/2018/


<a id="pdf-page-11"></a>
## Physical PDF page 11

[Original page image](../../index.md#p01)

J. J. Hamman et al.: VIC-5: infrastructure improvements
3491
MPI test simulations. One probable explanation for this is
that the MPI libraries on the Thunder supercomputer are op-
timized such that the overhead of switching between MPI
and OpenMP is larger than the performance improvements
gained by shared memory threading. We expect that for other
combinations of model configuration, machine, compiler,
and MPI and OpenMP libraries, this hybrid parallelization
scheme will perform better than pure MPI.
Additional performance enhancement in the scaling of the
VIC image and CESM drivers will likely occur through the
application of parallel I–O. Collective parallel reading and
writing of NetCDF files, made possible through the NetCDF-
4 and HDF5 libraries, is expected to dramatically reduce
the amount of data passed via MPI processes. For comput-
ers with high-performance parallel disk systems, parallel I–O
should allow the model to scale well beyond the limits shown
in Fig. 5. The development of this feature has been reserved
for later releases in the VIC-5 development track.
5
Conclusions
The VIC model continues to serve a broad user community.
The VIC users email listserve (vic_users@u.washington.edu,
last access: 20 August 2018) has more than 420 active mem-
bers, and the analytics from the VIC website and documen-
tation indicate that there are upwards of 1000 individual VIC
users. The original VIC paper (Liang et al., 1994) continues
to be widely cited in the hydrologic modeling literature with
nearly 2300 citations as of January 2018. The VIC source
code was moved to a public GitHub repository in 2013. Since
then over 160 users and developers have checked out “forks”.
Additionally, we are aware of multiple ongoing developing
efforts by the VIC community to implement new features.
The open-source framework that we have implemented will
facilitate mechanisms for the integration of model improve-
ments from the greater VIC community into future VIC re-
leases.
Beginning in 2014, the VIC model has been licensed with
the open-source GNU General Public License version 2.
The motivation behind making the model source code com-
pletely open source was to encourage participation by the
model user and development community at large and to
increase scientific transparency in the model development
and application process (Ince et al., 2012). The VIC source
code now uses the Git version control system (Torvalds and
Hamano, 2010) and is publicly available on GitHub (https:
//github.com/UW-Hydro/VIC, last access: 20 August 2018).
While the majority of the VIC-5 development was done by
researchers at the University of Washington, a number of
features, additions, and bug fixes were made by unsolicited
contributors. For example, the implementation of the RVIC
streamflow routing extension within VIC (Sect. 2.4) was a
community contribution and provides a poignant illustration
of the benefits of convenient open-source collaboration.
The development of VIC-5 focused on refactoring the
legacy source code to support a range of modern modeling
applications. While the release of VIC-5 does not modify
existing or add new process representations, it does mod-
ernize the supporting infrastructure in the model while pre-
serving legacy functionality. The incorporation of state-of-
the-art software engineering tools, such as GitHub and con-
tinuous integration, will facilitate the ongoing development
and maintenance of the model by the broader VIC developer
community.
We expect VIC-5’s infrastructure improvements, com-
bined with a suite of modern software tools, will help guide
future VIC development and enable new applications of
the model. For example, the enhancements related to high-
performance computing will enable the application of the
VIC model across larger, higher-resolution domains or for
larger sensitivity experiments. Moreover, the improvements
to the development process that were part of the path to VIC-
5 represent a key component of the long-term sustainability
of the model source code and the continued availability of
the model as a tool for the modeling community.
Code availability. Appendix B describes the locations and license
information for the VIC source code and documentation. The source
code, input data, and VIC configurations used as demonstrations
for this paper are provided in this GitHub repository: https://github.
com/jhamman/VIC5_paper (last access: 20 August 2018) (Hamman
et al., 2018).
www.geosci-model-dev.net/11/3481/2018/
Geosci. Model Dev., 11, 3481–3496, 2018


<a id="pdf-page-12"></a>
## Physical PDF page 12

[Original page image](../../index.md#p01)

3492
J. J. Hamman et al.: VIC-5: infrastructure improvements
Appendix A: Key VIC model development milestones
Since the original release of the VIC model and the origi-
nal publication of Liang et al. (1994), continued model de-
velopment has added a series of new features and additional
process representations. Table A1 highlights the key model
development milestones and provides citations for the rele-
vant literature.
Appendix B: VIC model source code and documentation
B1
Archive
– Name: VIC.5.0.1
– Persistent identifier:
http://doi.org/10.5281/zenodo.267178
(last access: 20 August 2018)
– License: GNU General Public License
version 2 (GPL-2.0)
– Publisher: Zenodo
– Version published: 5.0.1
– Date published: 1 February 2017
Table A1. Summary of major VIC developments present in VIC-5, focusing on improved process representations, and the model versions
that were added since the original publication of Liang et al. (1994).
Vegetation
VIC.4.0.3
Resistance factor approach to canopy resistance (Wigmosta et al., 1994)
VIC.4.2.0
Fractional canopy coverage; daily time series of phenology (Bohn and Vivoni, 2016)
Lakes and wetlands
VIC.4.1.0
Lake and wetland model (Cherkauer et al., 2003; Bowling and Lettenmaier, 2010)
Soil
VIC.4.0.3
Finite-difference soil temperature scheme with frozen soil (Cherkauer and Lettenmaier, 1999)
VIC.4.0.3
Exponential (quick-flux) soil temperature profile (Liang et al., 1999)
VIC.4.1.0
Soil temperature statistical heterogeneity (Cherkauer et al., 2003)
VIC.4.1.0
Implicit soil temperature scheme with optional exponential node distribution (Adam and Lettenmaier, 2008)
Snow
VIC.4.0.3
Elevation (snow) bands (Nijssen et al., 1997)
VIC.4.0.3
Multilayer snowpack (Cherkauer and Lettenmaier, 1999; Andreadis et al., 2009)
VIC.4.1.0
Blowing snow sublimation (Bowling et al., 2004)
B2
Code repository
– Name: GitHub
– Identifier: https://github.com/UW-Hydro/VIC
(last access: 20 August 2018)
– License: GNU General Public License
version 2 (GPL-2.0)
– Date published: 1 February 2018
B3
Versioned documentation
– Name: ReadTheDocs
– Identifier: https://vic.readthedocs.io/en/vic.5.0.1/
(last access: 20 August 2018)
– License: GNU General Public License,
version 2 (GPL-2.0)
– Date published: 1 February 2017
Geosci. Model Dev., 11, 3481–3496, 2018
www.geosci-model-dev.net/11/3481/2018/


<a id="pdf-page-13"></a>
## Physical PDF page 13

[Original page image](../../index.md#p01)

J. J. Hamman et al.: VIC-5: infrastructure improvements
3493
Author contributions. JH, BN, and TB performed the majority of
the source code reconfiguration. BN provided overall oversight. JH
designed the experiments with help from YM and DG to carry them
out. JH and BN prepared the paper with contributions from all coau-
thors.
Competing interests. The authors declare that they have no conflict
of interest.
Acknowledgements. This research was supported in part by United
States Department of Energy (DOE) grants DE-FG02-07ER64460
and DE-SC0006856 to the University of Washington and grant
1216037 from the National Science Foundation’s Science, En-
gineering, and Education for Sustainability (SEES) program.
Supercomputing resources were provided through the United States
Department of Defense (DoD) High Performance Computing
Modernization Program (HPCMP) at the Army Engineer Research
and Development Center (ERDC) and the Air Force Research
Laboratory (AFRL). We thank Anthony Craig for his feedback
during the design and implementation of the image and CESM
drivers. We also thank Wietse Franssen and Iwan Supit for their
contributions to the streamflow routing extension.
Edited by: Jeffrey Neal
Reviewed by: Thorsten Wagener and two anonymous referees
References
Abdulla, F. A. and Lettenmaier, D. P.: Application of regional pa-
rameter estimation schemes to simulate the water balance of a
large continental river, J. Hydrol., 197, 258–285, 1997.
Adam, J. C. and Lettenmaier, D. P.: Application of new precipita-
tion and reconstructed streamflow products to streamflow trend
attribution in northern Eurasia, J. Climate, 21, 1807–1828, 2008.
Adam, J. C., Stephens, J. C., Chung, S. H., Brady, M. P., Evans,
R. D., Kruger, C. E., Lamb, B. K., Liu, M., Stöckle, C. O.,
Vaughan, J. K., Rajagopalan, K., Harrison, J. A., Tague, C. L.,
Kalyanaraman, A., Chen, Y., Guenther, A., Leung, F.-Y., Leung,
L. R., Perleberg, A. B., Yoder, J., Allen, E., Anderson, S., Chan-
drasekharan, B., Malek, K., Mullis, T., Miller, C., Nergui, T.,
Poinsatte, J., Reyes, J., Zhu, J., Choate, J. S., Jiang, X., Nel-
son, R., Yoon, J.-H., Yorgey, G. G., Johnson, K., Chinnayakana-
halli, K. J., Hamlet, A. F., Nijssen, B., and Walden, V.: BioEarth:
Envisioning and developing a new regional earth system model
to inform natural and agricultural resource management, Cli-
matic Change, 129, 555–571, https://doi.org/10.1007/s10584-
014-1115-2, 2015.
Andreadis, K. M. and Lettenmaier, D. P.: Assimilating remotely
sensed snow observations into a macroscale hydrology model,
Adv. Water Resour., 29, 872–886, 2006.
Andreadis, K. M., Storck, P., and Lettenmaier, D. P.: Mod-
eling
snow
accumulation
and
ablation
processes
in
forested environments, Water Resour. Res., 45, W05429,
https://doi.org/10.1029/2008WR007042, 2009.
Anel, J. A.: Comment on “Most computational hydrology
is not reproducible, so is it really science?” by Christo-
pher Hutton et al., Water Resour. Res., 53, 2572–2574,
https://doi.org/10.1002/2016WR020190, 2017.
Baldocchi, D., Valentini, R., Running, S., Oechel, W., and
Dahlman, R.: Strategies for measuring and modelling carbon
dioxide and water vapour fluxes over terrestrial ecosystems,
Glob. Change Biol., 2, 159–168, https://doi.org/10.1111/j.1365-
2486.1996.tb00069.x, 1996.
Baldocchi, D., Falge, E., Gu, L., Olson, R., Hollinger, D., Run-
ning, S., Anthoni, P., Bernhofer, C., Davis, K., Evans, R.,
Fuentes, J., Goldstein, A., Katul, G., Law, B., Lee, X., Malhi,
Y., Meyers, T., Munger, W., Oechel, W., Paw, K. T., Pilegaard,
K., Schmid, H. P., Valentini, R., Verma, S., Vesala, T., Wil-
son, K., and Wofsy, S.: FLUXNET: A New Tool to Study
the Temporal and Spatial Variability of Ecosystem-Scale Car-
bon Dioxide, Water Vapor, and Energy Flux Densities, B. Am.
Meteorol. Soc., 82, 2415–2434, https://doi.org/10.1175/1520-
0477(2001)082<2415:FANTTS>2.3.CO;2, 2001.
Barnett, T. P., Adam, J. C., and Lettenmaier, D. P.: Potential impacts
of a warming climate on water availability in snow-dominated
regions, Nature, 438, 303–309, 2005.
Beyene, T., Lettenmaier, D. P., and Kabat, P.: Hydrologic impacts
of climate change on the Nile River Basin: implications of the
2007 IPCC scenarios, Climatic Change, 100, 433–461, 2010.
Bohn, T. J. and Vivoni, E. R.: Process-based characteriza-
tion of evapotranspiration sources over the North Amer-
ican monsoon region, Water Resour. Res., 52, 358–384,
https://doi.org/10.1002/2015WR017934, 2016.
Bohn,
T.
J.,
Livneh,
B.,
Oyler,
J.
W.,
Running,
S.
W.,
Nijssen, B., and Lettenmaier, D. P.: Global evaluation of
MTCLIM and related algorithms for forcing of ecological
and hydrological models, Agr. Forest Meteorol., 176, 38–49,
https://doi.org/10.1016/j.agrformet.2013.03.003, 2013.
Bowling, L. C. and Lettenmaier, D. P.: Modeling the Ef-
fects of Lakes and Wetlands on the Water Balance of
Arctic
Environments,
J.
Hydrometeorol.,
11,
276–295,
https://doi.org/10.1175/2009JHM1084.1, 2010.
Bowling, L. C., Lettenmaier, D. P., Nijssen, B., Graham, L. P.,
Clark, D. B., El Maayar, M., Essery, R., Goers, S., Gusev, Y. M.,
Habets, F., van den Hurk, B., Jin, J., Kahan, D., Lohmann, D.,
Ma, X., Mahanama, S., Mocko, D., Nasonova, O., Niu, G.-
Y., Samuelsson, P., Shmakin, A. B., Takata, K., Verseghy, D.,
Viterbo, P., Xia, Y., Xue, Y., and Yang, Z.-L.: Simulation of high-
latitude hydrological processes in the Torne–Kalix basin: PILPS
Phase 2(e): 1: Experiment description and summary intercom-
parisons, Global Planet. Change, 38, 1–30, 2003.
Bowling,
L.
C.,
Pomeroy,
J.
W.,
and
Lettenmaier,
D.
P.:
Parameterization
of
Blowing-Snow
Sublima-
tion
in
a
Macroscale
Hydrology
Model,
J.
Hydrom-
eteorol.,
5,
745–762,
https://doi.org/10.1175/1525-
7541(2004)005<0745:POBSIA>2.0.CO;2, 2004.
Ceola, S., Arheimer, B., Baratti, E., Blöschl, G., Capell, R., Castel-
larin, A., Freer, J., Han, D., Hrachowitz, M., Hundecha, Y., Hut-
ton, C., Lindström, G., Montanari, A., Nijzink, R., Parajka, J.,
Toth, E., Viglione, A., and Wagener, T.: Virtual laboratories: new
opportunities for collaborative water science, Hydrol. Earth Syst.
Sci., 19, 2101–2117, https://doi.org/10.5194/hess-19-2101-2015,
2015.
Cherkauer,
K.
A.
and
Lettenmaier,
D.
P.:
Hydro-
logic
effects
of
frozen
soils
in
the
upper
Mississippi
www.geosci-model-dev.net/11/3481/2018/
Geosci. Model Dev., 11, 3481–3496, 2018


<a id="pdf-page-14"></a>
## Physical PDF page 14

[Original page image](../../index.md#p01)

3494
J. J. Hamman et al.: VIC-5: infrastructure improvements
River
basin,
J.
Geophys.
Res.,
104,
19599–19610,
https://doi.org/10.1029/1999JD900337, 1999.
Cherkauer, K. A., Bowling, L. C., and Lettenmaier, D. P.: Vari-
able infiltration capacity cold land process model updates, Global
Planet. Change, 38, 151–159, 2003.
Christensen, N. S. and Lettenmaier, D. P.: A multimodel ensemble
approach to assessment of climate change impacts on the hydrol-
ogy and water resources of the Colorado River Basin, Hydrol.
Earth Syst. Sci., 11, 1417–1434, https://doi.org/10.5194/hess-11-
1417-2007, 2007.
Craig, A. P., Vertenstein, M., and Jacob, R.: A new flex-
ible
coupler
for
earth
system
modeling
developed
for
CCSM4 and CESM1, Int. J. High Perform. C., 26, 31–42,
https://doi.org/10.1177/1094342011428141, 2012.
Dagum, L. and Menon, R.: OpenMP: an industry standard API for
shared-memory programming, IEEE Comput. Sci. Eng., 5, 46–
55, https://doi.org/10.1109/99.660313, 1998.
Das, T., Pierce, D. W., Cayan, D. R., Vano, J. A., and Letten-
maier, D. P.: The importance of warm season warming to west-
ern US streamflow changes, Geophys. Res. Lett., 38, L23403,
https://doi.org/10.1029/2011GL049660, 2011.
Eaton, B., Gregory, J., Drach, R., Taylor, K., and Hankin, S.:
NetCDF Climate and Forecast (CF) Metadata Conventions,
available
at:
http://cfconventions.org/Data/cf-conventions/
cf-conventions-1.4/build/cf-conventions.html
(last
access:
20 August 2018), 2009.
Fienen, M. N. and Bakker, M.: HESS Opinions: Repeatable re-
search: what hydrologists can learn from the Duke cancer
research scandal, Hydrol. Earth Syst. Sci., 20, 3739–3743,
https://doi.org/10.5194/hess-20-3739-2016, 2016.
Gao, Y., Vano, J. A., Zhu, C., and Lettenmaier, D. P.: Eval-
uating climate change over the Colorado River basin us-
ing regional climate models, J. Geophys. Res., 116, D13104,
https://doi.org/10.1029/2010JD015278, 2011.
Gebregiorgis, A. and Hossain, F.: How much can a priori hydrologic
model predictability help in optimal merging of satellite precipi-
tation products?, J. Hydrometeorol., 12, 1287–1298, 2011.
Gergel, D. R., Nijssen, B., Abatzoglou, J. T., Lettenmaier, D. P., and
Stumbaugh, M. R.: Effects of climate change on snowpack and
fire potential in the western USA, Climatic Change, 141, 287–
299, https://doi.org/10.1007/s10584-017-1899-y, 2017.
Gil, Y., David, C. H., Demir, I., Essawy, B. T., Fulweiler, R. W.,
Goodall, J. L., Karlstrom, L., Lee, H., Mills, H. J., Oh, J. H.,
Pierce, S. A., Pope, A., Tzeng, M. W., Villamizar, S. R., and
Yu, X.: Toward the Geoscience Paper of the Future: Best prac-
tices for documenting and sharing research from data to soft-
ware to provenance, Earth and Space Science, 3, 388–415,
https://doi.org/10.1002/2015ea000136, 2016.
Gropp, W., Lusk, E., Doss, N., and Skjellum, A.: A high-
performance, portable implementation of the MPI message pass-
ing interface standard, Parallel Computing, 22, 789 – 828,
https://doi.org/10.1016/0167-8191(96)00024-5, 1996.
Haddeland, I., Lettenmaier, D. P., and Skaugen, T.: Effects of
irrigation on the water and energy balances of the Col-
orado and Mekong river basins, J. Hydrol., 324, 210–223,
https://doi.org/10.1016/j.jhydrol.2005.09.028, 2006.
Hamlet, A. F. and Lettenmaier, D. P.: Effects of climate change
on hydrology and water resources in the Columbia River
Basin, JAWRA J. Am. Water Resour. As., 35, 1597–1623,
https://doi.org/10.1111/j.1752-1688.1999.tb04240.x, 1999.
Hamlet,
A.
F.
and
Lettenmaier,
D.
P.:
Effects
of
20th
century
warming
and
climate
variability
on
flood
risk
in
the
western
US,
Water
Resour.
Res.,
43,
W06427,
https://doi.org/10.1029/2006WR005099, 2007.
Hamlet, A. F., Mote, P. W., Clark, M. P., and Lettenmaier, D. P.:
Effects of temperature and precipitation variability on snowpack
trends in the Western United States*, J. Climate, 18, 4545–4561,
2005.
Hamlet, A. F., Mote, P. W., Clark, M. P., and Lettenmaier, D. P.:
Twentieth-century trends in runoff, evapotranspiration, and soil
moisture in the Western United States*, J. Climate, 20, 1468–
1486, 2007.
Hamman, J., Nijssen, B., Brunke, M., Cassano, J., DuVivier, A., He,
J., Lettenmaier, D., Maslowski, W., Roberts, A., and Zeng, X.:
The Land Surface Climate in the Regional Arctic System Model,
J. Climate, 29, 6543–6562, https://doi.org/10.1175/JCLI-D-15-
0415.1, 2016.
Hamman, J., Nijssen, B., Roberts, A., Craig, A., Maslowski, W., and
Osinski, R.: The Coastal Streamflow Flux in the Regional Arc-
tic System Model, J. Geophys. Res.-Oceans, 122, 1683–1701,
https://doi.org/10.1002/2016JC012323, 2017.
Hamman,
J.
J.,
Nijssen,
B.,
Mao,
Y.,
and
Gergel,
D.:
jhamman/VIC5_paper
(Version
final),
Zenodo,
https://doi.org/10.5281/zenodo.1400709, last access: 20 August
2018.
Hurrell, J. W., Holland, M. M., Gent, P. R., Ghan, S., Kay, J. E.,
Kushner, P., Lamarque, J.-F., Large, W. G., Lawrence, D., Lind-
say, K., Lipscomb, W. H., Long, M. C., Mahowald, N., Marsh,
D. R., Neale, R. B., Rasch, P., Vavrus, S., Vertenstein, M.,
Bader, D., Collins, W. D., Hack, J. J., Kiehl, J., and Marshall,
S.: The Community Earth System Model a framework for col-
laborative research, B. Am. Meteorol. Soc., 94, 1339–1360,
https://doi.org/10.1175/BAMS-D-12-00121.1, 2013.
Hut, R. W., van de Giesen, N. C., and Drost, N.: Comment
on Most computational hydrology is not reproducible, so is
it really science?” by Christopher Hutton et al.: Let hydrol-
ogists learn the latest computer science by working with
Research Software Engineers (RSEs) and not reinvent the
waterwheel ourselves, Water Resour. Res., 53, 4524–4526,
https://doi.org/10.1002/2017wr020665, 2017.
Hutton, C., Wagener, T., Freer, J., Han, D., Duffy, C., and
Arheimer, B.: Most computational hydrology is not reproducible,
so is it really science?, Water Resour. Res., 52, 7548–7555,
https://doi.org/10.1002/2016wr019285, 2016.
Hutton, C., Wagener, T., Freer, J., Han, D. W., Duffy, C.,
and Arheimer, B.: Reply to comment by Melsen et al.
on “Most computational hydrology is not reproducible, so
is it really science?”, Water Resour. Res., 53, 2570–2571,
https://doi.org/10.1002/2017wr020476, 2017a.
Hutton,
C.,
Wagener,
T.,
Freer,
J.,
Han,
D.
W.,
Duffy,
C., and Arheimer, B.: Reply to comment by Anel on
“Most computational hydrology is not reproducible, so is
it really science?”, Water Resour. Res., 53, 2575–2576,
https://doi.org/10.1002/2017wr020480, 2017b.
Ince, D. C., Hatton, L., and Graham-Cumming, J.: The case for open
computer programs, Nature, 482, 485–488, 2012.
Geosci. Model Dev., 11, 3481–3496, 2018
www.geosci-model-dev.net/11/3481/2018/


<a id="pdf-page-15"></a>
## Physical PDF page 15

[Original page image](../../index.md#p01)

J. J. Hamman et al.: VIC-5: infrastructure improvements
3495
Kumar, S., Peters-Lidard, C., Tian, Y., Houser, P., Geiger, J., Olden,
S., Lighty, L., Eastman, J., Doty, B., Dirmeyer, P., Adams,
J., Mitchell, K., Wood, E., and Sheffield, J.: Land informa-
tion system: An interoperable framework for high resolution
land surface modeling, Environ. Modell. Softw., 21, 1402–1415,
https://doi.org/10.1016/j.envsoft.2005.07.004, 2006.
Larson, J., Jacob, R., and Ong, E.: The Model Coupling Toolkit:
A New Fortran90 Toolkit for Building Multiphysics Paral-
lel Coupled Models, Int. J. High Perform. C., 19, 277–292,
https://doi.org/10.1177/1094342005056115, 2005.
Li, H., Luo, L., Wood, E. F., and Schaake, J.: The role
of initial conditions and forcing uncertainties in seasonal
hydrologic
forecasting,
J.
Geophys.
Res.,
114,
D04114,
https://doi.org/10.1029/2008JD010969, 2009.
Liang, X., Lettenmaier, D. P., Wood, E. F., and Burges, S. J.: A
simple hydrologically based model of land surface water and en-
ergy fluxes for general circulation models, J. Geophys. Res., 99,
14415–14428, https://doi.org/10.1029/94JD00483, 1994.
Liang, X., Lettenmaier, D. P., and Wood, E. F.: One-dimensional
statistical dynamic representation of subgrid spatial variability of
precipitation in the two-layer variable infiltration capacity model,
J. Geophys. Res., 101, 21403–21422, 1996.
Liang, X., Wood, E. F., and Lettenmaier, D. P.: Modeling ground
heat flux in land surface parameterization schemes, J. Geophys.
Res., 104, 9581–9600, 1999.
Livneh, B., Bohn, T. J., Pierce, D. W., Munoz-Arriola, F., Nijssen,
B., Vose, R., Cayan, D. R., and Brekke, L.: A spatially com-
prehensive, hydrometeorological data set for Mexico, the US,
and Southern Canada 1950–2013, Scientific data, 2, 150042,
https://doi.org/10.1038/sdata.2015.42, 2015.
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
https://doi.org/10.1034/j.1600-0870.1996.t01-3-00009.x, 1996.
Luo, Y. Q., Randerson, J. T., Abramowitz, G., Bacour, C., Blyth, E.,
Carvalhais, N., Ciais, P., Dalmonech, D., Fisher, J. B., Fisher,
R., Friedlingstein, P., Hibbard, K., Hoffman, F., Huntzinger,
D., Jones, C. D., Koven, C., Lawrence, D., Li, D. J., Ma-
hecha, M., Niu, S. L., Norby, R., Piao, S. L., Qi, X., Peylin, P.,
Prentice, I. C., Riley, W., Reichstein, M., Schwalm, C., Wang,
Y. P., Xia, J. Y., Zaehle, S., and Zhou, X. H.: A framework
for benchmarking land models, Biogeosciences, 9, 3857–3874,
https://doi.org/10.5194/bg-9-3857-2012, 2012.
Matheussen, B., Kirschbaum, R. L., Goodman, I. A., O’Donnell,
G. M., and Lettenmaier, D. P.: Effects of land cover change
on streamflow in the interior Columbia River Basin (USA and
Canada), Hydrol. Process., 14, 867–885, 2000.
Maurer, E. P. and Lettenmaier, D. P.: Predictability of seasonal
runoff in the Mississippi River basin, J. Geophys. Res., 108,
8607, https://doi.org/10.1029/2002JD002555, 2003.
Maurer, E. P., O’Donnell, G. M., Lettenmaier, D. P., and
Roads, J. O.: Evaluation of the land surface water budget in
NCEP/NCAR and NCEP/DOE reanalyses using an off-line hy-
drologic model, J. Geophys. Res., 106, 17841–17862, 2001.
Maurer, E. P., Wood, A., Adam, J., Lettenmaier, D., and Nijssen, B.:
A long-term hydrologically based dataset of land surface fluxes
and states for the conterminous United States*, J. Climate, 15,
3237–3251, 2002.
Melsen, L. A., Torfs, P. J. J. F., Uijlenhoet, R., and Teul-
ing, A. J.: Comment on “Most computational hydrology
is not reproducible, so is it really science?” by Christo-
pher Hutton et al., Water Resour. Res., 53, 2568–2569,
https://doi.org/10.1002/2016wr020208, 2017.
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
we
unnecessarily
constraining
the
agility
of
complex
process-based models?, Water Resour. Res., 51, 716–728,
https://doi.org/10.1002/2014WR015820, 2015.
Mote, P. W., Hamlet, A. F., Clark, M. P., and Lettenmaier, D. P.: De-
clining Mountain Snowpack in western North America, B. Am.
Meteorol. Soc., 86, 39–49, https://doi.org/10.1175/BAMS-86-1-
39, 2005.
Nijssen, B. and Lettenmaier, D. P.: Effect of precipitation sampling
error on simulated hydrological fluxes and states: Anticipating
the Global Precipitation Measurement satellites, J. Geophys.
Res.,
109,
D02103,
https://doi.org/10.1029/2003JD003497,
2004.
Nijssen, B., Lettenmaier, D. P., Liang, X., Wetzel, S. W., and Wood,
E. F.: Streamflow simulation for continental-scale river basins,
Water Resour. Res., 33, 711–724, 1997.
Nijssen, B., O’Donnell, G. M., Hamlet, A. F., and Lettenmaier,
D. P.: Hydrologic sensitivity of global rivers to climate change,
Climatic Change, 50, 143–175, 2001a.
Nijssen, B., O’Donnell, G. M., Lettenmaier, D. P., Lohmann, D.,
and Wood, E. F.: Predicting the discharge of global rivers, J. Cli-
mate, 14, 3307–3323, 2001b.
Nijssen, B., Schnur, R., and Lettenmaier, D. P.: Global retrospective
estimation of soil moisture using the variable infiltration capacity
land surface model, 1980–93, J. Climate, 14, 1790–1808, 2001c.
Nijssen, B., Shukla, S., Lin, C., Gao, H., Zhou, T., Sheffield, J.,
Wood, E. F., and Lettenmaier, D. P.: A prototype global drought
information system based on multiple land surface models, J. Hy-
drometeorol., 15, 1661–1676, 2014.
Pan, M. and Wood, E. F.: Data assimilation for estimating the ter-
restrial water budget using a constrained ensemble Kalman filter,
J. Hydrometeorol., 7, 534–547, 2006.
Pan, M., Li, H., and Wood, E.: Assessing the skill of satellite-based
precipitation estimates in hydrologic applications, Water Resour.
Res.,
46,
W09535,
https://doi.org/10.1029/2009WR008290,
2010.
Preston-Werner, T.: Semantic Versioning 2.0.0, available at: https:
//semver.org/ (last access: 20 August 2018), 2018.
Rew,
R.
and
Davis,
G.:
NetCDF:
an
interface
for
sci-
entific
data
access,
IEEE
Comput.
Graph.,
10,
76–82,
https://doi.org/10.1109/38.56302, 1990.
Schewe, J., Heinke, J., Gerten, D., Haddeland, I., Arnell, N. W.,
Clark, D. B., Dankers, R., Eisner, S., Fekete, B. M., Colón-
González, F. J., Gosling, S. N., Kim, H., Liu, X., Masaki, Y.,
Portmann, F. T., Satoh, Y., Stacke, T., Tang, Q., Wada, Y.,
Wisser, D., Albrecht, T., Frieler, K., Piontek, F., Warszawski,
L., and Kabat, P.: Multimodel assessment of water scarcity un-
der climate change, P. Natl. Acad. Sci. USA, 111, 3245–3250,
https://doi.org/10.1073/pnas.1222460110, 2014.
Sheffield, J. and Wood, E. F.: Characteristics of global and regional
drought, 1950–2000: Analysis of soil moisture data from off-line
simulation of the terrestrial hydrologic cycle, J. Geophys. Res.,
112, D17115, https://doi.org/10.1029/2006JD008288, 2007.
www.geosci-model-dev.net/11/3481/2018/
Geosci. Model Dev., 11, 3481–3496, 2018


<a id="pdf-page-16"></a>
## Physical PDF page 16

[Original page image](../../index.md#p01)

3496
J. J. Hamman et al.: VIC-5: infrastructure improvements
Sheffield, J. and Wood, E. F.: Global trends and variability
in soil moisture and drought characteristics, 19502000, from
observation-driven simulations of the terrestrial hydrologic cy-
cle, J. Climate, 21, 432–458, 2008.
Sheffield, J., Goteti, G., and Wood, E. F.: Development of a 50-year
high-resolution global dataset of meteorological forcings for land
surface modeling, J. Climate, 19, 3088–3111, 2006.
Sheffield, J., Andreadis, K., Wood, E., and Lettenmaier, D.: Global
and continental drought in the second half of the twentieth cen-
tury: severity-area-duration analysis and temporal variability of
large-scale events, J. Climate, 22, 1962–1981, 2009.
Sheffield, J., Wood, E. F., Chaney, N., Guan, K., Sadri, S., Yuan,
X., Olang, L., Amani, A., Ali, A., Demuth, S., and Ogallo,
L.: A Drought Monitoring and Forecasting System for Sub-
Sahara African Water Resources and Food Security, B. Am. Me-
teorol. Soc., 95, 861–882, https://doi.org/10.1175/BAMS-D-12-
00124.1, 2014.
Shi, X., Groisman, P. Y., Déry, S. J., and Lettenmaier, D. P.: The
role of surface energy fluxes in pan-Arctic snow cover changes,
Environ. Res. Lett., 6, 035204, 2011.
Shukla, S., Steinemann, A. C., and Lettenmaier, D. P.: Drought
monitoring for Washington State: Indicators and applications,
J. Hydrometeorol., 12, 66–83, 2011.
Skamarock,
W.
C.:
A
description
of
theadvanced
re-
search
WRF
version
3,
NCAR
Tech.
Note,
1–96,
https://doi.org/10.5065/D68S4MVH, 2008.
Su, F., Adam, J. C., Bowling, L. C., and Lettenmaier, D. P.: Stream-
flow simulations of the terrestrial Arctic domain, J. Geophys.
Res.,
110,
D08112,
https://doi.org/10.1029/2004JD005518,
2005.
Su, F., Hong, Y., and Lettenmaier, D. P.: Evaluation of TRMM Mul-
tisatellite Precipitation Analysis (TMPA) and its utility in hydro-
logic prediction in the La Plata Basin, J. Hydrometeorol., 9, 622–
640, 2008.
Tan, A., Adam, J. C., and Lettenmaier, D. P.: Change in spring
snowmelt timing in Eurasian Arctic rivers, J. Geophys. Res., 116,
D03101, https://doi.org/10.1029/2010JD014337, 2011.
Thornton, P. E. and Running, S. W.: An improved algorithm for
estimating incident daily solar radiation from measurements of
temperature, humidity, and precipitation, Agr. Forest Meteorol.,
93, 211–228, https://doi.org/10.1016/S0168-1923(98)00126-9,
1999.
Torvalds, L. and Hamano, J.: Git: Fast version control system, avail-
able at: http://git-scm.com (last access: 20 August 2018), 2010.
Wang, A., Lettenmaier, D. P., and Sheffield, J.: Soil moisture
drought in China, 1950–2006, J. Climate, 24, 3257–3271, 2011.
Wigmosta, M. S., Vail, L. W., and Lettenmaier, D. P.: A distributed
hydrology-vegetation model for complex terrain, Water Re-
sour. Res., 30, 1665–1679, https://doi.org/10.1029/94WR00436,
1994.
Wilson, G., Aruliah, D. A., Brown, C. T., Chue Hong, N. P.,
Davis, M., Guy, R. T., Haddock, S. H. D., Huff, K. D., Mitchell,
I. M., Plumbley, M. D., Waugh, B., White, E. P., and Wilson,
P.: Best Practices for Scientific Computing, PLoS Biol., 12, 1–7,
https://doi.org/10.1371/journal.pbio.1001745, 2014.
Wood, A. W., Maurer, E. P., Kumar, A., and Lettenmaier,
D. P.: Long-range experimental hydrologic forecasting for
the eastern United States, J. Geophys. Res., 107, 4429,
https://doi.org/10.1029/2001JD000659, 2002.
Wood, E. F., Lettenmaier, D. P., Liang, X., Lohmann, D., Boone, A.,
Chang, S., Chen, F., Dai, Y., Dickinson, R. E., Duan, Q., Ek, M.,
Gusev, Y. M., Habets, F., Irannejad, P., Koster, R., Mitchel, K. E.,
Nasonova, O. N., Noilhan, J., Schaake, J., Schlosser, A., Shao, Y.,
Shmakin, A. B., Verseghy, D., Warrach, K., Wetzel, P., Xue, Y.,
Yang, Z.-L., and Zeng, Q.-c.: The Project for Intercomparison
of Land-surface Parameterization Schemes (PILPS) Phase 2(c)
Red-Arkansas River basin experiment: 1. Experiment description
and summary intercomparisons, Global Planet. Change, 19, 115–
135, https://doi.org/10.1016/S0921-8181(98)00044-7, 1998.
Zhu, C., Leung, R. L., Gochis, D., Qian, Y., and Lettenmaier, D. P.:
Evaluating the influence of antecedent soil moisture on variabil-
ity of the North American Monsoon precipitation in the cou-
pled MM5/VIC modeling system, J. Adv. Model. Earth Syst.,
1, 22 pp., https://doi.org/10.3894/james.2009.1.13, 2009.
Geosci. Model Dev., 11, 3481–3496, 2018
www.geosci-model-dev.net/11/3481/2018/


