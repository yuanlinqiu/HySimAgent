---
source_id: P34
language: en
status: page_anchored_extraction_not_scientific_verification
---

# Simulating human impacts on global water resources using VIC-5

DOI: https://doi.org/10.5194/gmd-13-5029-2020

Reading aid extracted from the retained PDF. PDF page numbers include cover pages. Equations and tables require checking against the original PDF.


<a id="pdf-page-01"></a>

## PDF page 1

Geosci. Model Dev., 13, 5029–5052, 2020
https://doi.org/10.5194/gmd-13-5029-2020
© Author(s) 2020. This work is distributed under
the Creative Commons Attribution 4.0 License.
Simulating human impacts on global water resources using VIC-5
Bram Droppers1, Wietse H. P. Franssen1, Michelle T. H. van Vliet2, Bart Nijssen3, and Fulco Ludwig1
1Water Systems and Global Change Group, Department of Environmental Sciences, Wageningen University,
P.O. Box 47, 6700 AA Wageningen, the Netherlands
2Department of Physical Geography, Utrecht University, P.O. Box 80115, 3508 TC Utrecht, the Netherlands
3Computational Hydrology Group, Department of Civil and Environmental Engineering,
University of Washington, P.O. Box 352700, 98195-2700, Seattle, USA
Correspondence: Bram Droppers (bram.droppers@wur.nl)
Received: 9 September 2019 – Discussion started: 2 December 2019
Revised: 13 July 2020 – Accepted: 27 August 2020 – Published: 27 October 2020
Abstract. Questions related to historical and future wa-
ter resources and scarcity have been addressed by several
macroscale hydrological models. One of these models is the
Variable Inﬁltration Capacity (VIC) model. However, further
model developments were needed to holistically assess an-
thropogenic impacts on global water resources using VIC.
Our study developed VIC-WUR, which extends the VIC
model using (1) integrated routing, (2) surface and ground-
water use for various sectors (irrigation, domestic, industrial,
energy, and livestock), (3) environmental ﬂow requirements
for both surface and groundwater systems, and (4) dam op-
eration. Global gridded datasets on sectoral demands were
developed separately and used as an input for the VIC-WUR
model.
Simulated national water withdrawals were in line with
reported Food and Agriculture Organization (FAO) na-
tional annual withdrawals (adjusted R2 > 0.8), both per sec-
tor and per source. However, trends in time for domes-
tic and industrial water withdrawal were mixed compared
with previous studies. Gravity Recovery and Climate Ex-
periment (GRACE) monthly terrestrial water storage anoma-
lies were well represented (global mean root-mean-squared
error, RMSE, values of 1.9 and 3.5 mm for annual and in-
terannual anomalies respectively), whereas groundwater de-
pletion trends were overestimated. The implemented anthro-
pogenic impact modules increased simulated streamﬂow per-
formance for 370 of the 462 anthropogenically impacted
Global Runoff Data Centre (GRDC) monitoring stations,
mostly due to the effects of reservoir operation. An as-
sessment of environmental ﬂow requirements indicates that
global water withdrawals have to be severely limited (by
39 %) to protect aquatic ecosystems, especially with respect
to groundwater withdrawals.
VIC-WUR has potential for studying the impacts of cli-
mate change and anthropogenic developments on current and
future water resources and sector-speciﬁc water scarcity. The
additions presented here make the VIC model more suited
for fully integrated worldwide water resource assessments.
1
Introduction
Questions related to historical and future water resources and
scarcity have been addressed by several macroscale hydro-
logical models over the last few decades (Liang et al., 1994;
Alcamo et al., 1997; Hagemann and Gates, 2001; Takata
et al., 2003; Krinner et al., 2005; Bondeau et al., 2007;
Hanasaki et al., 2008b; van Beek and Bierkens, 2009; Best
et al., 2011). Early efforts focused on the simulation of natu-
ral water resources and the impacts of land cover and climate
change on water availability (Oki et al., 1995; Nijssen et al.,
2001a, b). Recently, a larger focus has been on incorporating
anthropogenic impacts, such as water withdrawals and dam
operations, into water resource assessments (Alcamo et al.,
2003; Haddeland et al., 2006b; Biemans et al., 2011; Wada
et al., 2011b; Hanasaki et al., 2018).
Global water withdrawals have increased 8-fold over the
last century and are projected to increase further (Shiklo-
manov, 2000; Wada et al., 2011a). Although water with-
drawals are only a small fraction of the total global runoff
(Oki and Kanae, 2006), water scarcity can be severe due to
the variability of water in both time and space (Postel et al.,
Published by Copernicus Publications on behalf of the European Geosciences Union.



<a id="pdf-page-02"></a>

## PDF page 2

5030
B. Droppers et al.: Simulating human impacts on global water resources using VIC-5
1996). Severe water scarcity is already experienced by two-
thirds of the global population for at least part of the year
(Mekonnen and Hoekstra, 2016). To stabilize water availabil-
ity for different sectors (e.g. irrigation, hydropower, and do-
mestic uses), dams and reservoirs have been built, which are
able to strongly affect global river streamﬂow (Nilsson et al.,
2005; Grill et al., 2019). In addition, groundwater resources
are being extensively exploited to meet increasing water de-
mands (Rodell et al., 2009; Famiglietti, 2014).
One of the widely used macroscale hydrological mod-
els is the Variable Inﬁltration Capacity (VIC) model. This
model was originally developed as a land surface model
(Liang et al., 1994), but it has mostly been used as a stand-
alone hydrological model (Abdulla et al., 1996; Nijssen et al.,
1997) using an ofﬂine routing module (Lohmann et al., 1996,
1998a, b). Where land surface models focus on the verti-
cal exchange of water and energy between the land surface
and the atmosphere, hydrological models focus on the lateral
movement and availability of water. By combining these two
approaches, VIC simulations are strongly process based; this
provides a good basis for climate-impact modelling.
VIC has been used extensively in studies such as coupled
regional climate model simulations (Zhu et al., 2009; Ham-
man et al., 2016), combined river streamﬂow and water tem-
perature simulations (van Vliet et al., 2016), hydrological
sensitivity to climate change research (Hamlet and Letten-
maier, 1999; Nijssen et al., 2001a; Chegwidden et al., 2019),
global streamﬂow simulations (Nijssen et al., 2001b), ﬂow
regulation and redistribution research (Voisin et al., 2018;
Zhou et al., 2018), and real-time drought forecasting (Wood
and Lettenmaier, 2006; Mo, 2008). Several studies have also
used VIC to simulate the anthropogenic impacts of irriga-
tion and dam operation on water resources (Haddeland et al.,
2006a, b; Zhou et al., 2015, 2016) based on the model set-
up of Haddeland et al. (2006b). However, further develop-
ments were needed to holistically assess anthropogenic im-
pacts on global water resources using this model (Nazemi
and Wheater, 2015a, b; Döll et al., 2016; Pokhrel et al.,
2016).
Firstly, the VIC model did not include groundwater with-
drawals or water withdrawals from domestic, manufacturing,
and energy (thermoelectric) sources. Although these sectors
use less water than irrigation (Shiklomanov, 2000; Grobicki
et al., 2005; Hejazi et al., 2014), they are important actors
locally (Gleick et al., 2013), especially for the water–food–
energy nexus (Bazilian et al., 2011). Sufﬁcient water sup-
ply and availability are essential for meeting a range of local
and global sustainable development goals related to water,
food, energy, and ecosystems (Bijl et al., 2018). Secondly,
environmental ﬂow requirements (EFRs) have often been ne-
glected (Pastor et al., 2014), even though they are “neces-
sary to sustain aquatic ecosystems which, in turn, support hu-
man cultures, economies, sustainable livelihoods, and well-
being” (Arthington et al., 2018). Anthropogenic alterations
already strongly affect freshwater ecosystems (Carpenter
et al., 2011), with more than a quarter of all global rivers ex-
periencing very high biodiversity threats (Vorosmarty et al.,
2010). By neglecting EFRs, the sustainable water availability
for anthropogenic uses is overestimated (Gerten et al., 2013).
Lastly, while the model set-up of Haddeland et al. (2006b) al-
ready included important anthropogenic impact modules (i.e.
irrigation and dam operation), these were not fully integrated.
Therefore, multiple successive model runs were required (see
Sect. 2.1), which was computationally expensive – especially
for global water resources assessments.
Recently, version 5 of the VIC model (VIC-5) was re-
leased (Hamman et al., 2018), which focused on improving
the VIC model infrastructure. These improvements provide
the opportunity to fully integrate anthropogenic impacts into
the VIC model framework while also reducing computation
times. Here, the newly developed VIC-WUR model is pre-
sented (named after the development team at Wageningen
University and Research). The VIC-WUR model extends the
existing VIC-5 model using several modules that simulate
the anthropogenic impacts on water resources. These mod-
ules will implement previous major works on anthropogenic
impact modelling and will also integrate environmental ﬂow
requirements into VIC-5. The modules include the follow-
ing: (1) integrated routing, (2) surface and groundwater use
for various sectors (irrigation, domestic, industrial, energy,
and livestock), (3) environmental ﬂow requirements for both
surface and groundwater systems, and (4) dam operation.
The next section ﬁrst describes the original VIC-5 hy-
drological model (Sect. 2.1), which calculates natural wa-
ter resource availability. Subsequently, the integration of
the anthropogenic impact modules, which modify the wa-
ter resource availability, is described (Sect. 2.2). Global an-
thropogenic water uses for each sector are also estimated
(Sect. 2.3). To assess the capability of the newly developed
modules, the VIC-WUR results were compared with Food
and Agriculture Organization (FAO) national water with-
drawals by sector and by source (FAO, 2016); with Huang
et al. (2018), Steinfeld et al. (2006), and Shiklomanov (2000)
data on water withdrawals by sector; with Gravity Recov-
ery and Climate Experiment (GRACE) terrestrial water stor-
age anomalies (NASA, 2002); with Global Runoff Data Cen-
tre (GRDC) streamﬂow time series (GRDC, 2003); and with
Yassin et al. (2019) and Hanasaki et al. (2006) data on reser-
voir operation (Sect. 3.2). VIC-WUR simulation results are
also compared with various other state-of-the-art global hy-
drological models. Lastly, the impacts of adhering to surface
and groundwater environmental ﬂow requirements on water
availability are assessed (Sect. 3.3). This assessment is in-
cluded to indicate the effects of the newly integrated surface
and groundwater environmental ﬂow requirements on world-
wide water availability.
Geosci. Model Dev., 13, 5029–5052, 2020
https://doi.org/10.5194/gmd-13-5029-2020



<a id="pdf-page-03"></a>

## PDF page 3

B. Droppers et al.: Simulating human impacts on global water resources using VIC-5
5031
Figure 1. Schematic overview of the VIC-WUR model that includes the VIC-5 model (a) and several anthropogenic impact modules (b).
Water from river streamﬂow, groundwater, and small (within-grid) reservoirs is available for withdrawal. Surface and groundwater with-
drawals are constrained by environmental ﬂow requirements. Withdrawn water is available for irrigation, domestic, industrial, energy, and
livestock use. Unconsumed irrigation water is returned to the soil column of the hydrological model. Unconsumed water for the other sectors
is returned to the river streamﬂow. Small reservoirs ﬁll using surface runoff from the cell that they are located in, whereas large dam reservoirs
operate solely on rivers’ streamﬂow.
2
Model development
2.1
VIC hydrological model
The basis of the VIC-WUR model is the Variable Inﬁltration
Capacity model version 5 (VIC-5; Liang et al., 1994; Ham-
man et al., 2018). VIC-5 is an open-source macroscale hy-
drological model that simulates the full water and energy bal-
ance on a (latitude–longitude) grid. Each grid cell accounts
for sub-grid variability in land cover and topography as well
as allowing for variable saturation across the grid cell. For
each sub-grid, the water and energy balance is computed in-
dividually (i.e. sub-grids do not exchange water or energy
with one another). The methods used to calculate the water
and energy balance are summarized in Appendix A and are
mainly based on the work of Liang et al. (1994). For a de-
scription of the global calibration and validation of the water
balance, the reader is referred to Nijssen et al. (2001b).
VIC version 5 (Hamman et al., 2018) upgrades did not
change the model representation of physical processes, but
they improved the model infrastructure. Improvements in-
clude the use of NetCDF (network common data form) for
input and output processing and the implementation of par-
allelization through message passing interface (MPI). These
changes increase computational speed and make VIC-5 bet-
ter suited for (computationally expensive) global simula-
tions. The most signiﬁcant modiﬁcation that enables new
model applications is that VIC-5 also changed the process-
ing order of the model. In previous versions, all time steps
were processed for a single grid cell before continuing to the
next cell (time before space). In VIC-5, all grid cells are pro-
cessed before continuing to the next time step (space before
time). This development allows for interaction between grid
cells every time step, which is important for full integration
of the anthropogenic impact modules, especially water with-
drawals and dam operation.
For example, surface and subsurface runoff routing to
produce river streamﬂow was typically done as a post-
processing operation (Lohmann et al., 1996; Hamman et al.,
2017a), due to the time-before-space processing order of pre-
vious versions. In order for reservoirs to account for down-
stream water demand, an irrigation demand initialization
was required. This initialization could either be an indepen-
dent ofﬂine dataset (Voisin et al., 2013) or multiple succes-
sive model runs (Haddeland et al., 2006b). As VIC-5 uses
the space-before-time processing order, irrigation water de-
mands and runoff routing could be simulated each time step.
The routing post-process was replaced by our newly de-
veloped routing module, which simulates routing sequen-
tially (upstream to downstream) based on the Lohmann
et al. (1996) equations.
2.2
Anthropogenic impact modules
VIC-WUR extends the existing VIC-5 through the addition
of several newly implemented anthropogenic impact mod-
ules (Fig. 1). These modules include sector-speciﬁc water
withdrawal and consumption, environmental ﬂow require-
ments for both surface and groundwater systems, and dam
operation for large and small (within-grid) dams.
https://doi.org/10.5194/gmd-13-5029-2020
Geosci. Model Dev., 13, 5029–5052, 2020



<a id="pdf-page-04"></a>

## PDF page 4

5032
B. Droppers et al.: Simulating human impacts on global water resources using VIC-5
2.2.1
Water withdrawal and consumption
In VIC-WUR, sectoral water demands need to be speciﬁed
for each grid cell (Sect. 2.3). To meet water demands, water
can be withdrawn from river streamﬂow, small (within-grid)
reservoirs, and groundwater resources. Streamﬂow with-
drawals are abstracted from the grid cell discharge (as gen-
erated by the routing module), and reservoir withdrawals
are abstracted from small dam reservoirs (located in the
cell). Groundwater withdrawals are abstracted from the third-
layer soil moisture and an (unlimited) aquifer below the soil
column. Aquifer abstractions represent renewable and non-
renewable abstractions from deep groundwater resources.
Subsurface runoff is used to ﬁll the aquifer if there is a deﬁcit.
The partitioning of water withdrawals between surface and
ground water resources is data driven (similar to e.g. Döll
et al., 2012; Voisin et al., 2017; Hanasaki et al., 2018). Parti-
tioning was based on the study by Döll et al. (2012), who es-
timated groundwater withdrawal fractions for each sector in
around 15 000 national and subnational administrative units.
These groundwater fractions were mainly based on infor-
mation from the International Groundwater Resources As-
sessment Centre (IGRAC; https://www.un-igrac.org/, last ac-
cess: 17 October 2020) database. Surface water withdrawals
were partitioned between river streamﬂow and small reser-
voirs relative to water availability. Groundwater withdrawals
were ﬁrst withdrawn from the third soil layer, then from
the (remaining) river streamﬂow resources, and, ﬁnally, from
the groundwater aquifer. This order was implemented to
avoid an overestimation of non-renewable groundwater with-
drawals as a result of errors in the partitioning data. Aquifer
withdrawals are additionally limited by the pumping capac-
ity from Sutanudjaja et al. (2018), who estimated regional
pumping capacities based on information from IGRAC.
Water can also be withdrawn from the river streamﬂow of
other “remote” cells in delta areas. As rivers cannot split in
the routing module, the model is unable to simulate the re-
distribution of water resources in dendritic deltas. Therefore,
streamﬂow at the river mouth is available for use in delta
areas (partitioned based on demand) to simulate the actual
water availability. Delta areas were delineated by the global
delta map from Tessler et al. (2015).
In terms of water allocation, under conditions where water
demands cannot be met, water withdrawals are allocated to
the domestic, energy, manufacturing, livestock, and irrigation
sectors in that order. Withdrawn water is partly consumed,
meaning the water evaporates and does not return to the hy-
drological model. Consumption rates were set at 0.15 for the
domestic sector and 0.10 for the industrial sector, based on
data from Shiklomanov (2000). The water consumption in
the energy sector was based on Goldstein and Smith (2002)
and varies per thermoelectric plant based on the fuel type
and cooling system. For the livestock sector, the assump-
tion was made that all withdrawn water is consumed. Un-
consumed water withdrawals for these sectors are returned
as river streamﬂow. For the irrigation sector, consumption
was determined by the calculated evapotranspiration. Uncon-
sumed irrigation water remains in the soil column and even-
tually returns as subsurface runoff.
2.2.2
Environmental ﬂow requirements
Water withdrawals can be constrained by environmental ﬂow
requirements (EFRs). These EFRs specify the timing and
quantity of water needed to support terrestrial river ecosys-
tems (Smakhtin et al., 2004; Pastor et al., 2019). Surface and
groundwater withdrawals are constrained separately in VIC-
WUR, based on the EFRs for streamﬂow and baseﬂow re-
spectively. EFRs for streamﬂow specify the minimum river
streamﬂow requirements, whereas EFRs for baseﬂow specify
the minimum subsurface runoff requirements (from ground-
water to surface water). As baseﬂow is a function groundwa-
ter availability, baseﬂow requirements are used to constrain
groundwater (including aquifer) withdrawals.
Various EFR methods are available (Smakhtin et al., 2004;
Richter et al., 2012; Pastor et al., 2014). Our study used the
variable monthly ﬂow (VMF) method (Pastor et al., 2014)
to calculate the EFRs for streamﬂows. VMF calculates the
required streamﬂow as a fraction of the natural ﬂow during
high (30 %), intermediate (45 %), and low (60 %) ﬂow pe-
riods, as described in Appendix B. The VMF method per-
formed favourably compared with other hydrological meth-
ods, in 11 case studies where EFRs were calculated locally
(Pastor et al., 2014). The advantage of the VMF method
is that the method accounts for the natural ﬂow variability,
which is essential to support freshwater ecosystems (Poff
et al., 2010).
EFR methods for baseﬂow have been rather underdevel-
oped compared with EFR methods for streamﬂow. How-
ever, a presumptive standard of 90 % of the natural sub-
surface runoff through time was proposed by Gleeson and
Richter (2018), as described in Appendix B. This standard
should provide high levels of ecological protection, espe-
cially for groundwater-dependent ecosystems. Note that part
of the EFRs for baseﬂow are already captured in the EFRs
for streamﬂow, especially during low-ﬂow periods that are
usually dominated by baseﬂows. However, the EFRs for
baseﬂow speciﬁcally limit local groundwater withdrawals,
whereas EFRs for streamﬂow include the accumulated runoff
from upstream areas. Moreover, the chemical composition
of groundwater-derived ﬂows is inherently different, making
them a non-substitutable water ﬂow for environmental pur-
poses (Gleeson and Richter, 2018).
2.2.3
Dam operation
Due to the lack of globally available information on local
dam operations, several generic dam operation schemes have
been developed for macroscale hydrological models to repro-
duce the effect of dams on natural streamﬂow (Haddeland
Geosci. Model Dev., 13, 5029–5052, 2020
https://doi.org/10.5194/gmd-13-5029-2020



<a id="pdf-page-05"></a>

## PDF page 5

B. Droppers et al.: Simulating human impacts on global water resources using VIC-5
5033
et al., 2006a; Hanasaki et al., 2006; Zhao et al., 2016; Rougé
et al., 2019; Yassin et al., 2019). In VIC-WUR, a distinction
is made between “small” dam reservoirs (with an upstream
area smaller than the cell area) and “large” dam reservoirs,
similar to Hanasaki et al. (2018), Wisser et al. (2010), and
Döll et al. (2009). Small dam reservoirs act as buckets that
ﬁll using surface runoff from the grid cell they are located in,
and reservoirs’ storage can be used for water withdrawals in
the same cell. Large dam reservoirs are located in the main
river and use the operation scheme of Hanasaki et al. (2006),
as described in Appendix C.
The scheme distinguishes between two dam types:
(1) dams that do not account for water demands down-
stream (e.g. hydropower dams or ﬂood protection dams) and
(2) dams that do account for water demand downstream (e.g.
irrigation dams). For dams that do not account for demands,
dam release is aimed at reducing annual ﬂuctuations in dis-
charge. For dams that do account for demands, dam release
is additionally adjusted to provide more water during peri-
ods of high demand. The operation scheme was validated by
Hanasaki et al. (2006) for 28 reservoirs and has been used
in various other studies (Hanasaki et al., 2008b, 2018; Döll
et al., 2009; Pokhrel et al., 2012; Voisin et al., 2013). Here,
the scheme was adjusted slightly to account for monthly
varying EFRs and to reduce overﬂow releases, which is de-
scribed in Appendix C.
The Global Reservoir and Dam (GRanD) database
(Lehner et al., 2011) was used to specify location, capacity,
function (purpose), and construction year of each dam. The
capacity of multiple (small and large) dams located in the
same cell were combined.
2.3
Sectoral water demands
VIC-WUR water withdrawals are based on the irrigation, do-
mestic, industry, energy, and livestock water demand in each
grid cell. Water demands represent the potential water with-
drawal, which is reduced when insufﬁcient water is avail-
able. Irrigation demands were estimated based on the hy-
drological model, whereas water demands for other sectors
were provided to the model as an input. Domestic and in-
dustrial water demands were estimated based on several so-
cioeconomic predictors, whereas energy and livestock water
demands were derived from power plant and livestock distri-
bution data. Due to data limitations, the energy sector was in-
complete, and energy water demands were partly included in
the industrial water demands (which combined the remaining
energy and manufacturing water demands). For more details
concerning sectoral water demand calculations, the reader is
referred to Appendix D.
2.3.1
Irrigation demands
Irrigation demands were set to increase soil moisture in the
root zone so that water availability was not limiting crop
evapotranspiration and growth. The exception is rice paddy
irrigation (Brouwer et al., 1989), where irrigation was also
supplied to keep the upper soil layer saturated. Water de-
mands for rice paddy irrigation practices are relatively high
compared with conventional irrigation practices due to in-
creased evaporation and percolation. Therefore, the crop ir-
rigation demands for these two irrigation practices were cal-
culated and applied separately (i.e. in different sub-grids).
Note that multiple cropping seasons are included based on
the MIRCA2000 land use dataset (Portmann et al., 2010; see
Sect. 3.1 in this paper for more details).
Total irrigation demands also included transportation and
application losses. Note that transportation and application
losses are not “lost” but rather returned to the soil column
without being used by the crop. The water loss fraction was
based on Frenken and Gillet (2012), who estimated the ag-
gregated irrigation efﬁciency for 22 United Nations subre-
gions. Irrigation efﬁciencies were estimated based on the dif-
ference between AQUASTAT-reported irrigation water with-
drawals and calculated irrigation water requirements (Allen
et al., 1998), using data on crop information (e.g. growing
season and harvest area) from AQUASTAT.
2.3.2
Domestic and industrial demands
Domestic and industrial water withdrawals were estimated
based on the gross domestic product (GDP) per capita and
the gross value added (GVA) by industries respectively (from
Bolt et al., 2018; Feenstra et al., 2015; and World Bank,
2010; see Appendix D in this paper for more details). These
drivers do not fully capture the multitude of socioeconomic
factors that inﬂuence water demands (Babel et al., 2007).
However, the wide availability of data allows for the extrap-
olation of water demands to data-scarce regions and future
scenarios (using studies such as Chateau et al., 2014).
Domestic water demands per capita (used for drinking,
sanitation, hygiene, and amenity uses) were estimated in a
similar fashion to Alcamo et al. (2003). Demands increased
non-linearly with the GDP per capita due to the acquisition
of water-using appliances as households become richer. A
minimum water supply is needed for survival, and the satu-
ration of water-using appliances sets a maximum on domes-
tic water demands. Industrial water demands (used for cool-
ing, transportation, and manufacturing) were estimated in a
similar fashion to Flörke et al. (2013) and Voß and Flörke
(2010). Industrial demands increased linearly with the GVA
(as an indicator of industrial production). As industrial water
intensities (i.e. the water use per production unit) vary widely
between different industries (Flörke and Alcamo, 2004; Vas-
solo and Döll, 2005; Voß and Flörke, 2010), the average wa-
ter intensity was estimated for each country. Both domestic
and industrial water demands were also inﬂuenced by tech-
nological developments that increase water use efﬁciency
over time, as in Flörke et al. (2013).
https://doi.org/10.5194/gmd-13-5029-2020
Geosci. Model Dev., 13, 5029–5052, 2020



<a id="pdf-page-06"></a>

## PDF page 6

5034
B. Droppers et al.: Simulating human impacts on global water resources using VIC-5
Domestic water demands varied monthly based on air tem-
perature variability as in Huang et al. (2018), based on Wada
et al. (2011b). Using this approach, water demands were
higher in summer than in winter, especially for counties with
strong seasonal temperature differences. Domestic water de-
mand per capita was downscaled using the HYDE3.2 grid-
ded population maps (Goldewijk et al., 2017). Industrial wa-
ter demands were kept constant throughout the year. Indus-
trial demands were downscaled from national to grid cell val-
ues using the NASA Back Marble night-time light intensity
map (Roman et al., 2018). National industrial water demands
were allocated based on the relative light intensity per grid
cell for each country.
2.3.3
Energy and livestock demands
Energy water demands (used for the cooling of thermo-
electric plants) were estimated using data from van Vliet
et al. (2016). Water use intensity for generation (i.e. the wa-
ter use per generation unit) was estimated based on the fuel
and cooling system type (Goldstein and Smith, 2002), which
was combined with the generation capacity. Note that the
data only covered a selection of the total number of ther-
moelectric power plants worldwide. Around 27 % of the to-
tal (non-renewable) global installed capacity between 1980
and 2011 was included in the dataset due to lack of informa-
tion on cooling system types for the majority of thermoelec-
tric plants. To avoid double counting, energy water demands
were subtracted from the industrial water demands.
Livestock water demands (used for drinking and ani-
mal servicing) were estimated by combining the Gridded
Livestock of the World (GLW3) map (Gilbert et al., 2018)
with the livestock water requirement reported by Steinfeld
et al. (2006). Eight varieties of livestock were considered:
cattle, buffaloes, horses, sheep, goats, pigs, chicken, and
ducks. Drinking water demands varied monthly based on
temperature as described by Steinfeld et al. (2006) – drinking
water requirements were higher during higher temperatures.
3
Model application
3.1
Set-up
VIC-WUR results were generated between 1979 and 2016,
excluding a spin-up period of 1 year (analysis period from
1980 to 2016). The model used a daily time step (with a 6-
hourly time step for snow processes), and simulations were
executed on a 0.5◦× 0.5◦grid (around 55 km at the Equator)
with three soil layers per grid cell. Soil and (natural) vegeta-
tion parameters were the same as in Nijssen et al. (2001c; dis-
aggregated to 0.5◦), who used various sources to determine
the soil (Cosby et al., 1984; Carter and Scholes, 1999) and
vegetation parameters (Calder, 1993; Ducoudre et al., 1993;
Sellers et al., 1994; Myneni et al., 1997).
Nijssen et al. (2001c) used the Advanced Very High Res-
olution Radiometer vegetation type database (Hansen et al.,
2000) to spatially distinguish 13 land cover types. The land
cover type “cropland” in the original land cover dataset was
replaced by cropland extents from the MIRCA2000 cropland
dataset (Portmann et al., 2010). MIRCA2000 distinguishes
the monthly growing area(s) and season(s) of 26 irrigated
and rain-fed crop types around the year 2000. Crop types
were aggregated into three land cover types: rain-fed, irri-
gated, and rice paddy cropland. The natural vegetation was
proportionally rescaled to make up for discrepancies between
the natural vegetation and cropland extents.
Cropland coverage (the cropland area actually growing
crops) varied monthly based on the crop growing areas of
MIRCA2000. The remainder was treated as bare soil. Crop-
land vegetation parameters (e.g. leaf area index – LAI, dis-
placement, vegetation roughness, and albedo) vary monthly
based on the crop growing seasons and the development-
stage crop coefﬁcients of the Food and Agricultural Orga-
nization (Allen et al., 1998).
The latest WATCH forcing data ERA-Interim (aggregated
to a 6-hourly temporal resolution), developed by the EU
Water and Global Change (WATCH; Harding et al., 2011)
project, was used as climate forcing (WFDEI; Weedon et al.,
2014). The dataset provides gridded historical climatic vari-
ables of minimum and maximum air temperature, precipi-
tation (as the sum of snowfall and rainfall, GPCC bias cor-
rected), relative humidity, pressure, and incoming shortwave
and longwave radiation.
For naturalized simulations, only the routing module was
used. For the anthropogenic impact simulations, the sec-
toral water withdrawals and dam operation modules were
turned on in the model simulations. For the EFR-limited sim-
ulations, water withdrawals and dam operations were con-
strained as described.
3.2
Validation and evaluation
In order to validate the VIC-WUR anthropogenic impact
modules, water withdrawal, terrestrial total water storage
anomalies, and streamﬂow and reservoir operation simu-
lations were compared with observations. The validation
speciﬁcally focused on the effects of the newly included an-
thropogenic impact modules, meaning that streamﬂow and
total water storage anomaly results are shown for river basins
that are strongly inﬂuenced by human activities. A general
validation for streamﬂow and terrestrial total water storage
anomalies (including basins with limited human activities) is
shown in Appendix E.
3.2.1
Sectoral water withdrawals
Simulated global domestic, industrial, livestock, and irri-
gation mean water withdrawals were 310, 771, 36, and
2202 km3 yr−1 respectively for the period from 1980 to 2016.
Geosci. Model Dev., 13, 5029–5052, 2020
https://doi.org/10.5194/gmd-13-5029-2020



<a id="pdf-page-07"></a>

## PDF page 7

B. Droppers et al.: Simulating human impacts on global water resources using VIC-5
5035
Sectoral water withdrawals were compared with FAO na-
tional annual water withdrawals (FAO, 2016), monthly with-
drawal data from Huang et al. (2018), and annual withdrawal
data from Shiklomanov (2000) and Steinfeld et al. (2006).
For the latter studies, water withdrawals were aggregated by
region (world, Africa, Asia, Americas, Europe, and Ocea-
nia). Note that Huang et al. (2018) irrigation water with-
drawals integrate the results of four other macroscale hy-
drological models (WaterGAP, H08, LPJmL, and PCR-
GLOBWB), using the same land use and climate set-up as
our study. Results from individual macroscale hydrological
models are also shown.
Simulated domestic, industrial, and irrigation water with-
drawals correlated well with reported national water with-
drawals, with an adjusted R2 of 0.93, 0.94, and 0.82 for do-
mestic, industrial, and irrigation water withdrawals respec-
tively (Fig. 2a, b, c). Generally, smaller water withdrawals
were overestimated and larger water withdrawals were un-
derestimated. Differences for the domestic and industrial sec-
tor were small and probably related to the fact that smaller
countries were poorly delineated on a 0.5◦× 0.5◦grid. How-
ever, irrigation differences were larger with overestimations
of the irrigation water withdrawals in (mostly) Europe. As ir-
rigation water demands are the result of the simulated water
balance, overestimations would indicate a regional underes-
timation of the water availability for Europe or differences in
irrigation efﬁciency.
When domestic, industrial, and livestock water with-
drawals were compared to other studies, results were mixed
(Fig. 3a, b, c). Simulated domestic withdrawals followed
a similar trend in time. However, simulated domestic wa-
ter withdrawal trends were somewhat underestimated over-
all, with a mean bias of 54 km3 yr−1 compared with Huang
et al. (2018). Asia is the main contributor to the global un-
derestimation, but results are similar in most regions. The
simulated industrial water withdrawal was (mostly) higher in
our study, with a mean bias of 107 km3 yr−1 compared with
Huang et al. (2018) but only a mean bias of 5 km3 yr−1 com-
pared with Shiklomanov (2000). Moreover, industrial water
withdrawal trends in time were less consistent.
Withdrawal differences for the domestic and industrial
sector are probably due to the limited data availability. Our
approach to compute water demands was data-driven and
sensitive to data gaps (as opposed to Huang et al., 2018, who
also combined model results). For example, domestic with-
drawal data for China were not available before 2007, and in-
dustrial withdrawal data were limited before 1990. Moreover,
data on the disaggregation of industrial sectors (e.g. energy
and mining), which can be important sectors in the water–
food–energy nexus, were limited.
For livestock water withdrawals, there is a large discrep-
ancy between Huang et al. (2018) and Steinfeld et al. (2006).
Both studies used similar livestock maps, but there was large
differences in livestock water intensity (in units of litres per
animal per year). As our study used values from Steinfeld
et al. (2006) to estimate livestock water intensity, our re-
sults were closer to their values (slightly higher due to the
inclusion of buffaloes, horses, and ducks). Note that Huang
et al. (2018) shows trends in livestock water withdrawals,
whereas our study uses static livestock maps.
Simulated irrigation water withdrawals were within the
range of other macroscale hydrological model estimates (Ta-
ble 1). Simulated monthly variability in irrigation water with-
drawals is reduced compared with the compiled results of
Huang et al. (2018) (Fig. 3d), especially in Asia. Moreover,
trends in time are less pronounced, as can be seen in Africa.
These differences may indicate a relative low weather or cli-
mate sensitivity of evapotranspiration in VIC-WUR, as an-
nual and interannual weather changes affect irrigation water
demands to a lesser degree.
3.2.2
Groundwater withdrawals and depletion
Simulated global mean surface and groundwater withdrawals
were 2327 and 992 km3 yr−1 respectively for the period
from 1980 to 2016. Of the global groundwater withdrawals,
334 km3 yr−1 contributed to groundwater depletion. Simu-
lated ground and surface water withdrawals and terrestrial
total water storage anomalies were compared with FAO na-
tional annual water withdrawals (FAO, 2016) and monthly
storage anomaly data from the GRACE satellite (NASA,
2002). GRACE satellite total water storage anomalies were
used to validate total water storage dynamics as well as
groundwater exploitation contributing to downward trends in
total water storage. Groundwater depletion results from other
macroscale hydrological models are shown as well. In or-
der to compare the simulation results to the GRACE dataset,
a 300 km Gaussian ﬁlter was applied to the simulated data
(similar to Long et al., 2015).
Simulated surface and groundwater withdrawals corre-
lated well with the reported national water withdrawals, with
an adjusted R2 of 0.90 and 0.87 for surface and groundwa-
ter respectively (Fig. 4a, b). Surface water withdrawals were
overestimated for low withdrawals and underestimated for
large withdrawals. There is a weak correlation (−0.35) be-
tween the underestimations in surface water withdrawals and
the overestimation in groundwater withdrawals, meaning wa-
ter withdrawal differences could be related to the partitioning
between surface and groundwater resources. Furthermore, it
is likely that low water demands are overestimated (as dis-
cussed in Sect. 3.2.1), resulting in an overestimation of low
surface water withdrawals.
Simulated monthly terrestrial water storage anomalies cor-
related well with the GRACE observations, with a mean an-
nual and interannual root-mean-squared error (RMSE) of 1.9
and 3.5 mm respectively. The difference between annual and
interannual performance was primarily due to the ground-
water depletion process (Fig. 5). Simulated groundwater de-
pletion was (mostly) overestimated (e.g. Indus and Hai He
basins), with higher declining trends in terrestrial total water
https://doi.org/10.5194/gmd-13-5029-2020
Geosci. Model Dev., 13, 5029–5052, 2020



<a id="pdf-page-08"></a>

## PDF page 8

5036
B. Droppers et al.: Simulating human impacts on global water resources using VIC-5
Figure 2. Comparison between simulated national annual water withdrawals and the FAO-reported values for the (a) domestic, (b) industrial,
and (c) irrigation sectors. Colours distinguish between regions. Open circles were also used in the calibration of the water withdrawal
demands. The dashed line indicates the 1 : 1 ratio, and the dotted line indicates the simulated best linear ﬁt. Note the log–log axis which is
used to display the wide range of water withdrawals. The adjusted R2 is also based on the log values.
Figure 3. Comparison between the simulated monthly regional water withdrawal and values from Huang et al. (2018), Shiklomanov (2000),
and Steinfeld et al. (2006) for the (a) domestic, (b) industrial, (c) livestock, and (d) irrigation sectors. Colours and shapes distinguish between
studies. Note that the jitter in livestock withdrawals is due to the different days per month.
storage for most basins. However, the simulated groundwa-
ter withdrawal and exploitation was within range compared
with other macroscale hydrological models (Table 2), even
though total groundwater withdrawals were relatively high.
As with the FAO comparison, these results seems to in-
dicate that withdrawal partitioning towards groundwater is
overestimated. However, conclusions regarding groundwater
depletion are limited by the relatively simplistic approach to
groundwater used in our study (as discussed by Konikow,
2011, and de Graaf et al., 2017). For example, processes such
as wetland recharge and groundwater ﬂows between cells are
not simulated, even though these could decrease groundwater
depletion.
Geosci. Model Dev., 13, 5029–5052, 2020
https://doi.org/10.5194/gmd-13-5029-2020



<a id="pdf-page-09"></a>

## PDF page 9

B. Droppers et al.: Simulating human impacts on global water resources using VIC-5
5037
Table 1. Average annual global irrigation water withdrawals as calculated by several global hydrological models.
Model
Irrigation withdrawal (km3 yr−1)
Representative years
Reference
VIC-WUR
2202 (± 60)
1980–2016
Our study
H08
2810
1995
Hanasaki et al. (2008a)
2544 (± 75)
1984–2013
Hanasaki et al. (2018)
MATSIRO
2158 (± 134)
1983–2007
Pokhrel et al. (2012)
3028 (± 171)
1998–2002
Pokhrel et al. (2015)
LPJmL
2555
1971–2000
Rost et al. (2008)
PCR-GLOBWB
2644
2010
Wada and Bierkens (2014)
2309∗
2000–2015
Sutanudjaja et al. (2018)
WaterGAP
3185
1998–2002
Döll et al. (2012)
2400
2003–2009
Döll et al. (2014)
WBM
2997
2002
Wisser et al. (2010)
∗Includes livestock withdrawals.
Figure 4. Comparison between simulated national annual water withdrawals and FAO-reported values from (a) surface water and (b) ground-
water. Colours distinguish between regions. The dashed line indicates the 1 : 1 ratio, and the dotted line indicates the simulated best linear
ﬁt. Note the log–log axis which is used to display the wide range of water withdrawals. The adjusted R2 is also based on the log values.
3.2.3
Discharge modiﬁcation
Simulated discharge was compared to GRDC station data
(GRDC, 2003) for various anthropogenically impacted
rivers. Stations were selected if the upstream area was larger
than 20 000 km2, matched the simulated upstream area at
the station location, and the available data spanned more
than 2 years. Subsequently, stations where the anthropogenic
impact modules did not sufﬁciently affect discharge were
omitted. In order validate the reservoir operation more thor-
oughly, simulated reservoir inﬂow, storage, and release were
compared with operation data from Hanasaki et al. (2006)
and Yassin et al. (2019). Reservoirs were included if the sim-
ulated storage capacity (which is the combined storage ca-
pacity of all large dams in a grid) was similar to the observed
storage capacity.
The inclusion of the anthropogenic impact modules im-
proved discharge performance, measured in RMSE, for 370
of the 462 stations (80 %; Figs. 6, 7). Improvements were
mainly due to the effects of reservoir operation on discharges
(e.g. Cachoeira Morena and Suntar stations) but also due to
withdrawal reductions (e.g. Tore station). However, reservoir
effects on discharge were sometimes underestimated (e.g.
Timbues station). Decreased performance was mostly related
to under- or overestimations of (calibrated) natural stream-
ﬂow which was subsequently exacerbated by reservoir op-
https://doi.org/10.5194/gmd-13-5029-2020
Geosci. Model Dev., 13, 5029–5052, 2020



<a id="pdf-page-10"></a>

## PDF page 10

5038
B. Droppers et al.: Simulating human impacts on global water resources using VIC-5
Figure 5. Comparison between simulated monthly terrestrial total water storage anomalies and GRACE-observed values. Panels indicate the
time series and multiyear mean averages for naturalized simulations (dashed), anthropogenically impacted simulations (red), and observed
(black) terrestrial total water storage anomalies.
Table 2. Average annual global groundwater withdrawals and depletion as calculated by several global hydrological models.
Model
Groundwater withdrawal
(km3 yr−1)
Groundwater depletion
(km3 yr−1)
Representative years
Reference
VIC-WUR
992 (± 51)
316 (± 63)
1980–2016
Our study
H08
789 (± 30)
182 (± 26)
1984–2013
Hanasaki et al. (2018)
MATSIRO
570 (± 61)
330
1998–2002
Pokhrel et al. (2015)
GCAM
600
2005
Kim et al. (2016)
550
2000
Turner et al. (2019)
PCR-GLOBWB
952
304
2010
Wada and Bierkens (2014)
632
171
2000–2015
Sutanudjaja et al. (2018)
WaterGAP
1519
250
1998–2002
Döll et al. (2012)
888
113
2000–2009
Döll et al. (2014)
eration and water withdrawals. For example, the Clark Fork
River naturalized streamﬂow was underestimated, which was
subsequently further underestimated by the anthropogenic
impact modules (Whitehorse Rapids station). Moreover, in-
creases in discharge due to groundwater withdrawals could
increase naturalized streamﬂow (e.g. Turkeghat station). Fur-
ther improvements to discharge performance would most
likely require a recalibration of the VIC model parameters.
For individual reservoirs, operational characteristics were
generally well simulated (Fig. 8), with reductions in an-
nual discharge variations (e.g. Flaming Gorge and Garrison
dams) and increased water release for irrigation (e.g. Semi-
noe Dam). However, due to changes in locally simulated and
actual inﬂow, dam operation can take on different charac-
teristics (e.g. Toktogul Dam). Furthermore, peak discharge
events caused by reservoir overﬂow (as also described by
Masaki et al., 2018) were not always sufﬁciently represented
in the observations (e.g. Garrison Dam). These differences
indicate locally varying reservoir operation strategies. Sev-
eral studies have developed reservoir operation schemes that
can be calibrated to the local situation (Rougé et al., 2019;
Yassin et al., 2019). However, worldwide implementation of
these operation schemes remains limited by data availability.
Geosci. Model Dev., 13, 5029–5052, 2020
https://doi.org/10.5194/gmd-13-5029-2020



<a id="pdf-page-11"></a>

## PDF page 11

B. Droppers et al.: Simulating human impacts on global water resources using VIC-5
5039
Figure 6. Discharge improvement from naturalized to anthropogenically impacted simulations (as a fraction of the naturalized RMSE).
Circled larger stations are shown in Fig. 7.
Figure 7. Comparison between the simulated discharge and GRDC-observed values. Panels indicate the time series and multiyear averages
for naturalized simulations (dashed), anthropogenically impacted simulations (red), and observed (black) discharge.
3.3
Integrated environmental ﬂow requirements
In order to assess the impact and capabilities of the newly
integrated environmental ﬂow requirements (EFRs) module,
simulated water withdrawals with and without adhering to
EFRs were compared.
If water use was limited to EFRs, irrigation withdrawals
would need to be reduced by about 39 % (851 km3 yr−1;
Fig. 9a). Under the strict requirements used in our study,
81 % (693 km3 yr−1) of the reduction could be attributed
to limitations imposed on groundwater withdrawals. Subse-
quently, the impact of the environmental ﬂow requirements
(if adhered to) would be largest in groundwater-dependent
regions (Fig. 9b). Note that downstream surface water with-
drawals increase by 98 km3 yr−1 when limiting groundwater
https://doi.org/10.5194/gmd-13-5029-2020
Geosci. Model Dev., 13, 5029–5052, 2020



<a id="pdf-page-12"></a>

## PDF page 12

5040
B. Droppers et al.: Simulating human impacts on global water resources using VIC-5
Figure 8. Comparison between the simulated reservoir operation and values observed by Hanasaki et al. (2006) and Yassin et al. (2019).
Panels indicate the time series (a) inﬂow, (b) release, and (c) time series for anthropogenically impacted simulations (red) and observations
(black).
water withdrawals, due to increased subsurface runoff in the
integrated EFR module.
Reductions due to EFRs were similar to Jägermeyr
et al. (2017), who calculated irrigation withdrawal reductions
of 41 % (997 km3 yr−1) assuming only surface water abstrac-
tions. In our study, surface water reductions were smaller,
as the strict groundwater requirements increase subsurface
runoff to surface waters. The extent to which the EFRs for
baseﬂow were overly constrictive can be discussed, as they
were based on the relatively stringent EFR for streamﬂow
from Richter et al. (2012) – 10 % of the natural streamﬂow.
However, in the absence of any other standards, this baseﬂow
standard remains the best available. Note that, even when ac-
counting for EFRs for baseﬂow on a grid scale, withdrawals
could still have local and long-term impacts that are not
captured by the model. The timing, location, and depth of
groundwater withdrawals are important factors due to their
interactions with the local geohydrology, as discussed by
Gleeson and Richter (2018).
4
Conclusions
The VIC-WUR model introduced in this paper aims to pro-
vide new opportunities for global water resource assessments
using the VIC model. Accordingly, several anthropogenic
impact modules, based on previous major works, were in-
tegrated into the VIC-5 macroscale hydrological model: do-
mestic, industrial, energy, livestock, and irrigation water
withdrawals from both surface water and groundwater as
well as an integrated environmental ﬂow requirement mod-
ule and a dam operation module. Global gridded datasets on
domestic, industrial, energy, and livestock demand were de-
veloped separately and used to force the VIC-WUR model.
Simulated national water withdrawals were in line with
reported national annual withdrawals (adjusted R2 > 0.8;
both per sector and per source). However, the data-oriented
methodology used to derive sectoral water demands resulted
in different withdrawal trends over time compared with other
studies (Shiklomanov, 2000; Huang et al., 2018). While the
current set-up to estimate sectoral water demands is well
suited for future water withdrawal estimations, there are var-
ious other approaches (e.g. Alcamo et al., 2003; Vassolo and
Döll, 2005; Shen et al., 2008; Hanasaki et al., 2013; Wada
and Bierkens, 2014). As the model set-up of VIC-WUR al-
lows for the evaluation of other sectoral water demand in-
puts (on various temporal aggregations), several different ap-
proaches can be used depending on the focus region and data
availability for calibration. Terrestrial water storage anomaly
Geosci. Model Dev., 13, 5029–5052, 2020
https://doi.org/10.5194/gmd-13-5029-2020



<a id="pdf-page-13"></a>

## PDF page 13

B. Droppers et al.: Simulating human impacts on global water resources using VIC-5
5041
Figure 9. Average annual irrigation water withdrawal reductions when adhering to EFRs as a global gross total (a) and as spatially distributed
values (b). Global gross totals are separated into withdrawals without any reduction (green), surface water withdrawal reductions (orange),
and groundwater withdrawal reductions (purple). Note the log axis for the spatially distributed withdrawal reductions to better display the
spatial distribution of the reductions.
trends were well simulated (mean annual and interannual
RMSE of 1.9 and 3.6 mm respectively), whereas groundwa-
ter exploitation was overestimated. Overestimated ground-
water depletion rates are likely related to an over-partitioning
of water withdrawals to groundwater. The implemented an-
thropogenic impact modules increased simulated discharge
performance (at 370 of the 462 stations), mostly due to the
effects of reservoir operation.
An assessment of the effect of EFRs shows that (when
one adheres to these requirements) global water withdrawals
would be severely limited (39 %). This limitation is espe-
cially notable for groundwater withdrawals, which, under the
strict requirements used in our study, need to be reduced by
81 %.
VIC-WUR has potential for studying impacts of climate
change and anthropogenic developments on current and fu-
ture water resources and sector-speciﬁc water scarcity. The
additions presented here make the VIC model more suited
for fully integrated worldwide water resource assessments
and substantially decrease computation times compared with
Haddeland et al. (2006a).
https://doi.org/10.5194/gmd-13-5029-2020
Geosci. Model Dev., 13, 5029–5052, 2020



<a id="pdf-page-14"></a>

## PDF page 14

5042
B. Droppers et al.: Simulating human impacts on global water resources using VIC-5
Appendix A: VIC water and energy balance
n VIC, each sub-grid computes the water and energy bal-
ance individually (i.e. sub-grids do not exchange water or
energy with one another). For the water balance, incom-
ing precipitation is partitioned between evapotranspiration,
surface and subsurface runoff, and soil water storage. Po-
tential evapotranspiration is based on the Penman–Monteith
equation without the canopy resistance (Shuttleworth, 1993).
The actual evapotranspiration is calculated using two meth-
ods, based on whether the land cover is vegetated or not
(bare soil). Evapotranspiration of vegetation is constrained
by stomatal, architectural, and aerodynamic resistances and
is partitioned between canopy evaporation and transpiration
based on the intercepted water content of the canopy (Dear-
dorff, 1978; Ducoudre et al., 1993). Bare soil evaporation
is constrained by the saturated area of the upper soil layer.
The saturated area is variable within the grid, as (as the
model name implies) the inﬁltration capacity of the soil is as-
sumed to be heterogeneous (Franchini and Pacciani, 1991).
Saturated areas evaporate at the potential evaporation rate,
whereas evaporation is limited in unsaturated areas. Surface
runoff is produced by precipitation over saturated areas. Pre-
cipitation over unsaturated areas inﬁltrates into the upper soil
layer and drains through the soil layers based on the gravita-
tional hydraulic conductivity equations of Brooks and Corey
(1964). In the ﬁrst and second layer, water is available for
transpiration, while the third layer is assumed to be below
the root zone. From the third layer, baseﬂow is generated
based on the non-linear Arno conceptualization (Franchini
and Pacciani, 1991). Baseﬂow increases linearly with soil
moisture content when the moisture content is low. At higher
soil moisture contents, the relation is non-linear, representing
subsurface storm ﬂows.
For the energy balance, incoming net radiation is parti-
tioned between sensible, latent, and ground heat ﬂuxes as
well as energy storage in the air below the canopy. The en-
ergy storage below the canopy is omitted if it is considered
negligible (e.g. the canopy surface is open or close to the
ground). The latent heat ﬂux is determined by the evapotran-
spiration as calculated in the water balance. The sensible heat
ﬂux is calculated based on the difference between the air and
surface temperature, and the ground heat ﬂux is calculated
based on the difference between the soil and surface temper-
ature. As the incoming net radiation is also a function of the
surface temperature (speciﬁcally the outgoing longwave ra-
diation), the surface temperature is solved iteratively. Subsur-
face ground heat ﬂuxes are calculated assuming an exponen-
tial temperature proﬁle between the surface and the bottom
of the soil column, where the bottom temperature is assumed
to be constant. Later model developments included options
for ﬁnite difference solutions of the ground temperature pro-
ﬁle (Cherkauer and Lettenmaier, 1999), the spatial distribu-
tion of soil temperatures (Cherkauer and Lettenmaier, 2003),
a quasi-two-layer snowpack snow model (Andreadis et al.,
2009), and blowing snow sublimation (Bowling et al., 2004).
Appendix B: EFRs for surface and groundwater
VIC-WUR used the variable monthly ﬂow (VMF) method
(Pastor et al., 2014) to limit surface water withdrawals. The
VMF method (Pastor et al., 2014) calculates the EFRs for
streamﬂow as a fraction of the natural ﬂow during high
(Eq. B3), intermediate (Eq. B2), and low (Eq. B1) ﬂow pe-
riods. The presumptive standard from Gleeson and Richter
(2018) is used to limit groundwater withdrawals (including
aquifer groundwater withdrawals). This standard calculates
the EFRs for baseﬂow as 90 % of the natural subsurface
runoff through time (Eq. B4). Here, daily instead of monthly
EFRs were used to better capture the monthly ﬂow variabil-
ity.
EFRs,d = 0.6 · NFs,d
where NFs,d ≤0.4 · NFs,y
(B1)
EFRs,d = 0.45 · NFs,d
where 0.4 · NFs,y < NFs,d ≤0.8 · NFs,y
(B2)
EFRs,d = 0.3 · NFs,d
where NFs,d > 0.8 · NFs,y
(B3)
EFRb,d = 0.9 · NFb,d,
(B4)
where EFRs,d is the daily EFRs for streamﬂow (m3 s−1),
EFRb,d is the daily EFRs for baseﬂow (m3 s−1), NFs,d is the
average natural daily streamﬂow (m3 s−1), NFs,y is the aver-
age natural yearly streamﬂow (m3 s−1), and NFb,d is the av-
erage natural daily baseﬂow (m3 s−1). EFRs for streamﬂow
and baseﬂow were based on VIC-WUR naturalized simula-
tions between 1980 and 2010. Average natural daily ﬂows
were calculated as the interpolated multiyear monthly aver-
age ﬂow over the simulation period.
Appendix C: Dam operation scheme
VIC-WUR used a dam operation scheme based on Hanasaki
et al. (2006). Target release (i.e. the estimated optimal re-
lease) was calculated at the start of the operational year.
The operational year starts at the month where the inﬂow
drops below the average annual inﬂow and, thus, the storage
should be at its desired maximum. The scheme distinguished
between two dam types: (1) dams that did not account for
water demands downstream (e.g. hydropower dams or ﬂood
control) and (2) dams that did account for water demands
downstream (e.g. irrigation dams). The original scheme of
Hanasaki et al. (2006) also accounts for EFRs, which were
ﬁxed at half the annual mean inﬂow. Other studies lowered
the requirements to a 10th of the mean annual inﬂow, increas-
ing irrigation availability and preventing excessive releases
Geosci. Model Dev., 13, 5029–5052, 2020
https://doi.org/10.5194/gmd-13-5029-2020



<a id="pdf-page-15"></a>

## PDF page 15

B. Droppers et al.: Simulating human impacts on global water resources using VIC-5
5043
(Biemans et al., 2011; Voisin et al., 2013). In our study, the
original dam operation scheme was adapted slightly to ac-
count for monthly varying EFRs.
For dams that did not account for demands, the initial re-
lease was set at the mean annual inﬂow corrected by the vari-
able EFRs (Eq. C1). For dams that did account for demands,
the initial release was increased during periods of higher wa-
ter demand. If demands were relatively high compared with
the annual inﬂow, the release was corrected by the demand
relative to the mean demand (Eq. C2). If demands were rela-
tively low compared with the annual inﬂow, release was cor-
rected based on the actual water demand (Eq. C3).
R′
m = EFRs,m + (Iy −EFRs,y)
where Dy = 0
(C1)
R′
m = EFRs,m + (Iy −EFRs,y) · Dm
Dy
where Dy > 0
and
Dy > (Iy −EFRs,y)
(C2)
R′
m = EFRs,m + (Iy −EFRs,y) −Dy + Dm
where Dy > 0
and
Dy ≤(Iy −EFRs,y),
(C3)
where R′
m is the initial monthly target release (m3 s−1),
EFRs,m is the average monthly EFR for streamﬂow demand
(m3 s−1), Iy is the average yearly inﬂow (m3 s−1), EFRs,y is
the average yearly EFR for streamﬂow (m3 s−1), Dm is the
average monthly water demand (m3 s−1), and Dy is the aver-
age yearly water demand (m3 s−1).
As in Hanasaki et al. (2006), the initial target release was
adjusted based on storage and capacity. Target release was
adjusted to compensate for differences between the current
storage and the desired maximum storage (Eq. C4). Target
release was additionally adjusted if the storage capacity was
relatively low compared with the annual inﬂow and was un-
able to store large portions of the inﬂow for later release
(Eq. C5).
Rm = k · R′
m
where c ≥0.5
(C4)
Rm =
 c
0.5
2
· k · R′
m +

1 −
 c
0.5
2
· Im
where 0 ≤c ≤0.5,
(C5)
where Im is the average monthly inﬂow (m3 s−1), c is the
capacity parameter (–) calculated as the storage capacity di-
vided by the mean annual inﬂow, and k is the storage param-
eter (–) calculated as current storage divided by the desired
maximum storage. The desired maximum storage was set at
85 % of the storage capacity, as recommended by Hanasaki
et al. (2006).
Water inﬂow, demand and EFRs were estimated based on
the average of the past 5 years. Water demands were based
on the water demands of downstream cells. Only a fraction of
water demands were taken into account, based on the fraction
of discharge the dam controlled. For example, if a dam con-
trolled 70 % of the discharge of a downstream cell, 70 % of
its demands were taken into account. Fractions smaller than
25 % were ignored.
The
original
dam
operation
scheme
of
Hanasaki
et al. (2006) was shown to produce excessively high
discharge events due to overﬂow releases (Masaki et al.,
2018). These overﬂow releases occurred due to a mismatch
between the expected and actual inﬂow. In our study, dam
release was increased during high-storage events to prevent
overﬂow and the accompanying high discharge events. If
dam storage was above the desired maximum storage, target
dam release was increased to negate the difference (Eq. C6).
If dam storage was below the desired minimum storage,
release was decreased (Eq. C7). Dam release was adjusted
exponentially based on the relative storage difference: small
storage differences were only corrected slightly, but if the
dam was close to overﬂowing or emptying, the difference
was corrected strongly.
Ra = Rm + (S −Cα)
γ
·
 S
C −α
1 −α
!b
where S > Cα
(C6)
Ra = Rm + (S −C(1 −α))
γ
·


(1 −α) −S
C
1 −α


b
where S < C(1 −α),
(C7)
where Ra is the actual dam release (m3 s−1), S is the dam
storage capacity (m3), α is the fraction of the capacity that is
the desired maximum (–), b is the exponent determining the
correction increase (–), and γ is the parameter determining
the period when the release is corrected (s−1). In testing, the
exponent and period were tuned to 0.6 and 5 d respectively.
Appendix D: Water demand
D1
Fitting and validation data
Data on irrigation, domestic, and industrial water with-
drawals were based on the AQUASTAT database (FAO,
2016), the EUROSTAT database (EC, 2019), and the United
Nations World Water Development Report (Connor, 2015).
Data on GDP per capita and GVA were abstracted from the
Maddison Project Database 2018 (Bolt et al., 2018), the Penn
World Table 9.0 (Feenstra et al., 2015), and the World Devel-
opment Indicators (World Bank, 2010).
Available data for domestic and industrial withdrawals
were divided into a dataset used for parameter ﬁtting (80 %)
and a dataset used for validation (20 %). Domestic water de-
mands were estimated for each United Nations subregion;
thus, the data were divided per subregion to ensure a good
https://doi.org/10.5194/gmd-13-5029-2020
Geosci. Model Dev., 13, 5029–5052, 2020



<a id="pdf-page-16"></a>

## PDF page 16

5044
B. Droppers et al.: Simulating human impacts on global water resources using VIC-5
global coverage of data. In the same manner, industrial water
demand was divided per country. In cases where there was
only a single data entry, the entry was added to both the ﬁt-
ting and validation data.
D2
Irrigation sector
Conventional irrigation demands were calculated when soil
moisture contents dropped below the critical threshold where
evapotranspiration would be limited. Demands were set to re-
lieve water stress (Eq. D1). Rice paddy irrigation demands
were set to always keep the soil moisture content of the
upper soil layer saturated (Eq. D2), similar to Hanasaki
et al. (2008b) and Wada et al. (2014). For rice paddy irri-
gation, the saturated hydraulic conductivity of the upper soil
layer was reduced by its cubed root to simulate puddling
practices, as recommended by the CROPWAT model (Smith,
1996). Total irrigation demands were adjusted by the irriga-
tion efﬁciency (Eq. D3). Rice irrigation used an irrigation ef-
ﬁciency of one, as the water losses were already incorporated
in the water demand calculation.
ID′
conventional = (Wcr,1 + Wcr,2) −(W1 + W2)
where W1 + W2 < Wcr,1 + Wcr,2
(D1)
ID′
paddy = Wmax,1 −W1
where W1 < Wmax,1
(D2)
ID = ID′ · IE,
(D3)
where ID′
conventional is the conventional crop irrigation de-
mand (mm), ID′
paddy is the paddy crop irrigation demand
(mm), ID is the total irrigation demand (mm), W1 and W2 are
the soil moisture contents of the ﬁrst and second soil layers
respectively (mm), Wcr is the critical soil moisture content
(mm), Wmax is the maximum soil moisture content (mm),
and IE is the irrigation efﬁciency (mmmm−1).
D3
Domestic sector
Domestic water demands were represented using a sigmoid
curve for the calculation of structural domestic water de-
mands (Eq. D4) and an efﬁciency rate for the calculation of
water use efﬁciency increases (Eq. D5). These equations dif-
fer slightly from Alcamo et al. (2003), as our study used the
base 10 logarithms of GDP and water withdrawals per capita
because they provided a better ﬁt.
DSWy = DSWmin + (DSWmax −DSWmin)
·
1
1 + e−f (GDPy−o)
(D4)
DWy = 10DSWy · TEy−ybase,
(D5)
where DSW is the yearly structural domestic withdrawal
(log10m3 per capita), DW is the yearly domestic withdrawal
(m3 per capita), DSWmin is the minimum structural domes-
tic withdrawal (log10m3 per capita), DSWmax is the maxi-
mum structural domestic withdrawal (without technological
improvement; log10m3 per capita), GDP is the yearly gross
domestic product (log10USDequivalent per capita), f (–) and
o (log10USDequivalent) are the parameters that determine the
range and steepness of the sigmoid curve respectively, y is
the year index, TE is the technological efﬁciency rate (–), and
ybase is the base year (taken to be 1980).
DWmin was set at 7.5 L per capita per day based on the
World Health Organization standard (Reed and Reed, 2013);
DWmax was estimated at around 450 L per capita per year
based on a global curve ﬁt; and TE was set at 0.995, 0.99,
and 0.98 for developing, transition, and developed countries
respectively (United Nations development status classiﬁca-
tion) based on Flörke et al. (2013). The curve parameters f
and o were estimated for the 23 United Nations subregions
based on the GDP per capita and domestic water withdrawal
data. In cases where insufﬁcient data were available to calcu-
late parameters’ values, regional (four subregions) or global
(four subregions) parameter estimates were used.
D3.1
Industrial sector
Industrial water demands were represented using a linear
formula for the calculation of structural industrial water de-
mands (Eq. D6) and an efﬁciency rate for the calculation of
water use efﬁciency increases (Eq. D7).
ISWy = ISWint · GVAy
(D6)
IWy = ISWy · TEy−ybase,
(D7)
where ISW is the yearly structural industrial withdrawal
(m3), ISWint is the country-speciﬁc industrial water inten-
sity (m per USDequivalent), IW is the yearly industrial with-
drawal (m3), GVA is the yearly gross value added by indus-
try (USDequivalent), y is the year index, ybase is the base year
(taken to be the year when the industrial water intensity is
determined), and TE is the technological efﬁciency rate (–).
TE was set at 0.976 and 1 for Organisation for Eco-
nomic Co-operation and Development (OECD) and non-
OECD countries respectively before the year 1980, 0.976
between the years 1980 and 2000, and 0.99 after the year
2000, based on Flörke et al. (2013). Industrial water inten-
sities were estimated for the 246 United Nations countries
based on the GVA and industrial water withdrawal data. In
cases where insufﬁcient data were available to calculate the
industrial water intensities, either subregional (56 countries),
regional (17 countries), or global (9 countries) intensity esti-
mates were used.
D3.2
Energy sector
For each thermoelectric power plant, the water intensity was
combined with their generation to calculate the water de-
mands (Eq. D8). Actual generation is estimated by adjust-
ing the installed generation capacity by 46 % for fossil fuel,
72 % for nuclear power, and 56 % for biomass power plants
(based on the U.S. Energy Information Administration (EIA)
Geosci. Model Dev., 13, 5029–5052, 2020
https://doi.org/10.5194/gmd-13-5029-2020



<a id="pdf-page-17"></a>

## PDF page 17

B. Droppers et al.: Simulating human impacts on global water resources using VIC-5
5045
national annual generation data; EIA, 2013).
EWy = EWint · Gy,
(D8)
where EW is the yearly energy withdrawal (m3), EWint is the
energy water intensity (m3 MWh−1), G is the yearly genera-
tion for each plant (MWh), and y is the year index.
The energy water demands were subtracted from the in-
dustrial water demands at the location of each power plant.
In cases where the grid cell industrial water demand was less
than the energy water demand, national industrial water de-
mands were lowered. In cases where even the national in-
dustrial water demands were less than the national energy
water demand (three countries), the energy water demands
were lowered instead. Energy demands were lowered until
10 % of the national industrial water demand remained in or-
der to ensure some spatial coverage of industrial and energy
water demands.
D3.3
Livestock sector
Livestock water demands were estimated by combining the
livestock population with the water requirements for each
livestock variety (Eq. D9).
LWy = LWint · L,
(D9)
where LW is the yearly livestock withdrawal (m3), LWint is
the livestock water intensity (m3per animal), and L is the
number of animals for each variety.
Appendix E: General performance
VIC-WUR monthly discharge and monthly terrestrial total
water storage anomalies were compared with observations
from the GRDC dataset (GRDC, 2003) and the GRACE
satellite dataset (NASA, 2002) for eight major river basins
(Amazon, Congo, Lena, Volga, Yangtze, Danube, Columbia,
and Mississippi river basins). Discharge stations were se-
lected if the upstream area was larger than 20 000 m2,
matched the simulated upstream area at the station location,
and the available data spanned more than 2 years. A 300 km
Gaussian ﬁlter has been applied to the total water storage
simulation data (similar to Long et al., 2015).
https://doi.org/10.5194/gmd-13-5029-2020
Geosci. Model Dev., 13, 5029–5052, 2020



<a id="pdf-page-18"></a>

## PDF page 18

5046
B. Droppers et al.: Simulating human impacts on global water resources using VIC-5
Figure E1. Comparison between simulated discharge and terrestrial total water storage anomalies and GRDC- and GRACE-observed values.
Panels indicate the multiyear averages of anthropogenically impacted simulations (red) and observations (black).
Geosci. Model Dev., 13, 5029–5052, 2020
https://doi.org/10.5194/gmd-13-5029-2020



<a id="pdf-page-19"></a>

## PDF page 19

B. Droppers et al.: Simulating human impacts on global water resources using VIC-5
5047
Code availability. All code for the VIC-WUR model is freely avail-
able at https://github.com/wur-wsg/VIC (last access: June 2020,
tag VIC-WUR.2.1.0; DOI https://doi.org/10.5281/zenodo.3934325,
Droppers et al., 2020) under the GNU General Public Li-
cense, version 2 (GPL-2.0). VIC-WUR documentation can be
found at https://vicwur.readthedocs.io (last access: June 2020).
The original VIC model is freely available at https://github.com/
UW-Hydro/VIC (last access: June 2020, tag VIC.5.0.1; DOI
https://doi.org/10.5281/zenodo.267178, Hamman et al., 2017b) un-
der the GNU General Public License, version 2 (GPL-2.0). VIC
documentation can be found at https://vic.readthedocs.io (last ac-
cess: June 2020). Documentation and scripts concerning the input
data used in our study are freely available at https://github.com/
bramdr/VIC_support (last access: June 2020, tag VIC-WUR.2.1.0;
DOI https://doi.org/10.5281/zenodo.3934363, Droppers, 2020) un-
der the GNU General Public License, version 3 (GPL-3.0).
Author contributions. BD and WHPF developed and tested the
model additions introduced in VIC-WUR. MHPF was responsible
for model maintenance, testing, and the routing module; BD imple-
mented and tested the water use modules. MTHvV provided data for
the energy sector. BD generated and analysed the results. MTHvV,
BN, and FL provided general oversight and guidance. BD prepared
the paper with contributions from all co-authors.
Competing interests. The authors declare that they have no conﬂict
of interest.
Acknowledgements. The authors would like to thank Rik Leemans
for his guidance and detailed comments.
Financial support. This research has been supported by the Wa-
geningen Institute for Environmental Climate Research (grant
no. 5160957551).
Review statement. This paper was edited by Wolfgang Kurtz and
reviewed by three anonymous referees.
References
Abdulla, F. A., Lettenmaier, D. P., Wood, E. F., and Smith, J. A.:
Application of a macroscale hydrologic model to estimate the
water balance of the Arkansas Red River basin, J. Geophys. Res.-
Atmos., 101, 7449–7459, https://doi.org/10.1029/95jd02416,
1996.
Alcamo, J., Döll, P., Kaspar, F., and Siebert, S.: Global change and
global scenarios of water use and availability: an application of
WaterGAP1.0, Center for environmental systems research, Uni-
versity of Kassel, Kassel, Germany, 96, 1997.
Alcamo, J., Döll, P., Henrichs, T., Kaspar, F., Lehner, B., Rosch,
T., and Siebert, S.: Development and testing of the WaterGAP 2
global model of water use and availability, Hydrolog. Sci. J., 48,
317–337, https://doi.org/10.1623/hysj.48.3.317.45290, 2003.
Allen, R. G., Pereira, L. S., Raes, D., and Smith, M.: Crop Evap-
otranspiration – Guidelines for computing crop water require-
ments, Food and Agricultural Organisation, Rome, Italy, 326,
1998.
Andreadis, K. M., Storck, P., and Lettenmaier, D. P.: Mod-
eling
snow
accumulation
and
ablation
processes
in
forested environments, Water Resour. Res., 45, W05429,
https://doi.org/10.1029/2008wr007042, 2009.
Arthington, A. H., Bhaduri, A., Bunn, S. E., Jackson, S. E., Tharme,
R. E., Tickner, D., Young, B., Acreman, M., Baker, N., Capon,
S., Horne, A. C., Kendy, E., McClain, M. E., Poff, N. L., Richter,
B. D., and Ward, S.: The Brisbane Declaration and Global Ac-
tion Agenda on Environmental Flows, Front. Environ. Sci., 6,
45, https://doi.org/10.3389/fenvs.2018.00045, 2018.
Babel, M. S., Das Gupta, A., and Pradhan, P.: A multivariate econo-
metric approach for domestic water demand modeling: An ap-
plication to Kathmandu, Nepal, Water Resour. Manag., 21, 573–
589, https://doi.org/10.1007/s11269-006-9030-6, 2007.
Bazilian, M., Rogner, H., Howells, M., Hermann, S., Arent, D., Gie-
len, D., Steduto, P., Mueller, A., Komor, P., Tol, R. S. J., and
Yumkella, K. K.: Considering the energy, water and food nexus:
Towards an integrated modelling approach, Energ. Policy, 39,
7896–7906, https://doi.org/10.1016/j.enpol.2011.09.039, 2011.
Best, M. J., Pryor, M., Clark, D. B., Rooney, G. G., Essery, R. L.
H., Ménard, C. B., Edwards, J. M., Hendry, M. A., Porson, A.,
Gedney, N., Mercado, L. M., Sitch, S., Blyth, E., Boucher, O.,
Cox, P. M., Grimmond, C. S. B., and Harding, R. J.: The Joint
UK Land Environment Simulator (JULES), model description –
Part 1: Energy and water ﬂuxes, Geosci. Model Dev., 4, 677–699,
https://doi.org/10.5194/gmd-4-677-2011, 2011.
Biemans, H., Haddeland, I., Kabat, P., Ludwig, F., Hutjes, R.
W. A., Heinke, J., von Bloh, W., and Gerten, D.: Impact
of reservoirs on river discharge and irrigation water supply
during the 20th century, Water Resour. Res., 47, W03509,
https://doi.org/10.1029/2009wr008929, 2011.
Bijl, D. L., Bogaart, P. W., Dekker, S. C., and van Vuuren,
D. P.: Unpacking the nexus: Different spatial scales for wa-
ter, food and energy, Global Environ. Chang., 48, 22–31,
https://doi.org/10.1016/j.gloenvcha.2017.11.005, 2018.
Bolt, J., Inklaar, R., de Jong, H., and van Zanden, J. L.: Rebasing
“Maddison”: New income comparisons and the shape of long-
run economic developments, University of Groningen, Gronin-
gen, the Netherlands, 1–67, 2018.
Bondeau, A., Smith, P. C., Zaehle, S., Schaphoff, S., Lucht, W.,
Cramer, W., Gerten, D., Lotze-Campen, H., Muller, C., Re-
ichstein, M., and Smith, B.: Modelling the role of agricul-
ture for the 20th century global terrestrial carbon balance,
Glob. Change Biol., 13, 679–706, https://doi.org/10.1111/j.1365-
2486.2006.01305.x, 2007.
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
blowing-snow
sublima-
tion
in
a
macroscale
hydrology
model,
J.
Hydrom-
eteorol.,
5,
745–762,
https://doi.org/10.1175/1525-
7541(2004)005<0745:Pobsia>2.0.Co;2, 2004.
Brooks, R. H. and Corey, A. T.: Hydraulic properties of porous me-
dia, Colorado State University, Fort Collins, Colorado, 27 pp.,
1964.
https://doi.org/10.5194/gmd-13-5029-2020
Geosci. Model Dev., 13, 5029–5052, 2020



<a id="pdf-page-20"></a>

## PDF page 20

5048
B. Droppers et al.: Simulating human impacts on global water resources using VIC-5
Brouwer, C., Prins, K., and Heibloem, M.: Irrigation water manage-
ment: Irrigation scheduling, Food and Agricultural Organisation,
Rome, Italy, 1989.
Calder, I. R.: Hydrologic effects of land use change, in: Handbook
of hydrology, edited by: Maidment, D. R., McGraw-Hill, New
York, 471–515, 1993.
Carpenter, S. R., Stanley, E. H., and Vander Zanden, M. J.: State
of the World’s Freshwater Ecosystems: Physical, Chemical,
and Biological Changes, Annu. Rev. Env. Resour., 36, 75–99,
https://doi.org/10.1146/annurev-environ-021810-094524, 2011.
Carter, A. J. and Scholes, R. J.: Generating a global database of
soil properties, IGBP Data and Information Services, Potsdam,
Germany, 10 pp., 1999.
Chateau, J., Dellink, R., and Lanzi, E.: An overview of the OECD
ENV-linkages model, Organisation for Economic Co-operation
and Development, 1–29, 2014.
Chegwidden, O. S., Nijssen, B., Rupp, D. E., Arnold, J. R., Clark,
M. P., Hamman, J. J., Kao, S.-C., Mao, Y., Mizukami, N., Mote,
P. W., Pan, M., Pytlak, E., and Xiao, M.: How Do Model-
ing Decisions Affect the Spread Among Hydrologic Climate
Change Projections? Exploring a Large Ensemble of Simulations
Across a Diversity of Hydroclimates, Earths Future, 7, 623–637,
https://doi.org/10.1029/2018ef001047, 2019.
Cherkauer,
K.
A.
and
Lettenmaier,
D.
P.:
Hydrologic
ef-
fects
of
frozen
soils
in
the
upper
Mississippi
River
basin,
J.
Geophys.
Res.-Atmos.,
104,
19599–19610,
https://doi.org/10.1029/1999jd900337, 1999.
Cherkauer, K. A. and Lettenmaier, D. P.: Simulation of spatial vari-
ability in snow and frozen soil, J. Geophys. Res.-Atmos., 108,
8858, https://doi.org/10.1029/2003jd003575, 2003.
Connor, R.: Water for a sustainable world, United Nations Ed-
ucational, Scientiﬁc and Cultural Organisation, Paris, France,
122 pp., 2015.
Cosby, B. J., Hornberger, G. M., Clapp, R. B., and Ginn, T. R.:
A Statistical Exploration of the Relationships of Soil-Moisture
Characteristics to the Physical-Properties of Soils, Water Resour.
Res., 20, 682–690, https://doi.org/10.1029/WR020i006p00682,
1984.
Deardorff,
J.
W.:
Efﬁcient
Prediction
of
Ground
Surface-
Temperature
and
Moisture,
with
Inclusion
of
a
Layer
of Vegetation, J. Geophys. Res.-Oceans, 83, 1889–1903,
https://doi.org/10.1029/JC083iC04p01889, 1978.
de Graaf, I. E. M., van Beek, R. L. P. H., Gleeson, T., Moosdorf, N.,
Schmitz, O., Sutanudjaja, E. H., and Bierkens, M. F. P.: A global-
scale two-layer transient groundwater model: Development and
application to groundwater depletion, Adv. Water Resour., 102,
53–67, https://doi.org/10.1016/j.advwatres.2017.01.011, 2017.
Döll, P., Fiedler, K., and Zhang, J.: Global-scale analysis of river
ﬂow alterations due to water withdrawals and reservoirs, Hydrol.
Earth Syst. Sci., 13, 2413–2432, https://doi.org/10.5194/hess-13-
2413-2009, 2009.
Döll, P., Hoffmann-Dobrev, H., Portmann, F. T., Siebert, S., Eicker,
A., Rodell, M., Strassberg, G., and Scanlon, B. R.: Impact of
water withdrawals from groundwater and surface water on con-
tinental water storage variations, J. Geodyn., 59–60, 143–156,
https://doi.org/10.1016/j.jog.2011.05.001, 2012.
Döll, P., Müller Schmied, H., Schuh, C., Portmann, F. T., and
Eicker, A.: Global-scale assessment of groundwater deple-
tion and related groundwater abstractions: Combining hydro-
logical modeling with information from well observations
and GRACE satellites, Water Resour. Res., 50, 5698–5720,
https://doi.org/10.1002/2014wr015595, 2014.
Döll, P., Douville, H., Guntner, A., Muller Schmied, H., and
Wada, Y.: Modelling Freshwater Resources at the Global
Scale: Challenges and Prospects, Surv. Geophys., 37, 195–221,
https://doi.org/10.1007/s10712-015-9343-1, 2016.
Droppers,
B.:
BramDr/VIC_support:
Support
for
VIC-
WUR
version
2.1.0
(Version
VIC-WUR.2.1.0),
Zenodo,
https://doi.org/10.5281/zenodo.3934363, 2020.
Droppers,
B.,
Franssen,
W.
H.
P.,
van
Vliet,
M.
H.
T.,
Nijssen,
B.,
and
Ludwig,
F.:
BramDr/VIC:
VIC-
WUR
version
2.1.0
(Version
VIC-WUR.2.1.0),
Zenodo,
https://doi.org/10.5281/zenodo.3934325, 2020.
Ducoudre,
N.
I.,
Laval,
K.,
and
Perrier,
A.:
Sechiba,
a
New
Set
of
Parameterizations
of
the
Hydrologic
Ex-
changes
at
the
Land
Atmosphere
Interface
within
the
Lmd
Atmospheric
General-Circulation
Model,
J.
Climate,
6,
248–273,
https://doi.org/10.1175/1520-
0442(1993)006<0248:Sansop>2.0.Co;2, 1993.
EC: EUROSTAT, European Commission, available at: https://ec.
europa.eu/eurostat, last access: June 2019.
EIA: EIA, U.S. Energy Information Administration, available at:
https://www.eia.gov (last access: June 2019), 2013.
Famiglietti, J. S.: The global groundwater crisis, Nat. Clim. Change,
4, 945–948, https://doi.org/10.1038/nclimate2425, 2014.
FAO: AQUASTAT, Food and Agricultural Organisation, available
at: http://www.fao.org/aquastat (last access: June 2019), 2016.
Feenstra, R. C., Inklaar, R., and Timmer, M. P.: The Next Genera-
tion of the Penn World Table, Am. Econ. Rev., 105, 3150–3182,
https://doi.org/10.1257/aer.20130954, 2015.
Flörke, M. and Alcamo, J.: European outlook on water use, Centre
for Environmental Systems Research, Kassel, 86 pp., 2004.
Flörke, M., Kynast, E., Barlund, I., Eisner, S., Wimmer, F.,
and Alcamo, J.: Domestic and industrial water uses of the
past 60 years as a mirror of socio-economic development: A
global simulation study, Global Environ. Chang., 23, 144–156,
https://doi.org/10.1016/j.gloenvcha.2012.10.018, 2013.
Franchini, M. and Pacciani, M.: Comparative-Analysis of Several
Conceptual Rainfall Runoff Models, J. Hydrol., 122, 161–219,
https://doi.org/10.1016/0022-1694(91)90178-K, 1991.
Frenken, K. and Gillet, V.: Irrigation water requirement and wa-
ter withdrawal by country, Food and Agricultural Organisation,
Rome, Italy, 264 pp., 2012.
Gerten, D., Hoff, H., Rockstrom, J., Jagermeyr, J., Kummu,
M., and Pastor, A. V.: Towards a revised planetary bound-
ary for consumptive freshwater use: role of environmen-
tal ﬂow requirements, Curr. Opin. Env. Sust., 5, 551–558,
https://doi.org/10.1016/j.cosust.2013.11.001, 2013.
Gilbert, M., Nicolas, G., Cinardi, G., Van Boeckel, T. P., Van-
wambeke, S. O., Wint, G. R. W., and Robinson, T. P.: Global
distribution data for cattle, buffaloes, horses, sheep, goats,
pigs, chickens and ducks in 2010, Sci. Data, 5, 180227,
https://doi.org/10.1038/sdata.2018.227, 2018.
Gleeson, T. and Richter, B.: How much groundwater can we pump
and protect environmental ﬂows through time? Presumptive stan-
dards for conjunctive management of aquifers and rivers, River
Res. Appl., 34, 83–92, https://doi.org/10.1002/rra.3185, 2018.
Geosci. Model Dev., 13, 5029–5052, 2020
https://doi.org/10.5194/gmd-13-5029-2020



<a id="pdf-page-21"></a>

## PDF page 21

B. Droppers et al.: Simulating human impacts on global water resources using VIC-5
5049
Gleick, P. H., Cooley, H., Katz, D., Lee, E., Morrison, J., Meena, P.,
Samulon, A., and Wolff, G. H.: The world’s water 2006–2007:
The biennial report on freshwater resources, Island Press, Wash-
ington, 392 pp., 2013.
Goldstein, R. and Smith, W.: U.S. water consumption for power
production – the next half century, Electric Power Research In-
stitute, California, USA, 57, 2002.
GRDC: GRDC, The Global Runoff Data Centre, available at: https:
//www.bafg.de/GRDC (last access: March 2019), 2003.
Grill, G., Lehner, B., Thieme, M., Geenen, B., Tickner, D., An-
tonelli, F., Babu, S., Borrelli, P., Cheng, L., Crochetiere, H.,
Macedo, H. E., Filgueiras, R., Goichot, M., Higgins, J., Hogan,
Z., Lip, B., McClain, M. E., Meng, J., Mulligan, M., Nilsson, C.,
Olden, J. D., Opperman, J. J., Petry, P., Liermann, C. R., Saenz,
L., Salinas-Rodriguez, S., Schelle, P., Schmitt, R. J. P., Snider,
J., Tan, F., Tockner, K., Valdujo, P. H., van Soesbergen, A., and
Zarﬂ, C.: Mapping the world’s free-ﬂowing rivers, Nature, 569,
215–221, https://doi.org/10.1038/s41586-019-1111-9, 2019.
Grobicki, A., Huidobro, P., Galloni, S., Asano, T., and Delgau, K. F.:
Water, a shared responsibility (chapter 8), United Nations Educa-
tional, Scientiﬁc and Cultural Organisation, Paris, France, 276–
303, 2005.
Haddeland, I., Lettenmaier, D. P., and Skaugen, T.: Effects of
irrigation on the water and energy balances of the Col-
orado and Mekong river basins, J. Hydrol., 324, 210–223,
https://doi.org/10.1016/j.jhydrol.2005.09.028, 2006a.
Haddeland, I., Skaugen, T., and Lettenmaier, D. P.: Anthropogenic
impacts on continental surface water ﬂuxes, Geophys. Res. Lett.,
33, L08406, https://doi.org/10.1029/2006gl026047, 2006b.
Hagemann, S. and Gates, L. D.: Validation of the hydrological cy-
cle of ECMWF and NCEP reanalyses using the MPI hydrologi-
cal discharge model, J. Geophys. Res.-Atmos., 106, 1503–1510,
https://doi.org/10.1029/2000jd900568, 2001.
Hamlet, A. F. and Lettenmaier, D. P.: Effects of climate
change on hydrology and water resources in the Columbia
River basin, J. Am. Water Resour. As., 35, 1597–1623,
https://doi.org/10.1111/j.1752-1688.1999.tb04240.x, 1999.
Hamman, J., Nijssen, B., Brunke, M., Cassano, J., Craig, A., Du-
Vivier, A., Hughes, M., Lettenmaier, D. P., Maslowski, W., Os-
inski, R., Roberts, A., and Zeng, X. B.: Land Surface Climate in
the Regional Arctic System Model, J. Climate, 29, 6543–6562,
https://doi.org/10.1175/Jcli-D-15-0415.1, 2016.
Hamman, J., Nijssen, B., Roberts, A., Craig, A., Maslowski, W., and
Osinski, R.: The coastal streamﬂow ﬂux in the Regional Arc-
tic System Model, J. Geophys. Res.-Oceans, 122, 1683–1701,
https://doi.org/10.1002/2016jc012323, 2017a.
Hamman, J., Nijssen, B., Bohn, T., Franssen, W., Yixinmao, and
Gergel, D.: UW-Hydro/VIC: VIC 5.0.1 (Version VIC.5.0.1),
Zenodo, https://doi.org/10.5281/zenodo.267178, 2017b.
Hamman, J. J., Nijssen, B., Bohn, T. J., Gergel, D. R., and
Mao, Y.: The Variable Inﬁltration Capacity model version
5 (VIC-5): infrastructure improvements for new applications
and reproducibility, Geosci. Model Dev., 11, 3481–3496,
https://doi.org/10.5194/gmd-11-3481-2018, 2018.
Hanasaki, N., Kanae, S., and Oki, T.: A reservoir operation
scheme for global river routing models, J. Hydrol., 327, 22–41,
https://doi.org/10.1016/j.jhydrol.2005.11.011, 2006.
Hanasaki, N., Kanae, S., Oki, T., Masuda, K., Motoya, K., Shi-
rakawa, N., Shen, Y., and Tanaka, K.: An integrated model for
the assessment of global water resources – Part 2: Applica-
tions and assessments, Hydrol. Earth Syst. Sci., 12, 1027–1037,
https://doi.org/10.5194/hess-12-1027-2008, 2008a.
Hanasaki, N., Kanae, S., Oki, T., Masuda, K., Motoya, K., Shi-
rakawa, N., Shen, Y., and Tanaka, K.: An integrated model for the
assessment of global water resources – Part 1: Model description
and input meteorological forcing, Hydrol. Earth Syst. Sci., 12,
1007–1025, https://doi.org/10.5194/hess-12-1007-2008, 2008b.
Hanasaki, N., Fujimori, S., Yamamoto, T., Yoshikawa, S.,
Masaki, Y., Hijioka, Y., Kainuma, M., Kanamori, Y., Ma-
sui, T., Takahashi, K., and Kanae, S.: A global water
scarcity assessment under Shared Socio-economic Pathways –
Part 1: Water use, Hydrol. Earth Syst. Sci., 17, 2375–2391,
https://doi.org/10.5194/hess-17-2375-2013, 2013.
Hanasaki, N., Yoshikawa, S., Pokhrel, Y., and Kanae, S.: A
global hydrological simulation to specify the sources of wa-
ter used by humans, Hydrol. Earth Syst. Sci., 22, 789–817,
https://doi.org/10.5194/hess-22-789-2018, 2018.
Hansen, M. C., Defries, R. S., Townshend, J. R. G., and Sohlberg,
R.: Global land cover classiﬁcation at 1km spatial resolution us-
ing a classiﬁcation tree approach, Int. J. Remote Sens., 21, 1331–
1364, https://doi.org/10.1080/014311600210209, 2000.
Harding, R., Best, M., Blyth, E., Hagemann, S., Kabat, P., Tallak-
sen, L. M., Warnaars, T., Wiberg, D., Weedon, G. P., van Lanen,
H., Ludwig, F., and Haddeland, I.: WATCH: Current Knowledge
of the Terrestrial Global Water Cycle, J. Hydrometeorol., 12,
1149–1156, https://doi.org/10.1175/jhm-d-11-024.1, 2011.
Hejazi, M., Edmonds, J., Clarke, L., Kyle, P., Davies, E.,
Chaturvedi, V., Wise, M., Patel, P., Eom, J., Calvin, K.,
Moss, R., and Kim, S.: Long-term global water projections us-
ing six socioeconomic scenarios in an integrated assessment
modeling framework, Technol. Forecast. Soc., 81, 205–226,
https://doi.org/10.1016/j.techfore.2013.05.006, 2014.
Huang, Z., Hejazi, M., Li, X., Tang, Q., Vernon, C., Leng, G.,
Liu, Y., Döll, P., Eisner, S., Gerten, D., Hanasaki, N., and
Wada, Y.: Reconstruction of global gridded monthly sectoral
water withdrawals for 1971–2010 and analysis of their spa-
tiotemporal patterns, Hydrol. Earth Syst. Sci., 22, 2117–2133,
https://doi.org/10.5194/hess-22-2117-2018, 2018.
Jägermeyr, J., Pastor, A., Biemans, H., and Gerten, D.: Reconcil-
ing irrigated food production with environmental ﬂows for Sus-
tainable Development Goals implementation, Nat. Commun., 8,
15900, https://doi.org/10.1038/ncomms15900, 2017.
Kim, S. H., Hejazi, M., Liu, L., Calvin, K., Clarke, L., Ed-
monds, J., Kyle, P., Patel, P., Wise, M., and Davies, E.: Bal-
ancing global water availability and use at basin scale in an
integrated assessment model, Climatic Change, 136, 217–231,
https://doi.org/10.1007/s10584-016-1604-6, 2016.
Klein Goldewijk, K., Beusen, A., Doelman, J., and Stehfest, E.: An-
thropogenic land use estimates for the Holocene – HYDE 3.2,
Earth Syst. Sci. Data, 9, 927–953, https://doi.org/10.5194/essd-
9-927-2017, 2017.
Konikow, L. F.: Contribution of global groundwater depletion
since 1900 to sea-level rise, Geophys. Res. Lett., 38, L17401,
https://doi.org/10.1029/2011gl048604, 2011.
Krinner, G., Viovy, N., de Noblet-Ducoudre, N., Ogee, J., Polcher,
J., Friedlingstein, P., Ciais, P., Sitch, S., and Prentice, I. C.:
A dynamic global vegetation model for studies of the cou-
https://doi.org/10.5194/gmd-13-5029-2020
Geosci. Model Dev., 13, 5029–5052, 2020



<a id="pdf-page-22"></a>

## PDF page 22

5050
B. Droppers et al.: Simulating human impacts on global water resources using VIC-5
pled atmosphere-biosphere system, Global Biogeochem. Cy., 19,
GB1015, https://doi.org/10.1029/2003gb002199, 2005.
Lehner, B., Liermann, C. R., Revenga, C., Vorosmarty, C., Fekete,
B., Crouzet, P., Döll, P., Endejan, M., Frenken, K., Magome, J.,
Nilsson, C., Robertson, J. C., Rodel, R., Sindorf, N., and Wisser,
D.: High-resolution mapping of the world’s reservoirs and dams
for sustainable river-ﬂow management, Front. Ecol. Environ., 9,
494–502, https://doi.org/10.1890/100125, 2011.
Liang, X., Lettenmaier, D. P., Wood, E. F., and Burges, S. J.: A Sim-
ple Hydrologically Based Model of Land-Surface Water and En-
ergy Fluxes for General-Circulation Models, J. Geophys. Res.-
Atmos., 99, 14415–14428, https://doi.org/10.1029/94jd00483,
1994.
Lohmann, D., NolteHolube, R., and Raschke, E.: A large-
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
Lohmann, D., Raschke, E., Nijssen, B., and Lettenmaier, D. P.: Re-
gional scale hydrology: II. Application of the VIC-2L model
to the Weser River, Germany, Hydrolog. Sci. J., 43, 143–158,
https://doi.org/10.1080/02626669809492108, 1998a.
Lohmann, D., Raschke, E., Nijssen, B., and Lettenmaier, D. P.:
Regional scale hydrology: I. Formulation of the VIC-2L model
coupled to a routing model, Hydrolog. Sci. J., 43, 131–141,
https://doi.org/10.1080/02626669809492107, 1998b.
Long, D., Yang, Y., Wada, Y., Hong, Y., Liang, W., Chen, Y., Yong,
B., Hou, A., Wei, J., and Chen, L.: Deriving scaling factors using
a global hydrological model to restore GRACE total water stor-
age changes for China’s Yangtze River Basin, Remote Sens. En-
viron., 168, 177–193, https://doi.org/10.1016/j.rse.2015.07.003,
2015.
Masaki, Y., Hanasaki, N., Takahashi, K., and Hijioka, Y.:
Consequences
of
implementing
a
reservoir
operation
al-
gorithm
in
a
global
hydrological
model
under
multiple
meteorological forcing, Hydrolog. Sci. J., 63, 1047–1061,
https://doi.org/10.1080/02626667.2018.1473872, 2018.
Mekonnen, M. M. and Hoekstra, A. Y.: Four billion peo-
ple facing severe water scarcity, Sci. Adv., 2, e1500323,
https://doi.org/10.1126/sciadv.1500323, 2016.
Mo,
K.
C.:
Model-Based
Drought
Indices
over
the
United
States,
J.
Hydrometeorol.,
9,
1212–1230,
https://doi.org/10.1175/2008jhm1002.1, 2008.
Myneni, R. B., Nemani, R. R., and Running, S. W.: Estima-
tion of global leaf area index and absorbed par using radia-
tive transfer models, IEEE T. Geosci. Remote, 35, 1380–1393,
https://doi.org/10.1109/36.649788, 1997.
NASA: GRACE, National Aeronautics and Space Administra-
tion, available at: https://grace.jpl.nasa.gov (last access: Septem-
ber 2019), 2002.
Nazemi, A. and Wheater, H. S.: On inclusion of water re-
source management in Earth system models – Part 2: Rep-
resentation of water supply and allocation and opportunities
for improved modeling, Hydrol. Earth Syst. Sci., 19, 63–90,
https://doi.org/10.5194/hess-19-63-2015, 2015a.
Nazemi, A. and Wheater, H. S.: On inclusion of water resource
management in Earth system models – Part 1: Problem deﬁnition
and representation of water demand, Hydrol. Earth Syst. Sci., 19,
33–61, https://doi.org/10.5194/hess-19-33-2015, 2015b.
Nijssen, B., Lettenmaier, D. P., Liang, X., Wetzel, S. W.,
and Wood, E. F.: Streamﬂow simulation for continental-
scale
river
basins,
Water
Resour.
Res.,
33,
711–724,
https://doi.org/10.1029/96wr03517, 1997.
Nijssen,
B.,
O’Donnell,
G.
M.,
Hamlet,
A.
F.,
and
Let-
tenmaier,
D.
P.:
Hydrologic
sensitivity
of
global
rivers
to
climate
change,
Climatic
Change,
50,
143–175,
https://doi.org/10.1023/A:1010616428763, 2001a.
Nijssen, B., O’Donnell, G. M., Lettenmaier, D. P., Lohmann,
D., and Wood, E. F.: Predicting the discharge of global
rivers, J. Climate, 14, 3307–3323, https://doi.org/10.1175/1520-
0442(2001)014<3307:Ptdogr>2.0.Co;2, 2001b.
Nijssen, B., Schnur, R., and Lettenmaier, D. P.: Global ret-
rospective
estimation
of
soil
moisture
using
the
vari-
able
inﬁltration
capacity
land
surface
model,
1980–93,
J.
Climate,
14,
1790–1808,
https://doi.org/10.1175/1520-
0442(2001)014<1790:Greosm>2.0.Co;2, 2001c.
Nilsson, C., Reidy, C. A., Dynesius, M., and Revenga, C.: Fragmen-
tation and ﬂow regulation of the world’s large river systems, Sci-
ence, 308, 405–408, https://doi.org/10.1126/science.1107887,
2005.
Oki,
T.
and
Kanae,
S.:
Global
hydrological
cycles
and
world
water
resources,
Science,
313,
1068–1072,
https://doi.org/10.1126/science.1128845, 2006.
Oki,
T.,
Musiake,
K.,
Matsuyama,
H.,
and
Masuda,
K.:
Global
Atmospheric
Water-Balance
and
Runoff
from
Large
River
Basins,
Hydrol.
Process.,
9,
655–678,
https://doi.org/10.1002/hyp.3360090513, 1995.
Pastor, A. V., Ludwig, F., Biemans, H., Hoff, H., and Kabat,
P.: Accounting for environmental ﬂow requirements in global
water assessments, Hydrol. Earth Syst. Sci., 18, 5041–5059,
https://doi.org/10.5194/hess-18-5041-2014, 2014.
Pastor, A. V., Palazzo, A., Havlik, P., Biemans, H., Wada, Y., Ober-
steiner, M., Kabat, P., and Ludwig, F.: The global nexus of
food–trade–water sustaining environmental ﬂows by 2050, Na-
ture Sustainability, 2, 499–507, https://doi.org/10.1038/s41893-
019-0287-1, 2019.
Poff, N. L., Richter, B. D., Arthington, A. H., Bunn, S. E., Naiman,
R. J., Kendy, E., Acreman, M., Apse, C., Bledsoe, B. P., Free-
man, M. C., Henriksen, J., Jacobson, R. B., Kennen, J. G., Mer-
ritt, D. M., O’Keeffe, J. H., Olden, J. D., Rogers, K., Tharme,
R. E., and Warner, A.: The ecological limits of hydrologic al-
teration (ELOHA): a new framework for developing regional
environmental ﬂow standards, Freshwater Biol., 55, 147–170,
https://doi.org/10.1111/j.1365-2427.2009.02204.x, 2010.
Pokhrel, Y., Hanasaki, N., Koirala, S., Cho, J., Yeh, P. J.-F., Kim, H.,
Kanae, S., and Oki, T.: Incorporating Anthropogenic Water Reg-
ulation Modules into a Land Surface Model, J. Hydrometeorol.,
13, 255–269, https://doi.org/10.1175/jhm-d-11-013.1, 2012.
Pokhrel, Y. N., Koirala, S., Yeh, P. J.-F., Hanasaki, N., Longuev-
ergne, L., Kanae, S., and Oki, T.: Incorporation of groundwa-
ter pumping in a global Land Surface Model with the repre-
sentation of human impacts, Water Resour. Res., 51, 78–96,
https://doi.org/10.1002/2014wr015602, 2015.
Pokhrel, Y. N., Hanasaki, N., Wada, Y., and Kim, H.: Re-
cent progresses in incorporating human land-water manage-
ment into global land surface models toward their integra-
tion into Earth system models, WIREs Water, 3, 548–574,
https://doi.org/10.1002/wat2.1150, 2016.
Geosci. Model Dev., 13, 5029–5052, 2020
https://doi.org/10.5194/gmd-13-5029-2020



<a id="pdf-page-23"></a>

## PDF page 23

B. Droppers et al.: Simulating human impacts on global water resources using VIC-5
5051
Portmann, F. T., Siebert, S., and Döll, P.: MIRCA2000-Global
monthly irrigated and rainfed crop areas around the year
2000: A new high-resolution data set for agricultural and hy-
drological modeling, Global Biogeochem. Cy., 24, GB1011,
https://doi.org/10.1029/2008gb003435, 2010.
Postel, S. L., Daily, G. C., and Ehrlich, P. R.: Human ap-
propriation of renewable fresh water, Science, 271, 785–788,
https://doi.org/10.1126/science.271.5250.785, 1996.
Reed, B. and Reed, B.: How much water is needed in emergen-
cies, Water, Engineering and Development Centre, Leicester-
shire, 2013.
Richter, B. D., Davis, M. M., Apse, C., and Konrad, C.: A Presump-
tive Standard for Environmental Flow Protection, River Res.
Appl., 28, 1312–1321, https://doi.org/10.1002/rra.1511, 2012.
Rodell, M., Velicogna, I., and Famiglietti, J. S.: Satellite-based esti-
mates of groundwater depletion in India, Nature, 460, 999-U980,
https://doi.org/10.1038/nature08238, 2009.
Roman, M. O., Wang, Z. S., Sun, Q. S., Kalb, V., Miller, S. D.,
Molthan, A., Schultz, L., Bell, J., Stokes, E. C., Pandey, B., Seto,
K. C., Hall, D., Oda, T., Wolfe, R. E., Lin, G., Golpayegani, N.,
Devadiga, S., Davidson, C., Sarkar, S., Praderas, C., Schmaltz, J.,
Boller, R., Stevens, J., Gonzalez, O. M. R., Padilla, E., Alonso,
J., Detres, Y., Armstrong, R., Miranda, I., Conte, Y., Marrero,
N., MacManus, K., Esch, T., and Masuoka, E. J.: NASA’s Black
Marble nighttime lights product suite, Remote Sens. Environ.,
210, 113–143, https://doi.org/10.1016/j.rse.2018.03.017, 2018.
Rost, S., Gerten, D., Bondeau, A., Lucht, W., Rohwer, J., and
Schaphoff, S.: Agricultural green and blue water consumption
and its inﬂuence on the global water system, Water Resour. Res.,
44, W09405, https://doi.org/10.1029/2007wr006331, 2008.
Rougé, C., Reed, P. M., Grogan, D. S., Zuidema, S., Prusevich, A.,
Glidden, S., Lamontagne, J. R., and Lammers, R. B.: Coordina-
tion and Control: Limits in Standard Representations of Multi-
Reservoir Operations in Hydrological Modeling, Hydrol. Earth
Syst. Sci. Discuss., https://doi.org/10.5194/hess-2019-589, in re-
view, 2019.
Sellers, P. J., Tucker, C. J., Collatz, G. J., Los, S. O., Jus-
tice, C. O., Dazlich, D. A., and Randall, D. A.: A Global
1◦by 1◦NDVI Data Set for Climate Studies. Part 2. The
Generation of Global Fields of Terrestrial Biophysical Param-
eters from the NDVI, Int. J. Remote Sens., 15, 3519–3545,
https://doi.org/10.1080/01431169408954343, 1994.
Shen, Y., Oki, T., Utsumi, N., Kanae, S., and Hanasaki, N.: Projec-
tion of future world water resources under SRES scenarios: water
withdrawal/Projection des ressources en eau mondiales futures
selon les scénarios du RSSE: prélèvement d’eau, Hydrolog. Sci.
J., 53, 11–33, https://doi.org/10.1080/02626667.2013.862338,
2008.
Shiklomanov,
I.
A.:
Appraisal
and
assessment
of
world
water
resources,
Water
Int.,
25,
11–32,
https://doi.org/10.1080/02508060008686794, 2000.
Shuttleworth, W. J.: Evaporation, in: Handbook of Hydrology,
edited by: Maidment, D. R., McGraw-Hill, New York, 98–144,
1993.
Smakhtin, V., Revenga, C., and Döll, P.: A pilot global assessment
of environmental water requirements and scarcity, Water Int., 29,
307–317, https://doi.org/10.1080/02508060408691785, 2004.
Smith, M.: CROPWAT: A computer program for irrigation planning
and management, FAO irrigation and drainage paper, Food and
Agricultural Organisation, Rome, Italy, 127 pp., 1996.
Steinfeld, H., Gerber, P., Wassenaar, T. D., Castel, V., Rosales, M.,
and De Haan, C.: Livestock’s long shadow: environmental issues
and options, Food and Agricultural Organisation, Rome, Italy,
416 pp., 2006.
Sutanudjaja, E. H., van Beek, R., Wanders, N., Wada, Y., Bosmans,
J. H. C., Drost, N., van der Ent, R. J., de Graaf, I. E. M., Hoch, J.
M., de Jong, K., Karssenberg, D., López López, P., Peßenteiner,
S., Schmitz, O., Straatsma, M. W., Vannametee, E., Wisser, D.,
and Bierkens, M. F. P.: PCR-GLOBWB 2: a 5 arcmin global hy-
drological and water resources model, Geosci. Model Dev., 11,
2429–2453, https://doi.org/10.5194/gmd-11-2429-2018, 2018.
Takata, K., Emori, S., and Watanabe, T.: Development of
the
minimal
advanced
treatments
of
surface
interac-
tion
and
runoff,
Global
Planet.
Change,
38,
209–222,
https://doi.org/10.1016/S0921-8181(03)00030-4, 2003.
Tessler, Z. D., Vorosmarty, C. J., Grossberg, M., Gladkova, I.,
Aizenman, H., Syvitski, J. P. M., and Foufoula-Georgiou, E.:
Proﬁling risk and sustainability in coastal deltas of the world,
Science, 349, 638–643, https://doi.org/10.1126/science.aab3574,
2015.
Turner, S. W. D., Hejazi, M., Yonkofski, C., Kim, S. H., and Kyle,
P.: Inﬂuence of Groundwater Extraction Costs and Resource De-
pletion Limits on Simulated Global Nonrenewable Water With-
drawals Over the Twenty-First Century, Earths Future, 7, 123–
135, https://doi.org/10.1029/2018ef001105, 2019.
van Beek, L. P. H., and Bierkens, M. F. P.: The global hydrological
model PCR-GLOBWB: conceptualization, parameterization and
veriﬁcation, Departement of physical geography, Utrecht univer-
sity, Utrecht, The Netherlands, 54 pp., 2009.
van Vliet, M. T. H., Wiberg, D., Leduc, S., and Riahi, K.: Power-
generation system vulnerability and adaptation to changes in
climate and water resources, Nat. Clim. Change, 6, 375–380,
https://doi.org/10.1038/Nclimate2903, 2016.
Vassolo, S. and Döll, P.: Global-scale gridded estimates of thermo-
electric power and manufacturing water use, Water Resour. Res.,
41, W04010, https://doi.org/10.1029/2004wr003360, 2005.
Voisin, N., Li, H., Ward, D., Huang, M., Wigmosta, M., and Leung,
L. R.: On an improved sub-regional water resources management
representation for integration into earth system models, Hydrol.
Earth Syst. Sci., 17, 3605–3622, https://doi.org/10.5194/hess-17-
3605-2013, 2013.
Voisin, N., Hejazi, M. I., Leung, L. R., Liu, L., Huang, M. Y.,
Li, H. Y., and Tesfa, T.: Effects of spatially distributed sectoral
water management on the redistribution of water resources in
an integrated water model, Water Resour. Res., 53, 4253–4270,
https://doi.org/10.1002/2016wr019767, 2017.
Voisin, N., Kintner-Meyer, M., Wu, D., Skaggs, R., Fu, T., Zhou,
T., Nguyen, T., and Kraucunas, I.: Opportunities for Joint Water–
Energy Management Sensitivity of the 2010 Western US Elec-
tricity Grid Operations to Climate Oscillations, B. Am. Meteorol.
Soc., 99, 299–312, https://doi.org/10.1175/Bams-D-16-0253.1,
2018.
Vorosmarty, C. J., McIntyre, P. B., Gessner, M. O., Dudgeon, D.,
Prusevich, A., Green, P., Glidden, S., Bunn, S. E., Sullivan, C.
A., Liermann, C. R., and Davies, P. M.: Global threats to hu-
https://doi.org/10.5194/gmd-13-5029-2020
Geosci. Model Dev., 13, 5029–5052, 2020



<a id="pdf-page-24"></a>

## PDF page 24

5052
B. Droppers et al.: Simulating human impacts on global water resources using VIC-5
man water security and river biodiversity, Nature, 467, 555–561,
https://doi.org/10.1038/nature09440, 2010.
Voß, F. and Flörke, M.: Spatially explicit estimates of past and
present manufacturing and energy water use, Center for Envi-
ronmental Systems Research, Kassel, 16 pp., 2010.
Wada, Y. and Bierkens, M. F. P.: Sustainability of global water use:
past reconstruction and future projections, Environ. Res. Lett., 9,
104003, https://doi.org/10.1088/1748-9326/9/10/104003, 2014.
Wada, Y., van Beek, L. P. H., and Bierkens, M. F. P.: Modelling
global water stress of the recent past: on the relative importance
of trends in water demand and climate variability, Hydrol. Earth
Syst. Sci., 15, 3785–3808, https://doi.org/10.5194/hess-15-3785-
2011, 2011a.
Wada, Y., van Beek, L. P. H., Viviroli, D., Durr, H. H., Weingartner,
R., and Bierkens, M. F. P.: Global monthly water stress: 2. Wa-
ter demand and severity of water stress, Water Resour. Res., 47,
W07518, https://doi.org/10.1029/2010wr009792, 2011b.
Wada, Y., Wisser, D., and Bierkens, M. F. P.: Global modeling
of withdrawal, allocation and consumptive use of surface wa-
ter and groundwater resources, Earth Syst. Dynam., 5, 15–40,
https://doi.org/10.5194/esd-5-15-2014, 2014.
Weedon, G. P., Balsamo, G., Bellouin, N., Gomes, S., Best,
M. J., and Viterbo, P.: The WFDEI meteorological forcing
data set: WATCH Forcing Data methodology applied to ERA-
Interim reanalysis data, Water Resour. Res., 50, 7505–7514,
https://doi.org/10.1002/2014wr015638, 2014.
Wisser, D., Fekete, B. M., Vörösmarty, C. J., and Schumann, A.
H.: Reconstructing 20th century global hydrography: a contri-
bution to the Global Terrestrial Network- Hydrology (GTN-H),
Hydrol. Earth Syst. Sci., 14, 1–24, https://doi.org/10.5194/hess-
14-1-2010, 2010.
Wood, A. W. and Lettenmaier, D. P.: A test bed for new
seasonal
hydrologic
forecasting
approaches
in
the
west-
ern United States, B. Am. Meteorol. Soc., 87, 1699–1712,
https://doi.org/10.1175/Bams-87-12-1699, 2006.
World
Bank:
World
bank
development
indicators,
available
at:
https://databank.worldbank.org/source/
world-development-indicators
(last
access:
April
2019),
World Bank, 2010.
Yassin, F., Razavi, S., Elshamy, M., Davison, B., Sapriza-Azuri,
G., and Wheater, H.: Representation and improved param-
eterization of reservoir operation in hydrological and land-
surface models, Hydrol. Earth Syst. Sci., 23, 3735–3764,
https://doi.org/10.5194/hess-23-3735-2019, 2019.
Zhao, G., Gao, H. L., Naz, B. S., Kao, S. C., and Voisin, N.:
Integrating a reservoir regulation scheme into a spatially dis-
tributed hydrological model, Adv. Water Resour., 98, 16–31,
https://doi.org/10.1016/j.advwatres.2016.10.014, 2016.
Zhou, T., Haddeland, I., Nijssen, B., and Lettenmaier, D. P.: Human
induced changes in the global water cycle, AGU Geophysical
Monograph Series, https://doi.org/10.1002/9781118971772.ch4,
2015.
Zhou, T., Nijssen, B., Gao, H. L., and Lettenmaier, D. P.:
The Contribution of Reservoirs to Global Land Surface
Water Storage Variations, J. Hydrometeorol., 17, 309–325,
https://doi.org/10.1175/Jhm-D-15-0002.1, 2016.
Zhou, T., Voisin, N., Leng, G. Y., Huang, M. Y., and Kraucunas,
I.: Sensitivity of Regulated Flow Regimes to Climate Change
in the Western United States, J. Hydrometeorol., 19, 499–515,
https://doi.org/10.1175/Jhm-D-17-0095.1, 2018.
Zhu, C. M., Leung, L. R., Gochis, D., Qian, Y., and Lettenmaier,
D. P.: Evaluating the Inﬂuence of Antecedent Soil Moisture on
Variability of the North American Monsoon Precipitation in the
Coupled MM5/VIC Modeling System, J. Adv. Model. Earth. Sy.,
1, 13, https://doi.org/10.3894/James.2009.1.13, 2009.
Geosci. Model Dev., 13, 5029–5052, 2020
https://doi.org/10.5194/gmd-13-5029-2020

