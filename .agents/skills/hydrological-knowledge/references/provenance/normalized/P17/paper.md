# P17 — The ERA5 global reanalysis

Original: [PDF](../../index.md#p17). DOI: 10.1002/qj.3803. Extracted 2026-11-10.

**Reading aid:** Poppler layout text with physical PDF page anchors. Original glyphs, equations, columns and tables may be imperfect; the PDF remains authoritative. Extraction coverage is not scientific reading coverage. See the source card for inspected pages.

<a id="pdf-page-01"></a>
## PDF page 1

```text
Received: 3 September 2019      Revised: 17 March 2020       Accepted: 30 March 2020       Published on: 15 June 2020

DOI: 10.1002/qj.3803


RESEARCH ARTICLE




The ERA5 global reanalysis

Hans Hersbach1      Bill Bell1 Paul Berrisford1 Shoji Hirahara2 András Horányi1 Joaquín
Muñoz-Sabater1      Julien Nicolas1      Carole Peubey1 Raluca Radu1 Dinand
Schepers1     Adrian Simmons1        Cornel Soci1 Saleh Abdalla1       Xavier
Abellan1     Gianpaolo Balsamo1        Peter Bechtold1     Gionata Biavati1    Jean
Bidlot 1   Massimo Bonavita   1   Giovanna De Chiara   1    Per Dahlgren 3   Dick Dee1      Michail
Diamantakis1     Rossana Dragani1 Johannes Flemming1             Richard Forbes1     Manuel
Fuentes  1   Alan Geer 1   Leo Haimberger   4    Sean Healy  1    Robin J. Hogan 1     Elías
Hólm1 Marta Janisková1          Sarah Keeley1     Patrick Laloyaux1     Philippe Lopez1 Cristina
Lupu1      Gabor Radnoti1 Patricia de Rosnay1        Iryna Rozum1 Freja
Vamborg1      Sebastien Villaume1       Jean-Noël Thépaut1


1
  European Centre for Medium-Range                    Abstract
Weather Forecasts, Reading, UK
                                                      Within the Copernicus Climate Change Service (C3S), ECMWF is producing
2
 Japan Meteorological Agency, Tokyo,
                                                      the ERA5 reanalysis which, once completed, will embody a detailed record of
Japan
3
 The Norwegian Meteorological Institute,
                                                      the global atmosphere, land surface and ocean waves from 1950 onwards. This
Oslo, Norway                                          new reanalysis replaces the ERA-Interim reanalysis (spanning 1979 onwards)
4
 Department of Meteorology and                        which was started in 2006. ERA5 is based on the Integrated Forecasting Sys-
Geophysics, Universität Wien, Vienna,
                                                      tem (IFS) Cy41r2 which was operational in 2016. ERA5 thus benefits from a
Austria
                                                      decade of developments in model physics, core dynamics and data assimilation.
Correspondence                                        In addition to a significantly enhanced horizontal resolution of 31 km, compared
H. Hersbach, ECMWF, Shinfield Park,
                                                      to 80 km for ERA-Interim, ERA5 has hourly output throughout, and an uncer-
Reading RG2 9AX, Reading, UK.
Email: hans.hersbach@ecmwf.int                        tainty estimate from an ensemble (3-hourly at half the horizontal resolution).
                                                      This paper describes the general set-up of ERA5, as well as a basic evalua-
Funding information
                                                      tion of characteristics and performance, with a focus on the dataset from 1979
European Union through the Copernicus
Climate Change Service
                                                      onwards which is currently publicly available. Re-forecasts from ERA5 analyses
                                                      show a gain of up to one day in skill with respect to ERA-Interim. Compari-
                                                      son with radiosonde and PILOT data prior to assimilation shows an improved
                                                      fit for temperature, wind and humidity in the troposphere, but not the strato-
                                                      sphere. A comparison with independent buoy data shows a much improved
                                                      fit for ocean wave height. The uncertainty estimate reflects the evolution of
                                                      the observing systems used in ERA5. The enhanced temporal and spatial res-
                                                      olution allows for a detailed evolution of weather systems. For precipitation,
                                                      global-mean correlation with monthly-mean GPCP data is increased from 67%


This is an open access article under the terms of the Creative Commons Attribution License, which permits use, distribution and reproduction in any medium, provided the
original work is properly cited.
© 2020 The Authors. Quarterly Journal of the Royal Meteorological Society published by John Wiley & Sons Ltd on behalf of the Royal Meteorological Society.

Q J R Meteorol Soc. 2020;146:1999–2049.                                                                                      wileyonlinelibrary.com/journal/qj     1999
```

<a id="pdf-page-02"></a>
## PDF page 2

```text
                                                                                                                                                        1477870x, 2020, 730, Downloaded from https://rmets.onlinelibrary.wiley.com/doi/10.1002/qj.3803, Wiley Online Library on [09/11/2026]. See the Terms and Conditions (https://onlinelibrary.wiley.com/terms-and-conditions) on Wiley Online Library for rules of use; OA articles are governed by the applicable Creative Commons License
2000                                                                                                                                  HERSBACH et al.




                                                    to 77%. In general, low-frequency variability is found to be well represented and
                                                    from 10 hPa downwards general patterns of anomalies in temperature match
                                                    those from the ERA-Interim, MERRA-2 and JRA-55 reanalyses.

                                                    KEYWORDS
                                                    climate reanalysis, Copernicus Climate Change Service, data assimilation, ERA5, historical obser-
                                                    vations




1           I N T RO DU CT ION                                                      In recent years, ECMWF has also undertaken the sys-
                                                                                tematic production of ocean reanalyses culminating in
The role of reanalyses in climate monitoring applications                       the most recent, ORAS5. Although originally these ocean
is now widely recognized. ECMWF's ERA-Interim reanal-                           reanalyses were passive applications of the atmospheric
ysis (Dee et al., 2011) has been routinely used, together                       reanalyses in which the latter provided the atmospheric
with other datasets, as input to the WMO annual assess-                         forcing for the former, ORAS5 went a step further. For the
ment of the State of the Climate and in the assessments car-                    first time, the selection of consistent records for SST and
ried out by the IPCC1 . ERA-Interim and the earlier ERA-40                      SIC took into account the needs for atmospheric reanal-
reanalysis (Uppala et al., 2005) have also been a resource                      yses (Hirahara et al., 2016). Hence, the SST records are
for the production of ECVs (Bojinski et al., 2014)) and Cli-                    common to both ORAS5 and ERA5.
mate Indicators recommended by the GCOS. By optimally                               Within the European Commission-funded GEMS and
combining observations and models, reanalyses indeed                            MACC projects, and now the Copernicus Atmosphere
provide consistent “maps without gaps" of ECVs and strive                       Monitoring Service, ECMWF has also produced reanaly-
to ensure integrity and coherence in the representation of                      ses of atmospheric composition in 2008, 2010 and 2018,
the main Earth system cycles (e.g., water, energy).                             respectively (Table 1).
    Reanalyses have found a wide application in atmo-                               Preceding and in parallel with the development
spheric sciences, not least in operational weather centres                      of ERA5, ECMWF has produced centennial reanaly-
where, for example, reanalyses are used to assess the                           ses within the EC-funded ERA-CLIM and ERA-CLIM2
impact of observing system changes, to gauge progress                           research projects, involving international consortia and
in modelling and assimilation capabilities, and to obtain                       coordinated by ECMWF. One aspect was the provision
state-of-the-art climatologies to evaluate forecast-error                       of boundary datasets over the oceans (SST and SIC pro-
anomalies.                                                                      vided by the Met Office Hadley Centre) and forcing terms
    ECMWF has a long history with reanalysis, as indi-                          in radiation (from CMIP5) to provide a good represen-
cated in Table 1, and ERA5 is the fifth generation of                           tation of their evolution over the 20th century. This was
atmospheric reanalysis to be produced. Activities on atmo-                      successfully implemented in ERA-20CM, a century-long
spheric reanalysis started in 1979 with the FGGE project,                       ten-member ensemble model-only integration. The next
followed by the production of ERA-15 in the mid 1990s,                          step was the production of a century-long reanalysis,
ERA-40 from 2001 to 2003, and ERA-Interim from 2006                             ERA-20C, using surface pressure and marine wind obser-
to 2019. Successive atmospheric reanalyses have typically                       vations only (Poli et al. (2016)). The production of such a
offered higher horizontal resolution, more sophisticated                        model-based reanalysis that extends back more than one
DA schemes and have benefitted from the continuous                              century was first pursued in the 20CR Project (Compo
development of forecast models. All include a land com-                         et al., 2006) at NOAA's Earth Systems Research Laboratory,
ponent and, from ERA-40 onwards, ocean surface wave                             where a reanalysis spanning the period 1871–2010 was
and atmospheric ozone products have also been included.                         conducted (Compo et al., 2011). An experimental reanaly-
Beyond ECMWF, several groups produce global atmo-                               sis from 1939 to 1967 using in addition upper-air temper-
spheric reanalyses and the most recent products are the                         ature and wind was also produced (Hersbach et al., 2017).
MERRA-2 reanalysis (Gelaro et al., 2017) from the NASA                          In the ERA-CLIM2 project, research towards coupling
GMAO, JRA-55 (Kobayashi et al., 2015) produced by the                           with the ocean culminated in a century-long ten-member
JMA and CFSR (version 2) produced by NCEP (Saha et al.,                         reanalysis (CERA-20C) which is based on outer-loop
2014).                                                                          coupling between the ocean and atmosphere, and an

1
    All acronyms are defined in the Glossary (Table 8).
```

<a id="pdf-page-03"></a>
## PDF page 3

```text
                                                                                                                                        1477870x, 2020, 730, Downloaded from https://rmets.onlinelibrary.wiley.com/doi/10.1002/qj.3803, Wiley Online Library on [09/11/2026]. See the Terms and Conditions (https://onlinelibrary.wiley.com/terms-and-conditions) on Wiley Online Library for rules of use; OA articles are governed by the applicable Creative Commons License
HERSBACH et al.                                                                                                                  2001


    TA B L E 1     ECMWF reanalyses

                                                 Grid            Assimilation        IFS model
     Reanalysis           Period covered         resolution      scheme              cycle (year)      Reference

     Atmospheric reanalyses

     FGGE                 1979                   208 km          OI                  (1980)            Bengtsson et al. (1982)
     ERA-15               1979–1994              125 km          OI                  13r4 (1995)       Gibson et al. (1999)
     ERA-40               1957–2002              125 km          3D-Var              23r4 (2001)       Uppala et al. (2005)
     ERA-Interim          1979–2019              80 km           4D-Var              31r2 (2006)       Dee et al. (2011)
     ERA5                 1950–present           31 km           4D-Var              41r2 (2016)       This paper

     Ocean reanalyses

     ORAS3                1959–2012              1.0◦            OI                  (2006)            Balmaseda et al. (2008)
     ORAS4                1959–2018              1.0◦            3DVar-FGAT          (2010)            Balmaseda et al. (2013)
     ORAS5                1979–present           0.25◦           3DVar-FGAT          (2016)            Zuo et al. (2018)

     Atmospheric composition reanalyses
     MACC                 2003–2012              80 km           4D-Var              36r1 (2010)       Inness et al. (2013)
     CAMS-Interim         2003–2018              110 km          4D-Var              40r2 (2014)       Flemming et al. (2017)
     CAMS                 2003–present           80 km           4D-Var              42r1 (2016)       Inness et al. (2019)

     Centennial reanalyses and model-only climate integrations
     ERA-20CM             1899–2010              125 km          4D-Var              38r1 (2012)       Hersbach et al. (2015)
     ERA-20C              1900–2010              125 km          4D-Var              38r1 (2012)       Poli et al. (2016)
     CERA-20C             1901–2010              125 km          4D-Var              41r2 (2016)       Laloyaux et al. (2018)
     CERA-SAT             2008–2016              65 km           4D-Var              42r1 (2016)       Schepers et al. (2018)




eight-year reanalysis (CERA-SAT) for the current-day                  uncertainty information. This uncertainty information
full observing system with the same resolution as the                 is obtained from the underlying ten-member ensemble
ensemble component of ERA5. Collectively, these develop-              4D-Var DA system.
ments laid the foundations for future coupled reanalyses                  Another innovative aspect is a timely, preliminary
at ECMWF.                                                             product that is available within 5 days of real time. It is
    The developments outlined above also allow the                    replaced by a more thoroughly quality-checked final prod-
extension of ERA5 further back in time (to 1950) than                 uct two months later. In practice, though, it is expected
ERA-Interim, though the focus for this paper is the period            that both products will rarely differ, and in case they do
common to both, 1979–2019. ERA5 replaces the very pop-                (due to considerable errors found in the early release),
ular ERA-Interim reanalysis, which was progressively                  users will be notified.
becoming outdated and was stopped at the end of August                    The step forward with ERA5 is illustrated by Figure 1,
2019. ERA5 is a highly visible activity within the Coper-             which shows a gain of up to one day in skill of re-forecasts
nicus Climate Change Service (C3S; Thépaut et al., 2018),             started from ERA5 (thick lines) analyses using the
where it provides an improved and consistent record for               ERA5 model, compared to the re-forecasts run using the
a large number of ECVs for the C3S Climate Data Store                 ERA-Interim system (thin lines). The distinct improve-
(CDS; Raoult et al., 2017). Besides a considerable increase           ment originates from a better forecast model (which is an
in resolution (both in the horizontal and vertical) and               integral part of the assimilation system as well) and in par-
the benefit of 10 years of model and data assimilation                ticular the improved analyses from which these forecasts
(DA) developments, ERA5 provides an enhanced number                   are started.
of output parameters (such as the 100 m wind product),                    This paper provides an overview of the configura-
hourly high-resolution output throughout and 3-hourly                 tion of ERA5 and a basic description of its characteristics
```

<a id="pdf-page-04"></a>
## PDF page 4

```text
                                                                                                                                                   1477870x, 2020, 730, Downloaded from https://rmets.onlinelibrary.wiley.com/doi/10.1002/qj.3803, Wiley Online Library on [09/11/2026]. See the Terms and Conditions (https://onlinelibrary.wiley.com/terms-and-conditions) on Wiley Online Library for rules of use; OA articles are governed by the applicable Creative Commons License
2002                                                                                                                             HERSBACH et al.


       Range (days) when 365-day mean 500hPa height AC (%) falls below threshold
    (a) Northern hemisphere                             ERA5       ERA-Interim
                                                                                   2       ERA5 CONFIGURATION
9

8                                                                   60%            2.1       General overview
7

6                                                                   80%            This section provides an overview of the configuration of
                                                                                   ERA5. A summary is displayed in Table 2 which includes
5
                                                                                   a comparison with ERA-Interim.
4                                                                   95%
                                                                                        The starting point for ERA5 is IFS Cy41r2, which was
3
                                                                                   used in the ECMWF operational medium-range forecast-
2
    1980     1985     1990     1995     2000     2005      2010     2015           ing system from 8 March to 21 November 2016. With
    (b) Southern hemisphere                                                        respect to Cy31r2 on which ERA-Interim is based, this
9                                                                                  incorporates 10 years of R&D for all its components (atmo-
                                                                    60%
8                                                                                  sphere, land, ocean waves, observation operators and addi-
7                                                                                  tional observations; Sections 4 and 5) and improvements
                                                                    80%
6                                                                                  in the DA methodology, which is now based on a hybrid
5                                                                                  incremental 4D-Var system (Bonavita et al., 2016). ERA5
4                                                                   95%            contains an ensemble component (EDA; Isaksen et al.,
3                                                                                  2010) of one control and nine perturbed members which
2                                                                                  provide background-error estimates for the deterministic
    1980     1985     1990     1995     2000     2005      2010     2015
                                                                                   HRES DA system. The EDA system provides estimates of
F I G U R E 1 Range (days) at which running 365-day mean                           analysis and short-range forecast uncertainty which are
anomaly correlations of 500 hPa height forecasts from 0000 and                     considered to represent the evolution of the errors in the
1200 UTC reach 95% (green), 80% (orange) and 60% (blue), for (a)                   HRES system. This allows for the estimation of uncertain-
the extratropical Northern and (b) Southern Hemispheres, from                      ties in the reanalysis products. A concise assessment of this
1979 onwards. The heaviest lines denote ERA5, and the thin lines                   innovative feature is provided in Section 7.1. Details of the
ERA-Interim. Shading denotes the difference between ERA5 and                       EDA system are deferred to Section 2.4. Before then, focus
ERA-Interim. The improvement of ERA5 with respect to                               is on the HRES system.
ERA-Interim is thought to be dominated by a better analysis at
                                                                                        Although ozone is part of the Earth-system component
short forecast ranges, while towards longer ranges the improved
                                                                                   atmosphere, for technical reasons in this paper the term
forecast model will also contribute
                                                                                   atmosphere will be mainly used to denote the dynamical
                                                                                   and moist thermodynamical state of the atmosphere. The
                                                                                   specifics of the ozone analysis are discussed separately.
and performance. In general, results cover January 1979                                 The assimilation system makes use of 12-hourly win-
to August 2019, which corresponds with the period for                              dows in which observations are used from 0900 to
which ERA-Interim is available for comparison. The                                 2100 UTC (inclusive) and from 2100 to 0900 UTC (inclu-
structure is as follows. The general set-up is described                           sive) the next day. The resulting analysis fields follow
in Section 2. Details on the ERA5 production and data                              the time evolution within the window and are stored
access are provided in Section 3. A concise summary of                             hourly. Information gathered within each analysis window
the model improvements that took place between the                                 is transported by a short forecast initiated from the anal-
ECMWF IFS cycle releases between ERA-Interim and                                   ysis fields 9 hr into the window, that is, from 1800 and
ERA5 is given in Section 4. Section 5 details the obser-                           0600 UTC, where it provides the starting point (first guess)
vations which were assimilated in ERA5, a considerable                             for the next assimilation. In these forecasts (which are also
number of which originate from reprocessed datasets.                               archived hourly) all ERA5 components are coupled. The
Section 6 provides information on the ingested SST, sea                            atmosphere generates ocean waves through the surface
ice, and external forcing applied in the radiation scheme.                         wind stress, while the waves influence the atmospheric
The paper continues with some diagnostics from ensem-                              boundary layer via sea-state dependencies in the surface
ble spread, departure statistics and analysis increments                           roughness. A two-way interaction also exists between the
(Section 7). A basic assessment of characteristics is made                         atmosphere and land (Section 4.3).
in Section 8 (weather) and Section 9 (climate). This                                    The interaction between ozone and the (rest of the)
includes an intercomparison with the global reanalyses                             atmosphere is one-way. Ozone is advected by the atmo-
MERRA-2 and JRA-55. Section 10 summarizes strengths                                spheric flow. In addition, the prognostic ozone model
and weaknesses of ERA5 and ends with concluding                                    includes the representation of the stratospheric ozone
remarks.                                                                           chemistry based on the Cariolle and Teyssèdre (2007)
```

<a id="pdf-page-05"></a>
## PDF page 5

```text
                                                                                                                                            1477870x, 2020, 730, Downloaded from https://rmets.onlinelibrary.wiley.com/doi/10.1002/qj.3803, Wiley Online Library on [09/11/2026]. See the Terms and Conditions (https://onlinelibrary.wiley.com/terms-and-conditions) on Wiley Online Library for rules of use; OA articles are governed by the applicable Creative Commons License
HERSBACH et al.                                                                                                                      2003


       TA B L E 2       Overview of characteristics of ERA5

                                               ERA-Interim                        ERA5
         Publicly available now                1979 – August 2019                 1979 onwards
         Expected in 2020                                                         1950 – 1978
         Availability behind real time         2–3 months                         2–3 months (final product)
                                                                                  5 days (preliminary product)
         Model cycle (year)                    Cy31r2 (2006)                      Cy41r2 (2016)
         Atmospheric DA                        12 hr 4D-Var                       12 hr 4D-Var ensemble
         Window for 0000, 1200 UTC             (15day−1 , 03], (03,15]            (21day−1 , 09], (09, 21]
         Model input                           As in ERA-40,                      Appropriate for climate,
         (radiation and surface)               inconsistent SST                   e.g., evolution greenhouse gases,
                                               and sea ice                        aerosols, SST and sea ice
         Spatial resolution                    79 kms (TL255)                     31 km (TL639), HRES
                                               60 levels to 10 Pa                 137 levels to 1 Pa
                                                ◦
         Ocean waves                           1                                  0.36◦
         Inner-loop resolution                 TL95, TL159                        TL95, TL159, TL255
         Land-surface model                    TESSEL                             HTESSEL
         Soil moisture DA                      1D-OI                              SEKF
         Snow DA                               Cressman                           2D-OI
         Uncertainty estimate                  None                               From the 4D-Var ensemble, EDA
                                                                                  10 members at 63 km (TL319),
                                                                                  ocean waves 1◦ ,
                                                                                  TL127, TL159 inner loops
         Output frequency                      6-hourly for analyses,             Hourly throughout
                                               3-hourly for forecasts             (uncertainty 3-hourly)
         Output parameters                     84 (sfc), 25 (wave), 27 (ua)       205 (sfc), 46 (wave), 30 (ua)
         Extra observations                    Following ERA-40, GTS              In addition, latest instruments
         Reprocessed FCDRs                     Some                               Many more (Table 4)
         Radiative transfer model              RTTOV v7                           RTTOV v11
                                               Clear-sky assimilation             Partly all-sky assimilation
         VarBC                                 Radiances only                     Also ozone, ground-based radar–gauge composites,
                                                                                  aircraft temperature, surface pressure
         Radiosonde corrections                RAOBCORE                           RICH
         Other corrections                     scatterometer, altimeter           scatterometer, altimeter

       Note: DA=Data Assimilation; sfc=surface; ua=upper air.




parametrization scheme in which the time evolution is                         atmosphere via the radiation scheme. Diagnostic ozone is
expressed as a linear expansion with respect to the photo-                    used instead (Section 6.1).
chemical equilibrium for the local value of the ozone mass                        The HRES assimilation system contains two main
mixing ratio, the local overhead ozone column, the local                      components: incremental 4D-Var (Courtier et al., 1994)
temperature and an additional term for the rapid depletion                    for the atmosphere plus ozone, and the land DA (LDAS).
associated with the emergence of the ozone hole. How-                         The interaction between these is an example of weak cou-
ever, the ERA5 prognostic ozone has no feedback on the                        pling (Penny et al., 2017), where the influence from the
```

<a id="pdf-page-06"></a>
## PDF page 6

```text
                                                                                                                                             1477870x, 2020, 730, Downloaded from https://rmets.onlinelibrary.wiley.com/doi/10.1002/qj.3803, Wiley Online Library on [09/11/2026]. See the Terms and Conditions (https://onlinelibrary.wiley.com/terms-and-conditions) on Wiley Online Library for rules of use; OA articles are governed by the applicable Creative Commons License
2004                                                                                                                       HERSBACH et al.



                                                                       complete). Their ingestion includes a minor interpola-
                   LAND             ATMO
                                                                       tion step which involves regridding onto the ERA5 model
                                                                       grid, subject to its land–sea mask and some cross-checks
                                    WAVE                               between these two quantities.


                                                                       2.2     4D-Var including variational bias
                             4D -                                      correction (VarBC)
                             VAR
       LDAS
                                                                       The objective of 4D-Var is to find the best estimate of the
                                                                       state of the atmosphere within an assimilation time win-
                                                                       dow, given a background forecast xb valid at the start of
                   LAND             ATMO             SST               the window and observations yo falling within that win-
                                                                       dow. Here, approximately following the unified notation
                                                     ICE               proposed by Ide et al. (1997), any x contains the model data
                     OI             WAVE
                                                                       at one particular time across all locations, levels and vari-
                                                                       ables, and any y contains all the available observations in
                                                                       the window. The aim is to reduce the misfit d between the
                                                                       observations and their modelled equivalents y, that is,
                          Analysis
                                                                                               d = yo − y,                            (1)
F I G U R E 2 Assimilation diagram for ERA-Interim and ERA5
regarding the atmosphere including ozone (ATMO), land surface          consistent with the estimated uncertainty of the back-
(LAND), ocean waves (WAVE), sea surface temperature (SST) and          ground and observations. This is done by adjusting the
sea ice (ICE). Large boxes represent outer-loop integrations           state of the atmosphere at the start of the assimilation
(trajectories) where the indicated domains are coupled. Triangles      window x and, recognising the possibility of bias in obser-
represent the land-data assimilation (LDAS) and ocean wave
                                                                       vations, by adjusting a vector of parameters 𝜷 that describe
optimal interpolation (OI), while circles correspond to 4D-Var inner
                                                                       such biases b in observation space. Hence the vector of
loops. The ocean wave OI assimilation is performed only inside the
                                                                       simulated observations is computed as
final trajectory. For ERA5 the LDAS assimilation is an example of
weak coupling (Penny et al., 2017) where the influence from land
surface and other observations is only mixed in the next analysis                          y = H(x) + b(x , 𝜷).                       (2)
window via the coupled short forecast from the current
analysis                                                                   In 4D-Var the observation operator H () and bias model
                                                                       b () include the model integration from the start of the
                                                                       window to the time of the observation, as well as inter-
land surface and other observations is only mixed in the               polation to the observation location and simulating of the
next analysis via the coupled short forecast from the result-          observed quantity (such as radiance) from the model state.
ing sub-analyses. A graphical representation is provided in            The bias parameter vector consists of a large number of
Figure 2. The incremental formulation involves the step-               small subsets (containing between 1 and 12 elements),
wise minimization of a linearized quadratic 4D-Var cost                each of which determines the bias estimate for a particu-
function at reduced resolution in inner loops, with nonlin-            lar sub-group of observations, a ‘bias group’. Bias groups
ear updates at full resolution in outer loops (trajectories).          contain anything from a handful to tens of thousands of
These latter also involve the integration of the coupled               observations, collecting for example all the data from one
model over the length of the assimilation window. ERA5                 aircraft flight or from one channel of one satellite instru-
HRES uses three inner loops, and its ensemble compo-                   ment on one satellite. In ERA5 all bias models are linear
nent two inner loops. The ocean wave analysis, which is                (Dee, 2005), that is,
based on optimal interpolation (OI) is performed in the
                                                                                                        ∑
final trajectory of 4D-Var. In order to match the hourly out-                             bi (x, 𝜷) =         pj (x)𝛽j ,              (3)
put of ERA5, this OI is now performed hourly, rather than                                               j∈S
6-hourly in ERA-Interim.
    The LDAS consists of a number of sub-steps which are               with pj the linear predictors and where the sum is lim-
detailed in Section 2.3. Information from SST and SIC is               ited to the small subset S of bias parameters that relates
obtained from external level-4 sources (i.e., gridded and              to the bias group to which one observation i belongs.
```

<a id="pdf-page-07"></a>
## PDF page 7

```text
                                                                                                                                        1477870x, 2020, 730, Downloaded from https://rmets.onlinelibrary.wiley.com/doi/10.1002/qj.3803, Wiley Online Library on [09/11/2026]. See the Terms and Conditions (https://onlinelibrary.wiley.com/terms-and-conditions) on Wiley Online Library for rules of use; OA articles are governed by the applicable Creative Commons License
HERSBACH et al.                                                                                                                  2005



Each observation enters either exactly one bias group,               quadratic cost functions known as inner loops. Here min-
or none at all, in which case S = ∅ and no bias correc-              imizations are performed where in Equation (4), d is
tion is applied. Such latter observations are also called            approximated by the Taylor expansion:
anchors. The simplest predictor is a constant, while others
can depend on characteristics of the observations and/or                              d ≃ dn − H(x − xn ) − P𝛿𝜷,                 (5)
the model state at the observation location and time.
ERA-Interim was the first ECMWF reanalysis to include                with dn = yo − H(xn ) − b(xn , 𝜷 b ), the nonlinear departure
variational bias corrections (Dee and Uppala, 2009). It was          based on the previous trajectory started at xn , 𝜷 b where xn
applied to radiance data. In ERA5 this has been extended             is the updated estimate from the previous minimization.
to ground-based radar–gauge composites, total column                 Matrix H = 𝜕H∕𝜕x represents a linearization of the obser-
ozone, aircraft temperature and surface pressure obser-              vation operator and model equations around the most
vations. The bias correction for radiosonde temperatures,            recent trajectory (indexed n) started from xn , performed
scatterometer backscatter and altimeter wave height is               at lower inner-loop resolution (Table 2). P = 𝜕b∕𝜕𝜷 is
prescribed independently of the DA.                                  a matrix representation of the VarBC predictors from
    4D-Var minimizes the cost function                               Equation (3). In expansion (5), the dependency of x on
                                                                     b has been neglected. Note that, in contrast to the model
 J(𝜹x, 𝜹𝜷) = Jb (𝜹x) + Jp (𝜹𝜷) + Jo (d) =                            state, the formulation for the bias parameters is not incre-
            1 T −1           1            1                          mental, that is, the optimized increments are only added
              𝜹x B 𝜹x + 𝜹𝜷 T B𝜷 −1 𝜹𝜷 + dT R−1 d. (4)
            2                2            2                          in the final trajectory which is conducted after the final
                                                                     minimization.
      Here 𝜹x = x − xb and 𝜹𝜷 = 𝜷 − 𝜷 b are the deviation,               The first-guess departure is db from the background
or increment from the model and bias parameter back-                 trajectory, while the analysis departure da is that from the
grounds xb and 𝜷 b . T is the transpose operator. While xb is        final trajectory. In some implementations of 4D-Var, the
the result of a model integration starting from the previous         terms background and first guess have different meanings,
analysis, there is no bias evolution model, so 𝜷 b are sim-          but here they are interchangeable. So in the remainder of
ply the final values from the previous analysis. Covariance          the paper we refer to db as the first-guess departure. Note
matrices B, B𝜷 and R express the second-order moment                 that both db and da include the estimated bias corrections.
error characteristics in the background model state, bias                Observations in 4D-Var are subject to a range of qual-
parameter and (bias-adjusted) observations, respectively.            ity controls. This includes the a priori blacklisting of data
For simplicity in Equation (4), one term with minor effect,          known to be of poor quality, and a check on the size of
Jc , has been omitted; this is a digital filter for reducing grav-   the first-guess departure db (relative to its expected value,
ity waves in the increments (Gauthier and Thépaut, 2001).            which is estimated from the observation and background
      With the exception of some satellite radiances, correla-       errors), both of which are applied in the first outer loop
tions between observation errors are neglected, that is, R           prior to the assimilation. In addition, observations can be
is mostly diagonal. In general, ERA5 uses the observation            downgraded to have a much reduced weight inside the
errors described in Part I of ECMWF R&D (2016). Correla-             minimization, using the method of variational quality con-
tions between bias parameters are also neglected, that is,           trol (VarQC). This procedure is applied from the second
B𝜷 is diagonal. The diagonal elements model the rate at              minimization. In ERA5 it is based on the more robust
which bias parameters are allowed to change in one assim-            Huber norm (Tavolato and Isaksen, 2015) for conventional
ilation cycle. For most satellite data, where each bias group        data, while for satellite radiances the method of gross error
typically contains thousands of radiances, the weight is             (Anderson and Järvinen, 1999), as used for all observations
chosen to be that of 5,000 observations. Weights for other           in ERA-Interim, is still applied.
bias parameters vary. Off-diagonal terms in B describe the               The blacklist contains rules that vary from the exclu-
correlation length-scales in the model background-error              sion of certain channels on certain satellites, particular
estimate, as well as correlations across variables (such as          data over specific regions like land, sea or ice, entire instru-
between wind and temperature). At ECMWF, B is mod-                   ments for periods of known anomalies, and particular
elled using the wavelet formulation described by Fisher              observables from in situ observations (like 10 m wind over
(2003), where background-error correlations are local-               land). For ERA5 this is a blend between the blacklists of
ized in both the spectral and the spatial domains. It is             ERA-Interim (details in Dee et al., 2011) and the ECMWF
evolved dynamically by the underlying ERA5 ensemble                  operational system (for more recent periods), augmented
(Section 2.4).                                                       with rules for newly ingested reprocessed data. In addition,
      As mentioned above, the incremental formulation of             some extra exclusions were added, such as the blacklisting
4D-Var solves Equation (4) through a series of linearised            of stuck pressure sensors (section 3.4.2 of Hersbach et al.,
```

<a id="pdf-page-08"></a>
## PDF page 8

```text
                                                                                                                                    1477870x, 2020, 730, Downloaded from https://rmets.onlinelibrary.wiley.com/doi/10.1002/qj.3803, Wiley Online Library on [09/11/2026]. See the Terms and Conditions (https://onlinelibrary.wiley.com/terms-and-conditions) on Wiley Online Library for rules of use; OA articles are governed by the applicable Creative Commons License
2006                                                                                                              HERSBACH et al.



2018) and, based on experience in ERA-Interim, the exclu-              and relative humidity, and for snow (depth and
sion of the HIRS instrument on NOAA-18 (as shown later                 density),
in Figure 5).                                                       2. A point-wise Simplified Extended Kalman Filter
    The VarBC coefficients 𝜷 are initialized by either zero            (SEKF; de Rosnay et al., 2013) for three soil moisture
or based on the most populated bin of first-guess depar-               layers in the top 1 m of soil, and
tures db . In addition, there is the possibility to spin up their   3. A one-dimensional OI for soil, ice and snow tempera-
estimates over a desired period, prior to actively using the           ture.
data within their corresponding bias groups. This facility
is used for a large number of satellite data.                           These analyses only use data where the land–sea mask
    The 4D-Var cost function (4) is minimized for the               is 50% or higher (i.e., including many islands). Over sea,
atmosphere and ozone simultaneously. However, the back-             where 2 m temperature and humidity are purely diagnos-
ground term B is univariate for ozone, that is, there are           tic fields in the LDAS (i.e., they do not influence any
no cross-correlations with any other parts of the con-              subsequent results), increments are set to zero, so the anal-
trol vector. In addition, changes in ozone advection due            ysis equals the first-guess. This is an improvement on
to wind increments at the beginning of the assimilation             ERA-Interim and avoids the incorrect spill-over of incre-
window or changes in ozone due to temperature pertur-               ments from local land observations into the oceans. Over
bations are neglected in the inner-loop minimizations.              land, these parameters are fed into the soil-moisture anal-
The zeroing of the first dependency, which was already              ysis, and do cycle information forward in time.
in place for ERA-Interim, prevents anomalously large                    For soil moisture, the ERA5 hourly analysis products
wind increments in the stratosphere due to systematic               follow the temporal evolution of the SEKF within the 12 hr
model bias. Note that updates in wind and temperature               window. Each OI analysis (components 1. and 3. above)
in the outer loops do have an effect on ozone. Therefore,           is based on 6-hr sub-windows along the 12 hr assimila-
although reduced, the atmospheric analysis does influ-              tion windows of 4D-Var, each only providing an analysis
ence the ozone analysis. On the other hand, ozone influ-            at the central time of its ±3 hr window, without mak-
ences the assimilation of other atmospheric quantities, via         ing any corrections for misfits in timing. To accommodate
the observation operator for a number of satellite chan-            an hourly ERA5 product, these OI analyses are now per-
nels that are sensitive to both ozone and temperature or            formed hourly, that is, 12 times in the LDAS analysis step,
humidity. Examples of these are the HIRS instrument                 each retaining a ±3 hr observation window. Many obser-
(channel 9), and specific channels for the hyperspectral            vations are three-hourly (at 0000, 0300, ..,2100 UTC). As a
radiances from IASI, AIRS and CrIS. The provision of                result of this, analyses at other hours of the day may suffer
improved estimates for these observation operators was              from systematic biases. On the other hand, observations
one of the drivers to implement a prognostic ozone scheme           available at other times, such as some observations from
at ECMWF. Only when no such observations are avail-                 Australia, can introduce systematic biases for analyses at,
able (as in the pre-satellite era before the early 1970s)           for example, 0000 and 1200 UTC. Note that a particular
does ozone have no effect on the rest of the atmospheric            observation can be used in up to six OI analyses. There is
reanalysis.                                                         no conflict here, since up to only one of them (the 0600 or
                                                                    1800 UTC analysis) is used for the transport of information
                                                                    towards the next analysis window.
2.3        Land data assimilation (LDAS)                                The SST and SIC products are stored hourly as well,
                                                                    although their values only change once daily in line with
ERA5 includes an advanced land DA system to analyze                 the temporal resolution of the ingested level-4 products.
land surface prognostic variables (de Rosnay et al., 2014).
It is weakly coupled with 4D-Var (Figure 2). First-guess
values are provided by the short forecasts that originate           2.4    The Ensemble of Data Assimilation
from the previous LDAS and upper-air 4D-Var assimi-                 (EDA) systems
lation. However, the LDAS and 4D-Var assimilation are
produced separately and their influence is only combined            The ensemble component of ERA5 is an EDA of 10 mem-
towards the next assimilation. It consists of the following         bers which provides background-error estimates for the
components:                                                         deterministic HRES 4D-Var DA system.
                                                                       The analysis method is the same for each EDA member
1. A two-dimensional optimal interpolation (2D-OI)                  and follows that of the HRES as displayed in Figure 2. In
   scheme for the analysis of screen-level 2 m temperature          particular, each member makes use of the flow-dependent
```

<a id="pdf-page-09"></a>
## PDF page 9

```text
                                                                                                                                  1477870x, 2020, 730, Downloaded from https://rmets.onlinelibrary.wiley.com/doi/10.1002/qj.3803, Wiley Online Library on [09/11/2026]. See the Terms and Conditions (https://onlinelibrary.wiley.com/terms-and-conditions) on Wiley Online Library for rules of use; OA articles are governed by the applicable Creative Commons License
HERSBACH et al.                                                                                                            2007



B matrix as determined by the ensemble as a whole. How-           state of maturity of the observing system as a whole. There-
ever, resolution is lower (TL319, compared to TL639 for           fore, it should follow the evolution of the observing system.
the HRES), and two inner loops are performed, rather              In ERA5 this is handled in a rather crude way. One sin-
than three. Details are given in Table 2. In addition, each       gle estimate is used for the period from 1979 to the end of
member (except the control) is run with different ran-            1999 (called 1979-Bcli ) which represents the early satellite
dom perturbations added to the observations. The per-             era, and one from 2000 onwards for the modern satellite
turbations of observations are sampled from a zero-mean           era, which follows what is used by default in Cy41r2 (called
Gaussian distribution with variance equal to the expected         41r2-Bcli ). The effect of the abrupt transition on 1 January
variances of the observation errors. Likewise, the model          2000 on the resulting reanalysis products is described in
physical tendencies are perturbed (Leutbecher et al., 2017)       Section 9. The narrower correlations of the 41r2-Bcli allow
in the short forecasts that link subsequent analysis win-         for more accurate, local adjustments in the model anal-
dows. Perturbations in SST and SIC are taken from the             ysis around observations, while 1979-Bcli distributes the
spread within the range of available products (Hirahara           information of sparser observations over larger distances.
et al., 2016). The perturbations applied to the observa-          The static Bcli matrices were determined from the spread
tions, the SST, SIC and the model imply that the resulting        in a large number of short-range forecasts from dedicated
background (i.e., short-range forecast) of each member is         hybrid EDA runs, spanning several months and combining
implicitly perturbed, thus avoiding the need for explicitly       winter and summer cases in the period of interest.
perturbing the background fields. It can be shown (Isak-              The EDA also benefits from VarBC (Dee, 2005). As for
sen et al., 2010) that in a weakly nonlinear environment          the model initial state x, bias parameters 𝜷 are not per-
the combination of samples of perturbed short-range fore-         turbed. Analysis updates for 𝜷 are only estimated from the
casts provides a good flow-dependent error estimate for B         control, and are propagated as estimates for 𝜷 to all per-
when the ensemble size is sufficiently large.                     turbed members. The reason for this is to avoid artificially
    However, the ensemble size in ERA5 is quite limited.          long correlations in the background-error statistics as
Partly for this reason, the EDA and the HRES 4D-Var make          derived from the short-range ensemble forecasts (Isaksen
use of a hybrid B formulation (Bonavita et al., 2016). This       et al., 2010).
means that, as for the operational medium-range system, a
static, climatological background-error covariance matrix
(Bcli ) is combined with a dynamic one computed using             3   PRODUCTION
short-range forecasts from the EDA:                               AND AVA ILABILITY

                  B = (1 − 𝛼)Bcli + 𝛼BEDA .                (6)    ERA5 is produced on the ECMWF high-performance com-
                                                                  puting facility. Typically 6 to 9 days of reanalysis can be
    This latter brings in flow-dependent correlation struc-       completed per day. To produce 70 or so years of reanal-
tures to the resulting background-error covariance matrix.        ysis in a few years, ERA5 has been split into a num-
The weight 𝛼 increases with wavenumber, from 0.15 for             ber of parallel streams which are later merged into one
the largest to 0.74 for the smallest scales. These weights        consolidated public dataset. The original target for the
are lower than used in the Cy41r2 operational NWP sys-            40 years discussed in this paper was to have one stream per
tem (0.3 to 0.93), in order to limit sampling errors from         decade starting from ERA-Interim initial conditions, with
the smaller ensemble size (10 versus 25). The vertical pro-       the exception of the stream for the 1980s and mid-2010s
files of the global average ensemble standard deviation for       which were initialized from ERA-40 and ECMWF oper-
model state variables are determined by the forecast errors       ational (Cy40r1 for 30 May 2014) analyses, respectively.
of the day from the ensemble members.                             A one-year overlap between streams allows for a long
    For data produced prior to March 2017, 𝛼 had been             spin-up period. In practice, the final consolidated prod-
kept constant (0.15) inadvertently for all scales and a sim-      uct from 1979 onwards was built up from more streams.
ilar weighting for standard deviation was applied as well.        Details are listed in Table 3. This deviation was driven
This affected ERA5 data from January 2000 to June 2005,           by practical solutions which were implemented to handle
and from January 2010 to October 2014. As will be seen in         issues that were discovered and resolved during produc-
Section 7.1, this change had a minor effect on the HRES           tion. The most serious of these were: the initial appearance
reanalysis products. It did have a larger effect on the spread    of anomalously high ozone during the polar night because
in the EDA ensemble and standard deviation of analysis            of issues with the assimilation of ozone; an incomplete
increments.                                                       response to the Pinatubo eruption due to the usage of a
    The static part Bcli , that is, the long-term average error   sub-optimal Bcli in the stratosphere; and the persistent
characteristics of the model first-guess, depends on the          appearance of anomalous sea ice over parts of the Baltic
```

<a id="pdf-page-10"></a>
## PDF page 10

```text
                                                                                                                                                                 1477870x, 2020, 730, Downloaded from https://rmets.onlinelibrary.wiley.com/doi/10.1002/qj.3803, Wiley Online Library on [09/11/2026]. See the Terms and Conditions (https://onlinelibrary.wiley.com/terms-and-conditions) on Wiley Online Library for rules of use; OA articles are governed by the applicable Creative Commons License
2008                                                                                                                                           HERSBACH et al.


            TA B L E 3     Start months in the consolidated public ERA5 dataset of the collation of production streams
            from January 1979 to end of 2019

              HRES           Jan 1979† , Jul 1981, Apr 1986† , Oct 1988, Aug 1993† , Sep 1995, Jan 2000† , Oct 2000† , Oct 2001† ,
                             Oct 2002† , Oct 2003† , Oct 2004† , Oct 2005† , Oct 2006† , Jan 2008, Jan 2010, Jan 2015, Mar 2019
              EDA            Jan 1979, Apr 1986, Aug 1993, Jan 2000, Jan 2010, Jan 2015, Mar 2019

            Note: The † labels repair runs, while the stream starting March 2019 is effectively a continuation of (i.e., initialized by) its
            predecessor and is also used for the timely updates.




during summer. By extending certain streams sufficiently                          and a large number of near-surface parameters and other
long into the affected subsequent stream, the final con-                          two-dimensional fields. The CDS data have been con-
solidated public dataset was not affected by these issues.                        verted from the native reduced-Gaussian grid to a regu-
Details are provided in Hersbach et al. (2018). Another                           lar latitude–longitude grid (0.25◦ for the high-resolution
solution, which was used to clear the sea ice issue which                         deterministic reanalysis and 0.5◦ for the ensemble prod-
was discovered quite late in the production, was to con-                          ucts; for ocean wave products, 0.5 and 1◦ , respectively).
duct a number of relatively short ‘repair’ runs (11 in total)                     Several parameters, such as precipitation, surface fluxes
which replace data from affected periods. Much care was                           and minimum and maximum temperatures, are pro-
taken to ensure that the mean state of such re-runs only                          vided on the CDS as hourly timeseries which combine
deviates significantly from the original products where                           hourly analysis fields with short-range forecasts as needed.
required. This was accomplished by warm-starting such                             This simplifies many technical difficulties that users have
streams from the initial production with a two-week                               encountered in the past when retrieving ECMWF reanaly-
spin-up. In addition, the VarBC bias parameter estimates                          sis data.
𝛽 (Equation (3)) were imposed from the original produc-                               For convenience, ensemble spread and mean data
tion; this method is also used to avoid systematic dif-                           are directly available. Monthly-mean averages (both for
ferences between the EDA members (Section 2.4). Such                              a particular hour of the day and averaged over all hours
re-runs were not conducted for the ensemble component,                            in the entire month) have been pre-computed as well.
which means that the sea ice problem was not resolved                             Monthly-mean values for ensemble mean and spread were
for the uncertainty estimate; the reason for this was the                         not pre-computed.
prohibitive cost of so doing. Some details are provided                               The ERA5 online data documentation (available via
in Section 6.2.                                                                   https://confluence.ecmwf.int/display/CKB; accessed 11
    As shown later in Section 9, the mean state of the                            April 2020) provides a detailed description of the various
resulting consolidated dataset exhibits very few signifi-                         products and a list of all available geophysical parameters.
cant jumps in the troposphere or stratosphere at transition                           Timely updates are provided. Each day, one day of
points between streams. The most serious one is a disconti-                       reanalysis products is added with a delay of 5 days.
nuity in stratospheric and upper-tropospheric temperature                         Once a month, one month of this preliminary product
on 1 January 2000, which is the result of the switch of the                       is replaced by a more thoroughly quality-checked final
climatological part of the model background error from                            product with a delay of 2–3 months. In practice, both
1979-Bcli to 41r2-Bcli . Stratospheric humidity has a marked                      products will rarely differ, and if they do (due to con-
discontinuity at both this transition point and early in                          siderable errors found in the daily release), users will
1986, and smaller discontinuities occur at other times.                           be notified.
In the observation-free mesosphere and deep soil (where                               At the time of writing, the back extension from 1950
spin-up can take several years), at the seams discontinu-                         to 1978 had been completed, though was not yet pub-
ities in time are in general observed, with the exception of                      licly available. The stream consolidated up to Decem-
repair-runs (the streams denoted by a † in Table 3), since                        ber 1999 has been continued up to end of 2006 since,
these were warm-started.                                                          as will be discussed in Section 7, its usage of the
    The consolidated dataset is archived in the ECMWF                             1979-Bcli has a beneficial effect on stratospheric temper-
MARS. Its volume from 1979 onwards totals about                                   ature and the uncertainty estimate for ozone. It differs
5 petabytes. To ensure fast access to ERA5 data, a                                very little in the troposphere. A more in-depth assess-
post-processed product (around 1 petabyte), is available                          ment is provided in Simmons et al. (2020). This stream,
on the CDS cloud server (https://cds.climate.copernicus.                          which is labeled ERA5.1 in this document, was made
eu/; accessed 11 April 2020). This includes upper-air                             available as a supplement to the existing ERA5 dataset
parameters on 37 pressure levels from 1,000 to 1 hPa,                             in May 2020.
```

<a id="pdf-page-11"></a>
## PDF page 11

```text
                                                                                                                                 1477870x, 2020, 730, Downloaded from https://rmets.onlinelibrary.wiley.com/doi/10.1002/qj.3803, Wiley Online Library on [09/11/2026]. See the Terms and Conditions (https://onlinelibrary.wiley.com/terms-and-conditions) on Wiley Online Library for rules of use; OA articles are governed by the applicable Creative Commons License
HERSBACH et al.                                                                                                           2009



4    BENEFITS FRO M A DECADE                                     a modified convective available potential energy (CAPE)
OF IFS IMPROVEMENTS                                              closure (Bechtold et al., 2014).
AND PREVIOUS REANA LYSES                                             There were changes to the parametrizations of oro-
                                                                 graphic drag, subgrid turbulent mixing and interactions
In the ten-year period between ERA-Interim (Cy31r2) and          with the surface in unstable and stable conditions (Sandu
ERA5 (Cy41r2), many significant improvements have been           et al., 2011; Sandu et al., 2014).
made to the representation of model processes (and the               A non-orographic gravity wave drag parametrization
treatment of their adjoint and tangent-linear approxima-         was introduced to represent the effects of upward prop-
tions, where applicable) and to the DA methodology in            agating gravity waves from tropospheric sources such as
the IFS. This section provides for each component (atmo-         deep convection, frontal disturbances, and shear zones.
sphere, ozone, land and ocean waves) a summary of such           The parametrization uses a globally uniform wave spec-
changes, other than those already mentioned in Section 2.        trum, and propagates it vertically through changing hor-
It also provides a summary of the major changes in obser-        izontal winds and air density, thereby representing the
vation handling.                                                 wave breaking effects and associated drag due to critical
                                                                 level filtering and nonlinear dissipation in the stratosphere
                                                                 and mesosphere (Orr et al., 2010).
4.1        Improvements for the atmosphere                           An improvement in the wind extrapolation scheme
                                                                 SETTLS used for the departure point calculation,
The radiation scheme used in ERA5, McRad, described              described in Diamantakis (2014), reduced numerical
by Morcrette et al. (2008), is a major upgrade from the          noise in the upper stratosphere typically occurring during
scheme used by ERA-Interim. It incorporates the MCICA            SSW events. The practical benefits of this modification
(Pincus et al., 2003) for representing subgrid cloud struc-      was a large reduction of both analysis and forecast tem-
ture and overlap, and the short-wave RRTMG (Iacono               perature error and an overall enhanced medium-range
et al., 2008), consistent with the existing use of RRTMG in      predictability of SSW events.
the long-wave. The radiation scheme is called every hour             Improved de-aliasing of the pressure gradient term
on a grid 2.5 times coarser in each horizontal direction.        (ECMWF R&D, 2016), reduced numerical noise in the adi-
To mitigate erroneous temperatures at coastlines caused          abatic tendencies, allowing a reduction of the horizontal
by the coarser grid, approximate updates to the fluxes           diffusion used in the forecast.
are performed every time step and gridpoint (Hogan and               Regarding the tangent-linear and adjoint physics that
Bozzo, 2015). Infrequent radiation calls can lead to a warm      are used in the inner loops of the 4D-Var DA system
stratosphere bias through accumulated numerical error            (Janisková and Lopez, 2013), improvements include:
in sunrise and sunset times, but this has been mitigated
by the Hogan and Hirahara (2016) scheme for computing            1. Inclusion of the freezing of rain in the moist physics;
effective solar zenith angle.                                    2. Substantial revision of the moist physics to match the
    The large-scale cloud and precipitation scheme, based           nonlinear reference large-scale cloud and convection
on Tiedtke (1993), was upgraded with an improved repre-             schemes;
sentation of mixed-phase clouds (Forbes and Ahlgrimm,            3. Replacement of the old long-wave radiation
2014), and prognostic variables for precipitating rain              parametrization (neural network) by the more
and snow (Forbes and Tompkins, 2011; Forbes et al.,                 elaborate scheme of Morcrette (1991);
2011). In addition, there were numerous improvements             4. Linearized version of the new non-orographic gravity
to the parametrization of the microphysics, particularly            wave drag;
for warm-rain processes (Ahlgrimm and Forbes, 2014) but          5. Added simplified linearized parametrization scheme
also ice-phase processes and ice supersaturation.                   for surface processes to represent the evolution of the
    Changes to the parametrization of convection, origi-            top soil layer, snow and sea ice temperatures; and
nally based on Tiedtke (1989), include a thorough revi-          6. Revision of the linearized vertical diffusion to match
sion of the entrainment and the coupling with the large             the changes of the exchange coefficients in the nonlin-
scale, leading to a large redistribution of rainfall from the       ear scheme.
Hadley Cell to the Walker Cell, a large improvement in the
distribution of rain rate versus TRMM and an improved
representation of tropical variability (Bechtold et al., 2008;   4.2       Improvements for ozone
Hirons et al., 2013). Improvements in the diurnal cycle
of convection, shifting the rainfall peak over land from         The heterogeneous ozone chemistry, which is based on a
noon to late afternoon, have been achieved by use of             modified version of the Cariolle and Déqué (1986) scheme,
```

<a id="pdf-page-12"></a>
## PDF page 12

```text
                                                                                                                                1477870x, 2020, 730, Downloaded from https://rmets.onlinelibrary.wiley.com/doi/10.1002/qj.3803, Wiley Online Library on [09/11/2026]. See the Terms and Conditions (https://onlinelibrary.wiley.com/terms-and-conditions) on Wiley Online Library for rules of use; OA articles are governed by the applicable Creative Commons License
2010                                                                                                          HERSBACH et al.



was updated. A number of changes were introduced in              characterise freak waves (Janssen and Bidlot, 2009), swell
the assimilation system, such as the extension of VarBC to       systems and wave-modified fluxes to the oceans.
observations of total column ozone, which are described in
Sections 4.5 and 5.10.
                                                                 4.5       Improved handling of observations

4.3   Improvements for the land                                  ERA5 benefits from many improvements in the observa-
component                                                        tion operators and in the handling of observations imple-
                                                                 mented in the IFS since the start of ERA-Interim (based
In ERA5 the HTESSEL land surface scheme is used. Bal-            on Cy31r2, with RTTOV-7 as the radiative transfer model).
samo et al. (2015) documented the revised hydrology of           ERA5 uses RTTOV-11 (Saunders et al., 2018) as the obser-
the HTESSEL scheme as used in ERA-Interim/Land com-              vation operator for radiance data (Lupu and Geer, 2015),
pared with the TESSEL scheme (van den Hurk et al.,               which incorporates improvements in the underlying spec-
2000) used in ERA-Interim. Some of the most significant          troscopy in both the microwave and infrared as well as
changes from ERA-Interim to ERA5 are related to (a)              improvements in the optical depth predictor model rela-
the introduction of the soil texture map (Balsamo et al.,        tive to RTTOV-7.
2009), and (b) an improved representation of bare soil               ERA5 also benefits from the ongoing development of
evaporation (Albergel et al., 2012). The new scheme also         all-sky assimilation at ECMWF (Geer et al., 2017). Initially
accounts for seasonally varying monthly vegetation maps          implemented for the microwave imagers, the scheme was
specified from a MODIS-based satellite dataset (Bous-            successfully extended to microwave humidity sounding
setta et al., 2013). In addition, an enhanced snowpack           data. The approach exploits the capability of RTTOV to
parametrization allows a more realistic timing of runoff         model radiative transfer in cloudy and precipitating atmo-
and terrestrial water storage variations and a better match      spheres, as well as a linearised moist physics scheme
of the albedo to satellite products (Dutra et al., 2010). Bal-   (Janisková and Lopez, 2013), to assimilate microwave
samo et al. (2012) introduced the capacity of forecasting        observations in all-sky conditions. All-sky assimilation
of inland water bodies and evaluated the impact when             improves analyses both through the improved analysis
coupled to the atmosphere, following a previous offline          of moist variables, as well as through improved analyses
evaluation of sensitivity to lakes (Dutra et al., 2009). The     of dynamical fields resulting from the ability of 4D-Var
chosen parametrization for lakes (FLake; Mironov et al.,         to extract wind information from the advection of trac-
2010), allows consideration of both subgrid and resolved         ers, in this case humidity, cloud and rain. The scheme
water bodies (Manrique-Suñén et al., 2013). This series          rectified a problem with the earlier 1D+4D-Var assimi-
of changes contributes to significant improvements in the        lation of rain-affected radiances which, in ERA-Interim,
soil moisture and land surface fluxes consistency, which         resulted in an underestimation of global rainfall
allowed for the usage of satellite data in ERA5 to analyse       (Dee et al., 2011).
soil moisture as described below.                                    Several other developments have enhanced the
    Regarding the LDAS, the snow analysis and the SEKF           exploitation of observations since ERA-Interim. The diag-
for soil moisture are an improvement on ERA-Interim in           nosis and modelling of several types of observation error
which a Cressman interpolation and 1D-OI method were             has advanced significantly since 2007 (Bormann et al.,
used, respectively (de Rosnay et al., 2013).                     2009). For example, for AMSU-A improvements were
                                                                 made allowing for increased weight in the assimilation
                                                                 and improved handling of observation errors in cloudy
4.4       Improvements for ocean waves                           scenes and over orography. Situation-dependent observa-
                                                                 tion errors for AMVs were introduced and the observation
The model bathymetry was updated to use a more recent            errors for GNSS-RO bending angle data were re-tuned,
version of ETOPO2 (NOAA, 2006). A new wave advec-                with more weight given to bending angles in the middle
tion scheme was introduced with a revised unresolved             and upper stratosphere. Advances have also been made in
bathymetry scheme to better account for the propaga-             extending the use of microwave data over land and sea ice
tion along coastlines and to better model the impact of          surfaces (Bormann et al., 2017).
unresolved islands (Bidlot, 2012). The slow attenuation of           For GNSS-RO data, allowance for tangent point drift
long-period swell as well as the impact of shallow water         was introduced (Poli et al., 2009) and a 2D observation
on the wind input was introduced with an overall retun-          operator implemented (Healy et al., 2007). The refractive
ing of the level of dissipation due to white-capping (Bidlot,    index coefficients used in the ray-path computation were
2012). Extra output parameters were introduced to better         also revised, including non-ideal gas effects (Healy, 2011).
```

<a id="pdf-page-13"></a>
## PDF page 13

```text
                                                                                                                              1477870x, 2020, 730, Downloaded from https://rmets.onlinelibrary.wiley.com/doi/10.1002/qj.3803, Wiley Online Library on [09/11/2026]. See the Terms and Conditions (https://onlinelibrary.wiley.com/terms-and-conditions) on Wiley Online Library for rules of use; OA articles are governed by the applicable Creative Commons License
HERSBACH et al.                                                                                                        2011



    For observations of total column ozone, quality con-       in Section 5.1, followed by more details in dedicated sub-
trol was made stricter, rejecting all observations where       sections.
first-guess departures exceed 30 Dobson units. Assim-
ilation of IR ozone-sensitive radiances was introduced
(Dragani and McNally, 2013), exploiting a part of the spec-    5.1       The evolving observing system
trum never used before from HIRS (channel 9) and the
hyperspectral IR sounders IASI, AIRS and CrIS.                 The number of observations assimilated in ERA5 increases
    Regarding dedicated efforts for the ERA5 reanal-           from approximately 0.75 million per day on average in
ysis, several aspects of the observation operators for         1979 to around 24 million per day by January 2019. In the
key datasets have been improved for the early satellite        40 years from 1979 to 2019 inclusive, 94.6 billion observa-
era. Observations from IR sounding instruments provide         tions were actively assimilated in 4D-Var, 65 million in the
important information on upper-air temperatures. This          OI ocean-wave component and about one billion observa-
information is mainly extracted from channels at wave-         tions each of surface air temperature and relative humidity
lengths around the 15 𝜇m CO2 band. For these channels,         were processed by the LDAS.
the form of their weighting functions, and in particular the        The 4D-Var component of ERA5 uses observations
heights of the peaks in the weighting functions, is deter-     from over 200 satellite instruments or types of conven-
mined by the form of the CO2 concentration profile which       tional data. It extracts information from in situ obser-
exhibits seasonal variability as well as long-term trends.     vations of 10 m wind over sea and 2 m humidity over
Shine et al. (2008) have shown that the long-term trend        land, and pressure over land and sea. Upper-air obser-
in CO2 , if unaccounted for, gives rise to spurious atmo-      vations of wind, temperature and humidity are obtained
spheric temperature trends from SSU observations which         from PILOT, radiosonde, dropsonde and aircraft mea-
range from –0.4 K decade−1 to +0.4 K decade−1 , depend-        surements. Upper-air wind is also obtained from AMV
ing on altitude. In ERA5 the variability in CO2 is taken       winds from a number of polar and geostationary satel-
into account for the early IR sensors assimilated in the       lites. In addition, ERA5 uses information on rain rate
reanalysis for the duration of these missions: HIRS, SSU       from ground-based radar–gauge composite observations
and VTPR. CO2 profiles used in RTTOV-11 are estimated          from 2009. ERA5 uses measurements from many satellite
from zonal fields as used in the ERA5 radiation scheme         platforms. These include radiances sensitive to upper-air
(Section 6.1). For the advanced IR sounders (AIRS, IASI        temperature, humidity and ozone from (clear-sky) HIRS,
and CrIS) the evolution of atmospheric CO2 concentra-          MSU, SSU, AMSU-A, AMSU-B, ATMS, MWHS and
tions is not taken into account and the effect on the esti-    (all-sky) MWHS2, MHS, and from microwave imagers
mated bias corrections is as expected and is illustrated in    (also all-sky) SSMI, SSMIS, TMI, AMSR-2, AMSRE, GMI,
Figures S1 and S2.                                             and (hyperspectral infrared radiances) from IASI, AIRS,
    In a separate development, an improved observation         CRIS and (mixed clear-sky and all-sky) from geostation-
operator for the assimilation of SSU observations has          ary satellites. ERA5 uses level 2 ozone from a range of
been incorporated in ERA5. The SSU instruments, form-          instruments. ERA5 also benefits from GNSS-RO bending
ing part of the TOVS suite of instruments and opera-           angles (from 2001, but large quantities from 2006), pro-
tional from late-1978 until mid-2006, provide valuable         viding information on upper-air temperature and humid-
information on mid-upper stratospheric temperatures in         ity. Information on ocean vector wind (4D-Var) and land
the pre-ATOVS era (i.e., pre-1998). The SSU instrument         soil moisture (LDAS) is obtained from scatterometers,
is an infrared radiometer employing a detection tech-          while information on ocean-wave height (OI) is obtained
nique based on pressure modulation. Leaks in the pres-         from altimeters (both types of instruments from 1991).
sure modulator cells have led to complex time-dependent        In addition, the LDAS uses in situ observations of the
biases in the observations (Nash and Saunders, 2015). A        global SYNOP network for temperature and humidity
parametrized correction scheme has been developed and          at screen level, soil moisture and snow depth. From
tested, based on measured cell pressures, which improves       2004 onwards it also uses information on snow cover
the simulation of brightness temperatures for NOAA-7 and       over the Northern Hemisphere from the multi-sensor
NOAA-11.                                                       IMS system.
                                                                    Figure 3 shows daily counts of those observations
                                                               per assimilated variable, on a logarithmic scale. Radi-
5       OBSERVAT IONS                                          ances are the dominant and growing source of measure-
                                                               ments throughout the period. Major developments for
This section provides a detailed account of the observing      this class of observations have included the transition
system as used in ERA5. It starts with a general overview      from the TOVS (HIRS-2, MSU, SSU) to the ATOVS suite
```

<a id="pdf-page-14"></a>
## PDF page 14

```text
                                                                                                                                                  1477870x, 2020, 730, Downloaded from https://rmets.onlinelibrary.wiley.com/doi/10.1002/qj.3803, Wiley Online Library on [09/11/2026]. See the Terms and Conditions (https://onlinelibrary.wiley.com/terms-and-conditions) on Wiley Online Library for rules of use; OA articles are governed by the applicable Creative Commons License
2012                                                                                                                          HERSBACH et al.




F I G U R E 3 Number of daily actively assimilated observations (weak colours) and 30-day means (strong colours), both in log10 scale,
for ERA-Interim (blue) and ERA5 (red) for the 12 observables for which observations are assimilated in 4D-Var and ocean wave assimilation.
Numbers for (d) upper-air wind exclude assimilated AMV wind. Numbers of these latter are shown for ERA5 (black), while no statistics are
available for ERA-Interim. Rain (k) is assimilated only in ERA5. No statistics are available for (l) ERA-Interim significant wave height, while
information on data usage in LDAS is incomplete for both reanalyses. Each 0.3 tick on the vetical axis corresponds to a factor of 2, and minor
ticks (0.1) to a difference of 26%
```

<a id="pdf-page-15"></a>
## PDF page 15

```text
                                                                                                                               1477870x, 2020, 730, Downloaded from https://rmets.onlinelibrary.wiley.com/doi/10.1002/qj.3803, Wiley Online Library on [09/11/2026]. See the Terms and Conditions (https://onlinelibrary.wiley.com/terms-and-conditions) on Wiley Online Library for rules of use; OA articles are governed by the applicable Creative Commons License
HERSBACH et al.                                                                                                         2013



(HIRS-3/-4, AMSU-A, AMSU-B) of sounding instruments,            5.3    Conventional observations
the introduction of hyperspectral infrared radiances and        and ground-based radar–gauge composites
the increasing availability of observations from a grow-
ing constellation of microwave imagers. There has been a        Conventional meteorological measurements used as input
marked increase in the number of other satellite observa-       in ERA5 sample the troposphere and the lower and mid-
tions assimilated, notably GNSS-RO, scatterometer wind          dle stratosphere, and come from observations made near
observations and Level-2 ozone products. The volume of          the surface on land and over oceans, upper-air sound-
conventional observations has increased steadily through-       ings, and atmospheric measurements from instruments on
out the period. An analysis of the observation impact,          board aircraft operating on air routes. Their spatial cov-
based on the Degrees of Freedom for Signal diagnostic           erage and temporal resolution vary in time, from sparse
(DFS; Cardinali et al., 2004) shows that, as expected, satel-   observations in the 1950s particularly over the South-
lite observations play a progressively more important role      ern Hemisphere, to the current dense observing network.
through the period (Horányi, 2017).                             ERA5 uses conventional observations prepared initially
     Figure 3 also shows the observation volumes assim-         for ERA-40, spanning September 1957 to December 2001,
ilated in ERA-Interim. Generally, more observations are         and from the operational ECMWF data archive, received
assimilated in ERA5. Several discrepancies are apparent.        through the GTS, to cover the period from 2002 to the
The divergence in the volume of radiance measurements           present. For the period prior to 1979, ERA5 also benefits
assimilated post-2007 (Figure 3a) is due to the assimi-         from the assimilation of improved reprocessed conven-
lation of many new observations in ERA5, such as the            tional datasets, including the ISPD v 3.2.6 dataset (Cram
hyperspectral observations from IASI and CrIS, which are        et al., 2015), the ICOADS v 2.5.1 (Woodruff et al., 2011)
not assimilated in ERA-Interim, together with the grad-         and data collections from the NCEP. Figure 4 provides a
ual decline in the numbers assimilated in ERA-Interim,          detailed overview of the observation usage in ERA5 (and
as instruments and channels gradually fail. ERA5 uses           compared to ERA-Interim).
a revised cloud-detection scheme for HIRS (Krzeminski               Data selection rules for observations are predefined in
et al., 2009) which appears to remove more observa-             blacklists that cover the entire reanalysis period, and are
tions and this is why, initially, fewer radiance measure-       applied in the same way as in ERA-Interim (Dee et al.,
ments are used in ERA5. The initially smaller gain in           2011). Conventional observations are classified into five
forecast skill for ERA5 in Figure 1 seems to be unre-           types:
lated to this scheme, though, since ERA-Interim type
experiments with the revised scheme performed com-              •   SYNOP, consisting of measurements made near the sur-
parably to ERA-Interim itself. ERA-Interim also shows               face at land stations (surface pressure, relative humid-
a sharp decline in the number of surface pressure and               ity in daytime in 4D-Var and 2 m temperature, rela-
upper-air winds and temperatures following the tran-                tive humidity and snow depth in the land component)
sition by data providers to a BUFR format from 2013                 including airport weather reports (surface pressure),
onwards which the system cannot handle. In addition,                and on ships (surface pressure, wind components at
ERA5 makes use of several new and improved reprocessed              10 m);
datasets.                                                       •   DRIBU, comprising drifting and moored buoys (surface
                                                                    pressure, wind components at 10 m);
                                                                •   TEMP, which includes radiosondes and dropsondes
5.2        Reprocessed and new datasets                             (temperature, wind components, specific humidity);

Improvements in the characterisation, inter-calibration         •   PILOT balloon observations (wind components), and
and processing of conventional and satellite measure-               wind profilers (wind components), and
ments have enabled data providers to progressively refine       •   AIRCRAFT-based atmospheric observations (tempera-
the quality of historical observations, in terms of coverage        ture, wind components and specific humidity).
and accuracy. ERA5 has made use of several reprocessed
satellite datasets, which were acquired from a number of            In addition to those observations assimilated in
space agencies and institutes, as listed in Table 4. The        ERA-Interim, ERA5 assimilates the NCEP stage IV quan-
EU-funded precursor project, ERA-CLIM, provided AMVs            titative precipitation estimates produced over the USA
from Meteosat-8 and -9 and Metop-A AVHRR. Also shown            by combining precipitation estimates from the NEXRAD
in Table 4 are some new datasets not used in earlier            with gauge measurements. An overview of the method
ECMWF reanalyses. Details are provided in the following         used to assimilate this product is provided by Lopez (2011).
subsections.                                                    The usage of these measurements benefits from VarBC
```

<a id="pdf-page-16"></a>
## PDF page 16

```text
                                                                                                                              1477870x, 2020, 730, Downloaded from https://rmets.onlinelibrary.wiley.com/doi/10.1002/qj.3803, Wiley Online Library on [09/11/2026]. See the Terms and Conditions (https://onlinelibrary.wiley.com/terms-and-conditions) on Wiley Online Library for rules of use; OA articles are governed by the applicable Creative Commons License
2014                                                                                                        HERSBACH et al.




T A B L E 4 Reprocessed and
                                        Instrument / Satellite             Period covered         Agency
new(* ) satellite data assimilated in
ERA5                                    Atmospheric motion vectors
                                        Meteosat 1st Gen.(M-2 to -7)       1982–2000              EUMETSAT
                                        Meteosat 2nd Gen.(M-8,-9)          2004–2012              EUMETSAT
                                        GMS (-1,-3,-4,-5)                  1979, 1987–2003        JMA
                                        MTSAT-1R                           2005–2009              JMA
                                        GOES-9                             2003–2009              NOAA
                                        GOES GVAR (-8 to 13,-15)           1995–2013              CIMSS
                                        AVHRR (NOAA-7 to -18)              1981–2014              CIMSS
                                        AVHRR (MetOp-A)                    2007–2012              EUMETSAT

                                        Radiances
                                        DMSP SSMI (F-08 to -15)            1987–2008              EUMETSAT CM SAF
                                        Meteosat Second Gen. ASRs          2003–2012              EUMETAT
                                        IASI* (Metop-A,-B)                 2006–present           EUMETSAT
                                            *
                                        CrIS (S-NPP/ NOAA-20)              2012–present           NOAA
                                                *           *
                                        MWHS /MWHS-2 (FY-3B,-3C)           2012/2014–present      CMA
                                            *        *          *      *
                                        TMI /SSMIS /AMSR-2 /GMI            2005/2009/2012/2015-   NASA/DMSP/
                                                                           2015/(3)present        JAXA/NASA
                                        Ozone channels * (HIRS,            1979–present           NOAA, NASA,
                                        AIRS, IASI and CrIS)                                      EUMETSAT and NOAA

                                        Radio occultation
                                        Blackjack                          2001–2014              UCAR
                                        (GRACE-A, CHAMP, SAC-C)
                                        IGOR                               2006–2014              UCAR
                                        (TerraSAR-X, COSMIC-1 to -6)

                                        Scatterometer wind
                                        ASCAT* (MetOp-A,-B)                2007–2014              EUMETSAT
                                        Oceansat*                          2012–2014              ISRO

                                        Ozone retrievals
                                        GOME-2 (Metop-A,-B)                2007–2013              ESA/EUMETSAT
                                        GOME (ERS-2)                       1996–2002              ESA
                                        MIPAS (ENVISAT)                    2005–2012              ESA
                                        MLS (EOS-AURA)                     2004–2014              NASA
                                        OMI (EOS-AURA)                     2004–2015              NASA
                                        BUV (Nimbus-4)*                    1970–1977              NASA
                                        SBUV and SBUV-2 (Nimbus-7,         1978–2013              NOAA
                                        NOAA-9,-11,-14,-16,-17,-18,-19)
                                        SCHIAMACHY (ENVISAT)               2002–2012              ESA
                                        TOMS (NIMBUS-7, Earth Probe        1978–2006              NASA
                                        ADEOS-1)                           1996–1997              NASDA
```

<a id="pdf-page-17"></a>
## PDF page 17

```text
                                                                                                                                                   1477870x, 2020, 730, Downloaded from https://rmets.onlinelibrary.wiley.com/doi/10.1002/qj.3803, Wiley Online Library on [09/11/2026]. See the Terms and Conditions (https://onlinelibrary.wiley.com/terms-and-conditions) on Wiley Online Library for rules of use; OA articles are governed by the applicable Creative Commons License
HERSBACH et al.                                                                                                                             2015


                                                                                      TA B L E 4       Continued
 Instrument / Satellite          Period covered          Agency

 Scatterometer soil moisture
 AMI on ERS-1,-2                 1991–2006               TU Wien
 MetOp-A,-B ASCAT                2007–2014               EUMETSAT H SAF

 Altimeter wave height
 RA on ERS-1,-2                  1991–2003               ESA
                    *
 AltiKa on SARAL                 2014 onwards            CNES/ISRO
                        *
 SIRAL on CryoSat-2              2014 onwards            ESA
 Poseidon-2 on Jason-1           2001–2010               NASA / CNES
 RA-2 on Envisat                 2002–2012               ESA




F I G U R E 4 Conventional observations assimilated per day (2100 to 2100 UTC) in ERA5 during the period 1979–2018. Grey bars
indicate types of observation used in both ERA5 and in the reference system (ERA-Interim, from 1500 to 1500 UTC, until 2016; ECMWF
operations from 2100 to 2100 UTC thereafter; the transition is indicated by the vertical dashed line). Red bars indicate observations
assimilated in the reference system but not in ERA5, and green bars indicate observations that are used in ERA5, but not the reference
system. A pencil symbol preceding an observation type indicates that a prescribed bias correction is applied to at least one assimilated
variable (or and/or channel for satellite observations) provided by that observation type. Similarly, an anchor symbol indicates that at least
one variable or channel provided by the observation type is used to anchor the analysis, i.e., it is assimilated without applying a bias
correction. Details on anchored variables and channels as well as on prescribed bias corrections are given in the sections covering the
respective observations. The NCEP stage IV quantitative precipitation estimates observation type is indicated as radar/gauge composites



where all observations are grouped into one bias group                     minimum sea level pressure data contained in the ISPD
subject to a six-parameter bias model.                                     dataset. These are not used in the period from 1979.
   In order to better represent past extreme weather                           At cruise level (around 200 hPa), aircraft observations
events, the ERA5 segment prior to 1979 will benefit                        are on average biased warm by about 0.2 K, which had
from the assimilation of the tropical cyclone best-track                   affected temperature analyses in ERA-Interim when their
```

<a id="pdf-page-18"></a>
## PDF page 18

```text
                                                                                                                                           1477870x, 2020, 730, Downloaded from https://rmets.onlinelibrary.wiley.com/doi/10.1002/qj.3803, Wiley Online Library on [09/11/2026]. See the Terms and Conditions (https://onlinelibrary.wiley.com/terms-and-conditions) on Wiley Online Library for rules of use; OA articles are governed by the applicable Creative Commons License
2016                                                                                                                     HERSBACH et al.



numbers significantly increased around 1999 (Dee and                  T A B L E 5 Prescribed observation errors (K) for
                                                                      radiosonde temperature in ERA5 and ERA-Interim as a
Uppala, 2009). In ERA5 this has been alleviated by extend-
                                                                      function of height
ing VarBC to aircraft temperatures with one bias group per
type of aircraft. Only one predictor (a constant) is used,             Pressure (hPa)             ERA-Interim             ERA5
rather than three (also ascent and descent speed) in the               10                         1.47                    1.66
ECMWF operational system at the time since, during the
                                                                       20                         1.05                    1.34
preparations for ERA5, that implementation was discov-
ered to be flawed. This has since been corrected (Ingleby              30                         0.98                    1.28
et al., 2018) in Cy45r1 (5 June 2018).                                 70                         0.98                    1.28
     For surface pressure, bias estimates are updated by               100                        0.91                    1.09
VarBC as it was developed for the ERA-20C reanalysis
                                                                       150                        0.88                    0.70
(Poli et al., 2016), using one group per platform with one
predictor (a constant) and a background B𝛽 term that                   250                        0.81                    0.73
corresponds to a response time of 60 days. For these obser-            300                        0.70                    0.64
vations, VarBC is performed in the screening task, that                400                        0.63                    0.57
is, before the minimization in 4D-Var. This is achieved by
                                                                       500                        0.66                    0.61
solving Equation (4) for 𝜹𝜷 with 𝜹x = 0, which is then
decoupled into a set of low-dimensional linear equations,              700                        0.77                    0.70
one per bias group. For a one-parameter bias model, its                1000                       0.98                    0.89
solution is trivial. The reason for this choice is to avoid an        Note: At other heights, observation error is a linear
undesired (and understood) interaction with the applied               interpolation between the values at the listed pressures, while
Huber norm (Tavolato and Isaksen, 2015) which would                   it is constant from 10 hPa upwards. In the
                                                                      troposphere/stratosphere in ERA5, a higher/lower weight than
lead to a far too slow response.
                                                                      in ERA-Interim is assigned, with a crossover point at about
     In the ERA5 troposphere, about a 10% higher                      132 hPa.
weight is assigned to radiosonde temperatures than in
ERA-Interim (Tavolato and Isaksen, 2015). In the strato-
sphere the opposite is true, where prescribed observation        as brightness temperatures (as is the case for all radi-
errors were inflated by 20–30%. Details are provided in          ance observations), provide information on temperature
Table 5. At all heights the weight assigned to PILOT             throughout the troposphere and stratosphere. ATMS
and radiosonde wind was increased by 10%, while the              additionally provides humidity sounding capability. This
weight assigned to radiosonde humidity (assimilated              component of the observing system evolved consider-
below 100 hPa only) is unaltered. Regarding bias cor-            ably throughout the 1979–2019 period (Figure 5). For
rections for radiosonde temperature, an update of the            example in the mid-1990s, typically observations from
method of a pre-calculated RAOBCORE (Haimberger                  two microwave temperature sounding instruments were
et al., 2008) homogenization as in ERA-Interim is used,          assimilated. By early 2005 this had increased to four,
where estimates are now also based on comparison                 and by early 2019 observations from nine instruments
between neighbouring stations, rather than from depar-           (seven AMSU-A and two ATMS) were assimilated. This
ture statistics alone (RICH; Haimberger et al., 2012). An        improves the resilience of the system to discontinuities
additional solar-elevation-dependent correction is applied       resulting from outages of any single instrument, but also
as in ERA-Interim. From 1 January 2015 onwards, such             reduces analysis errors through the effect of averaging
estimates are not available and ERA5 instead follows the         independent errors in the observations, as well as through
bias-correction scheme in the operational medium-range           improved sampling in time through the analysis window.
forecast system.                                                 The radiances are bias corrected using VarBC (Auligné
                                                                 et al., 2007). The bias correction model for channels
                                                                 assimilated from these sensors employ a constant term, a
5.4       Microwave radiances                                    scan-angle-dependent correction (based on a third-order
                                                                 polynomial in scan-angle) and four airmass predictors,
5.4.1    Clear-sky assimilation                                  represented by the thickness of layers 1000–300 hPa,
of temperature sounder radiances                                 200–50 hPa, 50–5 hPa and 10–1 hPa. The exception here
                                                                 is AMSU-A channel 14 for which no bias correction is
Measurements from the microwave sounders MSU,                    applied, in order to anchor the temperature analysis in the
AMSU-A and ATMS (Bormann et al., 2012), assimilated              upper stratosphere.
```

<a id="pdf-page-19"></a>
## PDF page 19

```text
1477870x, 2020, 730, Downloaded from https://rmets.onlinelibrary.wiley.com/doi/10.1002/qj.3803, Wiley Online Library on [09/11/2026]. See the Terms and Conditions (https://onlinelibrary.wiley.com/terms-and-conditions) on Wiley Online Library for rules of use; OA articles are governed by the applicable Creative Commons License
   2017
                                                                                                                                                                                                                                                                                                        F I G U R E 5 Radiance observations assimilated in ERA5. The colour scheme is as for Figure 4. Additionally, blue bars indicate
                                                                                                                                                                                                                                                                                                        observations that are reprocessed relative to those assimilated in ERA-Interim, or for which the processing has changed significantly since
                                                                                                                                                                                                                                                                                                        ERA-Interim
   HERSBACH et al.
```

<a id="pdf-page-20"></a>
## PDF page 20

```text
                                                                                                                              1477870x, 2020, 730, Downloaded from https://rmets.onlinelibrary.wiley.com/doi/10.1002/qj.3803, Wiley Online Library on [09/11/2026]. See the Terms and Conditions (https://onlinelibrary.wiley.com/terms-and-conditions) on Wiley Online Library for rules of use; OA articles are governed by the applicable Creative Commons License
2018                                                                                                        HERSBACH et al.



   Similar bias models are used for the other radi-           and MetOp platforms (with the exception of NOAA-16 and
ance datasets described below in Sections 5.4.3, 5.5.1        NOAA-18) since the TIROS-N satellite.
and 5.5.2.                                                        The SSU instruments provide information on strato-
                                                              spheric temperatures, and have three channels with
                                                              peak sensitivities in the range 1–15 hPa. ERA5 assimi-
5.4.2    All-sky assimilation of humidity                     lates SSU observations from NOAA platforms during the
sounder radiances                                             period 1979–2006, and the treatment of SSU includes sev-
                                                              eral improvements since ERA-Interim (Section 4.5 and
Humidity information throughout the troposphere is            Kobayashi et al., 2009). SSU channel 3 is used to anchor
obtained from passive microwave observations, for most        the analysis. In contrast to ERA-Interim, it continued to
sensors using the all-sky approach (Geer et al., 2017).       be used as an anchor with the advent of AMSU-A observa-
Humidity sounding radiances from MHS instruments              tions in 1998.
on board NOAA-18 and -19 and the MetOp satellites
(Figure 5) are assimilated in all-sky conditions along with
the FY-3C humidity sounder MWHS-2 (Lawrence et al.,           5.5.2        Hyperspectral IR radiances
2018). However the MWHS-1 sensor on FY-3B (Chen
et al. 2014) and AMSU-B sensors on NOAA-16 and -17            Radiances, assimilated as brightness temperatures, have
were assimilated using clear-sky scenes only, as an all-sky   been assimilated from the hyperspectral IR instruments
configuration was not available in the Cy41r2 at the start    AIRS, IASI and CrIS. An overview is given in Figure 5.
of ERA5.                                                      AIRS radiances were assimilated from October 2002
                                                              (McNally et al., 2006) and by June 2019 radiances from two
                                                              CrIS instruments (S-NPP and NOAA-20; Eresmaa et al.,
5.4.3    All-sky assimilation of microwave                    2017) and two IASI instruments (Metop-A and -B; Collard
imager radiances                                              and McNally 2009) were also assimilated. The hyperspec-
                                                              tral IR sounders, measuring in the thermal IR region of the
Microwave imagers provide radiance observations which,        spectrum, provide information on temperature through-
over ice-free ocean surfaces, improve the analysis of         out the troposphere and lower-mid stratosphere and tropo-
lower-tropospheric humidity, cloud liquid water and           spheric humidity. Those channels that provide sufficient
ocean surface wind speed. An overview is given in             information are assimilated using a cloud-detection tech-
Figure 5. ERA5 assimilates EUMETSAT CM SAF SSM/I              nique based on McNally and Watts (2003). Observation
FCDRs (Fennig et al., 2017) during the period August          errors, including inter-channel correlations, have been
1987–December 2008. This aspect of the observing sys-         estimated using observation space diagnostics (Bormann
tem has grown considerably since the 1980s and radiances      et al., 2015).
from TMI and AMSR-E were used starting in 2005 and                Variational bias correction is applied to all assimilated
2009 (Geer et al., 2010), SSMI/S on F-17 starting in 2009,    channels with the exception of ozone-sensitive channels at
and AMSR2 and GMI in 2012 and 2015 (Kazumori et al.,          9.6 𝜇m for AIRS (channel 1088), CrIS (channel 626) and
2016; Geer et al., 2017). However, to avoid possible bias     IASI (channel 1585).
problems, usage has been limited through the blacklist to
a maximum of three imagers at any one time. In addi-
tion, the humidity sounding channels of SSMI/S have been      5.6       Geostationary radiances
assimilated, including those from the F-18 satellite, which
is not otherwise used.                                        An overview is given in Figure 5. Infrared radiances from
                                                              geostationary satellites are first assimilated in ERA5 in
                                                              May 2001 (Meteosat-7). Since that time radiances from the
5.5       Infrared sounder radiances                          US GOES series of satellites (specifically GOES-8 to -16),
                                                              covering America and neighbouring oceanic longitudes,
5.5.1       Multispectral IR radiances                        with sub-satellite longitudes of 135◦ W and 60–75◦ W, from
                                                              the Meteosat satellites (-5 to -11) covering much of Europe
The HIRS instruments are 20-channel infrared radiome-         and Africa at longitudes of 0◦ –10◦ E, and MTSAT-1R and
ters providing information on temperature throughout          -2 as well as Himawari-8 covering the Western Pacific,
the troposphere and lower-mid stratosphere and humid-         East Asia and Australia at 140◦ E have been assimilated.
ity information in the troposphere. An overview is given in   The IR imager instruments on board these satellites mea-
Figure 5. HIRS radiances have been used from all NOAA         sure radiances in the mid-IR water vapour band, in one
```

<a id="pdf-page-21"></a>
## PDF page 21

```text
                                                                                                                                 1477870x, 2020, 730, Downloaded from https://rmets.onlinelibrary.wiley.com/doi/10.1002/qj.3803, Wiley Online Library on [09/11/2026]. See the Terms and Conditions (https://onlinelibrary.wiley.com/terms-and-conditions) on Wiley Online Library for rules of use; OA articles are governed by the applicable Creative Commons License
HERSBACH et al.                                                                                                           2019



to three channels depending on instrument, and pro-               delay. The physical retrieval process is well known, so
vide information on tropospheric humidity. Details of the         they can be assimilated without bias correction. The latter
operational implementation of these radiances can be              means that GNSS-RO bending angles are anchor measure-
found in Köopken et al. (2003), Munro et al. (2004), Lupu         ments in the VarBC system, and therefore they constrain
and McNally (2012), Letertre-Danczak (2016) and Bur-              the bias corrections applied to the radiances. It has been
rows (2018). These observations have also been shown              shown that the consistency of lower/middle stratospheric
to improve analyses of wind fields through the abil-              temperatures amongst the global reanalyses has improved
ity of 4D-Var to extract dynamical information from the           since the assimilation of COSMIC GNSS-RO measure-
observed advection of water vapour features (Peubey and           ments in 2006 (Long et al., 2017).
McNally, 2009).                                                       The reprocessed COSMIC GNSS-RO dataset, provided
                                                                  by UCAR, incorporates improved filtering of the measured
                                                                  phase delays. The improvement was implemented in the
5.7        Atmospheric motion vectors                             near-real-time operational COSMIC RO dataset in Novem-
                                                                  ber 2009 and resulted in mean departure statistics more
AMVs are winds derived by tracking clouds or water                consistent with those of Metop-A GRAS. An overview is
vapour features in a sequence of images obtained from geo-        presented in Figure 6.
stationary satellites, or from pairs of images obtained from
polar orbiting satellites. AMVs therefore provide informa-
tion on vector winds throughout the troposphere. Heights          5.9    Scatterometer wind and soil
are assigned to the derived AMV winds using infrared win-         moisture
dow channel radiances. These observations are not bias
corrected.                                                        Backscatter (level 1B) from scatterometers provides infor-
    ERA5 assimilates winds throughout the period from             mation on near-surface vector wind over the global oceans
1979 to the present (Figure 6). AMVs from the GOES                and soil moisture over land. ERA5 is the first ECMWF
series of satellites, typically located at 135◦ W and 60–75◦ W,   reanalysis to include remotely sensed observations in a soil
cover the American continent from 1979. At 140◦ E the             moisture analysis. An overview of the usage of scatterom-
GMS/MTSAT/Himawari series of satellites, supplemented             eter data is presented in Figure 6.
by repositioned GOES satellites, provide near-continuous              In addition to ERS-1/-2 and QuikSCAT, ERA5 makes
coverage of the Western Pacific and East Asia since 1979.         use of wind information from the scatterometer on board
The Meteosat series of satellites, located at 0–10◦ E pro-        Oceansat-2 (2013), and the ASCAT scatterometers on
vide coverage over Europe, the Middle East and Africa             Metop-A/-B (2007–present), which were not used in
since 1982. The status of AMV assimilation at Cy41r2 is           ERA-Interim. To improve their usage for ocean vec-
summarised in (Salonen and Bormann, 2016).                        tor wind, the observation operator now acts on model
    ERA5 assimilates a number of reprocessed AMV                  equivalent-neutral wind at 10 m height rather than on
datasets (Table 4) from the three major providers and some        10 m wind itself (ERA-Interim). For ASCAT and ERS-2
new datasets (i.e., datasets which did not exist previously,      measurements from 22 August 2003 onwards, the rela-
e.g., recently generated polar winds from NOAA LEO                tion between wind and backscatter is provided by the
satellites operating in the early 1980s). In pre-production       CMOD5.n geophysical model function (Hersbach, 2010),
testing, significant benefit was obtained by assimilating         while for ERS-2 and (all) ERS-1 observations prior to that
reprocessed GOES observations (-8 to -13, covering the            date the (bias-corrected) CMOD4 model (Stoffelen and
period 1995–2013). Model background fits to low-level             Anderson, 1997) as also used in ERA-Interim, was used
winds (below 400 hPa) were improved by 10–30% relative            by mistake (however, acting on neutral wind). Although
to those obtained in experiments assimilating the original        departure statistics suggests that this had a limited effect
near-real-time operational datasets.                              on the surface-wind mean state, it likely had a negative
                                                                  impact on the usage of extreme scatterometer winds for
                                                                  that period.
5.8        GNSS-RO bending angles                                     Soil moisture information is only extracted from
                                                                  C-band, and not from Ku-band scatterometers, for which
The GNSS-RO bending angles provide high-quality tem-              the shorter wavelength penetrates less deeply into the sur-
perature information in the upper troposphere and low-            face. The usage of a reprocessed product from ERS-1 and
er/middle stratosphere. They complement the information           -2 brings the entire time series from 1992 to 2006 into con-
provided by satellite radiances, because they have good           sistency with the soil moisture products from MetOp-A/-B
vertical resolution. GNSS-RO measures an accurate time            ASCAT.
```

<a id="pdf-page-22"></a>
## PDF page 22

```text
                                                                                                                                1477870x, 2020, 730, Downloaded from https://rmets.onlinelibrary.wiley.com/doi/10.1002/qj.3803, Wiley Online Library on [09/11/2026]. See the Terms and Conditions (https://onlinelibrary.wiley.com/terms-and-conditions) on Wiley Online Library for rules of use; OA articles are governed by the applicable Creative Commons License
2020                                                                                                          HERSBACH et al.




FIGURE 6      Non-radiance satellite observations assimilated in ERA5. The colour scheme is as for Figure 5



    Reprocessed ASCAT observations from Metop-A                     5.10         Ozone
prior to 2014 (both wind and soil moisture) correct
inconsistencies in backscatter and brings observations              An overview is provided in Figure 7. All Level-2 ozone
into agreement with the operational data stream from                products assimilated in ERA5 except METOB-B GOME-2,
2014 onwards.                                                       METEOR-3 and ADEOS-1 TOMS have been improved
```

<a id="pdf-page-23"></a>
## PDF page 23

```text
                                                                                                                                    1477870x, 2020, 730, Downloaded from https://rmets.onlinelibrary.wiley.com/doi/10.1002/qj.3803, Wiley Online Library on [09/11/2026]. See the Terms and Conditions (https://onlinelibrary.wiley.com/terms-and-conditions) on Wiley Online Library for rules of use; OA articles are governed by the applicable Creative Commons License
HERSBACH et al.                                                                                                              2021




FIGURE 7          Ozone observations assimilated in ERA5. The colour scheme is as for Figure 5


through recent reprocessing efforts. Each reprocessed                      Ozone observations from SBUV are not assimilated
dataset is based on a single, temporally consistent retrieval          in the EDA prior to 2000. Their initial usage in this
algorithm used throughout the period of availability.                  component had been shown to lead to an unexplained
Reprocessed BUV/SBUV/SBUV-2 datasets (version 8.6;                     high ensemble spread over the polar night, which largely
McPeters et al., 2013), from NOAA/NASA, offer an                       reduced the weight assigned to the model first guess, and
increased number of levels in the vertical relative to ear-            led to anomalously high values of (total column) ozone
lier data releases, as well as improved consistency over               (Hersbach et al., 2018).
the period 1970–2013 while near-real-time observations
were used afterwards. Total column ozone observations
from Nimbus-7, and Earth Probe TOMS (v8.0) were used                   5.11         Altimeter wave height
in conjuction with an earlier version for METEOR-3
and ADEOS-1 TOMS observations. The reprocessed limb                    Altimeter measurements provide information on sig-
ozone profiles from MLS (v3) were assimilated until                    nificant wave height over the ocean. Observations have
December 2014 when the assimilation was switched to the                been used since the advent of ERS-1 in 1991 (Figure 6).
near-real-time product.                                                Observations from SARAL/AltiKa, CryoSat-2 and Jason-2
    For European instruments, several algorithms and                   are based on the operational stream, while those from
datasets were available at the start of ERA5. Initiatives              ERS-1/-2, Jason-1 and Envisat are based on repro-
such as the European Space Agency–Climate Change                       cessed products. Altimeter observations are subject
Initiative (ESA-CCI) were instrumental in providing                    to prescribed bias corrections such that wave height
long-term data records with improved inter-satellite                   estimates emerge unbiased with respect to the ERA5
consistency and uncertainty characterisation. Dedicated                model, rather than with respect to independent in situ
round-robin assimilation experiments were performed for                measurements. These wave-height-dependent tables
datasets for which multiple algorithms were available (i.e.,           were based on a comparison with ocean waves from
OMI, SCIAMACHY, MIPAS, GOME, and GOME-2) aim-                          ERA5-type test runs without using altimeter data. The
ing at identifying the best candidates for ERA5. Detailed              test period (January to May 2003) focused on Envisat
assessment studies were also performed to evaluate pos-                data, while results for other altimeters were determined
sible synergies from using ozone products derived from                 by inter-calibration of overlaps between the various
instruments with different characteristics (Dragani, 2016).            instruments.
    Additional information on ozone in ERA5 is pro-
vided by ozone-sensitive channels of the nadir-viewing
infrared sounders (HIRS, AIRS, IASI and CrIS; Dragani                 6   OBSERVATION-BASED
and McNally 2013). ERA5 uses the available operational                GRIDDED FORCINGS
NWP datasets for these sensors.                                       AND BOUNDARY CO NDITIONS
    Total column ozone observations are subject to VarBC
(Dragani, 2009). The two-parameter bias model corrects                 Besides information from sub-daily observations, the IFS
for a global bias and temporal-spatial systematic biases               relies on climatological information, such as those which
that vary with solar elevation angle. Observations of partial          influence forcing from the radiation scheme and the pre-
ozone layers from nadir- and limb-viewing instruments are              scription of SST and sea ice over the global oceans. For
not bias corrected and act as anchors.                                 ERA5 a special effort was made to include state-of-the-art
```

<a id="pdf-page-24"></a>
## PDF page 24

```text
                                                                                                                                          1477870x, 2020, 730, Downloaded from https://rmets.onlinelibrary.wiley.com/doi/10.1002/qj.3803, Wiley Online Library on [09/11/2026]. See the Terms and Conditions (https://onlinelibrary.wiley.com/terms-and-conditions) on Wiley Online Library for rules of use; OA articles are governed by the applicable Creative Commons License
2022                                                                                                                    HERSBACH et al.


       TA B L E 6     Global mean energy budgets (W ⋅ m−2 ) according to Trenberth et al., (2009), ERA-Interim and the ensemble
       mean of ERA-20CM, averaged from March 2000 to May 2004 for Trenberth et al., (2009), and from 1989 to 2008 for ERA5,
       ERA-Interim (both based on the first 12-hr forecasts) and ERA-20CM

        Model                                     Trenberth et al. (2009)       ERA-20CM          ERA-Interim          ERA5
        Incoming solar radiation (TSI∕4)          341.3                         340.4             344.2                340.4
        Net absorbed solar radiation (ASR)        239.4                         240.9             244.3                242.7
        Outgoing long-wave radiation (OLR)        238.5                         240.6             245.5                242.2
        TOA net radiation in (RT )                0.9                           0.3               −1.2                 0.4
        Net energy absorbed by surface (FS )      0.9                           1.9               6.9                  6.1
        Atmosphere net (TEI = RT − FS )           0.0                           −1.6              −8.1                 −5.6



datasets that describe well the low-frequency variability of          systematically adds energy, which is then deposited into
the climate system. A large part of this work was prepared            the surface during the connecting short forecasts, which
during the ERA-CLIM project.                                          emerges as the diagnosed loss (Mayer and Haimberger,
                                                                      2012). The loss of −1.6 W ⋅ m−2 for ERA-20CM results from
                                                                      an unknown error in the calculation of the post-processed
6.1        CMIP5 radiation forcing terms                              2D fields for energy budgets within the IFS, since for these
                                                                      model-only runs the energy in the atmosphere should rise
The provision of the total solar irradiance (TSI) is                  by only about 0.01 W ⋅ m−2 (associated with global warm-
very important, as well as the provision of fields of                 ing). Although the magnitude of this deficit varies with
aerosols, greenhouse gases and ozone. A reanalysis span-              model cycle, this would suggest that the actual energy
ning several decades requires that such fields follow the             imbalance in ERA5 is in the order of 4 W ⋅ m−2 .
observed 20th and 21st century evolution. Within the                      A more detailed picture is presented in Figure 8, which
ERA-CLIM project, state-of-the-art standardized sets of               shows the evolution from 1979. Figure 8a shows that
such long-term forcing fields from the WCRP initiative                the response from the El Chichón and Pinatubo erup-
CMIP5 were implemented as options in the IFS. They were               tions is clearly captured by ERA5 and ERA-20CM, but
first tested in an ensemble of century-long model inte-               missed by ERA-Interim. Responses from El Niño events
grations (ERA-20CM). These modifications are shared in                are captured by all. At the TOA there is no obvious and
ERA5. Details may be found in (Hersbach et al., 2015). This           significant long-term change. This is in sharp contrast
is an improvement on ERA-Interim, which, for example,                 to the surface (Figure 8b), and the resulting net loss in
omitted the occurrence of stratospheric sulphate due to               energy (Figure 8c) is worse when going further back in
major volcanic eruptions.                                             time. This could be the result of larger systematic incre-
    The average effect of these forcings on global radiation          ments. Around 2010, ERA5 for a brief time almost reaches
budgets averaged from 1989 to 2008 is displayed in Table 6            the ‘energy-neutral’ state of ERA-20CM. A detailed study
where, as in Berrisford et al. (2011), values are compared            on the origins and evolution of sinks (and sources) is
with Trenberth et al. (2009). From this it directly emerges           required. For ERA-20C and CERA-20C the Total Energy
that the lower value of TSI for ERA5 (based on rescaling              Input (TEI) is remarkably good and comparable to that for
to match the Total Irradiance Monitor instrument (Lean                ERA-20CM.
et al., 2005), first used at ECMWF in the Seasonal System 4
implementation (Molteni et al., 2011)) compares consid-
erably better with the estimates from Trenberth et al.                6.2        Sea-surface boundary conditions
(2009) than ERA-Interim does, which by mistake used
values which were too high. The net energy input at the               In ERA5, conditions for SST and SIC are provided by exist-
TOA, which results in a net global warming, agrees within             ing level-4 (i.e., gap-less) gridded datasets. ERA-Interim
known uncertainties (Allan et al., 2014; Trenberth et al.,            had used partly what was used in ERA-40 (Fiorino,
2014); this is in contrast to ERA-Interim which has the               2004) and subsequently what was used in the operational
wrong sign. However, as for ERA-Interim, the net energy               medium-range forecasting system at the time. Details may
absorbed by the surface is far too large. This leads to a net         be found in table 1 of Dee et al. (2011). For ERA5 a careful
energy loss of the atmosphere of about 5.6 W ⋅ m−2 (8.1 W ⋅           selection procedure was conducted (Hirahara et al., 2016).
m−2 for ERA-Interim). Apparently the assimilation system
```

<a id="pdf-page-25"></a>
## PDF page 25

```text
                                                                                                                                              1477870x, 2020, 730, Downloaded from https://rmets.onlinelibrary.wiley.com/doi/10.1002/qj.3803, Wiley Online Library on [09/11/2026]. See the Terms and Conditions (https://onlinelibrary.wiley.com/terms-and-conditions) on Wiley Online Library for rules of use; OA articles are governed by the applicable Creative Commons License
HERSBACH et al.                                                                                                                        2023



  (a) Anomaly of TOA Net in (Rt) Energy Flux (W/m^2), ERA-20CM, ERA-Interim, ERA5                         F I G U R E 8 Evolution of
 2                                                                                                  2
                                                                                                          one-year moving average of
 1                                                                                                  1
                                                                                                          energy budgets in ERA5 (red),
 0                                                                                                  0

 -1                                                                                                 -1
                                                                                                          ERA-Interim (blue) and
 -2                                                                                                 -2    ERA-20CM (gold), for (a) the
 -3                                                                                                 -3    TOA Net-in radiation (relative to
 -4                                                                                                 -4    1989–2008), (b) Net Absorbed
 1980       1985         1990        1995        2000         2005        2010        2015
                                                                                                          Surface radiation (relative to
  (b) Anomaly of Net Absorbed by Surface (Fs) Energy Flux (W/m^2), ERA-20CM, ERA-Interim, ERA5            1989-2008) and for (c) the
 4                                                                                                  4
                                                                                                          Atmosphere Net flux. The latter
 2                                                                                                  2
                                                                                                          includes ERA-20C (black) and
 0                                                                                                  0     CERA-20C (green). The vertical
 -2                                                                                                 -2    ochre dashed lines indicate the
 -4                                                                                                 -4    eruption dates of El Chichón
 1980       1985         1990        1995        2000         2005        2010        2015                and Pinatubo
  (c) Atmosphere Net In (TEI) Energy Flux (W/m^2), ERA-20CM, ERA-20C, CERA-20C, ERA-Interim, ERA5
 0                                                                                                  0
 -2                                                                                                 -2
 -4                                                                                                 -4
 -6                                                                                                 -6
 -8                                                                                                 -8
-10                                                                                                 -10
-12                                                                                                 -12

 1980       1985         1990        1995        2000         2005        2010        2015




The goal was to compile a dataset from 1950 onwards                     to the stricter analysis cut-off time, only the product from
that is                                                                 the previous day is available. The long-term evolution of
                                                                        SST and SIC as used in the ERA5 HRES is displayed in
(a) as accurate as possible at each moment in time,                     Figure 9. The global-mean SST shows the impact of global
(b) has quality suitable for climate applications, for                  warming from the mid-1970s, as well as the influence from
    example exhibiting no noticeable breaks at transitions              El Niño events and major volcanic eruptions. Arctic sea
    between datasets, and                                               ice shows a general decline over time, especially during
(c) is able to provide timely data for the ERA5 continua-               summer.
    tion close to real time.                                                Compared to ERA-Interim, ERA5 uses enhanced qual-
                                                                        ity control to deal with spurious coastal sea ice in the
    For SST various flavours of the Met Office Hadley                   Northern Hemisphere. The limit of clearing ice when SST
Centre HadISST2 product (J.J. Kennedy, 2016, personal                   exceeds 1 ◦ C (ERA-Interim) was raised to 3 ◦ C. It is very
communication) were considered (as developed within                     effective and not overactive. For the modern period, where
the ERA-CLIM project and used in the ERA-20CM,                          OSTIA is used, this check is not required. Unfortunately
ERA-20C and CERA-20C centennial products), as well as                   this enhanced check was only introduced quite late in the
the Climate Change Initiative (ESA CCI) SST v1.1 (Mer-                  production, to counteract the lack of any quality control in
chant et al., 2014), to be combined with the Met Office                 the initial part of the production, which appeared to give
OSTIA product (Donlon et al., 2012) used in the ECMWF                   rise to spurious ice over the Gulf of Finland and several
medium-range forecasting system since 2007. For SIC the                 other locations during each summer prior to 2008. For the
EUMETSAT OSI SAF reanalysis product (v409a; Eastwood                    HRES final production, this was resolved through repair
et al., 2014) and various flavours of the HadISST2 sea ice              runs as indicated in Table 3. For the EDA no repair runs
product (Titchner and Rayner, 2014) were considered, to                 were conducted. As a result the EDA does contain spurious
be combined with the operational OSI SAF product that is                ice during summer months in the periods from January
also part of the OSTIA product.                                         1979 to June 1981, April 1986 to September 1988, August
    As a result of this study, the choices for ERA5 are dis-            1993 to August 1995, and from January 2000 to August
played in Table 7. As mentioned in Section 2.4, the SST and             2007 (the end of usage of the OSI SAF sea ice product).
SIC for the ERA5 EDA follow a perturbation method as                    The effect on the ERA5 ensemble spread is found to be rel-
described in Hirahara et al. (2016). ERA5 uses the OSTIA                atively minor. An example is provided in Figure 10 which
product at the appropriate validity date. This is in contrast           confirms (a) a good-quality ice product for the HRES, (b) a
to the ECMWF operational forecasting system, where, due                 degraded estimate for the EDA, but (c) with a mild effect on
```

<a id="pdf-page-26"></a>
## PDF page 26

```text
                                                                                                                                                                  1477870x, 2020, 730, Downloaded from https://rmets.onlinelibrary.wiley.com/doi/10.1002/qj.3803, Wiley Online Library on [09/11/2026]. See the Terms and Conditions (https://onlinelibrary.wiley.com/terms-and-conditions) on Wiley Online Library for rules of use; OA articles are governed by the applicable Creative Commons License
2024                                                                                                                                          HERSBACH et al.




           TA B L E 7        SST and SIC products as used in ERA5

               Time period                            Sea Surface Temperature                   Sea Ice Concentration             Grid (deg)
               January 1949–December 1960             HadISST2.1.0.0 (monthly)                  HadISST2.0.0.0                    0.25 x 0.25
               January 1961–December 1978             HadISST2.1.1.0 (pentad)                   HadISST2.0.0.0                    0.25 x 0.25
               January 1979–August 2007               HadISST2.1.1.0 (pentad)                   OSI SAF (409a)                    0.25 x 0.25
               September 2007 onwards                 OSTIA                                     OSI SAF oper                      0.05 x 0.05

           Note: All products are daily, although ‘pentad’ is based on 5-daily and ‘monthly’ (and all HadISST2 ice datasets) on one-monthly
           analysis windows. HadISST2 sea ice is gridded on 0.25 ◦ , although the native resolution is 1◦ . The OSI SAF (409a) 10 km polar
           stereographic grid is regridded in-house to facilitate its usage. OSTIA is used for the correct date (see text for details).




                                               (a) ERA5 Sea Surface Temperature (Celsius), GLOBE           (monthly, yearly, moving average)
                                        18.8                                                                                                               18.8
                                        18.6                                                                                                               18.6
                                        18.4                                                                                                               18.4
                                        18.2                                                                                                               18.2
                                          18                                                                                                               18
                                        17.8                                                                                                               17.8
FIGURE 9            Time series of      17.6                                                                                                               17.6
(a) global sea surface                  17.4                                                                                                               17.4
                                          1950     1955     1960   1965   1970     1975    1980     1985   1990   1995   2000     2005   2010    2015
temperature (◦ C) and (b) Arctic
sea ice cover (percent) as used in             (b) ERA5 Sea Ice Cover (percent), 60N-90N          (monthly, yearly, moving average)
                                          80                                                                                                               80
the ERA5 HRES assimilation for
                                          70                                                                                                               70
data that have been released at           60                                                                                                               60
the time of writing (from 1979            50                                                                                                               50
                                          40                                                                                                               40
onwards), and produced but not
                                          30                                                                                                               30
yet released (1950–1978), for             20                                                                                                               20
monthly (blue) and yearly (red)           10                                                                                                               10
                                          1950     1955     1960   1965   1970     1975    1980     1985   1990   1995   2000     2005   2010    2015
running-mean averages




 (a) ERA5 HRES                                        (b) ERA5 EDA control                                   (c) Spread in 2m temperature




          10         20         30         50          70          80         90          100               0     0.25   0.5    0.75     1    1.25   1.5   2


F I G U R E 10 Sea ice cover (percent) on 27 July 2006 from (a) ERA5 HRES, (b) the ERA5 EDA control and (c) the daily-mean ensemble
spread of 2 m temperature (K)
```

<a id="pdf-page-27"></a>
## PDF page 27

```text
                                                                                                                                                      1477870x, 2020, 730, Downloaded from https://rmets.onlinelibrary.wiley.com/doi/10.1002/qj.3803, Wiley Online Library on [09/11/2026]. See the Terms and Conditions (https://onlinelibrary.wiley.com/terms-and-conditions) on Wiley Online Library for rules of use; OA articles are governed by the applicable Creative Commons License
HERSBACH et al.                                                                                                                                2025



             (a) 1980                                                           (b) 2017
         1                                                                  1
                                                                    2                -20                                                 2
         2                                                                  2                                                     -20
                  -20                                        -20                                      -20            -20
                                 -20            -20                 1.5                                                                  1.5
         5         -40                                       -40            5        -40                                          -40
                                                -40                 1                                               -40                  1
        10                       -40                                       10                         -40
                                                                    0.8                                                                  0.8
        20                                                   -60           20                                                     -60
                                                                    0.6                               -60                                0.6
        50                             -60                                 50
                         -60                                        0.4                                                                  0.4
       100                         -80                                    100
                                        -60                         0.3                                            -6 0                  0.3
       200                                                                200
                                       -40                                                                  -40
                         -40           -20           -40            0.2                    -40              -20           -40            0.2
       500               -20            0            -20                  500              -20               0            -20
                          0 20                                      0.1                     0                                            0.1
      1000                                                                1000                   20
        90°N      60°N    30°N     0°N        30°S    60°S   90°S           90°N    60°N    30°N       0°N        30°S     60°S   90°S

F I G U R E 11 Zonal-mean cross-section on a logarithmic pressure scale (hPa) of ERA5 control (contours) and ensemble spread (colour
shading) of temperature (◦ C) averaged over (a) 1980 and (b) 2017. The top of the black areas at the bottom mark the zonally and yearly
averaged surface pressure (hPa)



the ensemble spread for 2 m temperature. The large spread                     For this reason the ensemble spread should mainly be
south of Novaya Zemlya appears for a number of days in                    used as a guide for the quality of representing the cor-
July 2006 and indicates a particular sensitive location for               rect synoptic situation at a given time, rather than for
that month.                                                               long-term and/or large-scale averages, such as the global
    ERA5 does not impose the 100% ice concentration                       mean 2 m temperature. For such quantities any systematic
north of 82.5◦ N as was applied to ERA-Interim between                    errors in the ERA5 mean state may become significant and
January 1989 and February 2009 (Figure 10c), which was                    are not represented by the ensemble.
particularly poor in September 2007 when sea ice retreated                    The magnitude of the ensemble spread is closely
beyond that perimeter. In addition, in ERA5 the mini-                     related to the quality of the observing system. An example
mum non-zero sea ice fraction was lowered from 20%                        is provided by Figure 11, which shows cross-sections of
(ERA-Interim) to 15%, since the latter coincides with the                 the one-yearly and zonally averaged (synoptic) ensemble
usual threshold for defining ice edge.                                    spread in temperature for (a) 1980 and (b) 2017. The year
                                                                          1980 falls in the early-satellite era with upper-air sen-
                                                                          sitive data predominantly from the TOVS satellites and
7    DATA ASSIMILATION                                                    radiosondes. This explains why ensemble spread is the
DI AG N O ST I CS                                                         lowest over the Northern Hemisphere troposphere and
                                                                          lower stratosphere where radiosondes are mostly avail-
7.1    Evolution of the ERA5 uncertainty                                  able. The spread in the tropical upper stratosphere is quite
estimate                                                                  large. In 2017 the observing system is much more compre-
                                                                          hensive; about 30 times more observations are assimilated.
The ERA5 EDA spread among the ten ensemble mem-                           As a result ensemble spread has tightened up almost every-
bers can be interpreted as a measure for the uncertainty                  where.
in the HRES estimates. It mainly samples random errors,                       The 40-year evolution of monthly and globally aver-
although perturbations in the HadISST2.2 SST dataset                      aged spread is displayed in Figure 12. The reduction over
do contain long time correlations. The perturbed model                    time of temperature (Figure 12a) at 3 hPa is quite large.
tendencies can also lead to small systematic differences                  Major improvements seem to coincide with the advent of
in model climate for perturbed members with respect                       ATOVS data in 1998, and increasing numbers of GNSS-RO
to the unperturbed control. However, systematic differ-                   data in 2006. At other heights improvement of temperature
ences between perturbed members are small. For example,                   estimates is more gradual. In the troposphere, ensemble
in 2018 the mean difference (globally) between the nine                   spread is smallest in the mid to upper part and max-
ensemble members and the control member, for the vari-                    imal at around 850 hPa. For zonal wind (Figure 12b),
ables temperature, relative humidity and u-component of                   improvement over time is also largest for the upper part
wind at the 500 hPa level were 0.006 K, 0.3% and 0.4 cm⋅s−1               of the stratosphere, with the most radical changes marked
respectively. Values of a similar magnitude were found for                around 1998 and 2006 as well. Spread is lowest near to the
1980.                                                                     surface.
```

<a id="pdf-page-28"></a>
## PDF page 28

```text
                                                                                                                                               1477870x, 2020, 730, Downloaded from https://rmets.onlinelibrary.wiley.com/doi/10.1002/qj.3803, Wiley Online Library on [09/11/2026]. See the Terms and Conditions (https://onlinelibrary.wiley.com/terms-and-conditions) on Wiley Online Library for rules of use; OA articles are governed by the applicable Creative Commons License
2026                                                                                                                         HERSBACH et al.



(a)                                                                     (b)




(c)                                                                     (d)




F I G U R E 12 Time series of monthly and globally averaged ERA5 ensemble spread from 1979 to 2018 at indicated pressure levels for
(a) temperature (K), (b) zonal wind (m⋅s−1 ), (c) ozone (partial pressure in mPa) and (d) specific humidity (in percent of the 1981 to 2010
mean value at the pressure level in question). For (c), ozone estimates from ERA5.1 (dotted lines) have been included for 50 and 300 hPa



    Ozone (Figure 12c) shows two enhanced periods for                    7.2         Fit to observations
spread at 50 hPa which start at the consolidation seams
of January 2000 and January 2010. This inflation is not                  The increasing confidence of ERA5 HRES estimates over
related to differences in data usage. Instead, these are the             time, as apparent from the EDA ensemble spread, can be
result of a configuration change of the EDA configuration                verified by a comparison with observations. An example
in March 2017, as explained in Section 2.4. These segments               is provided in Figure 13 for ERA5 analysis ocean wave
originate from the production streams that had been pro-                 height versus independent buoy observations. Compared
duced prior to that date. For the extension ERA5.1 (also                 to ERA-Interim, the scatter index (normalized standard
displayed in Figure 12c) this increase is not observed.                  deviation) is in addition much lower (i.e., improved),
    The spikes in spread at 3 hPa in 1995 and 1997 are                   where both are verified against the same dataset. One can
related to anomalously high values of ozone in the polar                 also infer such evolution from the statistics of departures
night at those heights and were created by erroneous anal-               (defined in Equations (1) and (2)) that are readily avail-
ysis increments. These stem from the same mechanism as                   able from the assimilation system. Analysis departures are
described in Hersbach et al. (2018), although in a much                  not useful here, since these express the extent to which
milder form, and hardly affect estimates of total column                 the analysis has drawn to the observations, rather than
ozone. Somewhat surprisingly, the spread for tropospheric                providing an independent assessment of performance.
ozone increases over time.                                               As an alternative, first-guess departures are much more
    For tropospheric humidity (Figure 12d) the spread                    informative, since these represent the comparison with
decreases over time, with a sharp drop in late 1987 at                   observations just prior to their assimilation. Therefore
850 hPa coinciding with the start of microwave imager                    these are more (but not totally) independent. The 40-year
assimilation with the first SSM/I. Relative spread is lowest             evolution of the standard deviation of such first-guess
near the surface.                                                        departures is displayed in Figure 14 by red curves for
```

<a id="pdf-page-29"></a>
## PDF page 29

```text
                                                                                                                                                1477870x, 2020, 730, Downloaded from https://rmets.onlinelibrary.wiley.com/doi/10.1002/qj.3803, Wiley Online Library on [09/11/2026]. See the Terms and Conditions (https://onlinelibrary.wiley.com/terms-and-conditions) on Wiley Online Library for rules of use; OA articles are governed by the applicable Creative Commons License
HERSBACH et al.                                                                                                                          2027



                                                                                                       F I G U R E 13 Scatter index (%,
                                                                                                       lower is better) with respect to
                                                                                                       independent buoy wave height
                                                                                                       observations for ERA-Interim (blue)
                                                                                                       and ERA5 (red) analyses




F I G U R E 14 30-day mean (weak colours) of the standard deviation of first-guess departures and 360-day mean (strong colours), for
used data in ERA-Interim (blue) and ERA5 (red) for (a) upper-air temperature from radiosondes (from top to bottom in the panel) within
±25 hPa of 50, 850 and 400 hPa; (b) upper-air zonal wind from radiosondes, dropsondes and PILOTs; (c) upper-air humidity from radiosondes
and dropsondes; (d) surface pressure from SYNOP, buoys, ships and METAR; (e) 10 m zonal wind over sea from various in-situ sources; and
(f) 2 m relative humidity from SYNOP. The statistics for (b, c) are number-weighted averages of the standard deviation over pressure bands of
50 hPa throughout the vertical, without making corrections for any pressure-dependent biases. The vertical black line marks the start date of
the usage of BUFR TEMP data in ERA5 from 1 January 2015 (Figure 4)


upper-air data from assimilated radiosonde, PILOT and                    statistics for upper-air temperature once data from BUFR
dropsonde data (a–c) and for near-surface observations                   radiosondes are assimilated from 1 January 2015. This is
from SYNOP, buoys, ships and METAR data (d–f). The fits                  partly explained in Ingleby et al. (2016). Where previously
do improve considerably over time. However, it should be                 observations were more commonly used near significant
realized that these statistics measure the joint (random)                levels which are typically more difficult to represent, the
error between the reanalysis short forecast and observa-                 BUFR radiosonde data sample the vertical more densely
tions, and the latter, generally, also improve over time.                and homogeneously (figure SB1 of that paper). Figure S4
In addition, changes in sampling can also have an effect.                here shows the degree to which the spread (expressed as
A clear example is the apparent massive improvement in                   a standard deviation) in the ERA5 first-guess departures,
```

<a id="pdf-page-30"></a>
## PDF page 30

```text
                                                                                                                                        1477870x, 2020, 730, Downloaded from https://rmets.onlinelibrary.wiley.com/doi/10.1002/qj.3803, Wiley Online Library on [09/11/2026]. See the Terms and Conditions (https://onlinelibrary.wiley.com/terms-and-conditions) on Wiley Online Library for rules of use; OA articles are governed by the applicable Creative Commons License
2028                                                                                                                  HERSBACH et al.



for radiosonde temperatures at 500 hPa, is consistent with              Global-mean ob-bg for 60-40hPa radiosonde temperatures (K)

the spread in the EDA and the assumed observation                0.6                                        ERA5
errors.                                                                              ERA-Interim
                                                                 0.4
     For ERA-Interim, corresponding fits are displayed by
the blue curves in Figure 14. Note that the comparison           0.2
between ERA5 and ERA-Interim is not pure, since the                                                     ERA5.1
                                                                  0
verification sets (the used datasets) differ, as well as their
                                                                       1980   1985   1990    1995    2000     2005   2010   2015
bias adjustments. However, for the report types considered
here, the differences are reasonably small prior to January      F I G U R E 15 Monthly average observation–background
2015 (when ERA5 starts using BUFR data). For ERA5 the            differences from 1979 onwards for all assimilated bias-adjusted
fit to observations is better over the entire troposphere,       radiosonde temperature data (K) between 40 and 60 hPa, for
in particular for the near-surface parameters. The strato-       ERA-Interim, ERA5 (based on 1979-Bcli before 2000 and 41r2-Bcli
sphere is an exception, where the fit for ERA5 is actually       afterwards) and ERA5.1 (using 1979-Bcli from 2000–2006)
worse for temperature (Figure 14a) and wind (not shown).
The transition point is around 100 hPa. One reason for this
is that, despite 10 years of model development, Cy41r2               An example of a misfit that is related to the reanal-
exhibits a larger lower stratosphere cold bias. Therefore,       ysis product, rather than to the ingested observations, is
the analysis system is required to apply larger increments.      displayed in Figure 15. This shows the mean bias-adjusted
In addition, in Cy41r2, approximately 20–30% lower               departures of radiosonde data from the ERA5 (red) and
weight (Table 5) is given to radiosonde stratospheric tem-       ERA-Interim (blue) background forecasts, averaged over
peratures, so the larger misfit is weighted less. Thirdly, and   all assimilated radiosonde data from 40 to 60 hPa. Depar-
this applies from 2000, the smaller correlation lengths in B     tures for ERA5 suffer from a large jump at the transition
are less able to spread the initially sparse information hori-   point at January 2000 (Table 3). As mentioned above, this
zontally. This may have prevented part of the reduction for      is the result of the usage of 41r2-Bcli which is less able
temperature at 50 hPa around 2006 (when large amounts            to correct the model lower-stratospheric cold bias. The
of GNSS-RO data become available) to occur earlier.              resulting (cold) model background leads to more positive
     The improvement over time is in line with the evolu-        observation minus background departures. The ERA5 fit
tion of the skill of re-forecasts, as displayed in Figure 1.     to the radiosonde data considerably improves in 2006 once
                                                                 substantially more GNSS-RO data are assimilated. As
                                                                 mentioned in Section 3, the stream that was consolidated
7.3       Mean observation departures                            prior to January 2000 has been extended up to the end of
                                                                 2006 (as ERA5.1). It continues the usage of 1979-Bcli and
In general the time evolution of departure statistics pro-       the positive effect on departure statistics (brown curve
vide a sensitive health check for the ingested observations.     in Figure 15) is striking, providing a more-or-less seam-
Spikes in either their mean, standard deviation or bias          less transition when the GNSS-RO counts considerably
estimates typically indicate data problems. Alternatively,       increase.
these can also relate to problems in the analysis products           The upward spike in the ERA-Interim radiosonde fit
themselves. For this reason such departure statistics are        in mid-1979 is due to a slow adaptation to a change in cal-
closely monitored in the ERA5 production streams. The            ibration of the MSU radiances from TIROS-N. This is an
amount of statistics is immense (several thousands): one         example where one type of observation has had an adverse
time series per satellite channel, and a range of heights for    effect on the reanalysis product which then emerges in the
upper-air data, each stratified with respect to the globe,       departure statistic of another type of observation. Guided
and sub-areas. A comparison with similar statistics from a       by the departure-based monitoring, the radiance bias cor-
reference (ERA-40 prior to 1979, ERA-Interim, and for the        rection was adjusted for ERA5 to account for this special
more recent period, the ECMWF operational NWP assim-             case. The positive departures seen for ERA-Interim, which
ilation system), is made as well. Identified problems are        are related to a partial response to the Pinatubo eruption
investigated. When a simple solution is available (typically     in 1991, are not evident in ERA5.
a temporal blacklisting, or re-initialized bias estimates;
Hersbach et al., 2018), the production suite in question is
rewound to a date prior to the event (typically a month or       7.4          Analysis increments
two). This procedure has been applied several times during
the production, and contributes to the quality assurance of      After observation bias adjustments, the assimilation sys-
the final product.                                               tem implicitly assumes unbiased error characteristics. As
```

<a id="pdf-page-31"></a>
## PDF page 31

```text
                                                                                                                                               1477870x, 2020, 730, Downloaded from https://rmets.onlinelibrary.wiley.com/doi/10.1002/qj.3803, Wiley Online Library on [09/11/2026]. See the Terms and Conditions (https://onlinelibrary.wiley.com/terms-and-conditions) on Wiley Online Library for rules of use; OA articles are governed by the applicable Creative Commons License
HERSBACH et al.                                                                                                                         2029



      (a)                                                                   (b)




      (c)                                                                   (d)




F I G U R E 16 Profiles of monthly and globally averaged increments between ERA5 analyses and first-guess fields at 0000 and 1200 UTC
for (a) temperature (K), (b) zonal wind (m⋅s−1 ) (c) ozone (partial pressure) and (d) specific humidity (percent), on a logarithmic pressure
scale from 1,000 to 100 hPa, and (a–c) on an additional scale from 100 to 1 hPa



such, long-term averages of analysis increments 𝜹x from                 observations in September 1998 is smaller than it was for
the minimum of Equation (4) should be small. Systematic                 ERA-Interim. The reason for this is that ERA5 continues
deviations typically indicate an average conflict between               to use SSU channel 3 as an anchor (from its first assimi-
observations and the forecast model that is used both                   lation in July 1979 on NOAA 6), while it is bias-corrected
within the 4D-Var trajectories and the short forecast link-             in ERA-Interim once AMSU-A emerges. The jump in Jan-
ing to the next assimilation cycle. VarBC can alleviate this            uary 2000 at these heights is the consequence of the change
incompatibility, but only as long as relative biases can be             in Bcli . This is in line with the time series for radiosonde
traced back to the observations, rather than to the model.              departures, as shown in Figure 15. The emerging pos-
Abrupt changes in mean analysis increments can usually                  itive temperature increments in the lower troposphere
be related to changes in the observing system. The stan-                between 1988 and 2007 are over the oceans and a drying
dard deviation of increments indicates the work done by                 tendency is seen starting in 1988 for humidity and contin-
the assimilation, and is less informative about the health              uing to the present day (Figure 16d). These issues coincide
of the system.                                                          with the advent of microwave imagers, which are known
    Pressure–time diagrams for monthly and globally                     to warm and dry the analysis at 850 hPa over the ocean
averaged mean increments are displayed in Figure 16.                    (Geer et al., 2017). The exact mechanisms causing these
In general, these are significantly lower than for                      biases remain unclear. The mid-troposphere negative tem-
ERA-Interim (shown in Figure 17). Exceptions are ozone                  perature increments are mainly over land (Figure 16b).
and mid-tropospheric humidity where magnitudes are                      Analysis increments for specific humidity are in general
comparable. For temperature (Figure 16a) the positive                   smaller over land (not shown) than over oceans, while
mean ERA5 increment in the lower stratosphere is related                for zonal wind the opposite applies. For upper-air wind
to the model cold bias in this region.                                  (Figure 16b), the reason for the reduction of positive
    Opposite increments at the top of the stratosphere indi-            increments around 100 hPa around 1987 is unclear. For
cate a bias with respect to anchoring satellite observations            ozone the sharp transition in the upper stratosphere is
which peak at those heights. In this respect, the effect of             related to the start of using AURA MLS and OMI data.
the introduction of the anchoring AMSU-A channel 14                     Pressure–time diagrams for monthly and globally averaged
```

<a id="pdf-page-32"></a>
## PDF page 32

```text
                                                                                                                               1477870x, 2020, 730, Downloaded from https://rmets.onlinelibrary.wiley.com/doi/10.1002/qj.3803, Wiley Online Library on [09/11/2026]. See the Terms and Conditions (https://onlinelibrary.wiley.com/terms-and-conditions) on Wiley Online Library for rules of use; OA articles are governed by the applicable Creative Commons License
2030                                                                                                         HERSBACH et al.



       (a)                                                          (b)




       (c)                                                          (d)




F I G U R E 17   As Figure 16, but for ERA-Interim


standard deviations of analysis increments are shown in         2002). Lothar was the first of two December 1999 storms
Figure S3.                                                      and was followed by Martin 36 hr later. Both of these
                                                                storms caused considerable damage. The ERA5 hourly res-
                                                                olution presents a detailed view of this rapidly evolving
8    IMPROV ED RESOLUTION                                       storm, as is apparent from Figure 18a, b, c. Although at
FO R SYNOPTIC VARIABILITY                                       0900 UTC the ERA5 minimum pressure is about 5 hPa
                                                                higher (ensemble spread 2.1 hPa) than the reported mini-
The considerable increase in resolution of ERA5 allows          mum (Hewson and Neu, 2015) (which also has an associ-
much more detail to be represented both in space and            ated uncertainty) and also somewhat misplaced, the match
in time (hourly output). Many examples can be pro-              is within 1 hPa at 1000 and 1100 UTC (spread 0.5 hPa at
vided or have already been reported in the literature. For      1200 UTC), and the analysed position is highly accurate
example, the positive effect on the quality of near-surface     at 1100 UTC. ERA5 provides a detailed view of wind gust
wind is described in Olauson (2018). Re-forecasts from          (one of the available parameters, originating from the short
ERA5 reanalysis fields are more skilful than those from         forecasts linking analysis windows), with maximum val-
ERA-Interim, as was demonstrated in Figure 1. ERA5              ues up to 42 m⋅s−1 in the Black Forest and French Alpine
improves the representation of tropical cyclones. Cen-          area. Maximum observed gusts in the Black Forest area
tral pressures are lower, and closer to those of the            were 59 m⋅s−1 (DWD, 2000).
ECMWF operational HRES analysis than is the case for                A synoptic example for the stratosphere is displayed in
ERA-Interim (F. Prates, 2018, personal communication).          Figure 19. It maps the exceptional break-up of the south-
An illustration of this is provided in Hersbach (2019) for      ern polar vortex in late September and early October 2002.
hurricane Florence, which hit the east coast of the USA on      Water vapour is close to a conserved variable at the level
15 September 2018.                                              shown, and no humidity observations are assimilated at
    The benefit of hourly temporal resolution is illustrated    this level. It thus serves as a convenient tracer to illus-
in Figure 18 which shows the evolution of storm Lothar          trate the short-term dynamics of the polar stratospheric
at 0900, 1000 and 1100 UTC on 26 December 1999 when             vortex, despite quantitative limitations. Prior to break-
it swept rapidly through Western Europe after its landfall      down, the vortex is characterised by a relatively high abun-
in Brittany, early in the morning of that day (Wernli et al.,   dance of water vapour. The performance of the operational
```

<a id="pdf-page-33"></a>
## PDF page 33

```text
                                                                                                                                                                                      1477870x, 2020, 730, Downloaded from https://rmets.onlinelibrary.wiley.com/doi/10.1002/qj.3803, Wiley Online Library on [09/11/2026]. See the Terms and Conditions (https://onlinelibrary.wiley.com/terms-and-conditions) on Wiley Online Library for rules of use; OA articles are governed by the applicable Creative Commons License
HERSBACH et al.                                                                                                                                                                2031



                                                                                                                                           F I G U R E 18      ERA5
                                                                                                                                           analysis of mean sea level
(a) 26 December 1999 09 UTC                     (b) 26 December 1999 10 UTC (c) 26 December 1999 11 UTC                                    pressure (contours, in steps of
        0                                                  98                                                                              2.5 hPa) and wind gust within
      98                                                     0                                                    980
                                                                                                                                           the preceding hour (colours,
                                            0
                                           99                                                                                              m⋅s−1 ) for storm Lothar on 26
                                                                   969                             990                  970                December 1999 at (a) 0900,
             966                                     99
                                                       0                970                                                                (b) 1000, and (c) 1100 UTC.
99                                                                                                                                         Pressure minima for ERA5 are
  0
                 980                                                      980                                                              971/969/970 hPa and maximum
                                                                                                   1000                 990                gusts are 42/41/42 m⋅s−1 , for
                                                10
                                                     00                       990
                               990                                                                                                         0900/1000/1100 UTC,
                                                                                                                          00               respectively. Ensemble spread at
                   00                                                                                                   10
                 10                                                           10
                                                                                00                                                 1000    minimum pressure location is
                                                                                                                                           2.1/0.5 hPa at 0900/1200 UTC,
                                                                                    1000
                                                                                                                                           respectively. Red dots and values
                                                                                                                                           mark the position and pressure
                                                                                                                                           (hPa) of the reported low. Red
                          15               25                30                     35              40            45                       pluses indicate the ERA5 native
                                                                                                                                           grid


      (a) ERA-Interim                22 September (b) ERA-Interim                   26 September (c) ERA-Interim            30 September (d) ERA-Interim               4 October

                                                                                                                                                     L
                                                                                                                                                                   L

                      H                                                                                                                        L
                                                                    H                    L                              H         L                            H

                                                                                                                 L
                           L                                                                                                                               L
                                                                   L                H
                                                                                                                            H



      (e) ERA5                       22 September (f ) ERA5                         26 September (g) ERA5                   30 September (h) ERA5                      4 October

                                                                                                                                                     L
                                                                                                                                                                   L

                      H                                                                                                                        L
                                                                    H                    L                              H         L                            H

                                                                                                                 L
                           L                                                                                                                               L
                                                                   L                H
                                                                                                                            H




                                                                  3.5          4             4.5   5       5.5    6         6.5
                                                                                         Water vapour (ppm)

F I G U R E 19 Analyses over the Southern Hemisphere of the abundance of water vapour (mole fraction in ppm; shading) and
Montgomery potential (contour interval 4,000 m2 s−2 ) on the 850 K isentropic surface, for (a, e) 22, (b, f) 26 and (c, g) 30 September and
(d, h) 4 October 2002, from (a–d) ERA-Interim and (e–h) ERA5



ECMWF system at the time is discussed by Simmons et al.                                                  from it. Remnants of this material can be seen within the
(2005).                                                                                                  flanking anticyclones south of Australia and over south-
    On the first day shown, 22 September, the polar vor-                                                 ern South America. By 26 September the vortex has split
tex is already elongated, and has been reduced to a smaller                                              completely into two similarly sized parts, and the domi-
size than usual by a succession of events that strip material                                            nant anticyclone in the Australian sector extends to the
```

<a id="pdf-page-34"></a>
## PDF page 34

```text
                                                                                                                                       1477870x, 2020, 730, Downloaded from https://rmets.onlinelibrary.wiley.com/doi/10.1002/qj.3803, Wiley Online Library on [09/11/2026]. See the Terms and Conditions (https://onlinelibrary.wiley.com/terms-and-conditions) on Wiley Online Library for rules of use; OA articles are governed by the applicable Creative Commons License
2032                                                                                                                HERSBACH et al.



South Pole. Thereafter, the vortex in the Pacific sector is         (a) Mean                                 ERA5        ERA-Interim

stretched around the northern flank of this dominant anti-     0

cyclone, and breaks into several smaller vortices due to       -4
dynamical instability of the ambient easterly flow. Three      -8
of these vortices are evident in the maps for 4 October.      -12
The corresponding vortex in the Indian Ocean sector loses            1980    1985    1990    1995   2000   2005   2010    2015
less material in this way, and is eventually re-established         (b) Standard deviation
as the primary polar vortex, albeit a much weaker one
                                                               6
than is usual for October. This succession of events was
                                                               4
also seen in the operational analyses at the time. Sim-
mons et al. (2005) note that the operational analyses were     2
consistent with the 10 hPa temperature and wind mea-           0
surements from Australian and neighbouring radiosondes               1980    1985    1990    1995   2000   2005   2010    2015

during the passage of the smaller vortices around the
                                                              F I G U R E 20 (a) Monthly means and (b) standard deviations
anticyclone.
                                                              of 4D-Var (background minus observation) departures of 2 m
    ERA5 and ERA-Interim are very similar in their syn-       temperature (K) at Longyearbyen, Svalbard, Norway (78.2◦ N,
optic evolution. The filaments of air drawn from the          15.5◦ E) for ERA-Interim (blue) and ERA5 (red)
vortices or entrained around them are sharper and richer
in structure in ERA5, as expected given its higher res-
olution, and the small vortices in the Australian sector           The agreement found previously among various
are a little stronger. ERA5 benefits from further refine-     datasets including ERA-Interim led to the expectation that
ments of the assimilating model's semi-Lagrangian advec-      time series of global-mean temperature from ERA5 would
tion scheme (Diamantakis, 2014; Diamantakis and Mag-          not be substantially different to those from ERA-Interim.
nusson, 2016) and is accordingly free of the noise that       This is confirmed by Figure 21. The largest differences
occurs in the easterly flow on the southern flank of          between ERA5 and ERA-Interim occur in 2005 and 2006,
the Pacific sector vortex in the ERA-Interim analysis for     a period when the differences among various datasets are
26 September.                                                 relatively large. This is also a period in which differences
                                                              in SST analysis are quite large and in which the reanalyses
                                                              have large anomalies in polar regions that are not sam-
9   PERFORMANCE O F                                           pled well by the conventional analyses. Differences in the
LOW-FREQUENCY VARIABILITY                                     relationship between SST and marine air temperature also
AND C LIMATE TRENDS                                           play a part. Relatively large differences among datasets
                                                              have happened again recently, but in this case ERA5 and
9.1       Surface air temperature                             ERA-Interim (which at this time use common SST and
                                                              sea ice analyses) give very similar results.
Since April 2019, ERA5 analyses of 2 m temperature are             The global fit of the analysis to observations shows
used as input to monthly summaries published by the           little drift over time (not shown). The background fore-
C3S. Before that they had been based on ERA-Interim           casts have a global cold bias that is largely removed by the
for almost 4 years. Such analyses from ERA-Interim, and       optimal interpolation scheme: the monthly-mean analysis
earlier ones from ERA-40, have been shown to be of rea-       fit varies between zero and –0.16 K, and its annual range
sonable quality and complementary to the products of con-     decreases over time. These variations are small compared
ventional analyses of climatological station data (Simmons    with the rise in mean temperature over land, which for the
et al., 2017, and references).                                past four decades has been rather larger than the rise in
    A number of regional and local improvements are           global-mean temperature shown in Figure 21.
found in ERA5. An example is displayed in Figure 20
which shows a considerably improved fit to observa-
tions for a location in the Arctic. Annual-mean anal-         9.2           Global balance
ysis increments are smaller in most regions. This is
largely due to smaller mean background errors, although       The extent to which the sequence of ERA analyses
some differences have been traced to differences in           achieves global balance of quantities such as mass and
data quality control: ERA5 rejects fewer data as it has       water provides measures of the consistency of these anal-
fewer instances of large differences from background          yses, and of general progress made in DA and in obser-
values.                                                       vational quality and coverage. The approach adopted for
```

<a id="pdf-page-35"></a>
## PDF page 35

```text
                                                                                                                                                           1477870x, 2020, 730, Downloaded from https://rmets.onlinelibrary.wiley.com/doi/10.1002/qj.3803, Wiley Online Library on [09/11/2026]. See the Terms and Conditions (https://onlinelibrary.wiley.com/terms-and-conditions) on Wiley Online Library for rules of use; OA articles are governed by the applicable Creative Commons License
HERSBACH et al.                                                                                                                                     2033


              12-month running global mean 2m temperature anomaly (K)                                     ERA5          ERA-Interim
0.8
              ERA5        ERA-Interim       Six other datasets               983.4
0.6
                                                                             983.2
0.4
0.2                                                                           983

  0                                                                          982.8

-0.2                                                                                 1980   1985   1990   1995   2000      2005       2010   2015

-0.4
       1980    1985     1990    1995    2000     2005      2010   2015   F I G U R E 22 Monthly estimates from 1979 onwards of the
                                                                         contribution of dry air to the global-mean surface pressure (hPa)
F I G U R E 21 Twelve-month running averages from 1979
                                                                         from ERA5 (red) and ERA-Interim (blue), computed by subtracting
onwards of global-mean surface air temperature anomalies (K)
                                                                         the contribution from the total water content of the atmosphere
relative to 1981–2010 for ERA5 (red) and ERA-Interim (blue). Grey
                                                                         from the global-mean surface pressure
lines denote the spread from six other datasets: JRA-55 (Kobayashi
et al., 2015); GISTEMP version 4 (Hansen et al., 2010); HadCRUT4
(Morice et al., 2012); NOAAGlobalTemp version 5 (Karl et al., 2015);
                                                                         rise and fall in dry mass centred around the year 2000.
an infilled version of HadCRUT4 from Cowtan and Way (2014); and
                                                                         In contrast, dry mass increases quite sharply in the early
a dataset from the Berkeley Earth Surface Temperature Project. For
                                                                         years of ERA5, but is reasonably uniform after 1990. The
ERA-Interim, values over sea were taken from the first guess rather
than the analysis, and prior to 2002 sea points are further adjusted
                                                                         range of values is a little larger in ERA5 than ERA-Interim.
by subtracting 0.1 K                                                     The ERA5 rise in dry mass in the early and late 1980s is
                                                                         due to rises in the global mean of the analysed surface
                                                                         pressure that are not accompanied by rises in analysed
ERA5 and its predecessors contrasts with that adopted by                 moisture content (not shown). The variations in dry mass
the producers of the MERRA-2 reanalysis (Gelaro et al.,                  in ERA-Interim are likewise due mainly to variations in
2017), for which the assimilation method preserves, to                   global-mean surface pressure that are not matched by vari-
first order, the physical global constraint of conservation of           ations in the contribution from moisture. Reasons for the
dry-air mass (Takacs et al., 2016).                                      different variations in surface pressure analyses have yet
    Berrisford et al. (2011) examined the global atmo-                   to be identified. However, given that the spurious vari-
spheric budgets from ERA-Interim and made comparisons                    ations occur in different periods in the two reanalyses,
with ERA-40. Although most measures indicated improve-                   these problems may well be due to separate causes in each
ment of ERA-Interim over ERA-40, this was not the case                   reanalysis.
for the global budget of dry mass for the years compared                     Aspects of the global hydrological budget are presented
(1989–2002). Neglecting the effects of fossil fuel burning,              in Figure 23. Variations over time and imbalance are gen-
which contribute a variation of approximately 0.01 hPa,                  erally larger in ERA-Interim than in ERA5. The degree of
dry air mass is expected to be approximately conserved in                global annual balance between precipitation and evapo-
the atmosphere (Trenberth and Smith, 2005). Given that                   ration in ERA5 changes over time. Balance is quite good
there are no constraints on the global dry mass in the                   for a period of twenty or so years from the mid-1990s. The
DA system, the analysed variations of the global dry mass                change that brings better balance at that time appears to
provide a simple measure of the quality of the reanalysis.               be in values over sea, where evaporation increases more
As shown earlier by Trenberth and Smith (2005), ERA-40                   sharply than precipitation. An earlier gradual decrease in
performed much more poorly prior to the early 1970s.                     marine precipitation is not matched by a corresponding
This was found by Uppala et al. (2005) to be associated                  decrease in evaporation, which also improves the balance.
with higher analysed surface pressure, particularly over                     In the period when ERA5 is in good balance, both pre-
the data-sparse oceans of the Southern Hemisphere, and                   cipitation and evaporation increase over sea, but not over
with lower analysed water vapour prior to assimilation of                land. An increase over sea has been inferred from salin-
IR soundings, which began in 1973.                                       ity observations (Durack and Wijffels, 2010), but Figure 23
    The dry mass of the atmosphere is estimated from the                 shows a much smaller increase in marine precipitation
global-mean surface pressure by subtracting the contribu-                from the GPCP (Adler et al., 2003) than from ERA5. Inter-
tion from the water content of the atmosphere. Figure 22                 annual variations in net precipitation over land from ERA5
shows the dry mass for ERA5 and ERA-Interim. Neither                     agree quite well with values from GPCP and the under-
reanalysis conserves the contribution of dry air to surface              lying data from GPCC2 (Becker et al., 2013). Although
pressure to within 0.3 hPa over the whole period. However,
they differ in behaviour; ERA-Interim has similar values                 2
                                                                          Data downloaded from https://www.dwd.de/EN/ourservices/gpcc/
at the beginning and end of the period, but a spurious                   gpcc.html; accessed 13 April 2020
```

<a id="pdf-page-36"></a>
## PDF page 36

```text
                                                                                                                                                      1477870x, 2020, 730, Downloaded from https://rmets.onlinelibrary.wiley.com/doi/10.1002/qj.3803, Wiley Online Library on [09/11/2026]. See the Terms and Conditions (https://onlinelibrary.wiley.com/terms-and-conditions) on Wiley Online Library for rules of use; OA articles are governed by the applicable Creative Commons License
2034                                                                                                                                HERSBACH et al.


                          12-month running global mean precipitation (     ) and evaporation (       ) (mm/day)

 3
   (a) ERA-Interim                                                       (b) ERA5                                                               3


2.9                                                                                                                                             2.9


2.8                                                                                                                                             2.8


2.7                                                                                                                                             2.7
                                           GPCP precip                                                         GPCP precip

2.6                                                                                                                                             2.6
      1980    1985    1990    1995    2000      2005     2010   2015     1980    1985    1990     1995     2000    2005      2010     2015
2.6                                                                                                                                             2.6
       (c) ERA-Interim contribution from sea                             (d) ERA5 contribution from sea
2.5                                                                                                                                             2.5


2.4                                                                                                                                             2.4


2.3                                                                                                                                             2.3


2.2                                                                                                                                             2.2


2.1                                                                                                                                             2.1
                                           GPCP precip                                                         GPCP precip
 2                                                                                                                                              2
      1980    1985    1990    1995    2000      2005     2010   2015     1980    1985    1990     1995     2000    2005      2010     2015

0.7
       (e) ERA-Interim contribution from land                            (f) ERA5 contribution from land                                        0.7


0.6                          GPCP precip                                                         GPCP precip                                    0.6

                             GPCC precip                                                         GPCC precip
0.5                                                                                                                                             0.5


0.4                                                                                                                                             0.4

      1980    1985    1990    1995    2000      2005     2010   2015     1980    1985    1990     1995     2000    2005      2010     2015


F I G U R E 23 Twelve-month running averages from 1979 onwards of global mean precipitation (blue) and evaporation (red) rates
(mm⋅day−1 ) from (a) ERA-Interim and (b) ERA5. The precipitation estimates from version 2.3 of GPCP are also shown (green). The
corresponding contributions to these global averages from (c, d) sea and (e, f) land are also shown. Contributions from land are also shown in
(e, f) for estimates from GPCC (brown). The latter are based on GPCC's v.2018 monthly full-data product until the end of 2016, version 6 of its
monitoring product for most of the following period, and its first-guess monthly product for the latest 2 months



an improvement over ERA-Interim in this respect, ERA5                     3B43 dataset (Huffman et al., 2010) is used in this eval-
exhibits a larger decline in precipitation over land from                 uation. The dataset covers the period from 1998 onwards
the 1980s and 1990s to the 2000s than is the case for                     and the region from 50◦ S to 50◦ N. It utilizes data from
ERA-Interim (discussed by Simmons et al., 2014). Such a                   TRMM until April 2015 and from several other satellite
decline is not seen in the GPCC and GPCP data, and was                    instruments measuring in the microwave or the infrared.
not expected in ERA5 as it addressed issues believed to                   Analyses of direct precipitation measurements by gauges
be responsible for this behaviour in ERA-Interim. Further                 over land from GPCC (Becker et al., 2013) are also used
effort is needed to understand these findings.                            in producing the TRMM/3B43 dataset. The dataset has
                                                                          0.25◦ spatial resolution, and the ERA data are interpo-
                                                                          lated to this grid to make the comparisons. The dataset is
9.3   Comparison of long-term                                             not entirely independent of ERA, as ERA-Interim, ERA5
and monthly average precipitation rates                                   and TRMM/3B43 all make use of precipitation informa-
                                                                          tion from microwave imagery, albeit in different ways, and
In addition, long-term and monthly average precipita-                     the estimates of rainfall rate over the USA assimilated in
tion rates from ERA-Interim and ERA5 have been evalu-                     ERA5 from mid-2009 onwards make use of US gauge data
ated by comparing them with values from other datasets.                   that are also used in forming the GPCC datasets.
Figure 24 presents an example. Version 7 of NASA's                            Figure 24 shows maps of the mean differences (reanal-
TRMM Multi-satellite Precipitation Analysis (TMPA)                        ysis minus TRMM/3B43) for ERA-Interim and ERA5 for
```

<a id="pdf-page-37"></a>
## PDF page 37

```text
                                                                                                                                                         1477870x, 2020, 730, Downloaded from https://rmets.onlinelibrary.wiley.com/doi/10.1002/qj.3803, Wiley Online Library on [09/11/2026]. See the Terms and Conditions (https://onlinelibrary.wiley.com/terms-and-conditions) on Wiley Online Library for rules of use; OA articles are governed by the applicable Creative Commons License
HERSBACH et al.                                                                                                                                   2035



                                             -30
                                                   -4   -1.5 -0.6 -0.1 0.1   0.6   1.5   4    30
   (a) ERA-Interim                                                                                                                  (b) ERA5




   (c) ERA-Interim                                                                                                                  (d) ERA5




                                             -50   10   30   45 60 74 83           89    95   98
                                                              Correlation (%)

F I G U R E 24 Mean difference between (a) ERA-Interim and TMPA/3B43, and between (b) ERA5 and TMPA/3B43 precipitation rates
(mm⋅day−1 ) for 1998–2018. (c, d) show the corresponding correlations (%) of the sequence of monthly values from the two pairs of datasets.
The mean annual cycle is removed from each dataset prior to calculating the correlations


the period 1998–2018, and the corresponding correlations                those from ERA-Interim and JRA-55. Nevertheless ERA5
of monthly anomalies relative to the 1998–2018 means for                exhibits shifts over time compared with GPCC and GPCP.
each month. Differences from TRMM/3B43 are in most                      In particular, differences between ERA5 and both GPCC
respects smaller for ERA5 than ERA-Interim, including                   and GPCP exhibit a distinct decline for a few years cen-
along mountain ranges and coastlines, offshore of eastern               tred on the year 2000 over several regions, especially over
North America and Asia, and over the Congo Basin. Differ-               the Congo Basin and southeastern China. Differences are
ences are larger over the ITCZ in the eastern Pacific, and              steadier thereafter. This can be seen in the net contribu-
over the extratropical Pacific, South Atlantic and Indian               tions to global precipitation from all land areas that are
Oceans. Overall, the mean absolute difference over the                  shown for ERA5, GPCC and GPCP in Figure 23. Over-
domain from 50◦ S to 50◦ N is 0.58 mm⋅day−1 for ERA5 and                all, the 1979–2018 whole-globe correlations for the 2.5◦
0.65 mm⋅day−1 for ERA-Interim.                                          resolution GPCP dataset are 77% for ERA5 and 67% for
    ERA5 is also closer than ERA-Interim is to                          ERA-Interim. The correlations for this period with the
TRMM/3B43 in its representation of the temporal vari-                   1◦ resolution GPCC dataset, which covers all land except
ability of monthly precipitation. The correlation maps in               Antarctica, are 63% for ERA5 and 50% for ERA-Interim.
Figure 24 show this to be widespread, including regions
such as the eastern Pacific ITCZ where mean differences
are larger, as well as regions where mean differences are               9.4    Intercomparison of ERA5 upper-air
smaller. Improvement occurs both over the extratropical                 fields
regions and tropical oceanic zones where correlations are
already quite high in ERA-Interim, and over the trop-                   This section examines the temporal evolution of
ical land masses where ERA-Interim has particularly                     upper-air temperature and ozone fields from ERA5 and
low correlations. Correlations computed over the whole                  includes some comparison with three other reanalyses
domain are 70% for ERA5 and 63% for ERA-Interim.                        (ERA-Interim, JRA-55, and MERRA-2) for selected pres-
    Comparisons (shown in Figure S5) have also been                     sure levels. Note that a comparison with observation-based
made with the GPCC and GPCP datasets and with JRA-55,                   datasets, such as radiosondes or satellite retrievals, is not
for 12-month continental averages over the full period                  included here but can be found in the recent literature,
from 1979. Interpretation of mean differences is compli-                in particular Davis et al. (2017) and Long et al. (2017)3 .
cated by differences between GPCC and GPCP due in part
                                                                        3
to the adjustments for gauge undercatch made in GPCP                     Note that these two papers do not use data from ERA5. However,
but not in GPCC, as already found for ERA-Interim (Sim-                 as of writing, an updated version of Davis et al. (2017) that evaluates
                                                                        ERA5 is in preparation (M.I Hegglin and S.M Davis, 2019, personal
mons et al., 2010). Long-term variations from ERA5 are
                                                                        communication)
generally closer to those from GPCC and GPCP than are
```

<a id="pdf-page-38"></a>
## PDF page 38

```text
                                                                                                                                                  1477870x, 2020, 730, Downloaded from https://rmets.onlinelibrary.wiley.com/doi/10.1002/qj.3803, Wiley Online Library on [09/11/2026]. See the Terms and Conditions (https://onlinelibrary.wiley.com/terms-and-conditions) on Wiley Online Library for rules of use; OA articles are governed by the applicable Creative Commons License
2036                                                                                                                          HERSBACH et al.



       (a)                                                             (b)




       (c)                                                             (d)




                                                                       (e)




F I G U R E 25 Height–time evolution of monthly and globally averaged anomalies in (a) temperature and (b) ozone partial pressure
from ERA5. The anomalies are calculated by removing the 1981–2010 monthly climatology of ERA5. Time series of 12-month running mean
(c) global-average temperature anomalies at 3, 5, 30, and 500 hPa; (d) global-average ozone partial pressure anomalies at 70 hPa; and (e)
September mean total column ozone (TCO3) averaged over Antarctica (90◦ S–60◦ S). The time series are based on data from ERA5 (red),
ERA-Interim (blue), JRA-55 (green), and MERRA-2 (orange). In (c), the time series of ERA5.1 (Section 3 gives details) are also shown for the
3 and 5 hPa levels. (e) includes TCO3 time series from a C3S merged satellite product (Copernicus, 2019) labeled ‘Obs’ (black) in the legend.
All anomalies are calculated with respect to the 1981–2010 monthly climatology of each dataset. In (a) and (b), the vertical space is partioned
equally between pressure levels below and above 100 hPa. In (c), note the different intervals used in the vertical for each pressure level


Furthermore, time series of several upper-air fields from                 reanalyses, although MERRA-2 anomalies remain slightly
ERA5 were included for the first time in the 2019 annual                  lower (higher) during the 1980s (1990s). At 30 hPa, the
“State of the Climate” report (Blunden and Arndt, 2019).                  four reanalyses exhibit very similar interannual variabil-
    Figure 25a displays the time–height evolution of glob-                ity but reveal some differences in the overall trend, with
ally averaged upper-air temperature anomalies from ERA5                   ERA5 (ERA-Interim) suggesting larger (smaller) cooling.
while Figure 25c compares time series of these anomalies                  The behaviour of ERA-Interim may be related to a cold
with those from ERA-Interim, JRA-55, and MERRA-2 at                       bias in the lower stratosphere which persists through
four pressure levels. These levels are representative of the              the early 2000s but is then largely corrected through the
mid-troposphere (500 hPa), lower stratosphere (30 hPa),                   assimilation of GNSS-RO bending angles (Simmons et al.,
and upper stratosphere (5 and 3 hPa). Both figures high-                  2014). This explanation would thus lend more credence to
light transient increases in the global mean temperature                  the trends of the other three reanalyses.
related to well-known climatic events such as El Niño                         Spurious variations and inhomogeneities in ERA5
events (1983, 1987, 1998, 2010, 2016) in the troposphere,                 temperatures are more clearly apparent in the upper
and the volcanic eruptions of El Chichón (1982) and                       stratosphere (above 10 hPa) and are generally concurrent
Mount Pinatubo (1991) in the lower stratosphere. ERA5                     with changes seen in the analysis increments (Figure 16
also captures the observed cooling of the latter and its                  and Section 7.4). The large interannual variability of ERA5
levelling-off since the late 1990s (Randel et al., 2016;                  temperatures at 5 and 3 hPa (Figure 25c) greatly exceeds
Maycock et al., 2018).                                                    that seen in the other three reanalyses. The degraded skill
    In Figure 25c, the temperature anomalies at 500 hPa                   of ERA5 relative to ERA-Interim may come as a surprise
reveal close overall agreement between the four
```

<a id="pdf-page-39"></a>
## PDF page 39

```text
                                                                                                                                 1477870x, 2020, 730, Downloaded from https://rmets.onlinelibrary.wiley.com/doi/10.1002/qj.3803, Wiley Online Library on [09/11/2026]. See the Terms and Conditions (https://onlinelibrary.wiley.com/terms-and-conditions) on Wiley Online Library for rules of use; OA articles are governed by the applicable Creative Commons License
HERSBACH et al.                                                                                                           2037



given the improved treatment of SSU observations imple-           to ERA5 and MERRA-2 in Figure 25d can be explained
mented in ERA5 (Section 4.5). The largest anomalies in            by the fact that this reanalysis did not directly assimilate
ERA5 stratospheric temperatures occur in the early 1980s          ozone observations but rather used ozone fields gener-
above 5 hPa (Figure 25a) and clearly exceed the positive          ated offline by a chemistry climate model (Kobayashi
anomalies seen in the other reanalyses during the same            et al., 2015; Davis et al., 2017). The growing discrepancy
period (Long et al., 2017). In this instance, the pecu-           between ERA5 and the other reanalyses from around
liar behaviour of ERA5 can be ascribed to a combina-              2015 onwards, which is associated with larger positive
tion of three factors: (a) the use of smaller correlation         anomalies within 100–10 hPa in Figure 25b, is not fully
length-scales in the model background-error estimates in          understood at this stage.
ERA5 compared to ERA-Interim, (b) the known warm                      Stratospheric ozone depletion during austral spring
bias of the IFS model in the upper stratosphere (Shep-            over Antarctica has been an important driver of atmo-
herd et al., 2018), and (c) the more sporadic availability of     spheric changes in high southern latitudes in recent
SSU observations in the early 1980s. The subsequent sharp         decades. Therefore, we conclude this section by compar-
drop in ERA5 temperature in early 1985 coincides with             ing, in Figure 25e, the time series of September mean total
the transition between NOAA-7 SSU and NOAA-9 SSU                  column ozone (TCO3) averaged over 90◦ S–60◦ S from the
already cited as a problem in ERA-Interim by Long et al.          four reanalyses previously used. Additionally, we include
(2017), albeit at higher levels.                                  output from a Level-4 merged satellite ECV product
    Two other inhomogeneities in upper-stratospheric              (Copernicus, 2019) spanning the 1979–2018 period. One
temperatures occur in 1998 and 2000 and can be linked,            must keep in mind that this dataset is not independent
respectively, to the beginning of the anchoring of AMSU-A         from the reanalyses since to a large extent both rely on
channel 14 observations (Section 7.4) and to the change in        the same satellite observations. There is excellent agree-
Bcli (Section 2.4). The impact of the latter is most visible in   ment overall between ERA5 and the ECV product, with
the vicinity of 5 hPa. Figure 25c shows that the marked dis-      the exception of September 1993 and (to a lesser extent)
continuity in 2000 at this pressure level all but disappears      1994. These two months fall within a period of reduced
in ERA5.1 (dashed red curve in Figure 25c), underscor-            TCO3 observation coverage, between the end of the NIM-
ing the significantly improved temporal consistency pro-          BUS 7 TOMS record in mid-1993 and the beginning of the
vided by this stream. At 3 hPa, JRA-55 and ERA-Interim            ERS-2 GOME record in late 1995. The lesser observational
show remarkable agreement throughout the period while             constraint during these two months has likely had some
the marked drop in MERRA-2 temperature in 2004 is an              effect on the uncertainty of TCO3 estimates from the two
artefact known to be related to the assimilation of Aura          products, making it difficult to tell which one should be
MSL temperature profiles (Gelaro et al., 2017; Long et al.,       regarded as more reliable. However, it is noteworthy that
2017). The markedly reduced temperature variations from           ERA5 estimates for September 1993 are very much in line
2006 onwards in all four reanalyses denote the greater            with the previous and following years, which is not the
constraint on stratospheric temperatures provided by the          case of the ECV product. Furthermore, the larger discrep-
assimilation of GNSS-RO observations.                             ancies between MERRA-2 and ERA-Interim (on the one
    Figure 25b shows the time–height evolution of ERA5            hand) and the ECV product and ERA5 (on the other hand)
global mean anomalies in ozone partial pressure while             in 1993–1995 can similarly be explained by the reduced
Figure 25d compares the time series of these anomalies            observation availability (Davis et al., 2017). For example,
with those from the other three reanalyses at 70 hPa.             these authors found that MERRA-2 did not produce an
Above 100 hPa, ERA5 captures the observed significant             Antarctic ozone hole in 1994. Agreement is lower overall
decline in stratospheric ozone during the 1980s and early         between JRA-55 and the four other datasets for the same
1990s, followed by a gradual recovery in subsequent years         reason already mentioned in the previous paragraph (no
(Steinbrecht et al., 2018). This recovery is exaggerated in       direct ozone DA).
ERA5 by a spurious increase in ozone in 2004 at 40–90 hPa
(concurrent with a decrease at 90–150 hPa), which can
be traced to the beginning of the assimilation of ozone
profiles from Aura MLS. These observations were shown             10   CO NCLUDING REMARKS
to cause inhomogeneities in the ozone field of other              AND FUTURE D IRECTIONS
reanalyses as well (Davis et al., 2017), most notably in
MERRA-2 (Figure 25d). This figure also highlights large           10.1       ERA5 strengths
interannual variability in ERA-Interim ozone time series,
which Davis et al. (2017) found to exceed that seen in the        As stated above, a major strength of ERA5 is the
observations. The distinct behaviour of JRA-55 relative           much higher temporal and spatial resolutions than
```

<a id="pdf-page-40"></a>
## PDF page 40

```text
                                                                                                                               1477870x, 2020, 730, Downloaded from https://rmets.onlinelibrary.wiley.com/doi/10.1002/qj.3803, Wiley Online Library on [09/11/2026]. See the Terms and Conditions (https://onlinelibrary.wiley.com/terms-and-conditions) on Wiley Online Library for rules of use; OA articles are governed by the applicable Creative Commons License
2038                                                                                                         HERSBACH et al.



those of previous global reanalyses. The hourly out-           10.2        Known issues
put, 31 km horizontal resolution and 137 levels
spanning the surface of the Earth to 0.01 hPa cap-             An up-to-date list of known issues with more back-
ture much finer details of atmospheric phenomena               ground information is provided in the ERA5 online data
than in previous, lower-resolution, global reanaly-            documentation (https://confluence.ecmwf.int/display/
ses. The assimilation of a much larger number of               CKB; accessed 13 April 2020).
reprocessed datasets has also improved the reanaly-                Although, compared to ERA-Interim, ERA5 benefits
sis products. As shown in this paper, the improvement          from a decade of research and development at ECMWF,
with respect to ERA-Interim is considerable in the             some aspects did not improve. The main example is the
troposphere.                                                   larger cold bias in the lower stratosphere and a larger warm
     The provision of the accompanying ensemble, which         bias near the stratopause. As a result, in the stratosphere
was not available for ERA-Interim, provides an uncer-          the fit to radiosonde data is worse, and above 10 hPa the
tainty estimate for the reanalysis products, which is much     temporal consistency of the ERA5 product is compromised
sought after by users of the data.                             due to the time-evolving competition between model bias
     Another advantage of ERA5 compared to ERA-Interim         and sparse observations. In addition, in the mesosphere,
is a much shorter latency of 5 days rather than 2–3 months.    where there are no observations to control it, Cy41r2 can
Based on experience of the production of ERA5 so far, it       suffer from an overly strong tropical westerly jet, which
is expected that this preliminary product will only rarely     particularly affects the transition seasons. The resulting
deviate from the fully quality-checked final product that      volatility of this jet is one of the reasons why there can
is released 2 months later. This timely product serves         be large discontinuities in the mesosphere at the transi-
important classes of user needing up-to-date climate infor-    tion points between different production streams. Another
mation in combination with a long consistent climate           example of discontinuities at these transition points is
record.                                                        that of tropical stratospheric humidity, which is a slowly
     In ERA-Interim, several different datasets for pre-       evolving quantity.
scribed SST and SIC were required to cover the 40-plus             Although within the 12-hr assimilation windows the
years of the reanalysis, which made these two fields quite     model constraint ensures a smooth hourly product, anal-
inhomogeneous. ERA5 has only one such dataset change,          ysis increments can introduce systematic jumps at the
in 2007, so SST and sea ice are more homogeneous in ERA5       transition points between the windows. For ERA5 this has
than in ERA-Interim.                                           been observed for wind in the boundary layer. For example
     In ERA5, CMIP5 specifications provide more realistic      over Paris, France at 1000 UTC, ERA5 exhibits on aver-
input to the model radiative forcing than in ERA-Interim.      age a jump of about 0.25 m⋅s−1 in 10 m wind speed. This
As a result, ERA5 has an improved response to major            decrease in wind speed is small, but systematic, so can be
volcanic eruptions.                                            seen in climatologies.
     Following the initial release of ERA5, several inde-          At specific locations, ERA5 occasionally produces
pendent studies have evaluated its performance. ERA5           amounts of precipitation that are unrealistically high.
performs well in the Arctic (Graham et al., 2019) and          These “rain bombs" became apparent in the IFS since cycle
Antarctic (Tetzner et al., 2019) in representing winds, tem-   40r1 (which became operational in November 2013), at
perature and humidity. Mayer et al. (2019) found excellent     which time changes to its convection scheme were intro-
closure of the Arctic energy budget using ERA5 atmo-           duced to capture better the diurnal cycle of deep convec-
spheric data. The representation of irradiance fields has      tion. Under very special conditions (moist air, low-level
been compared with other reanalyses (Trolliet et al., 2018)    orographic forcing with converging low-intensity winds)
and with ground-based and satellite observations (Urraca       there is potential for “explicit-convection" at isolated
et al., 2018). The representation of precipitation over the    grid-points (Malardel and Ricard, 2015). These features
continental USA, in support of hydrological applications,      occur infrequently, of the order of ten episodes for an
has been evaluated relative to other modern reanalyses         entire year and mostly concentrated in Africa, at isolated
(Xu et al., 2019) and observations (Tarek et al., 2019).       grid-points mostly in orographic areas. This feature was
Finally, the characteristics of ERA5 surface and low-level     later resolved in the IFS with the introduction of the octa-
winds over the ocean, relative to observations and other       hedral reduced Gaussian grid.
reanalyses, has been the subject of several studies (Bel-          In mountainous regions above about 1,500 m, the snow
monte Rivas and Stoffelen, 2019; Olauson, 2018; Kalverla       depth is unrealistically large. This is due to the IFS's rep-
et al., 2019). Generally, ERA5 performs well in these          resentation of the snow pack with a single layer of snow
comparisons.                                                   which does not produce enough melting.
```

<a id="pdf-page-41"></a>
## PDF page 41

```text
                                                                                                                              1477870x, 2020, 730, Downloaded from https://rmets.onlinelibrary.wiley.com/doi/10.1002/qj.3803, Wiley Online Library on [09/11/2026]. See the Terms and Conditions (https://onlinelibrary.wiley.com/terms-and-conditions) on Wiley Online Library for rules of use; OA articles are governed by the applicable Creative Commons License
HERSBACH et al.                                                                                                        2039



    In the northern winter of 1996/1997, the ozone val-            In 2020 the period from 1950 to 1978 will be made avail-
ues in the upper stratosphere at high northern latitudes       able. This will extend the hourly ERA5 record to 70 years.
are many times larger than normal. This problem does not       Details on this extension and its characteristics will be
significantly affect total column ozone.                       reported elsewhere. The improved segment from 2000 to
    Due to the very long spin-up time and non-optimal ini-     2006 (ERA5.1) was recently made available as a separate
tialization, some soil parameters, such as root-zone soil      product. It provides better global-mean temperatures in
moisture, show discontinuities at the transition points of     the stratosphere and uppermost troposphere, with very
some of the production streams.                                similar performance in the lower and middle troposphere.
    Besides these limitations, there were several produc-          Also in 2020 access will be provided to 12-hourly aver-
tion oversights that could have been prevented. From           aged statistics of the ERA5 observation usage. This will
1979 to 2013, the SST was not used over the Great Lakes        include information on first-guess and analysis depar-
to nudge the lake model, as it should have been. Con-          tures, bias estimates, and applied observation errors and
sequently, the 2 m temperature over these lakes has an         quality control. This will, for example, allow the repro-
annual cycle that is too strong, with temperatures being       ducibility of ERA5 curves in most of the observation-based
too cold in winter and too warm in summer. This problem        Figures of this paper.
is particularly pronounced over Lake Superior. Over other
confined areas, like over the northern Caspian Sea and the
Gulf of Finland, systematic differences between the SST        10.4       Future directions
products used before (HadISST2) and after 2007 (OSTIA)
are known to exist.                                            The interaction between model bias and an evolving
    The prescribed sea ice field tends to exhibit sea ice      observing system (which comprises components that gen-
in the Baltic Sea in summertime, which is not there in         erally exhibit non-zero, and often significant, biases) is a
reality. Such occurrences of sea ice have been removed         concern in climate reanalysis, since it can affect the tem-
in the HRES ERA5 reanalysis but it is still partly present     poral consistency and accuracy of the product. For future
in the ten-member ensemble. However, its impact on the         reanalysis activities at ECMWF, research is needed to tailor
ensemble spread is found to be tempered.                       the latest available formulation of weak-constraint 4D-Var
    Up to once or twice per year, the analysed near-surface    for reanalysis as well as the optimization of the use of
(e.g., 10 m) winds in ERA5 suffer from a problem of            anchor data in VarBC. Regarding weak-constraint 4D-Var,
extremely large wind speeds; the largest speeds seen so far    at ECMWF recently significant progress has been made
are of order 300 m⋅s−1 . Typically, these occur in the last    in handling the model bias in the stratosphere (Laloyaux
two or three hours of the assimilation window and only at      et al., 2020). Potentially, large-scale model bias as esti-
one of several preferred locations around the globe, most      mated from the recent well-observed era (i.e., including
of which are near to orographic features. A more thorough      the availability of anchoring GNSS-RO data) can be used
quality check could have prevented such cases by using         as a forcing term to temper the adverse effect of model
the solution that is followed when instabilities occasion-     drift. This would make the mean state of reanalysis prod-
ally occur in the 4D-Var tangent-linear physics. For the       ucts more resilient with respect to changes in the observing
ERA5 timely updates, that check was implemented from           system.
19 February 2020 onwards to prevent further occurrences,           The non-closure of energy budgets, and particularly
while a practical solution for existing cases is provided in   its evolution over time, need to be better understood and
the online documentation.                                      improved in future reanalysis, as well as the lack of con-
                                                               servation of the global dry mass and hydrological balance.
                                                                   The hybrid incremental 4D-Var formulation in
10.3        Related products                                   ERA5 allows for flow-dependent estimates of the
                                                               background-error covariance matrix. For future C3S
In conjunction with ERA5, a down-scaled land product           reanalysis, a more dynamic system is to be put in place
has been made available. This ERA5-Land product, at 9 km       that allows for an improved response to the major changes
horizontal resolution (Muñoz-Sabater, 2019), was pro-          in the observing system. For the ocean (and also land), a
duced through a single simulation driven by near-surface       similar system would be required, such as to account for
atmospheric fields from ERA5, with thermodynamical             the enormous change since the advent of Argo floats in
orographic adjustment of temperature. In addition to           the early 2000s. In addition, prescribed observation errors
improving the quality of near-surface quantities, it pro-      should evolve over time to reflect improvements in instru-
vides a more homogeneous dataset for soil parameters           mentation, rather than to keep those constant over time
between ERA5 production streams.                               in ERA5.
```

<a id="pdf-page-42"></a>
## PDF page 42

```text
                                                                                                                                       1477870x, 2020, 730, Downloaded from https://rmets.onlinelibrary.wiley.com/doi/10.1002/qj.3803, Wiley Online Library on [09/11/2026]. See the Terms and Conditions (https://onlinelibrary.wiley.com/terms-and-conditions) on Wiley Online Library for rules of use; OA articles are governed by the applicable Creative Commons License
2040                                                                                                                 HERSBACH et al.




TA B L E 8     Glossary                                            TA B L E 8    Glossary

  Acronym     Description                                           Acronym      Description

  ADEOS-1     Advanced Earth Observing Satellite 1                  ERA5         70-year ERA starting from January 1950 onwards
                                                                                 with timely updates
  AIRS        Advanced Infrared Sounder
                                                                    ERA-15       15-year ERA starting from January 1979 to Febru-
  AMSR-E      Advanced Microwave Scanning Radiometer for
                                                                                 ary 1994
              EOS
                                                                    ERA-40       45-year ERA from September 1957 to August 2002
  AMSR-2      Advanced Microwave Scanning Radiometer 2
                                                                    ERA-20CM     20th Century ECMWF Model integration
  AMSU-A      Advanced Microwave Sounding Unit-A
                                                                    ERA-Interim 40-year ERA from January 1979 to August 2019
  AMSU-B      Advanced Microwave Sounding Unit-B
                                                                    ERA-CLIM     European Reanalysis of Global Climate Observa-
  AMV         Atmospheric Motion Vector
                                                                                 tions
  ASCAT       Advanced Scatterometer
                                                                    ERA-CLIM2 European Reanalysis of Global Climate Observa-
  ATOVS       Advanced TIROS Operational Vertical Sounder                     tions 2
  AVHRR       Advanced Very High Resolution Radiometer              ERS          European Remote Sensing Satellite
  BUFR        Binary Universal Form for the Representation of       ESA          European Space Agency
              meteorological data
                                                                    ETOPO2       2-Minute Gridded Global Relief Data
  CAMS        Copernicus Atmosphere Monitoring Service
                                                                    EUMETSAT     European Organisation for the Exploitation of
  CCI         (ESA) Climate Change Initiative                                    Meteorological Satellites
  CDS         C3S Climate Data Store                                FCDR         Fundamental Climate Data Record
  (C)ERA-20C (Coupled) ECMWF Reanalysis of the 20th Century         FGGE         First GARP Global Experiment
  CERA-SAT    Coupled ECMWF Reanalysis for the modern satel-        GARP         Global Atmospheric Research Program
              lite era
                                                                    GCM          Global Circulation Model
  CFSR        Climate Forecast System Reanalysis
                                                                    GCOS         Global Climate Observing System
  CHAMP       Challenging Mini-Satellite Payload
                                                                    GEMS         Global and regional Earth system Monitoring
  CIMSS       Cooperative Institute for Meteorological Satellite                 using Satellite and in situ data
              Studies
                                                                    GMAO         Global Modeling and Assimilation Office
  CKB         Copernicus Knowledge Base
                                                                    GMI          Global  precipitation      monitoring      mission
  CMIP5       Coupled Model Intercomparison Project, Phase 5                     Microwave Imager
  CMOD        C-band model                                          GMS          Geostationary Meteorological Satellite
  CM SAF      Climate Monitoring Satellite Applications Facility    GNSS-RO      Global Navigation Satellite System – Radio Occul-
                                                                                 tation
  COSMIC      Constellation Observing System for Meteorology,
              Ionosphere and Climate                                GOES         Geostationary Operational Environmental Satel-
                                                                                 lite
  CRIS        Cross-Track Infrared Sounder
                                                                    GOME         Global Ozone Monitoring Experiment
  C3S         Copernicus Climate Change Service
                                                                    GPCC         Global Precipitation Climatology Centre
  DMSP        Defense Meteorological Satellite Program
                                                                    GPCP         Global Precipitation Climatology Project
  DRIBU       Report from Drifting and moored Buoy
                                                                    GRAS         Global Navigation Satellite Systems Receiver for
  EC          European Commission
                                                                                 Atmospheric Sounding
  ECMWF       European Centre for Medium-Range Weather
                                                                    GTS          Global Telecommunication System
              Forecasts
                                                                    HadISST2     Hadley Centre Sea Ice and Sea Surface Tempera-
  ECV         Essential Climate Variable
                                                                                 ture dataset
  EDA         Ensemble of Data Assimilations
                                                                    HRES         High Resolution component (of ERA5)
  ENVISAT     Environmental Satellite
                                                                    HIRS         High-Resolution Infrared Sounder
  EOS         Earth Observing System
                                                                    HTESSEL      Revised Tiled ECMWF Scheme for Surface
  ERA         ECMWF Reanalysis                                                   Exchanges over Land
```

<a id="pdf-page-43"></a>
## PDF page 43

```text
                                                                                                                                          1477870x, 2020, 730, Downloaded from https://rmets.onlinelibrary.wiley.com/doi/10.1002/qj.3803, Wiley Online Library on [09/11/2026]. See the Terms and Conditions (https://onlinelibrary.wiley.com/terms-and-conditions) on Wiley Online Library for rules of use; OA articles are governed by the applicable Creative Commons License
HERSBACH et al.                                                                                                                    2041



TA B L E 8        Glossary                                             TA B L E 8   Glossary
  Acronym         Description                                           Acronym      Description
  IASI            Infrared Atmospheric Sounding Interferometer          NOAA         National Oceanic and Atmospheric Administra-
  ICOADS          International Comprehensive Ocean and Atmo-                        tion (USA)
                  sphere Data Set                                       OI           Optimal interpolation
  IFS             Integrated Forecast System                            OLR          Outgoing Long-wave Radiation
  IMS             Interactive Multisensor Snow and Ice Mapping          OMI          Ozone Monitoring Instrument
                  System
                                                                        ORASN        Nth ECMWF Ocean Reanalysis System
  IPCC            Intergovernmental Panel on Climate Change
                                                                        OSI SAF      Ocean and Sea Ice SAF
  IR              Infrared Radiation
                                                                        OSTIA        Operational Sea Surface Temperature and Sea Ice
  IRAS            Infrared Atmospheric Sounder                                       Analysis
  ISPD            International Surface Pressure Databank               PILOT        Wind report from pilot balloon
  ITCZ            InterTropical Convergence Zone                        QuikSCAT     Quick Scatterometer
  JAXA            Japan Aerospace Exploration Agency                    RAOBCORE     Radiosonde    Observation     Correction    using
  JMA             Japan Meteorological Agency                                        Reanalyses

  JRA-55          Japanese 55-year Reanalysis Project                   RICH         Radiosonde Innovation Composite Homogeniza-
                                                                                     tion
  LDAS            Land Data Assimilation System
                                                                        RISE         Radiosonde adjustments with solar elevation
  LEO             Low Earth Orbit
                                                                                     dependence
  MACC            Monitoring Atmospheric Composition and Cli-
                                                                        RRTMG        Rapid Radiative Transfer Model for GCMs
                  mate
                                                                        RTTOV        Radiative Transfer for TOVS
  MARS            ECMWF Meteorological Archival and Retrieval
                  System                                                SARAL        Satellite with ARGOS and Altika

  McICA           Monte Carlo Independent Column Approximation          SBUV         Solar Backscattered UltraViolet

  MERRA-2         Modern-Era Retrospective analysis for Research        SCIAMACHY Scanning Imaging Absorption Spectrometer for
                  and Applications, Version 2-2                                   Atmospheric Cartography

  METAR           Meteorological Aerodrome Reports                      SEKF         Simplified Extended Kalman Filter

  METEOSAT Meteorological Satellite                                     SETTLS       Stable Extrapolation Two-Time-Level Scheme

  METOP           Meteorological Operational Satellite                  SIC          Sea Ice Concentration

  MHS             Microwave Humidity Sounder                            SSM/I        Special Sensor Microwave/Imager

  MIPAS           Michelson Interferometer for Passive Atmospheric      SSMI/S       Special Sensor Microwave Imager/Sounder
                  Sounding                                              SST          Sea Surface Temperature
  MLS             Microwave Limb Sounder                                SSU          Stratospheric Sounding Unit
  MODIS           Moderate Resolution Imaging Spectroradiometer         SSW          Sudden Stratospheric Warming
  MSU             Microwave Sounding Unit                               SYNOP        Surface Synoptic Report
  MTSAT           Multifunctional Transport Satellite                   TEI          Total Energy Input
  MWHS            Microwave Humidity Sounder                            TEMP         Report from radiosounding
  MWHS2           Microwave Humidity Sounder 2                          TESSEL       Tiled ECMWF Scheme for Surface Exchanges
  NASA            National Aeronautics and Space Administration                      over Land
                  (USA)                                                 TIROS        Television Infrared Observation Satellite
  NASDA           National Space Development Agency (Japan)             TMI          TRMM Microwave Imager
  NCEP            National Centers for Environmental Prediction         TOA          Top Of Atmosphere
                  (USA)
                                                                        TOMS         Total Ozone Mapping Spectrometer
  NESDIS          National Environmental Satellite, Data, and Infor-
                  mation Service (USA)                                  TOVS         TIROS Operational Vertical Sounder

  NEXRAD          Next-Generation Radar Network                         TRMM         Tropical Rainfall Measuring Mission
```

<a id="pdf-page-44"></a>
## PDF page 44

```text
                                                                                                                              1477870x, 2020, 730, Downloaded from https://rmets.onlinelibrary.wiley.com/doi/10.1002/qj.3803, Wiley Online Library on [09/11/2026]. See the Terms and Conditions (https://onlinelibrary.wiley.com/terms-and-conditions) on Wiley Online Library for rules of use; OA articles are governed by the applicable Creative Commons License
2042                                                                                                        HERSBACH et al.


  TA B L E 8      Glossary                                        many people across ECMWF and from many collab-
       Acronym Description                                        orations. ECMWF implements the Copernicus Climate
                                                                  Change Service on behalf of the European Union, and
       TSI      Total Solar Irradiance
                                                                  ERA5 was produced with funding from this Service. The
       UCAR     University Corporation        for   Atmospheric   EU, through the 7th Framework Programme, supported
                Research (USA)
                                                                  the ERA-CLIM and ERA-CLIM2 projects which served
       UNFCCC   United Nations Framework Convention on Cli-       as precursors to the ERA5 reanalysis. The efforts of the
                mate Change                                       many scientists involved in these projects is gratefully
       VarBC    Variational bias correction                       acknowledged. Preparation of ERA5 has been supported
       VTPR     Vertical Temperature Profiling Radiometer         by ECMWF staff, three of which were supported by the
                                                                  ERA-CLIM2 project, funded by the European Union's Sev-
       WCRP     World Climate Research Programme
                                                                  enth Framework Program under grant agreement 607029,
       WMO      World Meteorological Organisation
                                                                  two of which were funded by EUMETSAT, and by staff sec-
       20CR     Twentieth Century Reanalysis                      ondments from NCAS, a NERC Collaborative Centre, and
       4D-Var   Four-Dimensional Variational data assimilation    the JMA. ERA5 benefits from the usage of a large num-
                                                                  ber of reprocessed datasets that were prepared by CIMMS,
                                                                  ESA, EUMETSAT Satellite Application Facilities (SAF),
    ERA5 uncertainty estimates are based on the spread            JMA, NASA, NASDA, NOAA, TU Wien and UCAR. The
in the EDA component which mainly samples random                  Copernicus (2019) ozone data were downloaded from the
error (although the perturbed HadISST2 realizations do            C3S CDS. In addition, we thank three reviewers for their
introduce long-term correlations near the surface). More          valuable feedback.
information is desirable on systematic errors which, for
example, capture and explain large-scale and long-term            ORCID
systematic differences with respect to other datasets.            Hans Hersbach https://orcid.org/0000-0001-5330-7071
    Following user requirement analyses from communi-             Joaquín Muñoz-Sabater https://orcid.org/0000-0002-
ties, a large part of the preparation for future C3S reanaly-     5997-290X
sis are being addressed at ECMWF, while part of the work          Julien Nicolas https://orcid.org/0000-0003-0518-100X
takes place via external C3S contracts with other European        Dinand Schepers https://orcid.org/0000-0002-2611-
organisations and includes wider international collabora-         487X
tions. This includes a considerable effort by EUMETSAT            Adrian Simmons https://orcid.org/0000-0002-7327-
on the reprocessing of a large number of satellite datasets       6310
for usage in future reanalysis. Support for climate reanal-       Saleh Abdalla https://orcid.org/0000-0003-4469-7949
ysis regarding satellite data rescue has been initiated, as       Xavier Abellan https://orcid.org/0000-0002-1999-1823
is the development and maintenance of quality-controlled          Gianpaolo Balsamo https://orcid.org/0000-0002-1745-
global databases containing all known digitised in situ           3634
upper-air weather observations. These will contain meta-          Peter Bechtold https://orcid.org/0000-0002-1967-3382
data and information needed for DA such as bias adjust-           Gionata Biavati https://orcid.org/0000-0002-1675-6967
ments and uncertainty estimates. In addition, a set of            Jean Bidlot https://orcid.org/0000-0001-7423-5118
services to improve access to available in situ instrumental      Giovanna De Chiara https://orcid.org/0000-0002-4540-
data records and data streams from observing networks is          0687
in place, as needed for monitoring climate change and to          Dick Dee https://orcid.org/0000-0002-8321-9125
support climate science.                                          Michail Diamantakis https://orcid.org/0000-0003-
    All these developments and data will feed into                2279-9717
the next generation of global reanalysis (ERA6), which            Johannes Flemming https://orcid.org/0000-0003-4880-
is to be based on a coupled atmosphere–ocean sys-                 5329
tem. It is foreseen that, until completion of this new            Richard Forbes https://orcid.org/0000-0002-3596-8287
full-observing-system reanalysis, ERA5 will be updated            Manuel Fuentes https://orcid.org/0000-0003-1544-9612
into the mid-2020s.                                               Leo Haimberger https://orcid.org/0000-0002-0379-6353
                                                                  Sean Healy https://orcid.org/0000-0003-4810-9593
ACKNOWLEDGMENTS                                                   Robin J. Hogan https://orcid.org/0000-0002-3180-5157
Reanalysis touches on a large number of activities at             Marta Janisková https://orcid.org/0000-0003-2644-
ECMWF and its success relies on the efforts from many,            8068
```

<a id="pdf-page-45"></a>
## PDF page 45

```text
                                                                                                                                                      1477870x, 2020, 730, Downloaded from https://rmets.onlinelibrary.wiley.com/doi/10.1002/qj.3803, Wiley Online Library on [09/11/2026]. See the Terms and Conditions (https://onlinelibrary.wiley.com/terms-and-conditions) on Wiley Online Library for rules of use; OA articles are governed by the applicable Creative Commons License
HERSBACH et al.                                                                                                                               2043



Sarah Keeley https://orcid.org/0000-0002-8046-765X                            ECMWF model: verification from field site to terrestrial water
Patrick Laloyaux https://orcid.org/0000-0003-2808-                            storage and impact in the Integrated Forecast System. Jour-
0463                                                                          nal of Hydrometeorology, 10, 623–643. https://doi.org/10.1175/
Cristina Lupu https://orcid.org/0000-0003-3530-8104                           2008JHM1068.1
                                                                           Bechtold, P., Köhler, M., Jung, T., Doblas-Reyes, F., Leutbecher, M.,
Patricia de Rosnay https://orcid.org/0000-0002-7374-
                                                                              Rodwell, M.J., Vitart, F. and Balsamo, G. (2008) Advances in
3820                                                                          simulating atmospheric variability with the ECMWF model: from
Freja Vamborg https://orcid.org/0000-0003-3092-0775                           synoptic to decadal time-scales. Quarterly Journal of the Royal
Sebastien Villaume https://orcid.org/0000-0002-3041-                          Meteorological Society, 134, 1337–1351.
                                                                           Bechtold, P., Semane, N., Lopez, P., Chaboureau, J.-P., Beljaars, A.
076X
                                                                              and Bormann, N. (2014) Representing equilibrium and nonequi-
Jean-Noël Thépaut https://orcid.org/0000-0003-3214-                           librium convection in large-scale models. Journal of the Atmo-
5266                                                                          spheric Sciences, 71(2), 734–753.
                                                                           Becker, A., Finger, P., Meyer-Christoffer, A., Rudolf, B., Schamm, K.,
                                                                              Schneider, U. and Ziese, M. (2013) A description of the global
REFERENCES                                                                    land-surface precipitation data products of the Global Precipita-
Adler, R.F., Huffman, G.J., Chang, A., Ferraro, R., Xie, P.-P.,               tion Climatology Centre with sample applications including cen-
   Janowiak, J., Rudolf, B., Schneider, U., Curtis, S., Bolvin, D., Gru-      tennial (trend) analysis from 1901–present. Earth System Science
   ber, A., Susskind, J., Arkin, P. and Nelkin, E. (2003) The version-2       Data, 5(1), 71–99.
   global precipitation climatology project (GPCP) monthly precipi-        Belmonte Rivas, M. and Stoffelen, A. (2019) Characterizing
   tation analysis (1979–present). Journal of Hydrometeorology, 4(6),         ERA-Interim and ERA5 surface wind biases using ASCAT. Ocean
   1147–1167                                                                  Science, 15(3), 831–852. https://doi.org/10.5194/os-15-831-2019
Ahlgrimm, M. and Forbes, R. (2014) Improving the representation            Bengtsson, L., Kanamitsu, M., Kållberg, P.W. and Uppala, S.M. (1982)
   of low clouds and drizzle in the ECMWF model based on ARM                  FGGE 4-dimensional data assimilation at ECMWF. Bulletin of the
   observations from the Azores. Monthly Weather Review, 142(2),              American Meteorological Society, 63, 29–43.
   668–685.                                                                Berrisford, P., Kållberg, P., Kobayashi, S., Dee, D.P., Uppala, S.M.,
Albergel, C., Balsamo, G., de Rosnay, P., Muñoz Sabater, J. and               Simmons, A.J., Poli, P. and Sato, H. (2011) Atmospheric conser-
   Boussetta, S. (2012) A bare ground evaporation revision in the             vation properties in ERA-Interim. Quarterly Journal of the Royal
   ECMWF land-surface scheme: evaluation of its impact using                  Meteorological Society, 137, 1381–1399.
   ground soil moisture and satellite microwave data. Hydrology and        Bidlot, J.-R. (2012). Present status of wave forecasting at ECMWF,
   Earth System Sciences, 16, 3607–3620. https://doi.org/10.5194/             pp. 25–27 in Workshop on Ocean Waves, ECMWF, Reading, UK.
   hess-16-3607-2012                                                       Blunden, J. and Arndt, D.S. (2019) State of the Climate in 2018.
Allan, R.P., Liu, C., Loeb, N.G., Palmer, M.D., Roberts, M., Smith, D.        Bulletin of the American Meteorological Society, 100(9), S1–S305.
   and Vidale, P.-L. (2014) Changes in global net radiative imbal-            https://doi.org/10.1175/2019BAMSStateoftheClimate.1
   ance 1985–2012. Geophysical Research Letters, 41(15), 5588–5597.        Bojinski, S., Verstraete, M., Peterson, T.C., Richter, C., Simmons, A.
   https://doi.org/10.1002/2014GL060962                                       and Zemp, M. (2014) The concept of essential climate variables
Anderson, E. and Järvinen, H. (1999) Variational quality con-                 in support of climate research, applications, and policy. Bulletin
   trol. Quarterly Journal of the Royal Meteorological Society, 125,          of the American Meteorological Society, 95(9), 1431–1443.
   697–722.                                                                Bonavita, M., Hólm, E.V., Isaksen, L. and Fisher, M. (2016) The evo-
Auligné, T., McNally, A.P. and Dee, D.P. (2007) Adaptive bias cor-            lution of the ECMWF hybrid data assimilation system. Quarterly
   rection for satellite data in a numerical weather prediction sys-          Journal of the Royal Meteorological Society, 142, 287–303.
   tem. Quarterly Journal of the Royal Meteorological Society, 133,        Bormann, N., Fouilloux, A. and Bell, W. (2012). Evaluation and
   631–642.                                                                   assimilation of ATMS data in the ECMWF system. Technical
Balmaseda, M.A., Mogensen, K. and Weaver, A.T. (2013) Evalua-                 Memorandum 689, ECMWF, Reading, UK.
   tion of the ECMWF ocean reanalysis system ORAS4. Quarterly              Bormann, N., Bonavita, M., Dragani, R., Eresmaa, R., Matricardi, M.
   Journal of the Royal Meteorological Society, 139, 1132–1161.               and McNally, A.P. (2015). Enhancing the impact of IASI obser-
Balmaseda, M.A., Vidard, A. and Anderson, D. (2008) The ECMWF                 vations through an updated observation error covariance matrix.
   Ocean Analysis System: ORA-S3. Monthly Weather Review, 136,                Technical Memorandum 756, ECMWF, Reading, UK.
   3018–3034.                                                              Bormann, N., Collard, A.D. and Bauer, P. (2009). Estimates of spa-
Balsamo, G., Albergel, C., Beljaars, A., Boussetta, S., Brun, E., Cloke,      tial and interchannel observation error characteristics for cur-
   H., Dee, D.P., Dutra, E., Muñoz Sabater, J., Pappenberger, F., de          rent sounder radiances for NWP. Technical Memorandum 600,
   Rosnay, P., Stockdale, T. and Vitart, F. (2015) ERA-Interim/Land:          ECMWF, Reading.
   a global land surface reanalysis data set. Hydrology and Earth          Bormann, N., Lupu, C., Geer, A.J., Lawrence, H., Weston, P.
   System Sciences, 19(1), 389–407.                                           and English, S.J. (2017). Assessment of the forecast impact
Balsamo, G., Salgado, R., Dutra, E., Boussetta, S., Stockdale, T.             of suface-sensitive microwave radiances over land and sea-ice.
   and Potes, M. (2012) On the contribution of lakes in predicting            Technical Memorandum 804, ECMWF, Reading, UK.
   near-surface temperature in a global weather forecasting model.         Boussetta, S., Balsamo, G., Beljaars, A., Kral, T. and Jarlan, L. (2013)
   Tellus A, 64(1). https://doi.org/10.3402/tellusa.v64i0.15829               Impact of a satellite-derived leaf area index monthly climatology
Balsamo, G., Viterbo, P., Beljaars, A., van den Hurk, B., Hirschi,            in a global numerical weather prediction model. International
   M., Betts, A. and Scipal, K. (2009) A revised hydrology for the            Journal of Remote Sensing, 34(9–10), 3520–3542.
```

<a id="pdf-page-46"></a>
## PDF page 46

```text
                                                                                                                                                      1477870x, 2020, 730, Downloaded from https://rmets.onlinelibrary.wiley.com/doi/10.1002/qj.3803, Wiley Online Library on [09/11/2026]. See the Terms and Conditions (https://onlinelibrary.wiley.com/terms-and-conditions) on Wiley Online Library for rules of use; OA articles are governed by the applicable Creative Commons License
2044                                                                                                                             HERSBACH et al.



Burrows, C. (2018). Assimilation of radiance observations from geo-           Tegtmeier, S., Wang, T., Wargan, K. and Wright, J.S. (2017) Assess-
   stationary satellites: first year report. EUMETSAT/ECMWF Fel-              ment of upper tropospheric and stratospheric water vapor and
   lowship Programme Research Report 47, ECMWF, Reading, UK.                  ozone in reanalyses as part of S-RIP. Atmospheric Chemistry
Cardinali, C., Pezzulli, S. and Anderson, E. (2004) Influence-matrix          and Physics, 17(20), 12743–12778. https://doi.org/10.5194/acp-
   diagnostic of a data assimilation system. Quarterly Journal of the         17-12743-2017
   Royal Meteorological Society, 130, 2767–2786.                           de Rosnay, P., Balsamo, G., Albergel, C., Muñoz Sabater, J. and
Cariolle, D. and Déqué, M. (1986) Southern Hemisphere                         Isaksen, L. (2014) Initialisation of land surface variables for
   medium-scale waves and total ozone disturbances in a spectral              numerical weather prediction. Surveys in Geophysics, 35(3),
   general circulation model. Journal of Geophysical Research, 91,            607–621. https://doi.org/10.1007/s10712-012-9207-x
   10825–10846.                                                            de Rosnay, P., Drusch, M., Vasiljevic, D., Balsamo, G., Albergel, C.
Cariolle, D. and Teyssèdre, H. (2007) A revised linear ozone photo-           and Isaksen, L. (2013) A simplified Extended Kalman Filter for
   chemistry parameterization for use in transport and general cir-           the global operational soil moisture analysis at ECMWF. Quar-
   culation models: multi-annual simulations. Atmospheric Chem-               terly Journal of the Royal Meteorological Society, 139, 1199–1213.
   istry and Physics Discussion, 7, 1655–1697.                                https://doi.org/10.1002/qj.2023
Chen, K., English, S.J., Bormann, N. and Zhu, J. (2014). Assessment        Dee, D.P. (2005) Bias and data assimilation. Quarterly Journal of the
   of FY-3A and FY-3B MWHS observations. ECMWF Technical                      Royal Meteorological Society, 131, 3323–3343.
   Memorandum 734, ECMWF, Reading.                                         Dee, D.P. and Uppala, S.M. (2009) Variational bias correction of
Collard, A.D. and McNally, A.P. (2009) The assimilation of Infrared           satellite radiance data in the ERA-Interim reanalysis. Quarterly
   Atmospheric Sounding Interferometer radiances at ECMWF.                    Journal of the Royal Meteorological Society, 135, 1830–1841.
   Quarterly Journal of the Royal Meteorological Society, 135,             Dee, D.P., Uppala, S.M., Simmons, A.J., Berrisford, P., Poli, P.,
   1044–1058. https://doi.org/10.1002/qj.410                                  Kobayashi, S., Andrae, U., Balmaseda, M.A., Balsamo, G., Bauer,
Compo, G.P., Whitaker, J.S. and Sardeshmukh, P.D. (2006) Fea-                 P., Bechtold, P., Beljaars, A.C.M., van de Berg, L., Bidlot, J.,
   sibility of a 100-year reanalysis using only surface pressure              Bormann, N., Delsol, C., Dragani, R., Fuentes, M., Geer, A.J.,
   data. Bulletin of the American Meteorological Society, 87(2),              Haimberger, L., Healy, S.B., Hersbach, H., Hólm, E.V., Isak-
   175–190.                                                                   sen, L., Kållberg, P., Köhler, M., Matricardi, M., McNally, A.P.,
Compo, G.P., Whitaker, J.S., Sardeshmukh, P.D., Matsui, N., Allan,            Monge-Sanz, B.M., Morcrette, J.-J., Park, B.-K., Peubey, C., de
   R.J., Yin, X., Gleason, B.E., Vose, R.S., Rutledge, G., Bessemoulin,       Rosnay, P., Tavolato, C., Thépaut, J.-N. and Vitart, F. (2011) The
   P., Brönnimann, S., Brunet, M., Crouthamel, R.I., Grant, A.N.,             ERA-Interim reanalysis: configuration and performance of the
   Groisman, P.Y., Jones, P.D., Kruk, M.C., Kruger, A.C., Marshall,           data assimilation system. Quarterly Journal of the Royal Meteoro-
   G.J., Maugeri, M., Mok, H.Y., Nordli, Ø., Ross, T.F., Trigo, R.M.,         logical Society, 137, 553–597.
   Wang, X.L., Woodruff, S.D. and Worley, S.J. (2011) The Twen-            Diamantakis, M. (2014) Improving ECMWF forecasts of sudden
   tieth Century Reanalysis Project. Quarterly Journal of the Royal           stratospheric warmings. ECMWF Newsletter, 141, 30–36.
   Meteorological Society, 137, 1–28.                                      Diamantakis, M. and Magnusson, L. (2016) Sensitivity of the
Copernicus (2019). Ozone monthly gridded data from 1970 to                    ECMWF model to semi-Lagrangian departure point iterations.
   present, Level 4, version 0021. Available at https://cds.climate.          Monthly Weather Review, 144(9), 3233–3250.
   copernicus.eu/portfolio/dataset/satellite-ozone; accessed 11            Donlon, C.J., Martin, M., Stark, J., Roberts-Jones, J., Fiedler, E. and
   April 2020.                                                                Wimmer, W. (2012) The operational sea surface temperature and
Courtier, P., Thépaut, J.-N. and Hollingsworth, A. (1994) A strategy          sea ice analysis (OSTIA) system. Remote Sensing of Environment,
   for operational implementation of 4D-Var, using an incremental             116, 140–158.
   approach. Quarterly Journal of the Royal Meteorological Society,        Dragani, R. (2009). Variational bias correction of satellite ozone data.
   120, 1367–1388.                                                            Technical Report R43.8/RD/0934, ECMWF, Reading, UK.
Cowtan, K. and Way, R.G. (2014) Coverage bias in the Had-                  Dragani, R. (2016) A comparative analysis of UV nadir-backscatter
   CRUT4 temperature series and its impact on recent temperature              and infrared limb-emission ozone data assimilation. Atmospheric
   trends. Quarterly Journal of the Royal Meteorological Society, 140,        Chemistry and Physics, 16(13), 8539–8557.
   1935–1944.                                                              Dragani, R. and McNally, A.P. (2013) Operational assimilation of
Cram, T.A., Compo, G.P., Yin, X., Allan, R.J., McColl, C., Vose, R.S.,        ozone-sensitive infrared radiances at ECMWF. Quarterly Journal
   Whitaker, J.S., Matsui, N., Ashcroft, L., Auchmann, R., Besse-             of the Royal Meteorological Society, 139, 2068–2080.
   moulin, P., Brandsma, T., Brohan, P., Brunet, M., Comeaux, J.,          Durack, P.J. and Wijffels, S.E. (2010) Fifty-year trends in global ocean
   Crouthamel, R., Gleason Jr, B.E., Groisman, P.Y., Hersbach, H.,            salinities and their relationship to broad-scale warming. Journal
   Jones, P.D., Jónsson, T., Jourdain, S., Kelly, G.A., Knapp, K.R.,          of Climate, 23(16), 4342–4362.
   Kruger, A., Kubota, H., Lentini, G., Lorrey, A., Lott, N., Lubker,      Dutra, E., Balsamo, G., Viterbo, P., Miranda, P.M.A., Beljaars, A.,
   S.J., Luterbacher, J., Marshall, G.J., Maugeri, M., Mock, C.J., Mok,       Schär, C. and Elder, K. (2010) An improved snow scheme for the
   H.Y., Nordli, Ø., Rodwell, M.J., Ross, T.F., Schuster, D., Srnec, L.,      ECMWF land surface model: description and offline validation.
   Valente, M.A., Vizi, Z., Wang, X.L., Westcott, N., Woollen, J.S. and       Journal of Hydrometeorology, 11(4), 899–916. https://doi.org/10.
   Worley, S.J. (2015) The international surface pressure databank            1175/2010JHM1249.1
   version 2. Geoscience Data Journal, 2(1), 31–46. https://doi.org/       Dutra, E., Stepanenko, V., Balsamo, G., Viterbo, P., Miranda, P.,
   10.1002/gdj3.25                                                            Mironov, D. and Schär, C. (2009). Impact of lakes on the ECMWF
Davis, S.M., Hegglin, M.I., Fujiwara, M., Dragani, R., Harada, Y.,            surface scheme. ECMWF Technical Memorandum 608, ECMWF,
   Kobayashi, C., Long, C., Manney, G.L., Nash, E.R., Potter, G.L.,           Reading, UK.
```

<a id="pdf-page-47"></a>
## PDF page 47

```text
                                                                                                                                                     1477870x, 2020, 730, Downloaded from https://rmets.onlinelibrary.wiley.com/doi/10.1002/qj.3803, Wiley Online Library on [09/11/2026]. See the Terms and Conditions (https://onlinelibrary.wiley.com/terms-and-conditions) on Wiley Online Library for rules of use; OA articles are governed by the applicable Creative Commons License
HERSBACH et al.                                                                                                                              2045



DWD (2000). Bewertung der Orkanwetterlage am 26.12.1999 aus kli-             Research and Applications, version 2 (MERRA-2). Journal of
   matologischer Sicht. Available at: http://www.wetter-extrem.de/           Climate, 30(14), 5419–5454.
   stuerme/lothar/orkan_lothar.pdf; accessed 11 April 2020.               Gibson, J.K., Kållberg, P., Uppala, S.M., Hernandez, A., Nomura,
Eastwood, S., Lavergne, T. and Tonboe, R. (2014). Algorithm The-             A. and Serrano, E. (1999). ECMWF re-analysis project report 1,
   oretical Basis Document for the OSI SAF global reprocessed                ERA-15 description (version 2). Technical Report, ECMWF,
   sea ice concentration product, version 1.1. EUMETSAT Satellite            Reading, UK.
   Application Facilities, Darmstadt, Germany.                            Graham, R.M., Hudson, S.R. and Maturilli, M. (2019) Improved Per-
ECMWF R&D (2016). IFS documentation cy41r2. https://www.                     formance of ERA5 in Arctic Gateway Relative to Four Global
   ecmwf.int/en/publications/ifs-documentation; accessed 11 April            Atmospheric Reanalyses. Geophysical Research Letters, 46(11),
   2020.                                                                     6138–6147. https://doi.org/10.1029/2019GL082781
Eresmaa, R., Letertre-Danczak, J., Lupu, C., Bormann, N. and              Haimberger, L., Tavolato, C. and Sperka, S. (2008) Toward elimina-
   McNally, A.P. (2017) The assimilation of Cross-track Infrared             tion of the warm bias in historic radiosonde temperature records:
   Sounder radiances at ECMWF. Quarterly Journal of the Royal                some new results from a comprehensive intercomparison of
   Meteorological Society, 143, 3177–3188. https://doi.org/10.1002/          upper-air data. Journal of Climate, 21, 4587–4606.
   qj.3171                                                                Haimberger, L., Tavolato, C. and Sperka, S. (2012) Homogenization
Fennig, K., Schroeder, M. and Hollmann, R. (2017). Funda-                    of the global radiosonde temperature dataset through combined
   mental climate data record of microwave imager radiances,                 comparison with reanalysis background series and neighboring
   edition 3. Technical Report, Satellite Application Facility on            stations. Journal of Climate, 25, 8108–8131.
   Climate Monitoring, EUMETSAT, Darmstadt, Germany, DOI                  Hansen, J., Ruedy, R., Sato, M. and Lo, K. (2010) Global surface
   10.5676/EUM_SAF_CM/FCDR_MWI/V003, (to appear in print).                   temperature change. Reviews of Geophysics, 48(4)
Fiorino, M. (2004). A multi-decadal daily sea surface temperature         Healy, S.B., Eyre, J., Hamrud, M. and Thépaut, J.-N. (2007) Assimilat-
   and sea ice concentration data set for the ERA-40 reanalysis.             ing GPS radio occultation measurements with two-dimensional
   Technical Report 12, ECMWF, Reading, UK.                                  bending angle observation operators. Quarterly Journal of the
Fisher, M. (2003). Background error covariance modelling. pp. 45–63          Royal Meteorological Society, 133, 1213–1227. https://doi.org/10.
   in Seminar on Recent Developments in Data Assimilation for                1002/qj.63
   Atmosphere and Ocean. ECMWF, Reading, UK.                              Healy, S.B. (2011) Refractivity coefficients used in the assimilation
Flemming, J., Benedetti, A., Inness, A., Engelen, R.J., Jones, L., Hui-      of GPS radio occultation measurements. Journal of Geophysical
   jnen, V., Remy, S., Parrington, M., Suttie, M., Bozzo, A., Peuch,         Research, 116. https://doi.org/10.1029/2010JD014013
   V.-H., Akritidis, D. and Katragkou, E. (2017) The CAMS interim         Hersbach, H. (2010) Comparison of C-band scatterometer CMOD5.N
   reanalysis of carbon monoxide, ozone and aerosol for 2003–2015.           equivalent neutral winds with ECMWF. Journal of Atmospheric
   Atmospheric Chemistry and Physics, 17(3), 1945–1983.                      and Oceanic Technology, 27(4), 721–736.
Forbes, R.M. and Tompkins, A.M. (2011) An improved representa-            Hersbach, H. (2019) ECMWF's ERA5 reanalysis extends back to
   tion of cloud and precipitation. ECMWF Newsletter, 129, 13–18.            1979. ECMWF Newsletter, 158, 1
Forbes, R.M. and Ahlgrimm, M. (2014) On the representation of             Hersbach, H., Peubey, C., Simmons, A.J., Berrisford, P., Poli, P. and
   high-latitude boundary-layer mixed-phase cloud in the ECMWF               Dee, D.P. (2015) ERA-20CM: a twentieth-century atmospheric
   global model. Monthly Weather Review, 142(9), 3425–3445.                  model ensemble. Quarterly Journal of the Royal Meteorological
Forbes, R.M., Tompkins, A.M. and Untch, A. (2011). A new prog-               Society, 141, 2350–2375.
   nostic bulk microphysics scheme for the IFS. ECMWF Technical           Hersbach, H., Brönnimann, S., Haimberger, L., Mayer, M., Villiger,
   Memorandum 649, ECMWF, Reading, UK.                                       L., Comeaux, J., Simmons, A.J., Dee, D.P., Jourdain, S., Peubey,
Gauthier, P. and Thépaut, J.-N. (2001) Impact of the digital filter          C., Poli, P., Rayner, N.A., Sterin, A.M., Stickler, A., Valente, M.A.
   as a weak constraint in the preoperational 4D-VAR assimila-               and Worley, S.J. (2017) The potential value of early (1939–1967)
   tion system of Météo-France. Monthly Weather Review, 129(8),              upper-air data in atmospheric climate reanalysis. Quarterly Jour-
   2089–2102.                                                                nal of the Royal Meteorological Society, 143, 1197–1210.
Geer, A.J., Baordo, F., Bormann, N., English, S.J., Kazumori, M.,         Hersbach, H., de Rosnay, P., Bell, B., Schepers, D., Simmons, A.J.,
   Lawrence, H., Lean, P., Lonitz, K. and Lupu, C. (2017) The grow-          Soci, C., Abdalla, S., Balmaseda, M.A., Balsamo, G., Bechtold, P.,
   ing impact of satellite observations sensitive to humidity, cloud         Berrisford, P., Bidlot, J., de Boisséson, E., Bonavita, M., Browne,
   and precipitation. Quarterly Journal of the Royal Meteorological          P., Buizza, R., Dahlgren, P., Dee, D.P., Dragani, R., Diamantaki,
   Society, 143, 3189–3206. https://doi.org/10.1002/qj.3172                  M., Flemming, J., Forbes, R., Geer, A.J., Haiden, T., Hólm, E.V.,
Geer, A.J., Bauer, P. and Bormann, N. (2010) Solar biases in                 Haimberger, L., Hogan, R., Horányi, A., Janisková, M., Laloyaux,
   microwave imager observations assimilated at ECMWF.                       P., Lopez, P., Muñoz Sabater, J., Peubey, C., Radu, R., Richard-
   IEEE Transactions on Geoscience and Remote Sensing, 48(6),                son, D., Thépaut, J.-N., Vitart, F., Yang, X., Zsótér, E. and Zuo, H.
   2660–2669. June                                                           (2018). Operational global reanalysis: progress, future directions
Gelaro, R., McCarty, W., Suárez, M.J., Todling, R., Molod, A., Takacs,       and synergies with NWP. ERA Report Series no. 27, ECMWF,
   L., Randles, C.A., Darmenov, A., Bosilovich, M.G., Reichle, R.,           Reading, UK.
   Wargan, K., Coy, L., Cullather, R., Draper, C., Akella, S., Buchard,   Hewson, T.D. and Neu, U. (2015) Cyclones, windstorms and the
   V., Conaty, A., da Silva, A.M., Gu, W., Kim, G.-K., Koster, R.,           IMILAST project. Tellus A, 67(1), 27128
   Lucchesi, R., Merkova, D., Nielsen, J.E., Partyka, G., Pawson,         Hirahara, S., Balmaseda, M.A., de Boisseson, E. and Hersbach, H.
   S., Putman, W., Rienecker, M., Schubert, S.D., Sienkiewicz, M.            (2016). Sea surface temperature and sea ice concentration for
   and Zhao, B. (2017) The Modern-Era Retrospective analysis for             ERA5. ERA Report Series no. 26, ECMWF, Reading, UK.
```

<a id="pdf-page-48"></a>
## PDF page 48

```text
                                                                                                                                                       1477870x, 2020, 730, Downloaded from https://rmets.onlinelibrary.wiley.com/doi/10.1002/qj.3803, Wiley Online Library on [09/11/2026]. See the Terms and Conditions (https://onlinelibrary.wiley.com/terms-and-conditions) on Wiley Online Library for rules of use; OA articles are governed by the applicable Creative Commons License
2046                                                                                                                              HERSBACH et al.



Hirons, L., Inness, P., Vitart, F. and Bechtold, P. (2013) Understand-      Janssen, P.A.E.M. and Bidlot, J. (2009). On the extension of the freak
    ing advances in the simulation of intraseasonal variability in the         wave warning system and its verification. Techical Memorandum
    ECMWF model. Part II: the application of process-based diag-               588, ECMWF, Reading, UK.
    nostics. Quarterly Journal of the Royal Meteorological Society, 139,    Kalverla, P.C., Duncan, J.B.J.r., Steeneveld, G.-J. and Holtslag, A.A.M.
    1427–1444.                                                                 (2019) Low-level jets over the North Sea based on ERA5 and
Hogan, R.J. and Bozzo, A. (2015) Mitigating errors in surface tem-             observations: together they do better. Wind Energy Science, 4(2),
    perature forecasts using approximate radiation updates. Journal            193–209.
    of Advances in Modeling Earth Systems, 7, 836–853.                      Karl, T.R., Arguez, A., Huang, B., Lawrimore, J.H., McMahon,
Hogan, R.J. and Hirahara, S. (2016) Effect of solar zenith angle spec-         J.R., Menne, M.J., Peterson, T.C., Vose, R.S. and Zhang, H.-M.
    ification in models on mean shortwave fluxes and stratospheric             (2015) Possible artifacts of data biases in the recent global sur-
    temperatures. Geophysical Research Letters, 43, 482–488.                   face warming hiatus. Science, 348, 1469–1472. https://doi.org/10.
Horányi, A. (2017) Some aspects on the use and impact of observa-              1126/science.aaa5632
    tions in the ERA5 Copernicus Climate Change Service reanalysis.         Kazumori, M., Geer, A.J. and English, S.J. (2016) Effects of all-sky
    Idojaras, 121(4), 329–344.                                                 assimilation of GCOM-W/AMSR2 radiances in the ECMWF
Huffman, G.J., Adler, R.F., Bolvin, D.T. and Nelkin, E.J. (2010).              numerical weather prediction system. Quarterly Journal of the
    The TRMM Multi-satellite Precipitation Analysis (TMPA), Chap-              Royal Meteorological Society, 142, 721–737. https://doi.org/10.
    ter 1 in Satellite Rainfall Applications for Surface Hydrology.            1002/qj.2669
    Gebremichael, M., Hossain, F. (eds) Springer, Berlin.                   Kobayashi, S., Matricardi, M., Dee, D.P. and Uppala, S.M. (2009)
Iacono, M.J., Delamere, J.S., Mlawer, E.J., Shephard, M.W., Clough,            Toward a consistent reanalysis of the upper stratosphere based on
    S.A. and Collins, W.D. (2008) Radiative forcing by long-lived              radiance measurements from SSU and AMSU-A. Quarterly Jour-
    greenhouse gases: calculations with the AER radiative transfer             nal of the Royal Meteorological Society, 135, 2086–2099. https://
    models. Journal of Geophysical Research: Atmospheres, 113(D13).            doi.org/10.1002/qj.514
    https://doi.org/10.1029/2008JD009944                                    Kobayashi, S., Ota, Y., Harada, Y., Ebita, A., Moriya, M., Onoda, H.,
Ide, K., Courtier, P., Ghil, M. and Lorenc, A.C. (1997) Uni-                   Onogi, K., Kamahori, H., Kobayashi, C., Endo, H., Miyaoka, K.
    fied notation for data assimilation: operational, sequential and           and Takahashi, K. (2015) The JRA-55 reanalysis: general speci-
    variational. Journal of the Meteorological Society of Japan, 39,           fications and basic characteristics. Journal of the Meteorological
    2038–2052.                                                                 Society of Japan. Series II, 93(1), 5–48. https://doi.org/10.2151/
Ingleby, B., Isaksen, L., Kral, T., Haiden, T. and Dahoui, M. (2018)           jmsj.2015-001
    Improved use of atmospheric in situ data. ECMWF Newsletter,             Köopken, C., Thépaut, J.-N. and Kelly, G.A. (2003). Assimilation
    155, 20–25.                                                                of Geostationary WV Radiances from GOES and Meteosat
Ingleby, B., Pauley, P., Kats, A., Ator, J., Keyser, D., Doerenbecher,         at ECMWF. EUMETSAT/ECMWF Fellowship Programme
    A., Fucile, E., Hasegawa, J., Toyoda, E., Kleinert, T., Qu, W.,            Research Report 14, ECMWF, Reading, UK.
    St. James, J., Tennant, W. and Weedon, R. (2016) Progress toward        Krzeminski, B., Bormann, N., Kelly, G.A., McNally, A.P. and Bauer,
    high-resolution, real-time radiosonde reports. Bulletin of the             P. (2009). Revision of the HIRS cloud detection at ECMWF.
    American Meteorological Society, 97(11), 2149–2161.                        EUMETSAT/ECMWF Fellowship Programme Research Report
Inness, A., Ades, M., Agustí-Panareda, A., Barré, J., Benedictow, A.,          19, ECMWF, Reading, UK.
    Blechschmidt, A.-M., Dominguez, J.J., Engelen, R., Eskes, H.,           Laloyaux, P., de Boisseson, E., Balmaseda, M.A., Bidlot, J.-R., Broen-
    Flemming, J., Huijnen, V., Jones, L., Kipling, Z., Massart, S., Par-       nimann, S., Buizza, R., Dalhgren, P., Dee, D.P., Haimberger,
    rington, M., Peuch, V.-H., Razinger, M., Remy, S., Schulz, M.              L., Hersbach, H., Kosaka, Y., Martin, M., Poli, P., Rayner, N.,
    and Suttie, M. (2019) The CAMS reanalysis of atmospheric com-              Rustemeier, E. and Schepers, D. (2018) CERA-20C: a coupled
    position. Atmospheric Chemistry and Physics, 19(6), 3515–3556.             reanalysis of the twentieth century. Journal of Advances in Mod-
    https://doi.org/10.5194/acp-19-3515-2019                                   eling Earth Systems, 10(5), 1172–1195. https://doi.org/10.1029/
Inness, A., Baier, F., Benedetti, A., Bouarar, I., Chabrillat, S., Clark,      2018MS001273
    H., Clerbaux, C., Coheur, P., Engelen, R., Errera, Q., Flemming,        Laloyaux, P., Bonavita, M., Dahoui, M., Farnan, J., Healy, S.B., Hölm,
    J., George, M., Granier, C., Hadji-Lazaro, J., Huijnen, V., Hurt-          E.V. and Lang, S.T.K. (2020) Towards an unbiased stratospheric
    mans, D., Jones, L., Kaiser, J.W., Kapsomenakis, J., Lefever, K.,          analysis. Quarterly Journal of the Royal Meteorological Society.
    Leitão, J., Razinger, M., Richter, A., Schultz, M.G., Simmons, A.J.,       https://doi.org/10.1002/qj.3798
    Suttie, M., Stein, O., Thépaut, J.-N., Thouret, V., Vrekoussis, M.      Lawrence, H., Bormann, N., Geer, A.J., Lu, Q. and English, S.J. (2018)
    and Zerefos, C. (2013) The MACC reanalysis: an 8-year data set             Evaluation and assimilation of the Microwave Sounder MWHS-2
    of atmospheric composition. Atmospheric Chemistry and Physics,             onboard FY-3C in the ECMWF numerical weather prediction sys-
    13, 4073–4109.                                                             tem. IEEE Transactions on Geoscience and Remote Sensing, 56,
Isaksen, L., Bonavita, M., Buizza, R., Fisher, M., Haseler, J., Leut-          3333–3349.
    becher, M. and Raynaud, L. (2010). Ensemble of Data Assimila-           Lean, J., Rottman, G., Harder, J. and Kopp, G. (2005) Sorce contribu-
    tions at ECMWF. Technical Memorandum 636, ECMWF, Read-                     tions to new understanding of global change and solar variability.
    ing, UK.                                                                   Solar Physics, 230, 27–53.
Janisková, M. and Lopez, P. (2013). Linearized physics for data assim-      Letertre-Danczak, J. (2016). Monitoring and operational assim-
    ilation at ECMWF, pp. 251–286 in Data Assimilation for Atmo-               ilation of Himawari-9 clear-sky geostationary radiances.
    spheric, Oceanic and Hydrologic Applications, Vol. II. Park, S.K.,         Research Department Memorandum RD16-029, ECMWF,
    Xu, L. (eds), Springer, Berlin.                                            Reading, UK.
```

<a id="pdf-page-49"></a>
## PDF page 49

```text
                                                                                                                                                   1477870x, 2020, 730, Downloaded from https://rmets.onlinelibrary.wiley.com/doi/10.1002/qj.3803, Wiley Online Library on [09/11/2026]. See the Terms and Conditions (https://onlinelibrary.wiley.com/terms-and-conditions) on Wiley Online Library for rules of use; OA articles are governed by the applicable Creative Commons License
HERSBACH et al.                                                                                                                            2047



Leutbecher, M., Lock, S.-J., Ollinaho, P., Lang, S.T., Balsamo, G.,         overview. Journal of Geophysical Research: Atmospheres, 118(14),
   Bechtold, P., Bonavita, M., Christensen, H.M., Diamantakis, M.,          8032–8039. https://doi.org/10.1002/jgrd.50597
   Dutra, E., English, S., Fisher, M., Forbes, R.M., Goddard, J.,        Merchant, C.J., Embury, O., Roberts-Jones, J., Fiedler, E., Bulgin,
   Haiden, T., Hogan, R.J., Juricke, S., Lawrence, H., MacLeod,             C.E., Corlett, G.K., Good, S., McLaren, A., Rayner, N.A.,
   D., Magnusson, L., Malardel, S., Massart, S., Sandu, I., Smo-            Morak-Bozzo, S. and Donlon, C. (2014) Sea surface temperature
   larkiewicz, P.K., Subramanian, A., Vitart, F., Wedi, N. and              datasets for climate applications from Phase 1 of the European
   Weisheimer, A. (2017) Stochastic representations of model uncer-         Space Agency Climate Change Initiative (SST CCI). Geoscience
   tainties at ECMWF: state of the art and future vision. Quar-             Data Journal, 1(2), 179–191. https://doi.org/10.1002/gdj3.20
   terly Journal of the Royal Meteorological Society, 143, 2315–2339.    Mironov, D., Heise, E., Kourzeneva, E., Ritter, B., Schneider,
   https://doi.org/10.1002/qj.3094                                          N. and Terzhevik, A. (2010) Implementation of the lake
Long, C., Fujiwara, M., Davis, S.M., Mitchell, D.M. and Wright,             parameterisation scheme FLake into the numerical weather pre-
   C.J. (2017) Climatology and interannual variability of dynamic           diction model COSMO. Boreal Environment Research, 15(2)
   variables in multiple reanalyses evaluated by the SPARC Reanal-       Molteni, F., Stockdale, T., Balmaseda, M.A., Balsamo, G., Buizza,
   ysis Intercomparison Project (S-RIP). Atmospheric Chemistry and          R., Ferranti, L., Magnusson, L., Mogensen, K., Palmer, T.N. and
   Physics, 17(23)                                                          Vitart, F. (2011). The new ECMWF Seasonal Forecast System
Lopez, P. (2011) Direct 4D-Var assimilation of NCEP Stage IV                (System 4). Technical Memorandum 656, ECMWF, Reading, UK.
   radar and gauge precipitation data at ECMWF. Monthly Weather          Morcrette, J.-J. (1991) Radiation and cloud radiative properties in
   Review, 139, 2098–2116.                                                  the European Centre for Medium Range Weather Forecasts fore-
Lupu, C. and Geer, A.J. (2015). Operational Implementation of               casting system. Journal of Geophysical Research: Atmospheres,
   RTTOV-11 in the IFS. Technical Memorandum 636, ECMWF,                    96(D5), 9121–9132.
   Reading, UK.                                                          Morcrette, J.-J., Barker, H.W., Cole, J.N.S., Iacono, M.J. and Pin-
Lupu, C. and McNally, A.P. (2012). Assimilation of cloud-affected           cus, R. (2008) Impact of a new radiation package, McRad, in
   radiances from Meteosat-9 at ECMWF. EUMETSAT/ECMWF                       the ECMWF Integrated Forecasting System. Monthly Weather
   Fellowship Programme Research Report 25, ECMWF, Reading,                 Review, 136, 4773–4798.
   UK.                                                                   Morice, C.P., Kennedy, J.J., Rayner, N.A. and Jones, P.D. (2012) Quan-
Malardel, S. and Ricard, D. (2015) An alternative cell-averaged depar-      tifying uncertainties in global and regional temperature change
   ture point reconstruction for pointwise semi-Lagrangian trans-           using an ensemble of observational estimates: the HadCRUT4
   port schemes. Quarterly Journal of the Royal Meteorological Soci-        data set. Journal of Geophysical Research: Atmospheres, 117(D8).
   ety, 141, 2114–2126.                                                     https://doi.org/10.1029/2011JD017187
Manrique-Suñén, A., Nordbo, A., Balsamo, G., Beljaars, A. and            Muñoz-Sabater, J. (2019) First ERA5-Land dataset to be released this
   Mammarella, I. (2013) Representing land surface heterogeneity:           spring. ECMWF Newsletter, 159 8–9.
   offline analysis of the tiling method. Journal of Hydrometeorology,   Munro, R., Kopken, C., Kelly, G.A., Thépaut, J.-N. and Saunders, R.
   14(3), 850–867. https://doi.org/10.1175/JHM-D-12-0108.1                  (2004) Characterization of the impact of geostationary clear-sky
Maycock, A.C., Randel, W.J., Steiner, A.K., Karpechko, A.Y., Christy,       radiances on wind analyses in a 4D-Var context. Quarterly Journal
   J., Saunders, R., Thompson, D.W.J., Zou, C.-Z., Chrysanthou,             of the Royal Meteorological Society, 130, 2293–2313.
   A., Abraham, N.L., Akiyoshi, H., Archibald, A.T., Butchart, N.,       Nash, J. and Saunders, R. (2015) A review of Stratospheric Sound-
   Chipperfield, M., Dameris, M., Deushi, M., Dhomse, S., Gen-              ing Unit radiance observations for climate trends and reanaly-
   ova, G.D., Jackel, P., Kinnison, D.E., Kirner, O., Ladstdter, F.,        ses. Quarterly Journal of the Royal Meteorological Society, 141,
   Michou, M., Morgenstern, O., O'Connor, F., Oman, L., Pitari, G.,         2103–2113.
   Plummer, D.A., Revell, L.E., Rozanov, E., Stenke, A., Visioni, D.,    NOAA (2006). 2-Minute Gridded Global Relief Data (ETOPO2) v2.
   Yamashita, Y. and Zeng, G. (2018) Revisiting the mystery of recent       National Geophysical Data Center, NOAA, Asheville, NC.
   stratospheric temperature trends. Geophysical Research Letters,       Olauson, J. (2018) ERA5: the new champion of wind power mod-
   45(18), 9919–9933. https://doi.org/10.1029/2018GL078035                  elling?. Renewable Energy, 126, 322–331.
Mayer, M. and Haimberger, L. (2012) Poleward atmospheric energy          Orr, A., Bechtold, P., Scinocca, J., Ern, M. and Janisková, M.
   transports and their variability as evaluated from ECMWF reanal-         (2010) Improved middle atmosphere climate and forecasts
   ysis data. Journal of Climate, 25(2), 734–752.                           in the ECMWF model through a non-orographic gravity
Mayer, M., Tietsche, S., Haimberger, L., Tsubouchi, T., Mayer, J. and       wave drag parameterization. Journal of Climate, 23(22),
   Zuo, H. (2019) An improved estimate of the coupled Arctic energy         5905–5926.
   budget. Journal of Climate, 32, 7915–7934.                            Penny, S.G., Akella, S., Buehner, M., Chevallier, M., Counillon, F.,
McNally, A.P. and Watts, P.D. (2003) A cloud detection algorithm for        Draper, C., Frolov, S., Fujii, Y., Karspeck, A., Kumar, A., Laloy-
   high-spectral-resolution infrared sounders. Quarterly Journal of         aux, P., Mahfouf, J.-F., Martin, M., Peña, M., de Rosnay, P., Subra-
   the Royal Meteorological Society, 129, 3411–3423. https://doi.org/       manian, A., Tardif, R., Wang, Y. and Wu, X. (2017). Coupled data
   10.1256/qj.02.208                                                        assimilation for Integrated Earth System Analysis and Prediction:
McNally, A.P., Watts, P.D., Smith, J.A., Engelen, R., Kelly, G.A.,          Goals, challenges, and recommendations. WWRP report 2017-3,
   Thpaut, J.-N. and Matricardi, M. (2006) The assimilation of AIRS         WMO, Geneva, Switzerland.
   radiance data at ECMWF. Quarterly Journal of the Royal Meteo-         Peubey, C. and McNally, A.P. (2009) Characterization of the impact
   rological Society, 132, 935–957. https://doi.org/10.1256/qj.04.171       of geostationary clear-sky radiances on wind analyses in a 4D-Var
McPeters, R.D., Bhartia, P., Haffner, D., Labow, G. and Flynn,              context. Quarterly Journal of the Royal Meteorological Society, 135,
   L. (2013) The version 8.6 SBUV ozone data record: an                     1863–1873.
```

<a id="pdf-page-50"></a>
## PDF page 50

```text
                                                                                                                                                        1477870x, 2020, 730, Downloaded from https://rmets.onlinelibrary.wiley.com/doi/10.1002/qj.3803, Wiley Online Library on [09/11/2026]. See the Terms and Conditions (https://onlinelibrary.wiley.com/terms-and-conditions) on Wiley Online Library for rules of use; OA articles are governed by the applicable Creative Commons License
2048                                                                                                                               HERSBACH et al.



Pincus, R., Barker, H.W. and Morcrette, J.-J. (2003) A fast, flexi-              humidity, temperature and precipitation: inferences from reanal-
    ble, approximate technique for computing radiative transfer in               yses and monthly gridded observational datasets. Journal of Geo-
    inhomogeneous clouds. Journal of Geophysical Research: Atmo-                 physical Research, 115, 22987–22994.
    spheres, 103(4376). https://doi.org/10.1029/2002JD003322                 Simmons, A.J., Poli, P., Dee, D.P., Berrisford, P., Hersbach, H.,
Poli, P., Hersbach, H., Dee, D.P., Berrisford, P., Simmons, A.J., Vitart,        Kobayashi, H. and Peubey, C. (2014) Estimating low-frequency
    F., Laloyaux, P., Tan, D.G.H., Peubey, C., Thépaut, J.-N., Trémo-            variability and trends in atmospheric temperature from the
    let, Y., Hólm, E.V., Bonavita, M., Isaksen, L. and Fisher, M. (2016)         ERA-Interim reanalysis. Quarterly Journal of the Royal Meteoro-
    ERA-20C: an atmospheric reanalysis of the twentieth century.                 logical Society, 140, 329–353.
    Journal of Climate, 29(11), 4083–4097.                                   Simmons, A.J., Berrisford, P., Dee, D.P., Hersbach, H., Hirahara, S.
Poli, P., Moll, P., Puech, D., Rabier, F. and Healy, S.B. (2009)                 and Thépaut, J.-N. (2017) A reassessment of temperature vari-
    Quality control, error analysis, and impact assessment of                    ations and trends from global reanalyses and monthly surface
    FORMOSAT-3/COSMIC in numerical weather prediction. Ter-                      climatological datasets. Quarterly Journal of the Royal Meteoro-
    restrial Atmospheric and Oceanic Sciences, 20, 101–113. https://             logical Society, 143, 101–119.
    doi.org/10.3319/TAO.2008.01.21.02(F3C)                                   Simmons, A.J., Soci, C., Nicolas, J., Bell, B., Berrisford, P., Dragani,
Randel, W.J., Smith, A.K., Wu, F., Zou, C.-Z. and Qian, H. (2016)                R., Flemming, J., Haimberger, L., Healey, S.B., Hersbach, H.,
    Stratospheric temperature trends over 1979–2015 derived from                 Horányi, A., Inness, A., Muñoz-Sabater, J., Radu, R. and Schep-
    combined SSU, MLS, and SABER satellite observations. Journal                 ers, D. (2020). Global stratospheric temperature bias and other
    of Climate, 29(13), 4843–4859. https://doi.org/10.1175/JCLI-D-               stratospheric aspects of ERA5 and ERA5.1. Technical Memoran-
    15-0629.1                                                                    dum 859, ECMWF, Reading, UK.
Raoult, B., Bergeron, C., Alós, A.L., Thépaut, J.-N. and Dee, D.P.           Steinbrecht, W., Hegglin, M.I., Harris, N. and Weber, M. (2018) Is
    (2017) Climate service develops user-friendly data store. ECMWF              global ozone recovering?. Comptes Rendus Geoscience, 350(7),
    Newsletter, 151, 22–27.                                                      368–375.
Saha, S., Moorthi, S., Wu, X., Wang, J., Nadiga, S., Tripp, P., Behringer,   Stoffelen, A. and Anderson, D. (1997) Scatterometer data inter-
    D., Hou, Y.-T., Chuang, H.-y., Iredell, M., Ek, M., Meng, J., Yang,          pretation: estimation and validation of the transfer function
    R., Mendez, M.P., van den Dool, H., Zhang, Q., Wang, W., Chen,               CMOD4. Journal of Geophysical Research: Oceans, 102(C3),
    M. and Becker, E. (2014) The NCEP climate forecast system                    5767–5780.
    version 2. Journal of Climate, 27(6), 2185–2208.                         Takacs, L.L., Suárez, M.J. and Todling, R. (2016) Maintaining atmo-
Salonen, K. and Bormann, N. (2016). Atmospheric Motion Vec-                      spheric mass and water balance in reanalyses. Quarterly Journal
    tor observations in the ECMWF system: Fifth year report 41.                  of the Royal Meteorological Society, 142, 1565–1573.
    EUMETSAT/ECMWF Fellowship Programme Research Report                      Tarek, M., Brissette, F.P. and Arsenault, R. (2019) Evaluation of the
    41, ECMWF, Reading, UK.                                                      ERA5 reanalysis as a potential reference dataset for hydrological
Sandu, I., Beljaars, A., Balsamo, G. and Ghelli, A. (2011) Revision              modeling over North America. Hydrology and Earth System Sci-
    of the surface roughness length table. ECMWF Newsletter, 130,                ences Discussion, 2019, 1–35. https://doi.org/10.5194/hess-2019-
    8–10.                                                                        316
Sandu, I., Beljaars, A., Bechtold, P., Mauritsen, T. and Balsamo, G.         Tavolato, C. and Isaksen, L. (2015) On the use of a Huber norm
    (2014) Why is it so difficult to represent stably stratified condi-          for observation quality control in the ECMWF 4D-Var. Quarterly
    tions in numerical weather prediction (NWP) models?. Journal of              Journal of the Royal Meteorological Society, 141, 1514–1527.
    Advances in Modeling Earth Systems, 5(2), 117–133.                       Tetzner, D., Thomas, E. and Allen, C. (2019) A validation of ERA5
Saunders, R., Hocking, J., Turner, E., Rayer, P., Rundle, D., Brunel, P.,        reanalysis data in the Southern Antarctic peninsula – Ellsworth
    Vidot, J., Roquet, P., Matricardi, M., Geer, A.J., Bormann, N. and           Land region, and its implications for ice core studies. Geosciences,
    Lupu, C. (2018) An update on the RTTOV fast radiative transfer               9. https://doi.org/10.3390/geosciences9070289
    model (currently at version 12). Geoscientific Model Development,        Thépaut, J.-N., Dee, D.P., Engelen, R. and Pinty, B. (2018). The Coper-
    11(7), 2717–2737.                                                            nicus programme and its climate change service. pp. 1591–1593
Schepers, D., de Boisséson, E., Eresmaa, R., Lupu, C. and de Rosnay,             in IEEE International Geoscience and Remote Sensing Sympo-
    P. (2018) CERA-SAT: A coupled satellite-era reanalysis, ECMWF                sium, Valencia, Spain.
    Newletter 155, 32–37                                                     Tiedtke, M. (1989) A comprehensive mass flux scheme for cumulus
Shepherd, T.G., Polichtchouk, I., Hogan, R.J. and Simmons, A.J.                  parameterization in large-scale models. Monthly Weather Review,
    (2018). Report on Stratosphere Task Force. Technical Memoran-                117(8), 1779–1800.
    dum 824, ECMWF, Reading, UK.                                             Tiedtke, M. (1993) Representation of clouds in large-scale models.
Shine, K.P., Barnett, J.J. and Randel, W.J. (2008) Temperature trends            Monthly Weather Review, 121(11), 3040–3061.
    derived from Stratospheric Sounding Unit radiances: The effect of        Titchner, H.A. and Rayner, N.A. (2014) The Met Office Hadley Cen-
    increasing CO2 on the weighting function. Geophysical Research               tre sea ice and sea surface temperature data set, version 2: 1. Sea
    Letters, 35(L02710)                                                          ice concentrations. Journal of Geophysical Research: Atmospheres,
Simmons, A.J., Hortal, M., Kelly, G.A., McNally, A.P., Untch, A. and             119(6), 2864–2889.
    Uppala, S.M. (2005) ECMWF analyses and forecasts of strato-              Trenberth, K.E., Fasullo, J.T. and Balmaseda, M.A. (2014) Earth's
    spheric winter polar vortex breakup: September 2002 in the                   energy imbalance. Journal of Climate, 27(9), 3129–3144. https://
    Southern Hemisphere and related events. Journal of the Atmo-                 doi.org/10.1175/JCLI-D-13-00294.1
    spheric Sciences, 62(3), 668–689.                                        Trenberth, K.E., Fasullo, J.T. and Kiehl, J. (2009) Earth's global
Simmons, A.J., Willett, K.M., Jones, P.D., Thorne, P.W. and Dee,                 energy budget. Bulletin of the American Meteorological Society, 90,
    D.P. (2010) Low-frequency variations in surface atmospheric                  311–323.
```

<a id="pdf-page-51"></a>
## PDF page 51

```text
                                                                                                                                                    1477870x, 2020, 730, Downloaded from https://rmets.onlinelibrary.wiley.com/doi/10.1002/qj.3803, Wiley Online Library on [09/11/2026]. See the Terms and Conditions (https://onlinelibrary.wiley.com/terms-and-conditions) on Wiley Online Library for rules of use; OA articles are governed by the applicable Creative Commons License
HERSBACH et al.                                                                                                                              2049



Trenberth, K.E. and Smith, L. (2005) The mass of the atmosphere: a         Woodruff, S.D., Worley, S.J., Lubker, S.J., Ji, Z., Freeman, J.E.,
   constraint on global analyses. Journal of Climate, 18(6), 864–875.         Berry, D.I., Brohan, P., Kent, E.C., Reynolds, R.W., Smith, S.R.
Trolliet, M., Walawender, J.P., Bourlès, B., Boilley, A., Trentmann, J.,      and Wilkinson, C. (2011) ICOADS Release 2.5: extensions and
   Blanc, P., Lefèvre, M. and Wald, L. (2018) Downwelling surface             enhancements to the surface marine meteorological archive.
   solar irradiance in the tropical Atlantic Ocean: a comparison of           International Journal of Climatology, 31(7), 951–967. https://doi.
   re-analyses and satellite-derived data sets to PIRATA measure-             org/10.1002/joc.2103
   ments. Ocean Science, 14(5), 1021–1056.                                 Xu, X., Frey, S.K., Boluwade, A., Erler, A.R., Khader, O., Lapen, D.R.
Uppala, S.M., Kållberg, P.W., Simmons, A.J., Andrae, U., da Costa             and Sudicky, E. (2019) Evaluation of variability among different
   Bechtold, V., Fiorino, M., Gibson, J.K., Haseler, J., Hernandez,           precipitation products in the Northern Great Plains. Journal of
   A., Kelly, G.A., Li, X., Onogi, K., Saarinen, S., Sokka, N., Allan,        Hydrology: Regional Studies, 24(100608). https://doi.org/10.1016/
   R.P., Andersson, E., Arpe, K., Balmaseda, M.A., Beljaars, A.C.M.,          j.ejrh.2019.100608
   van de Berg, L., Bidlot, J., Bormann, N., Caires, S., Chevallier, F.,   Zuo, H., Balmaseda, M.A., Mogensen, K. and Tietsche, S. (2018).
   Dethof, A., Dragosavac, M., Fisher, M., Fuentes, M., Hagemann,             OCEAN5: The ECMWF Ocean Reanalysis System and its
   S., Hólm, E.V., Hoskins, B.J., Isaksen, L., Janssen, P.A.E.M.,             real-time analysis component. Technical Report 823, ECMWF,
   Jenne, R., McNally, A.P., Mahfouf, J.-F., Morcrette, J.-J., Rayner,        Reading, UK.
   N.A., Saunders, R.W., Simon, P., Sterl, A., Trenberth, K.E., Untch,
   A., Vasiljevic, D., Viterbo, P. and Woollen, J. (2005) The ERA-40
   re-analysis. Quarterly Journal of the Royal Meteorological Society,     SUPPORTING INFORMATION
   131, 2961–3012.                                                         Additional supporting information may be found online
Urraca, R., Huld, T., Gracia-Amillo, A., Martinez-de Pison, F.J., Kas-
                                                                           in the Supporting Information section at the end of this
   par, F. and Sanz-Garcia, A. (2018) Evaluation of global horizontal
                                                                           article.
   irradiance estimates from ERA5 and COSMO-REA6 reanalyses
   using ground and satellite-based data. Solar Energy, 164, 339–354.
van den Hurk, B.J., Viterbo, P., Beljaars, A. and Betts, A. (2000).
                                                                              How to cite this article: Hersbach H, Bell B,
   Offline validation of the ERA40 surface scheme. Technical Mem-
                                                                              Berrisford P, et al. The ERA5 global reanalysis. Q J R
   orandum 295, ECMWF, Reading, UK.
Wernli, H., Dirren, S., Liniger, M.A. and Zillig, M. (2002) Dynamical         Meteorol Soc. 2020;146:1999–2049.
   aspects of the life cycle of the winter storm Lothar (24–26 Decem-         https://doi.org/10.1002/qj.3803
   ber 1999). Quarterly Journal of the Royal Meteorological Society,
   128, 405–429.
```
