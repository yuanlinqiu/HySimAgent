# Routing interpretation: response, spatial support and hydrograph memory

Use this topic to distinguish runoff production from the downstream response and to interpret volume, timing and response memory. The baselines are VIC 5.1.0 Image, commit 14a371a8dbee7ea834152f8ac65e2d6d54a9c30a, and retained RVIC 1.1.1 documentation; later guidance and historical routing studies keep their own versions. Documented identifies source statements, Inference conditional deductions, and Unresolved retained discrepancies. Manual lines and physical PDF pages locate evidence. Navigation: [topic index](index.md); definitions: [O09](../provenance/extracts/source_cards/O09.md), [O10](../provenance/extracts/source_cards/O10.md).

## Mechanism and direction of effect

### Generated water and a linear response

**Documented:** VIC reports surface runoff and bottom-layer drainage as OUT_RUNOFF and OUT_BASEFLOW in mm. RVIC combines upstream source contributions into downstream discharge through impulse responses. [O05 OutputVarList, lines 49–94](../provenance/normalized/O05/OutputVarList.md); [O09 model-overview, lines 14–21 and 44–45](../provenance/normalized/O09/model-overview.md).

**Documented:** RVIC uses linear, time-invariant source-to-sink responses, representing travel within the source cell and along downstream paths with diffusion. Velocity and diffusion are potential calibration quantities, and the FAQ says the method does not track streamflow's location along its path. [O09 model-overview, lines 14–27](../provenance/normalized/O09/model-overview.md); [faq, lines 17–18](../provenance/normalized/O09/faq.md).

**Inference:** linearity permits superposition of source contributions; time invariance uses the same response after a time shift. Timing and spreading alter hydrograph shape while a correctly normalized, fully accounted response preserves its contributed water. The definition and normalization distinctions are in [core §6](../core-equations.md#6-routing-response-definitions-only-link-routing-topic), supported by [P11 pp. 8–10 (locator)](../provenance/normalized/P11/paper.md#pdf-page-08) and [O23 pp. 13–15 (locator)](../provenance/normalized/O23/atbd.md#pdf-page-13).

**Inference:** at fixed path and other response properties, a larger effective wave velocity corresponds to shorter advective travel time; diffusion controls spreading around that transport. The cited roles motivate timing-versus-width evidence rather than a unique parameter assignment. [O09 model-overview, lines 19–27](../provenance/normalized/O09/model-overview.md); [O23 p. 15 (locator)](../provenance/normalized/O23/atbd.md#pdf-page-15); [core §6](../core-equations.md#6-routing-response-definitions-only-link-routing-topic).

**Documented:** P11 couples VIC-2L surface runoff plus baseflow to a normalized fast response. **Inference:** the conceptual slow reservoir in its response analysis is not an additional soil store to count after VIC has already generated delayed drainage. Compare the land-store roles of [Ds](../parameters/ds.md), [Dsmax](../parameters/dsmax.md) and [Ws](../parameters/ws.md) with transport timing. [P11 p. 10 (locator)](../provenance/normalized/P11/paper.md#pdf-page-10); [core §§2/6](../core-equations.md#2-arno-baseflow).

### Area and response weights

| Quantity | Documented meaning | Diagnostic implication (Inference) | Source |
|---|---|---|---|
| Flow direction | Downstream neighbor; legacy VIC and ArcGIS encodings differ | Network identity precedes interpreting a connected basin | [O09 parameters, lines 24–55](../provenance/normalized/O09/parameters.md) |
| Flow distance | Zonal, meridional or diagonal path through one cell | A cell path differs from the full source-to-outlet distance | [O09 parameters, lines 24–55](../provenance/normalized/O09/parameters.md) |
| Upstream area | Physical area in m² or a cell count | A count needs the corresponding cell areas before a volume interpretation | [O09 parameters, lines 24–55](../provenance/normalized/O09/parameters.md) |
| Domain area and land fraction | Geographic cell area, with m²/rad² examples, and a separate land fraction | Geometry, units and fractional support enter separately | [O09 parameters, lines 60–72](../provenance/normalized/O09/parameters.md); [O10 convolution, lines 146–151](../provenance/normalized/O10/convolution.md) |
| Pour point | Selected outlet, optionally with a name or contributing area | Station identity and its upstream support define the comparison | [O09 parameters, lines 74–83](../provenance/normalized/O09/parameters.md) |

**Documented:** high-resolution responses are remapped to the land grid by first-order conservative area remapping, described as retaining the land-cell unit response. Without remapping the domain is a same-resolution subset of the routing grid; the guide also identifies differing y-axis order in examples. [O09 model-overview, lines 41–42](../provenance/normalized/O09/model-overview.md); [parameters, lines 50–72](../provenance/normalized/O09/parameters.md).

**Documented:** the documented fraction constraint gives final unit-hydrograph sums an upper bound of the domain fractions. **Inference:** equality is not required, and a response that already includes a contribution weight changes volume if that same weight is applied again. The upper-bound meaning is [IR02](../provenance/extracts/cross_source_evidence_20261104.md#ir02); version-dependent advice remains [X41](../provenance/extracts/cross_source_evidence_20261104.md#x41). [O09 parameters, lines 154–160](../provenance/normalized/O09/parameters.md); [later guide, lines 154–160](../provenance/normalized/O09_RVIC/parameters_after_PR115.md).

**Inference:** nested gauges share upstream water. Their total hydrographs are overlapping exports unless incremental catchments are distinguished. This follows the source-to-sink and upstream-area definitions, [O09 overview, line 45](../provenance/normalized/O09/model-overview.md) and [parameters, lines 24–55 and 74–83](../provenance/normalized/O09/parameters.md).

### Response memory and the comparison statistic

**Documented:** the source-cell unit response describes travel to its edge; illustrated ordinates sum to one with time in seconds and an interval of one hour or less. The IRF output interval is a multiple of that interval, and separate durations describe retained response length and maximum cell/basin travel time. [O09 parameters, lines 85–100, 150–152, 167–173 and 200–208](../provenance/normalized/O09/parameters.md).

**Inference:** an analysis window can receive previously generated water and finish with water still in transit. Window runoff and exported volume therefore differ when their boundary memory differs; response-tail completeness is part of this accounting. [O09 model-overview, lines 26–45](../provenance/normalized/O09/model-overview.md); [core §6](../core-equations.md#6-routing-response-definitions-only-link-routing-topic).

**Documented:** standalone RVIC history distinguishes mean, instantaneous, maximum and minimum values, grid/outlet organization, and m³/s versus kg m⁻² s⁻¹ units; its documented frequency conventions distinguish timesteps, monthly output and hours. **Inference:** a known-interval mean volumetric rate yields volume when multiplied by duration; a maximum or instantaneous sample has a different support. [O10 convolution, lines 95–131](../provenance/normalized/O10/convolution.md).

**Documented — historical scale condition:** the VIC 4.2.d calibration guide's 1.5 m/s velocity and 800 m²/s diffusivity suggestion concerns monthly means in the context of large-basin applications. Its Weser examples are 1–3 m/s and 200–4000 m²/s, attributed by that guide to earlier work. These are historical examples, not current RVIC defaults. [O08 calibration_4.2.d, lines 89–105](../provenance/normalized/O08/calibration_4.2.d.md).

## Diagnostic signals

These are **Inference** patterns grounded in the response and support definitions.

- Similar total generated water but late, early, broad or narrow outlet peaks focuses attention on response timing after checking the time of runoff/melt production. [O09 overview, lines 14–27 and 44–45](../provenance/normalized/O09/model-overview.md).
- A nearly proportional volume discrepancy across intervals, with similar hydrograph shape, makes source area, contribution weights and quantity units discriminating evidence. [O09 parameters, lines 60–72 and 154–160](../provenance/normalized/O09/parameters.md).
- A mismatch concentrated near the beginning/end of an evaluation window points to inherited or remaining routing memory and retained tails. [O09 parameters, lines 150–152 and 200–208](../provenance/normalized/O09/parameters.md).
- A flood-peak difference between a daily average and an instantaneous/extreme statistic identifies a support difference before a transport explanation. [O10 convolution, lines 110–131](../provenance/normalized/O10/convolution.md).

## Candidate causes and discriminating evidence

**Inference:** candidates are ordered by the direct evidence accompanying each signal; replace that order when measured upstream evidence points elsewhere.

| Signal | Candidate causes, ordered by supporting evidence | Discriminating evidence | Source |
|---|---|---|---|
| Runoff generation is timely but outlet peaks are late | 1. Travel-time response; 2. response/time-label mismatch; 3. unresolved upstream phase or storage | Runoff/baseflow timing, source-to-outlet response, interval labels and snow depletion | [O09 overview, lines 14–27/44–45](../provenance/normalized/O09/model-overview.md); [core §6](../core-equations.md#6-routing-response-definitions-only-link-routing-topic) |
| Outlet volume bias with plausible timing | 1. Area/fraction support; 2. flux/statistic units; 3. land water-balance bias | Effective source area, response weights, discharge statistic, generated-water balance | [O09 parameters, lines 60–72/154–160](../provenance/normalized/O09/parameters.md); [O10 convolution, lines 110–131](../provenance/normalized/O10/convolution.md) |
| Peak is broad after a sharp generated-water pulse | 1. Response spreading; 2. averaging interval; 3. spatially staggered source supply | IRF shape/tail, mean versus maximum support, source-cell timing | [O09 overview, lines 19–27/41–45](../provenance/normalized/O09/model-overview.md); [O10 convolution, lines 95–131](../provenance/normalized/O10/convolution.md) |
| Early/late-window volume fails to match input | 1. Routing memory; 2. incomplete retained response; 3. land-store change | Initial/final response history, complete lag contributions, land endpoint stores | [O09 parameters, lines 85–100/150–152/167–173/200–208](../provenance/normalized/O09/parameters.md); [O10 convolution, lines 48–58/153–156](../provenance/normalized/O10/convolution.md) |
| Modeled and station catchment support disagree | 1. Outlet/network delineation; 2. product coverage/connectivity; 3. land-fraction definition | Station coordinates and upstream area, incremental versus cumulative basins, product provenance | [O09 parameters, lines 24–83](../provenance/normalized/O09/parameters.md); [P15 card](../provenance/extracts/source_cards/P15.md) |

## Regime dependence

- **Inference — [seasonal snow](../regime-index.md#24-seasonal-snow) and [high relief](../regime-index.md#26-high-relief):** elevation-dependent melt can spread source timing before channel transport; plausible depletion timing followed by delayed discharge makes response memory more discriminating. [O07 SnowBandsText, lines 14–22](../provenance/normalized/O07/SnowBandsText.md); [core §§5–6](../core-equations.md#6-routing-response-definitions-only-link-routing-topic).
- **Inference — [dry regimes](../regime-index.md#21-hyper-aridarid):** uncertain intermittent network connectivity is a possible area/support explanation, distinct from infiltration sensitivity. Product-specific limitations remain in [MERIT details](../data-context/merit-and-vicglobal-products.md#provider-limitations). [O16 Hydro, lines 280–322 (locator)](../provenance/normalized/O16/page_03.md); [P15](../provenance/extracts/source_cards/P15.md).
- **Inference — [possible regulation](../regime-index.md#3-regulation-recognition-report-only-no-treatment-advice):** where independent upstream evidence supports regulation, altered seasonal or extreme-flow signatures describe a possible represented-system mismatch. Report the judgement and its evidence; any follow-up advice remains conditional. [Regime reporting basis](../regime-index.md#33-what-to-report).

## Conditions, versions and conflicts

- **Unresolved — [X41](../provenance/extracts/cross_source_evidence_20261104.md#x41):** the 1.1.1 guide favors the fraction constraint for coastal cells and not otherwise; the later guide favors it in most cases except nested basins. Both state an upper bound, as retained by [IR02](../provenance/extracts/cross_source_evidence_20261104.md#ir02). Neither describes verified current-project behavior. [O09 and later guide, lines 154–160](../provenance/normalized/O09/parameters.md); [later snapshot](../provenance/normalized/O09_RVIC/parameters_after_PR115.md).
- **Unresolved — [X23](../provenance/extracts/cross_source_evidence_20261104.md#x23):** mislabeled fraction/area descriptions do not replace the supported concepts. [O09 parameters, lines 223–228 versus 65–70](../provenance/normalized/O09/parameters.md); [O10 convolution, lines 146–151](../provenance/normalized/O10/convolution.md).
- **Unresolved — [X09](../provenance/extracts/cross_source_evidence_20261104.md#x09)/[X32](../provenance/extracts/cross_source_evidence_20261104.md#x32):** degraded routing-equation notation and P10 sign/figure-attribution issues remain excluded from numerical prescriptions. [O09 overview, lines 27–39](../provenance/normalized/O09/model-overview.md); [P10 pp. 5/8–10 (project notes)](../provenance/normalized/P10/paper.md#pdf-page-05). Historical core-equation differences remain [X48](../provenance/extracts/cross_source_evidence_20261104.md#x48)/[X64](../provenance/extracts/cross_source_evidence_20261104.md#x64).
- **Unresolved:** initialization mode names and calendars do not establish the complete numerical water history; mass-flux area normalization and universal response-tail tolerance are not specified here. [O10 convolution, lines 48–58, 128–131 and 153–156](../provenance/normalized/O10/convolution.md).
- **Documented qualification:** integrated VIC routing uses a matching VIC domain and OUT_DISCHARGE; its page reports RVIC 1.1.0 testing. Standalone history semantics remain separate. Coastal aggregation advice concerns CESM coastal cells. [O10 Routing, lines 14–28](../provenance/normalized/O10/Routing.md); [O09 parameters, lines 135–140](../provenance/normalized/O09/parameters.md). O08's monthly-scale examples do not establish daily timing adequacy. [O08 lines 89–105](../provenance/normalized/O08/calibration_4.2.d.md).

## Where to read next

- [Core §6](../core-equations.md#6-routing-response-definitions-only-link-routing-topic), [P10](../provenance/extracts/source_cards/P10.md), [P11](../provenance/extracts/source_cards/P11.md), [P12 RVIC context](../provenance/extracts/source_cards/P12_Hamman_2017.md) and [routing synthesis](../provenance/extracts/paper_synthesis_20261109.md#paper-routing).
- [Spatial support](spatial-parameters.md) and [output/balance accounting](outputs-observations-and-balance.md) for area, aggregation and finite-window volumes.
- [P15](../provenance/extracts/source_cards/P15.md) for hydrography limitations and [P16](../provenance/extracts/source_cards/P16.md) for a VIC–RAPID comparison with evaluation-overlap limits; RAPID context remains distinct from RVIC.
