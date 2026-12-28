# P16 — Global Reconstruction of Naturalized River Flows at 2.94 Million Reaches

Original: [PDF](../../index.md#p16). DOI: 10.1029/2019WR025287. Extracted 2026-11-10.

**Reading aid:** Poppler layout text with physical PDF page anchors. Original glyphs, equations, columns and tables may be imperfect; the PDF remains authoritative. Extraction coverage is not scientific reading coverage. See the source card for inspected pages.

<a id="pdf-page-01"></a>
## PDF page 1

```text
RESEARCH ARTICLE                            Global Reconstruction of Naturalized River Flows
10.1029/2019WR025287
                                            at 2.94 Million Reaches
Key Points:
• Thirty‐ﬁve‐year global
                                            Peirong Lin1 , Ming Pan1 , Hylke E. Beck1 , Yuan Yang1,2 , Dai Yamazaki3 ,
  reconstruction of river ﬂows at           Renato Frasson4 , Cédric H. David5 , Michael Durand4 , Tamlin M. Pavelsky6 ,
  unprecedented 2.94 million reaches        George H. Allen7 , Colin J. Gleason8 , and Eric F. Wood1
  extracted from 90‐m high‐accuracy
                                            1
  DEM                                        Department of Civil and Environmental Engineering, Princeton University, Princeton, NJ, USA, 2State Key Laboratory of
• Novel bias correction (“sparse CDF
                                            Hydroscience and Engineering, Department of Hydraulic Engineering, Tsinghua University, Beijing, China, 3Institute of
  matching”) is conducted
  grid‐by‐grid against machine              Industrial Science, The University of Tokyo, Tokyo, Japan, 4School of Earth Sciences, The Ohio State University,
  learning‐derived global runoff            Columbus, OH, USA, 5Jet Propulsion Laboratory, California Institute of Technology, Pasadena, CA, USA, 6Department of
  characteristics maps                      Geological Sciences, University of North Carolina at Chapel Hill, Chapel Hill, NC, USA, 7Department of Geography, Texas
• Evaluation against >14,000 gauges         A&M University, College Station, TX, USA, 8Department of Civil and Environmental Engineering, University of
  shows data robustness for
  hydrologic applications and utility
                                            Massachusetts Amherst, Amherst, MA, USA
  in spaceborne discharge estimation
  efforts
                                            Abstract Spatiotemporally continuous global river discharge estimates across the full spectrum of
Supporting Information:                     stream orders are vital to a range of hydrologic applications, yet they remain poorly constrained. Here we
• Supporting Information S1                 present a carefully designed modeling effort (Variable Inﬁltration Capacity land surface model and Routing
                                            Application for Parallel computatIon of Discharge river routing model) to estimate global river discharge at
                                            very high resolutions. The precipitation forcing is from a recently published 0.1° global product that
Correspondence to:
P. Lin, and M. Pan,
                                            optimally merged gauge‐, reanalysis‐, and satellite‐based data. To constrain runoff simulations, we use a set
peirongl@princeton.edu                      of machine learning‐derived, global runoff characteristics maps (i.e., runoff at various exceedance
mpan@princeton.edu                          probability percentiles) for grid‐by‐grid model calibration and bias correction. To support spaceborne
                                            discharge studies, the river ﬂowlines are deﬁned at their true geometry and location as much as possible
Citation:                                   —approximately 2.94 million vector ﬂowlines (median length 6.8 km) and unit catchments are derived
Lin, P., Pan, M., Beck, H. E., Yang, Y.,    from a high‐accuracy global digital elevation model at 3‐arcsec resolution (~90 m), which serves as the
Yamazaki, D., Frasson, R., et al. (2019).
Global reconstruction of naturalized
                                            underlying hydrography for river routing. Our 35‐year daily and monthly model simulations are evaluated
river ﬂows at 2.94 million reaches.         against over 14,000 gauges globally. Among them, 35% (64%) have a percentage bias within ±20% (±50%),
Water Resources Research, 55,               and 29% (62%) have a monthly Kling‐Gupta Efﬁciency ≥0.6 (0.2), showing data robustness at the scale the
6499–6516. https://doi.org/10.1029/
2019WR025287
                                            model is assessed. This reconstructed discharge record can be used as a priori information for the Surface
                                            Water and Ocean Topography satellite mission's discharge product, thus named “Global Reach‐level A
Received 3 APR 2019                         priori Discharge Estimates for Surface Water and Ocean Topography”. It can also be used in other
Accepted 14 JUL 2019                        hydrologic applications requiring spatially explicit estimates of global river ﬂows.
Accepted article online 24 JUL 2019
Published online 5 AUG 2019


                                            1. Introduction
                                            Reconstructing historical river ﬂows across the full spectrum of stream orders is of vital importance for scien-
                                            tiﬁc understanding of global water and biogeochemical cycles (Downing, 2012; Oki & Kanae, 2006) and the
                                            greenhouse gas contribution from rivers to the global carbon budget (Catalán et al., 2016; Lauerwald et al.,
                                            2015; Marx et al., 2017; Raymond et al., 2013). It is also of tremendous practical value to be able to predict
                                            global river ﬂows at hyperresolution with appropriate lead times (Bierkens et al., 2015; Wood et al., 2011)
                                            to inform early ﬂood and drought warnings. However, adequate reconstruction and prediction of global river
                                            ﬂow dynamics is still hindered by many challenges in front of the research communities.
                                            Stream gauging is the most accurate way to measure river discharge, but the spatial coverage of global gauge
                                            observations is largely limited for practical, economic, and political reasons (Fekete & Vörösmarty, 2007).
                                            Recent decreases in active stream gauges (Hannah et al., 2011) have exacerbated the problem especially
©2019. The Authors.
This is an open access article under the
                                            for understanding the hydrology in ungauged basins (Sivapalan, 2003). Hydrologic modeling can be used
terms of the Creative Commons               to ﬁll in the spatial gaps and predict ﬂows in ungauged basins. However, the performance of hydrologic
Attribution License, which permits use,     modeling often suffers from the lack of high‐quality global data sets for modeling inputs (Beck et al.,
distribution and reproduction in any
medium, provided the original work is
                                            2019), optimal combination of physical parameterization schemes (Zheng et al., 2018), reliable approaches
properly cited.                             to estimating model parameters (Samaniego et al., 2010), and computational power to represent physical


LIN ET AL.                                                                                                                                                   6499
```

<a id="pdf-page-02"></a>
## PDF page 2

```text
                                                                                                                                 19447973, 2019, 8, Downloaded from https://agupubs.onlinelibrary.wiley.com/doi/10.1029/2019WR025287, Wiley Online Library on [09/11/2026]. See the Terms and Conditions (https://onlinelibrary.wiley.com/terms-and-conditions) on Wiley Online Library for rules of use; OA articles are governed by the applicable Creative Commons License
               Water Resources Research                                                       10.1029/2019WR025287



             realism at sufﬁciently high resolutions (Bierkens et al., 2015). In recent decades, global river modeling has
             seen advancements in better physical representations of ﬂoodplain and hillslope processes (Li et al., 2013;
             Yamazaki et al., 2011), improved routing methods (Bates et al., 2010; Häﬂiger et al., 2015; Ngo‐Duc et al.,
             2007), incorporation of human activity and water management modules (Hanasaki et al., 2006;
             Sutanudjaja et al., 2018; Zajac et al., 2017), and improved precipitation forcing data from satellites
             (Wu et al., 2014). However, often research emphasizes a single aspect of the hydrologic modeling chain,
             that is, forcing, land surface models (LSMs), or routing, while attempts to systematically reduce the uncer-
             tainty from all components have been relatively rare. In addition, although the coarse channel representa-
             tions used by pioneering global routing studies (Lohmann et al., 1998; Miller et al., 1994; Oki & Sud,
             1998) have been improved in recent studies, these have not yet advanced to a scale that pertains to “locally
             relevant” societal needs (Bierkens et al., 2015) and a scale matching satellite depiction of the global water
             surfaces (Allen & Pavelsky, 2018; Pekel et al., 2016). For example, the ﬁnest channel resolution in previous
             global river modeling studies is at the level of kilometers, for example, 5 arcmin (~8 km; Sutanudjaja et al.,
             2018), 1/16° (~6 km; Li et al., 2013), and 15 arcmin (~25 km; Yamazaki et al., 2011). However, rivers
             are highly sinuous geomorphic features and require much ﬁner depictions at a resolution of meters to
             tens of meters to preserve the true planform ﬂow geometry, and this scale has not been pinned down by
             existing global river routing models. Several studies have used vector‐based river network for realistic
             channel representations while being computationally efﬁcient (David et al., 2011; Lehner & Grill, 2013;
             Yamazaki et al., 2013). These vector‐based models are very promising, but they have yet to be implemented
             at the global scale.

             Recent progress in remote sensing (RS) offers promising alternatives to monitoring global river discharge
             from space (Bjerklie et al., 2018; Dijk et al., 2016; Durand et al., 2016; Gleason et al., 2014; Gleason &
             Smith, 2014; Hagemann et al., 2017; Tarpanelli et al., 2013). These RS progresses may particularly beneﬁt
             regions with complex processes where simple extrapolations of model physical parameterizations may raise
             problems. Although collected less frequently than desired for daily streamﬂow estimation, RS can also
             greatly complement the stream gauge observations in terms of spatial coverage. However, the conversion
             of RS observations to streamﬂow estimates is also subject to large uncertainties (e.g., Biancamaria et al.,
             2010; Durand et al., 2016; Gleason et al., 2014). For example, the upcoming Surface Water and Ocean
             Topography (SWOT) mission, scheduled for launch in 2021, will provide global estimates of river discharge
             derived exclusively from its interferometer measurements, which will set a new standard in RS (Biancamaria
             et al., 2016). Based on SWOT's expected observations of river width, height, and slope, a range of discharge
             algorithms have been developed and intercompared to evaluate the strengths and weaknesses of each
             algorithm in different climatic and hydraulic settings (Durand et al., 2016). Note that as SWOT is not yet
             launched, SWOT discharge algorithms were developed and tested using either hydraulic model outputs
             (e.g., Bonnema et al., 2016; Durand et al., 2016), estimates of river width and/or height from current satellites
             (Bjerklie et al., 2018; Gleason et al., 2014; Hagemann et al., 2017), or AirSWOT, an airborne variant of the
             SWOT instrument (e.g., Tuozzolo et al., 2019). However, due to the underconstrained nature of the estima-
             tion problem (i.e., solving for discharge without knowing channel geometry and friction parameter), existing
             SWOT discharge algorithms improve as prior knowledge of river discharge improves (Durand et al., 2016).
             For example, Tuozzolo et al. (2019) recently tested three algorithms on AirSWOT data collected over the
             Willamette River in Oregon, USA, and found that all three algorithms were sensitive to the initial estimates
             of mean annual discharge used to begin the estimation process. While the importance of initial estimates of
             river ﬂows is highlighted, at the global scale, models remain the only tool for providing such estimates, and,
             at present, hydrologic modeling outputs from the Water Balance Model (WBM; Wisser et al., 2010) or
             WBMsed (Cohen et al., 2014) are used to provide prior information to current SWOT algorithms.
             However, the model is run at relatively low resolution (5‐arcmin at global scale), and there is a lack of
             spatially explicit understanding of the skill of the WBM‐simulated discharge. This limitation potentially
             hampers future SWOT discharge accuracy for global rivers, and it has become increasingly clear that ade-
             quate modeling must be separately conducted so that the novel RS measurements such as those from
             SWOT can improve the best‐possible current understanding of global ﬂows.

             To provide an improved a priori estimate of global river ﬂows in support of the SWOT mission and other
             scientiﬁc applications requiring spatiotemporally continuous discharge estimates, we aim to develop an
             advanced modeling framework that simulates reach‐scale river discharge based on realistically


LIN ET AL.                                                                                                               6500
```

<a id="pdf-page-03"></a>
## PDF page 3

```text
                                                                                                                                                              19447973, 2019, 8, Downloaded from https://agupubs.onlinelibrary.wiley.com/doi/10.1029/2019WR025287, Wiley Online Library on [09/11/2026]. See the Terms and Conditions (https://onlinelibrary.wiley.com/terms-and-conditions) on Wiley Online Library for rules of use; OA articles are governed by the applicable Creative Commons License
                                          Water Resources Research                                                        10.1029/2019WR025287



                                                                             represented channel networks. The modeling framework attempts to
                                                                             address the challenges facing the ﬁeld of global river modeling (i.e., coarse
                                                                             channel representations and a lack of systematic uncertainty reduction)
                                                                             while considering the speciﬁc needs of SWOT. A range of state‐of‐the‐art
                                                                             global data sets and novel modeling practices are developed and synthe-
                                                                             sized to achieve the optimal model performance (section 2). The 35‐year
                                                                             reconstruction of daily and monthly streamﬂow records (1979 to 2014)
                                                                             are comprehensively assessed using observations from over 14,000 stream
                                                                             gauges globally, covering the full spectrum of stream orders, and the aim is
                                                                             to inform, to the maximum extent possible, the capabilities and limitations
                                                                             of the modeling database. Lastly, we present the ﬁnal modeling results in
                                                                             the context of SWOT‐observable river reaches as an example to illustrate
                                                                             the potential applications of the updated global ﬂow record.
                                                                         The paper is organized as follows: The models, data, and newly devel-
Figure 1. The hydrologic modeling workﬂow and data sets to constrain the
                                                                         oped methods of this study are described in section 2. Section 3 presents
global simulation. VIC = Variable Inﬁltration Capacity; LSM = land surface
model; RAPID = Routing Application for Parallel computatIon of           the modeling results with comprehensive global assessments, analyses
Discharge; MSWEP = Multi‐Source Weighted‐Ensemble Precipitation.         of methods to improve the model simulation, analyses of factors poten-
                                                                         tially inﬂuencing the model performance, followed by discussing the
                                        utility of the results to the SWOT mission. Section 4 closes with major conclusions and suggestions for
                                        future work.

                                        2. Data, Models, and Methods
                                        2.1. Hydrologic Modeling Workﬂow
                                        Streamﬂow modeling sits at the end of the hydrologic modeling chain consisting of atmospheric forcing,
                                        LSMs, and a river routing model (Figure 1, black boxes). Therefore, its modeling uncertainty can stem from
                                        all these upstream components. To constrain the uncertainty as much as possible, we use the state‐of‐the‐art
                                        datasets available at the global scale and a range of newly developed modeling practices as detailed below
                                        (blue boxes in Figure 1):
                                        1. For the precipitation forcing, a recently published 0.1° and 3‐hourly precipitation data set that optimally
                                           merges a range of gauge‐, reanalysis‐, and satellite‐based precipitation with full global coverage (Beck
                                           et al., 2019) is used. Other forcing variables (including min/max 2‐m air temperatures and 10‐m wind
                                           speed) are obtained from the Climate Forecasting System Reanalysis.
                                        2. For runoff simulation, the Variable Inﬁltration Capacity (VIC) LSM (Liang et al., 1994) is used, where
                                           model parameter calibration and bias correction (BC) are performed against machine learning
                                           (ML)‐derived, global runoff characteristic maps (Beck et al., 2015; hereafter Qc maps). More speciﬁcally,
                                           Beck et al. (2015) regionalized runoff signatures (i.e., runoff values at speciﬁc levels) to the global scale by
                                           regressing discharge observations from 3,000–4,000 naturalized catchments to 20 climatic and physio-
                                           graphic predictors through neural network training, which generated 17 global Qc maps. Motivated by
                                           these maps constraining runoff signatures in ungauged basins, new calibration approaches have been
                                           developed and tested for the VIC LSM. In this study, instead of directly calibrating VIC against limited
                                           gauge observation as in a traditional approach, we calibrate VIC at each 0.25° grid cell (a total of ~0.24
                                           million grid cells for the globe) independently, using the baseﬂow index, climatology runoff (QMEAN),
                                           and runoff percentiles (Q10 and Q90) as the reference. Three sensitive VIC parameters controlling the gen-
                                           eration of surface and subsurface ﬂow are selected for calibration (see Text S1 in the supporting informa-
                                           tion), including the variable inﬁltration curve parameter (bi), thickness of soil layer 2 (thick2), and
                                           fraction of the maximum velocity of base ﬂow at which nonlinear base ﬂow begins (Ds). The Shufﬂed
                                           Complex Evolution (SCE‐UA) algorithm is employed to ﬁnd the optimal parameter set for each grid cell.
                                           The objective function for each grid cell was as follows:
                                                                                                                            
                                                                    QMEANm               BFIm             Q10m             Q90m 
                                                      Obj ¼ w1  ln               þ w  ln            þ w   ln          þ w   ln
                                                                     QMEANo 
                                                                                      2
                                                                                             BFIo 
                                                                                                           3
                                                                                                                 Q10o 
                                                                                                                              4
                                                                                                                                     Q90o 
                                        where subscript o represents GSCD values and subscript m represents values calculated from the model
                                        simulation. wi(i = 1,2,3,4) represents the weighting factor to indicate the importance of each runoff


LIN ET AL.                                                                                                                                           6501
```

<a id="pdf-page-04"></a>
## PDF page 4

```text
                                                                                                                                     19447973, 2019, 8, Downloaded from https://agupubs.onlinelibrary.wiley.com/doi/10.1029/2019WR025287, Wiley Online Library on [09/11/2026]. See the Terms and Conditions (https://onlinelibrary.wiley.com/terms-and-conditions) on Wiley Online Library for rules of use; OA articles are governed by the applicable Creative Commons License
               Water Resources Research                                                          10.1029/2019WR025287



             characteristics during calibration, and it is set to {0.6, 0.2, 0.1, 0.1} for the four characteristics in this study.
             More details of this calibration method will be illustrated in a companion paper. The spatially distributed
             global VIC parameters after calibration are shown in Figures S1–S3. Here we develop a new postprocessing
             approach to further reduce the model biases that are still present after calibration, and details of the new BC
             method named “sparse cumulative density function (CDF) matching” are provided in section 2.2.
             3. For the river network routing, the Routing Application for Parallel computatIon of Discharge
                (RAPID; David et al., 2011; David, 2019) is used due to its ﬂexibility in dealing with vector river
                networks in a range of regional‐ to continental‐scale applications (David et al., 2013; Lin, Hopper,
                et al., 2018; Lin, Rajib, et al., 2018; Tavakoly et al., 2017). Global extraction of the vector river ﬂowlines
                used for RAPID routing (~2.94 million, covering 60°S to 90°N) are described in section 2.3. Below,
                the RAPID conﬁguration and model parameters and its spatial mapping with the VIC LSM are
                brieﬂy summarized.
             The RAPID model solves a matrix form of the Muskingum method, which requires two parameters (k and x)
             to be estimated for each vector river ﬂowline: while x is a dimensionless weighting factor less sensitive in
             Muskingum and is set to 0.3 globally, k is a ﬂood wave travel time parameter that can play a key role in
             the routing performance. To reasonably estimate k for the 2.94 million river reaches used for routing, the
             following steps are undertaken. Those include (1) running RAPID with QMEAN and arbitrarily set k and x
             to generate Qclim for all river reaches, (2) using Qclim to estimate river width (w) and depth (d) following a
             long‐established power law equation recently used by Andreadis et al. (2013) to general global data set,
             (3) using Manning's equation to estimate ﬂow celerity (c) with w, d, channel slope, and Manning's roughness
             assumed 0.035, similar to Allen, David, et al. (2018), and (4) using channel length (L) and c to calculate ﬂood
             wave travel time (L/c) to obtain k for each river reach. To map the VIC gridded runoff (0.25°) onto the vec-
             torized hydrography (section 2.3) to determine the lateral inﬂows to RAPID, an area‐weighted mapping
             technique (Lin, Yang, et al., 2018) is adopted, which is demonstrated to perform better than a simple
             centroid‐based runoff extraction technique used in earlier studies (Lin, Rajib, et al., 2018). The RAPID model
             also requires the global river network topology (i.e., connectivity) to be speciﬁed as inputs. These processes
             are all established with Python scripting for computationally efﬁcient global implementation, which is ﬂex-
             ible to deal with any grid‐based LSM and vector hydrography (see shared Python scripts at https://github.
             com/peironglinlin/GlobalHydro/). The spin‐up time for VIC and RAPID are both ﬁve years, and the internal
             time step are both 3‐hourly; the modeled discharge is averaged to daily and monthly values for ﬁnal model
             evaluation (sections 3.1 to 3.3).

             2.2. A New Approach for BC: Sparse CDF Matching
             To deal with the model biases that may still be present after LSM calibration (e.g., biases related to errors
             from precipitation forcing, LSM structures/parameterizations, and underrepresented routing processes),
             we propose a new BC approach that corrects the VIC runoff biases referenced against nine Qc maps also
             delivered by Beck et al. (2015). The problem is very similar to the CDF matching used in a traditional BC
             (Reichle & Koster, 2004), except here no full CDF is available except for some sparse percentile values
             (Qc). Our assumption is that these Qc maps trained from ML can potentially offer useful information on
             runoff signatures beyond our limited knowledge of model processes and parameters, which is in line with
             the increasing recognition that considers ML as a powerful approach to understand hydrology in ungauged
             basins (e.g., Zhang et al., 2018).
             At each VIC grid cell (Figure 2), the model‐simulated daily runoff (35‐year, 12,784 samples) is used to con-
             struct the empirical CDF (blue line), with runoff values at different exceedance probabilities computed as
             R99,m, R95,m, R90,m, R80,m, R50,m, R20,m, R10,m, R5,m, and R1,m (blue dots). The corresponding nine runoff
             characteristics, denoted as R99,o, R95,o, R90,o, R80,o, R50,o, R20,o, R10,o, R5,o, R1,o, respectively, are used as
             reference points for adjustment (red dots). To use the sparse reference information, the ratio correction
             factor Ci is calculated (equation (1)) at all available reference points. Assuming the intermediate ratio correc-
             tion factors (Cij) between Ci and Ci+1 follow a loglinear relationship (where j and N stand for the jth point
             and the total number of points between i and i+1, respectively; i+1stands for the next available runoff
             characteristics), Cij can be written as equation (2). For modeled runoff values (Rm) greater than R1,o and
             those less than R99,o, a simple extrapolation technique is applied by taking the correction factor as C99 and
             C1. The bias‐corrected values are eventually computed by multiplying the original runoff time series by


LIN ET AL.                                                                                                                  6502
```

<a id="pdf-page-05"></a>
## PDF page 5

```text
                                                                                                                                     19447973, 2019, 8, Downloaded from https://agupubs.onlinelibrary.wiley.com/doi/10.1029/2019WR025287, Wiley Online Library on [09/11/2026]. See the Terms and Conditions (https://onlinelibrary.wiley.com/terms-and-conditions) on Wiley Online Library for rules of use; OA articles are governed by the applicable Creative Commons License
               Water Resources Research                                                             10.1029/2019WR025287




             Figure 2. Schematics of the newly developed bias correction approach. Stars mark the grid cell under bias correction:
             dynamic LSM runoff time series are used for cumulative density function construction (blue line) and static runoff
             characteristics maps are used as the reference (red points). LSM = land surface model.


             Cij. To avoid some rare cases of extremely large values (i.e., large model and observation mismatch seen in
             runoff values at 99% exceedance probability at ~4% of the cells), Cij is capped at 1,000 after trial‐and‐error to
             ensure the corrected values are within a realistic range. The BC method is implemented using Python script-
             ing; it is referred as “sparse CDF matching” and made available at https://github.com/peironglinlin/
             GlobalHydro/.

                                                                C i ¼ Ri;o =Ri;m                                              (1)
                                                     8 1−j=N
                                                     >
                                                     < Ci    ·Ciþ1 j=N ;       if R99;o <Rm <R1;o
                                              C ij ¼        C99 ;            if Rm ≤R99;o                                     (2)
                                                     >
                                                     :
                                                              C1 ;           if Rm ≥R1;o

             2.3. Vectorizing River Network and Unit Catchment from MERIT Hydro: MERIT Basins
             Several preexisting global hydrography data sets (e.g., Lehner et al., 2006; Wu et al., 2012) can be used as the
             global routing data infrastructure. However, these data either lack coverages above 60°N (thus lacking
             arctic river basins), or their underlying DEM accuracy is limited in depicting realistic river planform geome-
             try. In this study, we vectorize river ﬂowlines and unit catchments from Multi‐Error‐Removed‐Improved‐
             Terrain (MERIT) Hydro, a recently developed high‐accuracy raster hydrography data (Yamazaki et al.,
             2019). The MERIT Hydro was based on MERIT DEM at 3‐arcsec (~90 m) resolution, which is an advanced
             high‐accuracy global DEM recently created by Yamazaki et al. (2017). MERIT Hydro precisely
             represents river networks as raster ﬂow direction and ﬂow accumulation from this DEM, providing a reliable
             hydrography at 3 arc‐second resolution with the full global coverage (60°S to 90°N). In order to tailor the
             MERIT Hydro for the modeling purpose that separates global basins, a few preprocessing steps are con-
             ducted. First, the Pfafstetter Level‐2 basin polygons from HydroBASINS (https://hydrosheds.org/images/
             inpages/HydroBASINS_TechDoc_v1c.pdf) are used to roughly divide the MERIT Hydro basins, because
             HydroBASINS jointly considers topographic controls and groundwater connections for its basin delineation
             (Lehner, 2014), providing a reasonable reference and coding protocol for hydrologic modeling. As MERIT
             Hydro provides data in 10°×10° tiles, for each basin, all intersecting MERIT tiles are ﬁrst mosaiced as a single
             raster with sufﬁcient buffer, where a 25 km2 channelization threshold is applied. Then, the vector ﬂowlines
             and catchments are extracted from the 61 buffered mosaics by implementing TauDEM (http://hydrology.
             usu.edu/taudem/taudem5/index.html) with Princeton high‐performance computing to deal with the huge


LIN ET AL.                                                                                                                  6503
```

<a id="pdf-page-06"></a>
## PDF page 6

```text
                                                                                                                                 19447973, 2019, 8, Downloaded from https://agupubs.onlinelibrary.wiley.com/doi/10.1029/2019WR025287, Wiley Online Library on [09/11/2026]. See the Terms and Conditions (https://onlinelibrary.wiley.com/terms-and-conditions) on Wiley Online Library for rules of use; OA articles are governed by the applicable Creative Commons License
               Water Resources Research                                                       10.1029/2019WR025287



             demand for computer memory. The resulting buffered data is then trimmed within Level‐2 basin boundaries
             by (1) locating the most downstream reaches within the HydroBASINS boundaries, (2) back‐tracing their
             contributing areas, and (3) redeﬁning Level‐2 boundaries. Globally, there is less than 1% difference between
             MERIT Hydro and HydroBASINS Level‐2 basin boundaries on average; the ﬁnal basin boundary is redeﬁned
             based on MERIT Hydro. The vectorized hydrography (ﬂowlines and unit catchments) within separated
             basin boundaries are referred as MERIT Basins v0.1 for future use. The 61 level‐2 MERIT Basins are further
             merged into nine Level‐1 continents (i.e., Africa, Europe, Siberia, Asia, Australia, South America, North
             America, Arctic of North America, and Greenland) for RAPID routing. See http://hydrology.princeton.
             edu/data/mpan/MERIT_Basins/ for more details and access of the MERIT Basins shapeﬁles derived in this
             study. It is worth noting that the median (mean) reach length is 6.8 km (9.2 km) and the unit catchment size
             is 36.8 km2 (45.6 km2). Although the routing algorithm adopted here (Muskingum) is of relatively low com-
             plexity, the underlying data infrastructure represents signiﬁcantly improved accuracy and resolution for
             channel representation compared to existing global river modeling studies (e.g., Li et al., 2013; Renssen &
             Knoop, 2000; Sutanudjaja et al., 2018; Yamazaki et al., 2011). A visual comparison between the vector hydro-
             graphy and the Google Map Images also suggest that the channel depictions are realistic enough to support
             locally relevant applications. In the future, the routing method can be updated with variable coefﬁcient
             Muskingum‐Cunge (Lin, Hopper, et al., 2018) or other more advanced algorithms to further improve the
             surface water routing module.

             2.4. Observational Data and Skill Metrics for Model Evaluation
             To evaluate the simulated discharge, we use daily streamﬂow observations obtained from a global database
             we compiled from multiple national and international sources (see Acknowledgements for more details),
             which covers >17,000 gauges globally (Figure 3). Not surprisingly, these data are unevenly distributed with
             richer data in developed countries than other parts of the world (Figure 3a). Due to inconsistent data collec-
             tion and sharing policies, these data also differ signiﬁcantly in total record length and data quality (e.g., the
             U.S. Geological Survey uses “quality tags” to inform measurements quality while others do not and may con-
             tain poor data). Nevertheless, to make the most use of the data to reveal the model performance to the max-
             imum spatial extent possible, over 14,000 gauges with more than 3 years of data (not necessarily consecutive)
             are used for model validation. The gauges are snapped onto the MERIT Basins ﬂowlines with a “spatial join”
             analysis—gauges located >500 m from its closest reach are considered to have poor coordinate information
             and are eliminated from evaluation (lowering the snapping threshold may more accurately locate gauges for
             small reaches, but we found very few wrong locations when comparing the gauges' documented drainage
             areas with the reaches' calculated areas, so it is adopted to retain more gauges in a consistent manner).
             To further classify the gauges into those inﬂuenced by lakes or dam regulations and those located in natur-
             alized basins with no lake or dam impacts, the Global Reservoir and Dam point data set (GRanD v1.01,
             http://sedac.ciesin.columbia.edu/data/set/grand‐v1‐dams‐rev01) and the HydroLAKES polygon data set
             (Messager et al., 2016) are used as the ancillary data. GRanD compiles 6,862 dams globally and
             HydroLAKES compiles 1.4 million natural lakes. We delineate the upstream drainage basins of all gauges
             and intersect them with the ancillary data–this determines how many GRanD dams (Figure 3b) and
             HydroLAKES natural lakes (Figure 3c) are located in the drainage basin of each gauge. The gauges are thus
             separated into three groups: (1) naturalized gauges with no inﬂuences from lakes/dams (11,313), (2) gauges
             inﬂuenced by reservoir regulations (2,073), and (3) gauges with inﬂuence from lakes (6,316). Geographically,
             gauges with large numbers of upstream dams are mostly located in large rivers with higher Strahler stream
             orders, corresponding to the places that have the most human impacts (Figure 3b). Gauges with large num-
             bers of upstream natural lakes (Figure 3c) are located in the tropics (due to large precipitation inputs) as well
             as the high‐latitude river basins (due to lake formation during the glacial‐interglacial geologic cycles).
             These gauges cover the full spectrum of stream orders (Figure 4a), and they also range greatly in drainage
             basin size (see Figure 4b)—the median and mean of the drainage area sizes are 965.1 km2 and 18,613.9
             km2, respectively. Since this study uses a highly accurate hydrography derived from the 90‐m DEM for river
             routing, we are able to include gauges located in headwater streams with very small drainage basins (e.g.,
             22% of the gauges have a drainage area of <250 km2) in the model evaluation. This is in contrast to previous
             global studies that mainly performed their evaluation for large drainage basins (Decharme et al., 2010; Li
             et al., 2013). The inclusion of all gauges in the evaluation poses more challenges toward the


LIN ET AL.                                                                                                               6504
```

<a id="pdf-page-07"></a>
## PDF page 7

```text
                                                                                                                                      19447973, 2019, 8, Downloaded from https://agupubs.onlinelibrary.wiley.com/doi/10.1029/2019WR025287, Wiley Online Library on [09/11/2026]. See the Terms and Conditions (https://onlinelibrary.wiley.com/terms-and-conditions) on Wiley Online Library for rules of use; OA articles are governed by the applicable Creative Commons License
               Water Resources Research                                                           10.1029/2019WR025287




             Figure 3. Global stream gauges used in model evaluation from (a) different gauge networks. Gauges are classiﬁed
             based on if they are inﬂuenced by (b) dams and (c) lakes or not. If inﬂuenced by dams/lakes, colors show the number of
             dams/lakes upstream. USGS = U.S. Geological Survey; GRDC = Global Runoff Data Centre.

             “hyperresolution” goal of any global river modeling framework, and thus both excellent and poor
             simulations are expected at the scale the model is assessed.
             To comprehensively evaluate the model, the Kling‐Gupta Efﬁciency (KGE, equation (3)) and its component
             statistics including correlation coefﬁcient (CC, equation (4)), bias ratio (BR, equation (5)), and relative




                                                                                    2
             Figure 4. Histogram of (a) stream order and (b) drainage basin area (km ) of the gauges shown in Figure 3a.


LIN ET AL.                                                                                                                   6505
```

<a id="pdf-page-08"></a>
## PDF page 8

```text
                                                                                                                                                         19447973, 2019, 8, Downloaded from https://agupubs.onlinelibrary.wiley.com/doi/10.1029/2019WR025287, Wiley Online Library on [09/11/2026]. See the Terms and Conditions (https://onlinelibrary.wiley.com/terms-and-conditions) on Wiley Online Library for rules of use; OA articles are governed by the applicable Creative Commons License
              Water Resources Research                                                                                      10.1029/2019WR025287



             variability (RV, equation (6)) are calculated at both daily and monthly time scales. In the equations, Qm and
             Qo denote modeled and observed discharge, respectively; σ Qm and σ Qo denote standard deviation of the mod-
             eled and observed discharge, respectively. KGE measures the Euclidean distance between a point and the
             optimal point that has CC = 1, BR = 1, and RV = 1 (Gupta et al., 2009; Kling et al., 2012). Therefore, it is
             an integrated skill metric to jointly consider the modeled time series covariability with the observation,
             the model bias, and the model standard error, and is widely used in evaluating environmental models
             (Gupta et al., 2009). Any approach that attempts to maximize the KGE is a multiobjective calibration process
             that simultaneously optimizes CC, BR, and RV. In the following sections, we purposefully do not differenti-
             ate gauges inﬂuenced by water management and those gauges located in naturalized basins in the spatial
             plot analyses (sections 3.1–3.3); a closer look at the inﬂuence from reservoirs/lakes, drainage basin area,
             and climatic aridity index will be separately conducted through boxplot analyses in section 3.4.

                                                       qﬃﬃﬃﬃﬃﬃﬃﬃﬃﬃﬃﬃﬃﬃﬃﬃﬃﬃﬃﬃﬃﬃﬃﬃﬃﬃﬃﬃﬃﬃﬃﬃﬃﬃﬃﬃﬃﬃﬃﬃﬃﬃﬃﬃﬃﬃﬃﬃﬃﬃﬃﬃﬃﬃﬃﬃﬃﬃﬃﬃﬃﬃﬃﬃﬃ
                                            KGE ¼ 1−    ðCC−1Þ2 þ ðBR−1Þ2 þ ðRV −1Þ2                                                               (3)

                                                                         covðQm ; Qo Þ
                                                            CC ¼                                                                                   (4)
                                                                           σ Qm ·σ Qo

                                                                 BR ¼ Qm =Qo                                                                       (5)
                                                                            
                                                      RV ¼ σ Qm =Qm = σ Qo =Qo                                                                     (6)



             3. Results
             3.1. Baseline Model Simulation Performance
             Figure 5 shows the geographic distribution of the CC, percentage bias (PBIAS = (Qm −Qo Þ=Qo ×100%), RV,
             and KGE skill metrics. Overall, the model shows better performance in humid regions than dry regions. The
             monthly statistics (right column) are better than the daily KGE scores (left column)—the difference is
             mainly a result of the CC difference, suggesting daily ﬂow dynamics are less well captured than monthly
             ﬂows. This is partly related to the difﬁculty for the forcing to capture the dynamic daily precipitation varia-
             bility, and partly due to the use of the simple Muskingum routing method that cannot fully resolve daily ﬂow
             variations. Solving the full Saint‐Venant equations may improve the simulation of the daily ﬂow ﬂuctua-
             tions, but the performance will still depend on the channel geometry parameterizations required by the
             hydrodynamic equations. For the purpose of providing a priori information for SWOT, however, we consider
             the relatively simple routing scheme sufﬁcient because the monthly and climatological ﬂow is of the primary
             focus in this study. Over majority global land areas, CC is in the range of 0.6 to 1 (monthly) and 0.4 to 0.8
             (daily) except for a few complex‐terrain areas such as Chile, the Alps, and the central to western United
             States. Such a result is generally better than those when evaluating ten state‐of‐the‐art hydrologic models
             for discharge modeling (Beck et al., 2017). Compared to CC, the model bias problem is more pronounced,
             and only 24.2% of the gauges have a PBIAS within ±20%—not knowing the observational data quality
             (Kiang et al., 2018), a PBIAS within ±20% is used to delineate geographic locations showing very good model
             performances. For the mostly dry central United States, Africa, and Australia, the model exhibits >100%
             PBIAS (blue color); this problem is general in a couple of other LSMs as well (e.g., Xia et al., 2012). For
             the western United States, Europe, and eastern Asia, the model slightly underpredicts runoff (see red colors
             for the negative model biases). The biases cause unsatisfactory KGEs in both daily and monthly simulations
             (i.e., white dots with negative KGEs; Figures 5g and 5h), and they need to be resolved before the database can
             be used in serving other hydrologic applications, as performed here and discussed next.

             3.2. Grid‐by‐Grid BC Against Runoff Characteristics
             To deal with the model biases, the sparse CDF matching introduced in section 2.2 is implemented at all
             ~0.24 million VIC grid cells. Figure 6 illustrates the BC effectiveness by showing the runoff time series
             and the CDF changes before (blue) and after the correction (orange) at seven example grid cells. These cells
             exhibit different types of bias problems. Regions with over‐predicted runoff problems, such as central United


LIN ET AL.                                                                                                                                    6506
```

<a id="pdf-page-09"></a>
## PDF page 9

```text
                                                                                                                                                                            19447973, 2019, 8, Downloaded from https://agupubs.onlinelibrary.wiley.com/doi/10.1029/2019WR025287, Wiley Online Library on [09/11/2026]. See the Terms and Conditions (https://onlinelibrary.wiley.com/terms-and-conditions) on Wiley Online Library for rules of use; OA articles are governed by the applicable Creative Commons License
                                            Water Resources Research                                                                 10.1029/2019WR025287




Figure 5. Global streamﬂow modeling evaluated against over 14,000 gauges (left column: daily; right column: monthly). Results shown are correlation coefﬁcient
(a, b), percentage bias (c, d), relative variability (e, f), and the Kling‐Gupta Efﬁciency (g, h). Note the CC plot has a range of 0 to 1 because only ~1% of gauges have
negative CC; the PBIAS plot has asymmetric ranges because of its deﬁnition that can result into asymmetric values for dry and wet biases. CC = correlation
coefﬁcient; RV = relative variability; KGE = Kling‐Gupta Efﬁciency; PBIAS = percentage bias.




                                          States (A), Africa (B), and Australia (C), have seen lowered runoff after BC (Figures 6a–6c). BC reduces the
                                          positive biases because the runoff signatures above Q50 estimated by ML are much lower than the model
                                          simulation (Figures 6a–6c). Over regions with underpredicted runoff such as Europe (D) and eastern Asia
                                          (E, red dots in the original bias map), runoff time series are corrected to match the systematically higher
                                          Qc estimates (Figures 6d and 6e). For regions where the model originally shows good model performances
                                          such as the eastern United States (F) and the Amazon River basin (G, see yellow dots in Figures 6f and
                                          6g), the inﬂuence of BC is minimal particularly on the mean/median ﬂows (i.e., very little change in ﬂows
                                          around Q50 before and after BC). This suggests the VIC LSM and the ML‐derived Qc maps provide similar
                                          mean/median runoff estimates over these areas, which implies it is generally less challenging to understand
                                          the hydrology there. Note that the BC approach is not only effective in addressing systematic model biases
                                          such as Point A through Point E but also able to adjust different runoff percentiles by lowering high ﬂows
                                          and increasing low ﬂows (e.g., Point F and Point G, where the fourth and third last reference points, respec-
                                          tively, are break points to deviate from model‐simulated low ﬂows and high ﬂows). The log‐linear assump-
                                          tion (equation (2)) avoids the sudden change in the ratio correction factors, which leads to the overall
                                          smooth corrections of the CDF in matching the ML‐derived Qc maps. A global difference map before and
                                          after BC is shown in Figure S4.


LIN ET AL.                                                                                                                                                         6507
```

<a id="pdf-page-10"></a>
## PDF page 10

```text
                                                                                                                                             19447973, 2019, 8, Downloaded from https://agupubs.onlinelibrary.wiley.com/doi/10.1029/2019WR025287, Wiley Online Library on [09/11/2026]. See the Terms and Conditions (https://onlinelibrary.wiley.com/terms-and-conditions) on Wiley Online Library for rules of use; OA articles are governed by the applicable Creative Commons License
               Water Resources Research                                                                10.1029/2019WR025287




             Figure 6. Effectiveness of the bias correction approach against nine runoff characteristics. The spatial plot shows the
             percentage bias (%) of the original model simulation; (a)–(g) show the CDF and time series change before (blue) and
             after bias correction (orange) at seven example grid cells. For clarity, only the runoff time series for Year 1979 are shown.
             CDF = cumulative density function.



             3.3. Global Streamﬂow Simulation After BC
             To further evaluate the BC effectiveness, the corrected runoff is routed with RAPID and the resultant model
             performance is shown in Figure 7. Among all gauges, now 35% have a PBIAS within ±20% (yellow dots in
             Figures 7c and 7d), and 29% (62%) have a monthly KGE greater than 0.6 (0.2). The best KGEs are seen over
             the eastern United States, South America, Europe, and eastern Asia, all generally humid regions, while the
             model still struggles to produce satisfactory KGEs for central United States, eastern South America, parts of
             Africa, and Australia (see white dots in KGE plot). The negative KGEs are partly related to the runoff biases
             still present after BC (Figures 7c and 7d), and partly related to the consistently low CC (Figures 7a and 7b)
             that cannot be adjusted unless better ﬂow dynamics are simulated using better precipitation forcing or
             updated routing methods. It is noteworthy that these spatial plots do not differentiate gauges inﬂuenced
             by lakes/reservoirs and those with small drainage basins (or very small, narrow rivers). Thus, gauges whose
             mean ﬂow and ﬂow dynamics are by nature difﬁcult to simulate in a perfect sense have not been screened
             out, and the aim is to reveal, to the maximum extent possible, the capabilities and limitations with the pre-
             sented model. These issues are not expected to be resolved by the proposed BC approach and will need to be
             addressed using improved‐accuracy precipitation inputs, and/or well‐represented and calibrated water
             management modules, which is not yet available to the framework. These are also the places where RS
             observations like those from SWOT may make a contribution by providing new primary data and indepen-
             dent estimates of the river ﬂow. Problems associated with the Qc maps (Beck et al., 2015) may also impede a
             perfect skill improvement everywhere, for example, the bias can be increased at certain gauges (see next
             section). Future studies are warranted to reﬁne the data/methods/models by addressing the above‐
             mentioned issues. Nevertheless, given the availability of high‐quality global data sets and limited informa-
             tion in ungauged basins, the improvements across a large spatial scale after the proposed BC still
             demonstrate promising results, upon which future reﬁnements could be conducted.


LIN ET AL.                                                                                                                          6508
```

<a id="pdf-page-11"></a>
## PDF page 11

```text
                                                                                                                                         19447973, 2019, 8, Downloaded from https://agupubs.onlinelibrary.wiley.com/doi/10.1029/2019WR025287, Wiley Online Library on [09/11/2026]. See the Terms and Conditions (https://onlinelibrary.wiley.com/terms-and-conditions) on Wiley Online Library for rules of use; OA articles are governed by the applicable Creative Commons License
               Water Resources Research                                                             10.1029/2019WR025287




             Figure 7. The same as Figure 5, but for the simulation performance after bias correction.




             Figure 8. Histogram of the (a) CC, (b) PBIAS, (c) RV, and (d) KGE skill changes before (blue) and after BC (red bars) for
             the monthly simulation. CC = correlation coefﬁcient; RV = relative variability; KGE = Kling‐Gupta Efﬁciency;
             PBIAS = percentage bias; BC = bias correction.


LIN ET AL.                                                                                                                      6509
```

<a id="pdf-page-12"></a>
## PDF page 12

```text
                                                                                                                                        19447973, 2019, 8, Downloaded from https://agupubs.onlinelibrary.wiley.com/doi/10.1029/2019WR025287, Wiley Online Library on [09/11/2026]. See the Terms and Conditions (https://onlinelibrary.wiley.com/terms-and-conditions) on Wiley Online Library for rules of use; OA articles are governed by the applicable Creative Commons License
               Water Resources Research                                                            10.1029/2019WR025287




             Figure 9. Boxplot of the model performance statistics based on (a) dam regulation and (b) lake impacts. The left (right)
             column in each plot shows gauges with (without) the inﬂuence from dams or lakes. Statistics for experiment with no
             BC and that with BC are shown in green and blue boxes, respectively. CC = correlation coefﬁcient; RV = relative
             variability; KGE = Kling‐Gupta Efﬁciency; PBIAS = percentage bias; BC = bias correction.



             The bulk statistics for the 14,000 gauges (Figure 8) show that BC is able to increase the number of gauges that
             have a PBIAS within ±20% by 11% (Figure 8b), while shifting the peak KGE to 0.6–0.7 (red bars) from 0.4–0.5
             previously (blue bars) in Figure 8d. CC is barely changed (Figure 8a) and gauges with RV between 0.8 and 1.2
             are also increased (Figure 8c). Despite the promising improvements, there are still gauges consistently show-
             ing negative KGEs (although less after BC). These are mostly for extremely dry rivers (see section 3.4), where
             a slight overestimation by the model (e.g., 0.1 mm) would easily produce a large percentage error. Hence,
             although BC is able to reduce the absolute amount of the overestimated runoff amount (e.g., Figures 6a–
             6c), the remaining bias still takes up a large percentage, resulting into negative KGEs. There is also a ten-
             dency for BC to shift the PBIAS to the higher end (Figure 8b), which implies that the ML‐derived Qc maps
             provide consistently higher mean runoff estimates than the model (although not at the highest end), which
             is a place needing reﬁnements in the future. The fact that the model is not representing transmission loss in
             dry regions can also partly explain the stubborn bias. In addition, water management activities such as diver-
             sions and irrigations are neither parameterized by the model nor implicitly incorporated in the Qc maps
             (only naturalized ﬂows were used for ML training; see Beck et al., 2015). Therefore, room is left for further
             improvements in future studies.
             3.4. Dam Regulation, Lake Impacts, Drainage Basin Area, and Aridity Index
             To better understand the spatially explicit model performance, this section presents more analyses that
             differentiate the evaluation gauges based on whether or not they have dam/lake impacts, their drainage
             basin size, and their climate aridity.
             In the “no BC” experiment, whether or not a gauge has upstream natural lakes only minimally inﬂuences
             the model performance (i.e., no signiﬁcant difference between left and right groups of Figure 9b). The exis-
             tence of dams (Figure 9a), on the other hand, is slightly more inﬂuential as can be seen from the higher med-
             ian PBIAS and RV in the “With dams” group and the slightly higher (narrower) KGEs in the “No dams”
             group (green boxes in Figure 9a). This suggests that dams are more effective in altering ﬂow dynamics than
             natural lakes, which is because natural lakes (especially small ones) can behave like wide river channels
             while dams are usually regulated by humans to counteract natural ﬂow variability. Consequently, the cur-
             rent routing model might beneﬁt more from incorporating a well‐represented and calibrated global
             dams/reservoirs scheme compared to adding a scheme for lake processes. After BC, we see the model perfor-
             mance differences between gauges with and without the inﬂuence from lakes or dams both become less pro-
             minent (blue boxes in Figure 9) with improved model performance. This indicates that BC is able to reduce
             some biases resulted from the underrepresented lakes/reservoirs in the routing model. Overall, the


LIN ET AL.                                                                                                                     6510
```

<a id="pdf-page-13"></a>
## PDF page 13

```text
                                                                                                                               19447973, 2019, 8, Downloaded from https://agupubs.onlinelibrary.wiley.com/doi/10.1029/2019WR025287, Wiley Online Library on [09/11/2026]. See the Terms and Conditions (https://onlinelibrary.wiley.com/terms-and-conditions) on Wiley Online Library for rules of use; OA articles are governed by the applicable Creative Commons License
               Water Resources Research                                                             10.1029/2019WR025287




             Figure 10. Same as Figure 9, but for (a, left) drainage area and (b, right) aridity.



             difference between gauges with and without upstream lakes/reservoirs is surprisingly less prominent than
             expected. This may be partly related to the ﬁne scale at which the model is assessed, which makes other
             existing problems more outstanding than the lack of reservoir or lake schemes (as will be discussed
             below). It may also be partly ascribed to the uncertainty in the dams/lakes datasets used for the analyses,
             for example, GRanD only accounts for large dams, but recent studies suggested that those small yet much
             more widespread reservoirs, especially small farm dams to draw water from rivers for irrigation, can have
             a strong cumulative impact on hydrology (Habets et al., 2018). In addition, our analyses did not account
             for distance between the dams/lakes and the gauges. These issues will need to be more carefully
             investigated in the future with improved data sets.
             We next show the model performance as a function of the drainage basin size and the climate aridity
             (Figure 10). In the BC experiment, the median KGE slightly increases with drainage size for basins smaller
             than 5,000–10,000 km2, which is because the model errors of various sources tend to be canceled out as the
             drainage basins aggregate in size (Cunha et al., 2012; Lin, Yang, et al., 2018). The median KGE becomes
             slightly lower for basins greater than 10,000 km2, which is most likely related to the dam existence that
             makes the model to produce high‐biased ﬂows (Figure 10a, PBIAS) and ﬂow variabilities (lower CC, higher
             RV in Figure 10a); note that the lower KGEs are more obvious for no BC experiment for drainage areas
             greater than 5,000 km2. Among all factors analyzed (i.e., lakes, dams, drainage area, and aridity), the most
             pronounced challenge for the model simulation lies in the dry region runoff prediction (Figure 10b), where
             both the ﬂow dynamics (median CC < 0.5, median RV > 1.5) and the mean ﬂow (median PBIAS > 100%) are
             difﬁcult to resolve compared to humid regions (median CC > 0.6, median PBIAS < 20%, median KGE > 0.5).
             This problem, although alleviated after BC (Figure 10b), is still the most outstanding issue. These results can
             be used to prioritize, among many potential pathways for model improvements, the most important tasks as
             the immediate next step. Here we suggest to largely improve the geographically distributed model perfor-
             mance, future studies tailored to dry regions are critical. For the purpose of providing a priori river ﬂow
             information for SWOT, however, this may be less of an issue because most dry region rivers will be not obser-
             vable from SWOT (section 3.5).

             3.5. Potential Applications to the SWOT Mission
             As mentioned in section 1, SWOT discharge estimates will be computed using simple ﬂow laws such as
             Manning's equation where some terms in the equation are directly observable, and some parameters (e.g.,
             river bathymetry and friction parameter) are not observable. Thus, the inversions are often ill posed and will
             rely upon an a priori estimate of river ﬂows. Our presented 35‐year model‐estimated river discharge would
             provide one such estimate of a priori river ﬂow, to help constrain the inversion algorithms. In this section,
             we cast our results in terms of SWOT‐observable reaches to demonstrate the potential application of the


LIN ET AL.                                                                                                             6511
```

<a id="pdf-page-14"></a>
## PDF page 14

```text
                                                                                                                                        19447973, 2019, 8, Downloaded from https://agupubs.onlinelibrary.wiley.com/doi/10.1029/2019WR025287, Wiley Online Library on [09/11/2026]. See the Terms and Conditions (https://onlinelibrary.wiley.com/terms-and-conditions) on Wiley Online Library for rules of use; OA articles are governed by the applicable Creative Commons License
               Water Resources Research                                                            10.1029/2019WR025287




             Figure 11. (a) The global river width and (b) the Variable Inﬁltration Capacity‐Routing Application for Parallel
             computatIon of Discharge‐simulated mean annual discharge for the river reaches observable by SWOT (width >50 m,
             as determined using GRWL)—there are 211,968 such reaches, taking up 8.8% of the total modeled reaches. Cross‐sectional
             width measurements are obtained from the GRWL database (Allen & Pavelsky, 2018) and are averaged over the Multi‐
             Error‐Removed‐Improved‐Terrain reaches, excluding measurements with lake/reservoir tags and multichannels. Note
             that SWOT will not observe a handful of reaches north of 78°N, but they are not differentiated here. GRWL = Global River
             Widths from Landsat; SWOT = Surface Water and Ocean Topography.



             ﬁnal data record. Note that SWOT will only observe rivers wider than 100 m, with a target of 50 m (Pavelsky
             et al., 2014), which is a subset of the spatiotemporally continuous global discharge record presented in this
             study. We use a new observation‐based global river width data set—the Global River Widths from Landsat
             (GRWL) database (Allen & Pavelsky, 2018) to determine which modeled reaches can be seen by SWOT.
             GRWL used over 7,000 Landsat scenes to calculate channel widths for reaches wider than 30 m (i.e., the
             Landsat pixel resolution) at their mean annual discharge. It provides >58 million width measurements
             orthogonal to the Landsat centerlines. To map these “cross‐sectional” widths onto the MERIT Basins
             reaches (median length 6.8 km), geospatial analyses are performed by (1) spatially joining GRWL point
             measurements with the ﬂowlines (excluding measurements located >100 m away from its closest
             ﬂowline), (2) excluding GRWL measurements tagged with lakes, reservoirs, and multiple channels, and
             (3) calculating the reach‐averaged widths only if a MERIT reach has more than 10 GRWL measurements
             to reduce possible noisy data. The MERIT Basins ﬂowlines are then enhanced with width measurements
             informed from GRWL. The spatial patterns of the global reach‐based “effective” river widths and the
             mean annual discharge computed from the best modeling experiments from this study are shown in
             Figure 11.
             For all river reaches potentially observable from SWOT taking up 8.8% of our modeling database
             (Figure 11a), the newly reconstructed ﬂow record shows even better statistics as evaluated against ~4,000
             gauges: 44% (76%) of them have a PBIAS within ±20% (±50%), and 42% (75%) have a monthly KGE greater
             than 0.6 (0.2). This gives us conﬁdence in using the model‐derived ﬂow characteristics such as mean annual
             discharge (Figure 11b) in a range of established SWOT discharge algorithms (e.g., those in Durand et al.,
             2016; Hagemann et al., 2017). Since this modeling database involves the ﬂow duration curve across the
             35‐year time span, it can also provide ﬂow uncertainty needed by some algorithms, or it can be extended
             to ingest multi‐LSMs, multiple forcings, and parameter perturbations in the future for more rigorous ﬂow
             uncertainty estimation. Daily, monthly, and seasonally varying ﬂow estimates may also be used to improve
             the SWOT discharge accuracy, beyond the static QMEAN currently used (Durand et al., 2016)—Figure S5


LIN ET AL.                                                                                                                     6512
```

<a id="pdf-page-15"></a>
## PDF page 15

```text
                                                                                                                                 19447973, 2019, 8, Downloaded from https://agupubs.onlinelibrary.wiley.com/doi/10.1029/2019WR025287, Wiley Online Library on [09/11/2026]. See the Terms and Conditions (https://onlinelibrary.wiley.com/terms-and-conditions) on Wiley Online Library for rules of use; OA articles are governed by the applicable Creative Commons License
               Water Resources Research                                                       10.1029/2019WR025287



             shows the model performance statistics as separated by season. Newly developed discharge estimation meth-
             ods such as Bjerklie et al. (2018) rely on ﬂow quantiles, e.g., discharge with a 2‐year recurrence interval as an
             approximation for bankfull discharge, which can also be directly calculated from our presented database.
             Overall, the updated framework/methodology shows robustness in estimating global river ﬂows “every-
             where and locally relevant,” synthesizing the most recent advancements in precipitation merging, LSM cali-
             bration, LSM BC, and hydrography developments (section 2.1). Moreover, it addresses the ﬁne‐scale channel
             depiction needs as required by the SWOT satellite mission and biogeochemical applications (Downing,
             2012). Together with the spatially‐explicit accuracy assessment as shown in Figure 7, we expect the database
             to be used by RS and modeling groups in an iterative manner in the future, that is, hydrologic modeling pro-
             vides updated initial estimates to improve RS estimates and RS provides constraints to update the modeling
             parameters and simulations through data assimilation, to jointly improve our quantiﬁcation of the global
             river ﬂow dynamics.
             Lastly, it is also interesting to note the reach‐averaged width pattern in Figure 11a shows some deviations
             from another reach‐based global river width database derived from the traditional downstream‐hydraulic‐
             geometry (DHG) approach (Andreadis et al., 2013). This implies that the simpliﬁed DHG theory may be
             inadequate at the scale of the state‐of‐the‐art RS and modeling (i.e., 30 to 90 m), as was also discussed by
             Allen and Pavelsky (2018). Using the updated global discharge database and the newly available global river
             width data set, the DHG theory can be revisited, similar to a recent study by Frasson et al. (2019), but with
             improved water balance accounting and covering rivers beyond 60°N. Updating the theoretical understand-
             ing of DHG, or adopting different geomorphological paradigms, may potentially further our understanding
             of the spatial variability of global river widths.


             4. Conclusions and Discussions
             This study presents a carefully designed modeling effort for global river discharge simulation at unprece-
             dented 2.94 million reaches. To constrain the simulation as much as possible, we (1) utilize a newly
             developed 0.1° global precipitation dataset that optimally merged a range of global gauge‐, satellite‐,
             reanalysis‐based data sets, (2) conduct grid‐by‐grid (instead of basin‐by‐basin) VIC model parameter calibra-
             tion, (3) bias‐correct the runoff simulation with a newly proposed “sparse CDF matching” approach, and (4)
             extract vector river ﬂowlines from the high‐accuracy 90‐m global MERIT DEM covering 60°N and above
             (our resulting vector hydrography is named “MERIT Basins”) for river routing. The 35‐year daily and
             monthly model simulation (1979 to 2014) are comprehensively evaluated against >14,000 gauges globally
             covering the full spectrum of stream orders, results of which demonstrates the robustness and high‐accuracy
             of the data record for use in SWOT and other hydrologic applications—the new ﬂow record is named
             “Global Reach‐Level A Priori Discharge Estimates for SWOT (GRADES).” “MERIT Basins” and
             “GRADES” will be made publicly available for research purposes at http://hydrology.princeton.edu/data/
             mpan/MERIT_Basins/ and http://hydrology.princeton.edu/data/mpan/GRADES/.
             Despite the promise of the newly reconstructed global river ﬂow records, we believe there are still several
             areas where future reﬁnements can be conducted. First, as presented in the Results section, the modeling
             performance can still beneﬁt from improving the dry region simulations, adding reservoir regulation
             modules, updating the routing method with advanced algorithms, and adding modules for lake processes
             (the order of appearance reﬂects the modeling priority in future work). Second, although our goal is to esti-
             mate river ﬂows across the full spectrum of stream orders and this goal is better approached compared to
             previous global modeling studies, many headwater streams important for freshwater biogeochemical
             cycling (Benstead & Leigh, 2012) may still not be explicitly modeled. Flow estimation for those headwater
             streams will need to be made possible with future advancements in global LSM and DEM at higher spatial
             resolutions, combined with insights gained via new in situ observations (Allen, Pavelsky, et al., 2018).
             Third, the Qc maps used for BC and model calibration contain some “observational information” from a
             small subset of the ﬁnal evaluation gauges, and they are assumed as the reference despite these maps are
             not free from errors (Beck et al., 2015). Future work may revise this assumption in order to achieve
             additional skill increment on top of the BC method presented. Finally, local errors may still be present,
             but we do not aim to address these issues unless other high‐quality global datasets become available to
             serve as the reference. Future improvements could beneﬁt from in‐depth analyses of the uncertainty


LIN ET AL.                                                                                                               6513
```

<a id="pdf-page-16"></a>
## PDF page 16

```text
                                                                                                                                                                                                   19447973, 2019, 8, Downloaded from https://agupubs.onlinelibrary.wiley.com/doi/10.1029/2019WR025287, Wiley Online Library on [09/11/2026]. See the Terms and Conditions (https://onlinelibrary.wiley.com/terms-and-conditions) on Wiley Online Library for rules of use; OA articles are governed by the applicable Creative Commons License
                                              Water Resources Research                                                                                10.1029/2019WR025287



                                            with runoff characteristics maps (Beck et al., 2013, 2015), the model performance in arid regions (Newman
                                            et al., 2015; Parajka et al., 2013; Pilgrim et al., 1988; Ye et al., 1997), and the precipitation forcing uncer-
                                            tainty (Alijanian et al., 2017; Beck et al., 2017, 2019; Satgé et al., 2019). Based upon the reconstructed nat-
                                            uralized river ﬂows presented in this study, we expect future iterative efforts between modeling and RS
                                            groups, that is, updated models provide better a priori ﬂow information to the RS and RS provides con-
                                            straints to the model parameters and simulations through data assimilation, to jointly improve our quanti-
                                            ﬁcation of the global river ﬂows.

Acknowledgments                             References
We appreciate the funding support
from NASA on the development of pre‐        Alijanian, M., Rakhshandehroo, G. R., Mishra, A. K., & Dehghani, M. (2017). Evaluation of satellite rainfall climatology using CMORPH,
SWOT ESDRs for global surface water            PERSIANN‐CDR, PERSIANN, TRMM, MSWEP over Iran. International Journal of Climatology, 37(14), 4896–4914. https://doi.org/
storage dynamics (Project:                     10.1002/joc.5131
NNX15AH05A). The following                  Allen, G. H., David, C. H., Andreadis, K. M., Hossain, F., & Famiglietti, J. S. (2018). Global estimates of river ﬂow wave travel times and
organizations are thanked for providing        implications for low‐latency satellite data. Geophysical Research Letters, 45, 7551–7560. https://doi.org/10.1029/2018GL077914
river discharge data: the U.S. Geological   Allen, G. H., & Pavelsky, T. M. (2018). Global extent of rivers and streams. Science, 361(6402), 585–588. https://doi.org/10.1126/science.
Survey (USGS), the Global Runoff Data          aat0636
Centre (GRDC), the Brazilian Agência        Allen, G. H., Pavelsky, T. M., Barefoot, E. A., Lamb, M. P., Butman, D., Tashie, A., & Gleason, C. J. (2018). Similarity of stream width
Nacional de Águas, EURO‐FRIEND‐                distributions across headwater systems. Nature Communications, 9(1), 610. https://doi.org/10.1038/s41467‐018‐02991‐w
Water, the European Commission Joint        Andreadis, K. M., Schumann, G. J.‐P., & Pavelsky, T. (2013). A simple global river bankfull width and depth database. Water Resources
Research Centre (JRC), the Water               Research, 49, 7164–7168. https://doi.org/10.1002/wrcr.20440
Survey of Canada (WSC), the                 Bates, P. D., Horritt, M. S., & Fewtrell, T. J. (2010). A simple inertial formulation of the shallow water equations for efﬁcient two‐
Australian Bureau of Meteorology               dimensional ﬂood inundation modelling. Journal of Hydrology, 387(1–2), 33–45. https://doi.org/10.1016/j.jhydrol.2010.03.027
(BoM), and the Chilean Centro de            Beck, H. E., de Roo, A., & van Dijk, A. I. J. M. (2015). Global maps of streamﬂow characteristics based on observations from several
Ciencia del Clima y la Resiliencia             thousand catchments. Journal of Hydrometeorology, 16(4), 1478–1501. https://doi.org/10.1175/JHM‐D‐14‐0155.1
(CR2). Hylke E. Beck was supported          Beck, H. E., van Dijk, A. I. J. M., de Roo, A., Dutra, E., Fink, G., Orth, R., & Schellekens, J. (2017). Global evaluation of runoff from ten state‐
through IPA support from the U.S.              of‐the‐art hydrological models. Hydrology and Earth System Sciences, 21(6), 2881–2903. https://doi.org/10.5194/hess‐21‐2881‐2017
Army Corps of Engineers' International      Beck, H. E., van Dijk, A. I. J. M., Miralles, D. G., de Jeu, R. A. M., Sampurno Bruijnzeel, L. A., McVicar, T. R., & Schellekens, J. (2013).
Center for Integrated Water Resources          Global patterns in base ﬂow index and recession based on streamﬂow observations from 3394 catchments. Water Resources Research, 49,
Management (ICIWaRM), under the                7843–7863. https://doi.org/10.1002/2013WR013918
auspices of UNESCO. Cédric H. David         Beck, H. E., Wood, E. F., Pan, M., Fisher, C. K., Miralles, D. G., van Dijk, A. I. J. M., et al. (2019). MSWEP V2 global 3‐hourly 0.1° preci-
is supported by the Jet Propulsion             pitation: Methodology and quantitative assessment. Bulletin of the American Meteorological Society, 100(3), 473–500. https://doi.org/
Laboratory, California Institute of            10.1175/BAMS‐D‐17‐0138.1
Technology, under a contract with           Benstead, J. P., & Leigh, D. S. (2012). An expanded role for river networks. Nature Geoscience, 5(10), 678–679. https://doi.org/10.1038/
NASA. All hydrography (“MERIT                  ngeo1593
Basins”) and discharge (“GRADES”)           Biancamaria, S., Andreadis, K. M., Durand, M., Clark, E. A., Rodriguez, E., Mognard, N. M., et al. (2010). Preliminary characterization of
data related to the presented modeling         SWOT hydrology error budget and global capabilities. IEEE Journal of Selected Topics in Applied Earth Observations and Remote Sensing,
framework are made publicly available          3(1), 6–19. https://doi.org/10.1109/JSTARS.2009.2034614
for research purposes (http://hydrol-       Biancamaria, S., Lettenmaier, D. P., & Pavelsky, T. M. (2016). The SWOT mission and its capabilities for land hydrology. Surveys in
ogy.princeton.edu/data/mpan/                   Geophysics, 37(2), 307–337. https://doi.org/10.1007/s10712‐015‐9346‐y
MERIT_Basins/ and http://hydrology.         Bierkens, M. F. P., Bell, V. A., Burek, P., Chaney, N., Condon, L. E., David, C. H., et al. (2015). Hyper‐resolution global hydrological
princeton.edu/data/mpan/GRADES/).              modelling: What is next? Hydrological Processes, 29(2), 310–320. https://doi.org/10.1002/hyp.10391
                                            Bjerklie, D. M., Birkett, C. M., Jones, J. W., Carabajal, C., Rover, J. A., Fulton, J. W., & Garambois, P.‐A. (2018). Satellite remote sensing
                                               estimation of river discharge: Application to the Yukon River Alaska. Journal of Hydrology, 561, 1000–1018. https://doi.org/10.1016/j.
                                               jhydrol.2018.04.005
                                            Bonnema, M. G., Sikder, S., Hossain, F., Durand, M., Gleason, C. J., & Bjerklie, D. M. (2016). Benchmarking wide swath altimetry‐based
                                               river discharge estimation algorithms for the Ganges river system. Water Resources Research, 52, 2439–2461. https://doi.org/10.1002/
                                               2015WR017296
                                            Catalán, N., Marcé, R., Kothawala, D. N., & Tranvik, L. J. (2016). Organic carbon decomposition rates controlled by water retention time
                                               across inland waters. Nature Geoscience, 9(7), 501–504. https://doi.org/10.1038/ngeo2720
                                            Cohen, S., Kettner, A. J., & Syvitski, J. P. M. (2014). Global suspended sediment and water discharge dynamics between 1960 and 2010:
                                               Continental trends and intra‐basin sensitivity. Global and Planetary Change, 115, 44–58. https://doi.org/10.1016/j.
                                               gloplacha.2014.01.011
                                            Cunha, L. K., Mandapaka, P. V., Krajewski, W. F., Mantilla, R., & Bradley, A. A. (2012). Impact of radar‐rainfall error structure on esti-
                                               mated ﬂood magnitude across scales: An investigation based on a parsimonious distributed hydrological model. Water Resources
                                               Research, 48, W10515. https://doi.org/10.1029/2012WR012138
                                            David, C. H. (2019). RAPID, Zenodo. https://doi.org/10.5281/zenodo.593867
                                            David, C. H., Maidment, D. R., Niu, G.‐Y., Yang, Z.‐L., Habets, F., & Eijkhout, V. (2011). River Network Routing on the NHDPlus Dataset.
                                               Journal of Hydrometeorology, 12(5), 913–934. https://doi.org/10.1175/2011JHM1345.1
                                            David, C. H., Yang, Z.‐L., & Hong, S. (2013). Regional‐scale river ﬂow modeling using off‐the‐shelf runoff products, thousands of mapped
                                               rivers and hundreds of stream ﬂow gauges. Environmental Modelling & Software, 42, 116–132. https://doi.org/10.1016/j.
                                               envsoft.2012.12.011
                                            Decharme, B., Alkama, R., Douville, H., Becker, M., & Cazenave, A. (2010). Global evaluation of the ISBA‐TRIP continental hydrological
                                               system. Part II: Uncertainties in river routing simulation related to ﬂow velocity and groundwater storage. Journal of Hydrometeorology,
                                               11(3), 601–617. https://doi.org/10.1175/2010JHM1212.1
                                            Dijk, A. I. J. M. V., Brakenridge, G. R., Kettner, A. J., Beck, H. E., Groeve, T. D., & Schellekens, J. (2016). River gauging at global scale using
                                               optical and passive microwave remote sensing. Water Resources Research, 52, 6404–6418. https://doi.org/10.1002/2015WR018545
                                            Downing, J. (2012). Global abundance and size distribution of streams and rivers. Inland Waters, 2(4), 229–236. https://doi.org/10.5268/
                                               IW‐2.4.502



LIN ET AL.                                                                                                                                                                               6514
```

<a id="pdf-page-17"></a>
## PDF page 17

```text
                                                                                                                                                                  19447973, 2019, 8, Downloaded from https://agupubs.onlinelibrary.wiley.com/doi/10.1029/2019WR025287, Wiley Online Library on [09/11/2026]. See the Terms and Conditions (https://onlinelibrary.wiley.com/terms-and-conditions) on Wiley Online Library for rules of use; OA articles are governed by the applicable Creative Commons License
               Water Resources Research                                                                               10.1029/2019WR025287



             Durand, M., Gleason, C. J., Garambois, P. A., Bjerklie, D., Smith, L. C., Roux, H., et al. (2016). An intercomparison of remote sensing river
                discharge estimation algorithms from measurements of river height, width, and slope. Water Resources Research, 52, 4527–4549. https://
                doi.org/10.1002/2015WR018434
             Fekete, B. M., & Vörösmarty, C. J. (2007). The current status of global river discharge monitoring and potential new technologies com-
                plementing traditional discharge measurements, 8.
             Frasson, R. P. D. M., Pavelsky, T. M., Fonstad, M. A., Durand, M. T., Allen, G. H., Schumann, G., et al. (2019). Global relationships between
                river width, slope, catchment area, meander wavelength, sinuosity, and discharge. Geophysical Research Letters, 46, 3252–3262. https://
                doi.org/10.1029/2019GL082027
             Gleason, C. J., & Smith, L. C. (2014). Toward global mapping of river discharge using satellite images and at‐many‐stations hydraulic
                geometry. Proceedings of the National Academy of Sciences, 111(13), 4788–4791. https://doi.org/10.1073/pnas.1317606111
             Gleason, C. J., Smith, L. C., & Lee, J. (2014). Retrieval of river discharge solely from satellite imagery and at‐many‐stations hydraulic
                geometry: Sensitivity to river form and optimization parameters. Water Resources Research, 50, 9604–9619. https://doi.org/10.1002/
                2014WR016109
             Gupta, H. V., Kling, H., Yilmaz, K. K., & Martinez, G. F. (2009). Decomposition of the mean squared error and NSE performance criteria:
                Implications for improving hydrological modelling. Journal of Hydrology, 377(1‐2), 80–91. https://doi.org/10.1016/j.jhydrol.2009.08.003
             Habets, F., Molénat, J., Carluer, N., Douez, O., & Leenhardt, D. (2018). The cumulative impacts of small reservoirs on hydrology: A review.
                Science of The Total Environment, 643, 850–867. https://doi.org/10.1016/j.scitotenv.2018.06.188
             Häﬂiger, V., Martin, E., Boone, A., Habets, F., David, C. H., Garambois, P.‐A., et al. (2015). Evaluation of regional‐scale river depth
                simulations using various routing schemes within a hydrometeorological modeling framework for the preparation of the SWOT mission.
                Journal of Hydrometeorology, 16(4), 1821–1842. https://doi.org/10.1175/JHM‐D‐14‐0107.1
             Hagemann, M. W., Gleason, C. J., & Durand, M. T. (2017). BAM: Bayesian AMHG‐Manning inference of discharge using remotely sensed
                stream width, slope, and height: BAM FLOW USING STREAM WIDTH SLOPE HEIGHT. Water Resources Research, 53, 9692–9707.
                https://doi.org/10.1002/2017WR021626
             Hanasaki, N., Kanae, S., & Oki, T. (2006). A reservoir operation scheme for global river routing models. Journal of Hydrology, 327(1–2),
                22–41. https://doi.org/10.1016/j.jhydrol.2005.11.011
             Hannah, D. M., Demuth, S., van Lanen, H. A. J., Looser, U., Prudhomme, C., Rees, G., et al. (2011). Large‐scale river ﬂow archives:
                Importance, current status and future needs. Hydrological Processes, 25(7), 1191–1200. https://doi.org/10.1002/hyp.7794
             Kiang, J. E., Gazoorian, C., McMillan, H., Coxon, G., le Coz, J., Westerberg, I. K., et al. (2018). A comparison of methods for streamﬂow
                uncertainty estimation. Water Resources Research, 54, 7149–7176. https://doi.org/10.1029/2018WR022708
             Kling, H., Fuchs, M., & Paulin, M. (2012). Runoff conditions in the upper Danube basin under an ensemble of climate change scenarios.
                Journal of Hydrology, 424‐425, 264–277. https://doi.org/10.1016/j.jhydrol.2012.01.011
             Lauerwald, R., Laruelle, G. G., Hartmann, J., Ciais, P., & Regnier, P. A. G. (2015). Spatial patterns in CO2 evasion from the global river
                network. Global Biogeochemical Cycles, 29, 534–554. https://doi.org/10.1002/2014GB004941
             Lehner, B., & Grill, G. (2013). Global river hydrography and network routing: Baseline data and new approaches to study the world's large
                river systems. Hydrological Processes, 27(15), 2171–2186. https://doi.org/10.1002/hyp.9740
             Lehner, B., Verdin, K., & Jarvis, A. (2006). HydroSHEDS technical documentation, version 1.0, (pp. 1–27). Washington, DC: World Wildlife
                Fund US.
             Lehner, B. V. (2014). HydroBASINS technical documentation, version 1.c. https://hydrosheds.org/images/inpages/HydroBASINS_
                TechDoc_v1c.pdf
             Li, H., Wigmosta, M. S., Wu, H., Huang, M., Ke, Y., Coleman, A. M., & Leung, L. R. (2013). A physically based runoff routing model for land
                surface and Earth System Models. Journal of Hydrometeorology, 14(3), 808–828. https://doi.org/10.1175/JHM‐D‐12‐015.1
             Liang, X., Lettenmaier, D. P., Wood, E. F., & Burges, S. J. (1994). A simple hydrologically based model of land surface water and energy
                ﬂuxes for general circulation models. Journal of Geophysical Research, 99(D7), 14,415–14,428. https://doi.org/10.1029/94JD00483
             Lin, P., Hopper, L. J., Yang, Z.‐L., Lenz, M., & Zeitler, J. W. (2018). Insights into hydrometeorological factors constraining ﬂood prediction
                skill during the May and October 2015 Texas Hill Country Flood Events. Journal of Hydrometeorology, 19(8), 1339–1361. https://doi.org/
                10.1175/JHM‐D‐18‐0038.1
             Lin, P., Rajib, M. A., Yang, Z.‐L., Somos‐Valenzuela, M., Merwade, V., Maidment, D. R., et al. (2018). Spatiotemporal evaluation of simu-
                lated evapotranspiration and streamﬂow over Texas using the WRF‐Hydro‐RAPID modeling framework. JAWRA Journal of the
                American Water Resources Association, 54(1), 40–54. https://doi.org/10.1111/1752‐1688.12585
             Lin, P., Yang, Z.‐L., Gochis, D. J., Yu, W., Maidment, D. R., Somos‐Valenzuela, M. A., & David, C. H. (2018). Implementation of a vector‐
                based river network routing scheme in the community WRF‐Hydro modeling framework for ﬂood discharge simulation. Environmental
                Modelling & Software, 107, 1–11. https://doi.org/10.1016/j.envsoft.2018.05.018
             Lohmann, D., Raschke, E., Nijssenn, B., & Lettenmaier, D. P. (1998). Regional scale hydrology: I. Formulation of the VIC‐2L model coupled
                to a routing model. Hydrological Sciences Journal, 43(1), 131–141. https://doi.org/10.1080/02626669809492107
             Marx, A., Dusek, J., Jankovec, J., Sanda, M., Vogel, T., van Geldern, R., et al. (2017). A review of CO2 and associated carbon dynamics in
                headwater streams: A global perspective. Reviews of Geophysics, 55, 560–585. https://doi.org/10.1002/2016RG000547
             Messager, M. L., Lehner, B., Grill, G., Nedeva, I., & Schmitt, O. (2016). Estimating the volume and age of water stored in global lakes using a
                geo‐statistical approach. Nature Communications, 7(1), 13,603. https://doi.org/10.1038/ncomms13603
             Miller, J. R., Russell, G. L., & Caliri, G. (1994). Continental‐scale river ﬂow in climate models. Journal of Climate, 7(6), 914–928. https://doi.
                org/10.1175/1520‐0442(1994)007<0914:CSRFIC>2.0.CO;2
             Newman, A. J., Clark, M. P., Sampson, K., Wood, A., Hay, L. E., Bock, A., et al. (2015). Development of a large‐sample watershed‐scale
                hydrometeorological data set for the contiguous USA: Data set characteristics and assessment of regional variability in hydrologic model
                performance. Hydrology and Earth System Sciences, 19(1), 209–223. https://doi.org/10.5194/hess‐19‐209‐2015
             Ngo‐Duc, T., Oki, T., & Kanae, S. (2007). A variable streamﬂow velocity method for global river routing model: Model description and
                preliminary results. Hydrology and Earth System Sciences Discussions, 4(6), 4389–4414. https://doi.org/10.5194/hessd‐4‐4389‐2007
             Oki, T., & Kanae, S. (2006). Global hydrological cycles and world water resources. Science, 313(5790), 1068–1072. https://doi.org/10.1126/
                science.1128845
             Oki, T., & Sud, Y. C. (1998). Design of Total Runoff Integrating Pathways (TRIP)—A global river channel network. Earth Interactions, 2(1),
                1–37. https://doi.org/10.1175/1087‐3562(1998)002<0001:DOTRIP>2.3.CO;2
             Parajka, J., Viglione, A., Rogger, M., Salinas, J. L., Sivapalan, M., & Blöschl, G. (2013). Comparative assessment of predictions in ungauged
                basins—Part 1: Runoff‐hydrograph studies. Hydrology and Earth System Sciences, 17(5), 1783–1795. https://doi.org/10.5194/hess‐17‐
                1783‐2013



LIN ET AL.                                                                                                                                              6515
```

<a id="pdf-page-18"></a>
## PDF page 18

```text
                                                                                                                                                                 19447973, 2019, 8, Downloaded from https://agupubs.onlinelibrary.wiley.com/doi/10.1029/2019WR025287, Wiley Online Library on [09/11/2026]. See the Terms and Conditions (https://onlinelibrary.wiley.com/terms-and-conditions) on Wiley Online Library for rules of use; OA articles are governed by the applicable Creative Commons License
               Water Resources Research                                                                              10.1029/2019WR025287



             Pavelsky, T. M., Durand, M. T., Andreadis, K. M., Beighley, R. E., Paiva, R. C. D., Allen, G. H., & Miller, Z. F. (2014). Assessing the
                potential global extent of SWOT river discharge observations. Journal of Hydrology, 519, 1516–1525. https://doi.org/10.1016/j.
                jhydrol.2014.08.044
             Pekel, J.‐F., Cottam, A., Gorelick, N., & Belward, A. S. (2016). High‐resolution mapping of global surface water and its long‐term changes.
                Nature, 540(7633), 418–422. https://doi.org/10.1038/nature20584
             Pilgrim, D. H., Chapman, T. G., & Doran, D. G. (1988). Problems of rainfall‐runoff modelling in arid and semiarid regions. Hydrological
                Sciences Journal, 33(4), 379–400. https://doi.org/10.1080/02626668809491261
             Raymond, P. A., Hartmann, J., Lauerwald, R., Sobek, S., McDonald, C., Hoover, M., et al. (2013). Global carbon dioxide emissions from
                inland waters. Nature, 503(7476), 355–359. https://doi.org/10.1038/nature12760
             Reichle, R. H., & Koster, R. D. (2004). Bias reduction in short records of satellite soil moisture. Geophysical Research Letters, 31, L19501.
                https://doi.org/10.1029/2004GL020938
             Renssen, H., & Knoop, J. M. (2000). A global river routing network for use in hydrological modeling. Journal of Hydrology, 230(3‐4),
                230–243. https://doi.org/10.1016/S0022‐1694(00)00178‐5
             Samaniego, L., Kumar, R., & Attinger, S. (2010). Multiscale parameter regionalization of a grid‐based hydrologic model at the mesoscale.
                Water Resources Research, 46, W05523. https://doi.org/10.1029/2008WR007327
             Satgé, F., Ruelland, D., Bonnet, M.‐P., Molina, J., & Pillco, R. (2019). Consistency of satellite‐based precipitation products in space and over
                time compared with gauge observations and snow‐hydrological modelling in the Lake Titicaca region. Hydrology and Earth System
                Sciences, 23(1), 595–619. https://doi.org/10.5194/hess‐23‐595‐2019
             Sivapalan, M. (2003). Prediction in ungauged basins: A grand challenge for theoretical hydrology. Hydrological Processes, 17(15), 3163–3170
                . https://doi.org/10.1002/hyp.5155
             Sutanudjaja, E. H., van Beek, R., Wanders, N., Wada, Y., Bosmans, J. H. C., Drost, N., et al. (2018). PCR‐GLOBWB 2: A 5 arcmin global
                hydrological and water resources model. Geoscientiﬁc Model Development, 11(6), 2429–2453. https://doi.org/10.5194/gmd‐11‐2429‐2018
             Tarpanelli, A., Barbetta, S., Brocca, L., & Moramarco, T. (2013). River discharge estimation by using altimetry data and simpliﬁed ﬂood
                routing modeling. Remote Sensing, 5(9), 4145–4162. https://doi.org/10.3390/rs5094145
             Tavakoly, A. A., Snow, A. D., David, C. H., Follum, M. L., Maidment, D. R., & Yang, Z.‐L. (2017). Continental‐scale river ﬂow modeling of
                the Mississippi River Basin using high‐resolution NHDPlus dataset. JAWRA Journal of the American Water Resources Association, 53(2),
                258–279. https://doi.org/10.1111/1752‐1688.12456
             Tuozzolo, S., Lind, G., Overstreet, B., Mangano, J., Fonstad, M., Hagemann, M., et al. (2019). Estimating river discharge with swath alti-
                metry: A proof of concept using AirSWOT observations. Geophysical Research Letters, 46, 1459–1466. https://doi.org/10.1029/
                2018GL080771
             Wisser, D., Fekete, B. M., Vorosmarty, C. J., & Schumann, A. H. (2010). Reconstructing 20th century global hydrography: A contribution to
                the Global Terrestrial Network‐Hydrology (GTN‐H). Hydrology and Earth System Sciences, 14(1), 1–24. https://doi.org/10.5194/hess‐14‐
                1‐2010
             Wood, E. F., Roundy, J. K., Troy, T. J., van Beek, L. P. H., Bierkens, M. F. P., Blyth, E., et al. (2011). Hyperresolution global land surface
                modeling: Meeting a grand challenge for monitoring Earth's terrestrial water. Water Resources Research, 47, W05301. https://doi.org/
                10.1029/2010WR010090
             Wu, H., Adler, R. F., Tian, Y., Huffman, G. J., Li, H., & Wang, J. (2014). Real‐time global ﬂood estimation using satellite‐based precipitation
                and a coupled land surface and routing model. Water Resources Research, 50, 2693–2717. https://doi.org/10.1002/2013WR014710
             Wu, H., Kimball, J. S., Li, H., Huang, M., Leung, L. R., & Adler, R. F. (2012). A new global river network database for macroscale hydrologic
                modeling. Water Resources Research, 48, W09701. https://doi.org/10.1029/2012WR012313
             Xia, Y., Mitchell, K., Ek, M., Cosgrove, B., Shefﬁeld, J., Luo, L., et al. (2012). Continental‐scale water and energy ﬂux analysis and validation
                for North American Land Data Assimilation System project phase 2 (NLDAS‐2): 2. Validation of model‐simulated streamﬂow. Journal of
                Geophysical Research, 117, D03110. https://doi.org/10.1029/2011JD016051
             Yamazaki, D., de Almeida, G. A. M., & Bates, P. D. (2013). Improving computational efﬁciency in global river models by implementing the
                local inertial ﬂow equation and a vector‐based river network map. Water Resources Research, 49, 7221–7235. https://doi.org/10.1002/
                wrcr.20552
             Yamazaki, D., Ikeshima, D., Sosa, J., Bates, P. D., Allen, G. H., & Pavelsky, T. (2019). MERIT Hydro: A high‐resolution global hydrography
                map based on latest topography datasets. Water Resources Research, 55, 5053–5073. https://doi.org/10.1029/2019WR024873
             Yamazaki, D., Ikeshima, D., Tawatari, R., Yamaguchi, T., O'Loughlin, F., Neal, J. C., et al. (2017). A high‐accuracy map of global terrain
                elevations. Geophysical Research Letters, 44, 5844–5853. https://doi.org/10.1002/2017GL072874
             Yamazaki, D., Kanae, S., Kim, H., & Oki, T. (2011). A physically based description of ﬂoodplain inundation dynamics in a global river
                routing model. Water Resources Research, 47, W04501. https://doi.org/10.1029/2010WR009726
             Ye, W., Bates, B. C., Viney, N. R., Sivapalan, M., & Jakeman, A. J. (1997). Performance of conceptual rainfall‐runoff models in low‐yielding
                ephemeral catchments. Water Resources Research, 33(1), 153–166. https://doi.org/10.1029/96WR02840
             Zajac, Z., Revilla‐Romero, B., Salamon, P., Burek, P., Hirpa, F. A., & Beck, H. (2017). The impact of lake and reservoir parameterization on
                global streamﬂow simulation. Journal of Hydrology, 548, 552–568. https://doi.org/10.1016/j.jhydrol.2017.03.022
             Zhang, Y., Chiew, F. H. S., Li, M., & Post, D. (2018). Predicting runoff signatures using regression and hydrological modeling approaches.
                Water Resources Research, 54, 7859–7878. https://doi.org/10.1029/2018WR023325
             Zheng, H., Yang, Z. L., Lin, P., Wei, J., Wu, W. Y., Li, L., et al. (2018). On the sensitivity of the precipitation partitioning into evapotran-
                spiration and runoff in land surface parameterizations. Water Resources Research, 55, 95–111. https://doi.org/10.1029/2017WR022236


             References From the Supporting Information
             Demaria, E. M., Nijssen, B., & Wagener, T. (2007). Monte Carlo sensitivity analysis of land surface parameters using the Variable
               Inﬁltration Capacity model. Journal of Geophysical Research, 112, D11113. https://doi.org/10.1029/2006JD007534




LIN ET AL.                                                                                                                                             6516
```
