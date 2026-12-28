# Spatial support, fractions and parameter interpretation

Use this topic to interpret parameter fields and distinguish a physical response from a support or provenance mismatch. The baseline is VIC 5.1.0 Image, commit 14a371a8dbee7ea834152f8ac65e2d6d54a9c30a; routing definitions use retained RVIC 1.1.1 documentation and products keep their captured releases. Documented denotes source statements, Inference conditional reasoning, and Unresolved an unestablished definition or conflict. Manual lines and physical PDF pages provide evidence locators. Navigation: [topic index](index.md); definitions: [O03](../provenance/extracts/source_cards/O03.md).

## Mechanism and direction of effect

### Fractions select different physical supports

**Documented:** the land model combines vegetation-tile and elevation-band contributions by their respective areas. Vegetation fractions repeat within each elevation band; the documented partitions are normalized and area-weighted band elevation matches cell elevation. [O07 ModelOverview, lines 43–46 and 109–116](../provenance/normalized/O07/ModelOverview.md); [SnowBandsText, lines 18–22](../provenance/normalized/O07/SnowBandsText.md); [O03 Params, line 17](../provenance/normalized/O03/Params.md).

| Quantity | Documented numerator and denominator | Effect on interpretation (Inference) | Source |
|---|---|---|---|
| Domain mask and cell activation | Binary inclusion or activation | A change selects represented cells, rather than continuously scaling their land area | [O03 Domain, lines 22–24](../provenance/normalized/O03/Domain.md); [Params, line 33](../provenance/normalized/O03/Params.md) |
| Domain fraction | Table says land fraction; example says active fraction | Effective-area interpretation depends on the unresolved wording and actual domain definition | [O03 Domain, lines 24 and 44–50](../provenance/normalized/O03/Domain.md) |
| Cv | Cell share assigned to a vegetation tile | Increasing the share increases that tile's weight relative to the area it replaces | [O03 Params, lines 73–92](../provenance/normalized/O03/Params.md); [core §4.1](../core-equations.md#41-area-weighted-et-and-the-five-component-total) |
| FCANOPY | Vegetated cover within the tile's canopy/gap treatment | Alters within-tile partition, separately from the tile's cell-area weight | [O03 Params, lines 108–112](../provenance/normalized/O03/Params.md); [O07 ModelOverview, lines 43–54](../provenance/normalized/O07/ModelOverview.md) |
| AreaFract and Pfactor | Band share of cell area and band share of cell precipitation, respectively | Changing a precipitation share changes supply; changing an area share changes contribution support | [O03 Params, lines 151–168](../provenance/normalized/O03/Params.md); [snow-band card](../parameters/snow_bands.md) |
| root_fract | Roots in a root zone relative to total roots | Changes access to water by depth; root zones and soil layers are distinct | [O03 Params, lines 91–92](../provenance/normalized/O03/Params.md); [root-zone card](../parameters/root_zones.md) |
| Routing contribution | Flow from upstream cells reaching a selected point at a given lag; domain area and land fraction are separate quantities | Weights the source-to-outlet response and its volume | [O09 overview, line 45](../provenance/normalized/O09/model-overview.md); [parameters, lines 60–72](../provenance/normalized/O09/parameters.md) |

**Inference:** a cell flux, land-area flux and outlet-weighted contribution can have different denominators even when they share coordinates. Multiplying by another fraction changes the volume unless that fraction represents a previously unaccounted support. The basis is the separate area and response definitions above, including [O09 parameters, lines 60–72](../provenance/normalized/O09/parameters.md).

### Storage, drainage and vegetation parameters

**Documented:** initial moisture is water depth in mm, whereas layer depth is thickness in m. Critical and wilting fractions use maximum moisture as denominator; residual moisture uses total soil-layer volume. [O03 Params, lines 45–47 and 58–63](../provenance/normalized/O03/Params.md).

**Inference — dimensional identity:** for volumetric water content theta and layer thickness z in m, water depth is 1000 × theta × z mm. A fraction of maximum storage needs that maximum before the same conversion applies. Thus the manual's 70%-of-field-capacity description is not itself a critical fraction of 0.7. [O03 Params, lines 45–47 and 58–63](../provenance/normalized/O03/Params.md); [Wcr_FRACT](../parameters/wcr_fract.md); [core §1.2](../core-equations.md#12-maximum-capacity-porosity-and-soil-thickness).

| Parameter family | Conditional direction (Inference) | Read | Evidence |
|---|---|---|---|
| infilt and depth | Larger infilt raises direct-runoff tendency at comparable capacity and state; greater thickness raises capacity at fixed porosity | [infilt](../parameters/infilt.md), [depth](../parameters/depth.md); [core §1](../core-equations.md#1-variable-infiltration-curve-and-direct-runoff) | [O21 Definitions, lines 21 and 49](../provenance/normalized/O21/Definitions.md); [P28 p. 3 (locator)](../provenance/normalized/P28/paper.md#pdf-page-03) |
| Ds, Dsmax, Ws and c | Distinguish release scale, transition discharge, transition storage and the wet-branch exponent role | [Ds](../parameters/ds.md), [Dsmax](../parameters/dsmax.md), [Ws](../parameters/ws.md), [c](../parameters/c.md); [core §2](../core-equations.md#2-arno-baseflow) | [O03 Params, lines 38–41](../provenance/normalized/O03/Params.md) |
| Ksat, expt and residual moisture | Conductivity scales local drainage; a larger positive exponent reduces it at fixed interior effective saturation; the residual defines that saturation reference | [Ksat](../parameters/ksat.md), [expt](../parameters/expt.md), [residual moisture](../parameters/resid_moist.md); [core §3](../core-equations.md#3-interlayer-drainage-and-soil-water-movement) | [O03 Params, lines 42–43 and 63](../provenance/normalized/O03/Params.md); [P28 p. 3 (locator)](../provenance/normalized/P28/paper.md#pdf-page-03) |
| LAI, resistance and roots | Larger LAI reduces resistance at fixed stress and increases interception capacity; roots control access to stored water | [LAI](../parameters/lai.md), [rmin](../parameters/rmin.md), [rarc](../parameters/rarc.md), [root zones](../parameters/root_zones.md); [core §4](../core-equations.md#4-evapotranspiration-components-and-canopy-resistance) | [O03 Params, lines 91–92 and 128–140](../provenance/normalized/O03/Params.md); [P37 p. 20](../provenance/normalized/P37/paper.md#pdf-page-20) |

**Documented:** Ksat and ordinary Dsmax use mm/day, bubble uses cm, soil depth uses m, and resistances use s/m; magnitudes have meaning only with their physical quantity and unit. [O03 Params, lines 38–50 and 128–140](../provenance/normalized/O03/Params.md).

### Provenance check

Before interpreting a current value, establish whether it is the **VICGlobal original, a calibrated value or a manual edit** using the [parameter-card provenance check](../parameters/README.md#provenance-check).

**Documented:** P13 describes input soil/land-cover products and pedotransfer assumptions, with initial layer thicknesses of 0.1, 0.2 and 0.7 m and an uncalibrated distributed product. **Inference:** an inherited estimate, fitted effective value and undocumented change carry different evidence about the basin; the current field's origin is needed separately for each parameter. [P13 pp. 3–4](../provenance/normalized/P13/paper.md#pdf-page-03); [p. 12](../provenance/normalized/P13/paper.md#pdf-page-12). Retain its source-resolution and unit qualifications [X04](../provenance/extracts/cross_source_evidence_20261104.md#x04) and [X05](../provenance/extracts/cross_source_evidence_20261104.md#x05).

**Documented:** VICGlobal parameter estimates, MERIT terrain heights and MERIT hydrography have distinct product roles and spatial supports. Release/seasonality details, height references, encoding and construction thresholds are in [MERIT and VICGlobal products](../data-context/merit-and-vicglobal-products.md), preserving [O16 VICGlobal lines 30–51](../provenance/normalized/O16/page_01.md), [DEM lines 15–30 and 96–108 (locator)](../provenance/normalized/O16/page_02.md), [Hydro lines 166–205 (locator)](../provenance/normalized/O16/page_03.md) and [Basins lines 21–51 and 66–75 (locator)](../provenance/normalized/O16/page_04.md).

## Diagnostic signals

These **Inference** patterns connect support and parameter meanings to observable differences.

- A persistent discharge-volume ratio with plausible timing directs attention to contributing area, land fraction and flux denominator alongside precipitation/ET balance. [O09 parameters, lines 60–72](../provenance/normalized/O09/parameters.md); [routing topic](routing-interpretation.md).
- A plausible cell mean accompanied by extreme tile or band contributions points to weighting, supply allocation or real subgrid heterogeneity. [O07 ModelOverview, lines 43–46 and 109–116](../provenance/normalized/O07/ModelOverview.md); [O03 Params, lines 151–168](../provenance/normalized/O03/Params.md).
- Implausible water amounts appearing after a depth or moisture change indicate a denominator/depth question; the relevant comparison is amount versus capacity, not the fraction's bare number. [O03 Params, lines 45–47 and 58–63](../provenance/normalized/O03/Params.md); [core §1.2](../core-equations.md#12-maximum-capacity-porosity-and-soil-thickness).
- Similar outlet fit but contrasting seasonal ET, layer water or spatial parameter fields motivates a scale/provenance comparison. Regional field coherence and local fit are different evidence. [P36 source-supported content](../provenance/extracts/source_cards/P36.md#evidence-package-and-source-supported-content); [P43 source-supported content](../provenance/extracts/source_cards/P43.md#evidence-package-and-source-supported-content).

## Candidate causes and discriminating evidence

**Inference:** order hypotheses by the supporting observation named in each row, then revise the order using the actual fields. No universal sensitivity order is implied.

| Signal | Candidate causes, ordered by supporting evidence | Discriminating evidence | Source |
|---|---|---|---|
| Basin-area mismatch accompanies volume bias | 1. Different upstream/local/land-area definitions; 2. outlet or connectivity mismatch; 3. physical water partition | Station and modeled upstream support, cell area and fractions, nested contributing areas, precipitation and ET | [O09 parameters, lines 60–72](../provenance/normalized/O09/parameters.md); [P15 card](../provenance/extracts/source_cards/P15.md) |
| Cell total conflicts with plausible band quantities | 1. Area versus precipitation weighting; 2. band elevation/forcing support; 3. soil response | Distinct AreaFract/Pfactor meanings, weighted elevation, band supply and fluxes | [O03 Params, lines 17 and 151–168](../provenance/normalized/O03/Params.md); [O07 SnowBandsText, lines 18–22](../provenance/normalized/O07/SnowBandsText.md) |
| Layer-water amount is inconsistent with changed depth | 1. Water-depth/volume-fraction conversion; 2. fraction-of-maximum denominator; 3. changed actual storage | Layer thickness, units, maximum-water definition, original and current parameter provenance | [O03 Params, lines 45–47 and 58–63](../provenance/normalized/O03/Params.md); [X05](../provenance/extracts/cross_source_evidence_20261104.md#x05) |
| Baseflow parameters appear incomparable across studies | 1. Different baseflow parameterization; 2. calibration/forcing context; 3. physical basin contrast | Ordinary-ARNO versus alternative coefficient meanings, current origins and study versions | [O03 Params, lines 38–41 and 69](../provenance/normalized/O03/Params.md); [O02 GlobalParam, line 172](../provenance/normalized/O02/GlobalParam.md); [core §2.2](../core-equations.md#22-historical-alternative-coefficients-and-the-nijssen2001-interpretation) |
| Vegetation-related ET differs with soil-water depth profile | 1. Root access and water stress; 2. LAI/resistance; 3. meteorological demand | Root-zone/layer overlap, critical/wilting fractions, component ET and forcing | [P37 p. 20](../provenance/normalized/P37/paper.md#pdf-page-20); [root-zone card](../parameters/root_zones.md) |

## Regime dependence

- **Documented — [dry and semi-arid regimes](../regime-index.md#22-semi-arid):** P37's dry-class runoff targets emphasize infiltration, second-layer depth and hydraulic exponent, while its vegetation targets retain root-zone water availability. Interpret the current field against the matched metric and its origin. [P37 p. 20, Table 6](../provenance/normalized/P37/paper.md#pdf-page-20); [X28](../provenance/extracts/cross_source_evidence_20261104.md#x28).
- **Documented — [humid regimes](../regime-index.md#23-humid-rain-dominated):** P37's wet-class high-flow targets emphasize lower-layer release and storage; runoff-ratio/transpiration targets emphasize LAI and minimum resistance. These are VIC 4.1.2.g reference-simulation results. [P37 pp. 10–11](../provenance/normalized/P37/paper.md#pdf-page-10); [p. 20](../provenance/normalized/P37/paper.md#pdf-page-20).
- **Inference — [high relief](../regime-index.md#26-high-relief):** band precipitation and area shares determine whether a within-cell elevation contrast affects supply, weighting or both. Basin-average elevation alone misses this distinction. [O07 SnowBandsText, lines 14–22](../provenance/normalized/O07/SnowBandsText.md).

## Conditions, versions and conflicts

- **Unresolved:** land-versus-active domain fraction and zone_fract-versus-root_fract wording do not define a complete schema. [O03 Domain, lines 24 and 45](../provenance/normalized/O03/Domain.md); [Params, lines 17 and 92](../provenance/normalized/O03/Params.md).
- **Unresolved — [X19](../provenance/extracts/cross_source_evidence_20261104.md#x19):** the infiltration curve's shape definition conflicts with the example's mm/day label. [O03 Params, lines 37 and 212–216](../provenance/normalized/O03/Params.md).
- **Unresolved:** the alternative baseflow option reinterprets Ds/Dsmax/Ws/c as D1–D4 without the complete conversion in these passages. [O03 Params, line 69](../provenance/normalized/O03/Params.md); [O02 GlobalParam, line 172](../provenance/normalized/O02/GlobalParam.md).
- **Unresolved — [X20](../provenance/extracts/cross_source_evidence_20261104.md#x20)/[X21](../provenance/extracts/cross_source_evidence_20261104.md#x21):** MERIT encoding and upstream-variable identity discrepancies remain beside their [product definitions](../data-context/merit-and-vicglobal-products.md#encoding-and-attribute-conflicts), with [O16 Hydro lines 113–163 and 184–187 (locator)](../provenance/normalized/O16/page_03.md). Provider limitations at [line 39 and lines 280–322 (locator)](../provenance/normalized/O16/page_03.md) retain local connectivity uncertainty.
- **Unresolved — [X04](../provenance/extracts/cross_source_evidence_20261104.md#x04)/[X05](../provenance/extracts/cross_source_evidence_20261104.md#x05):** P13 source-resolution wording and dimensional conversions do not certify a particular released field's construction. [P13 pp. 3–4](../provenance/normalized/P13/paper.md#pdf-page-03).
- **Documented qualification — [X28](../provenance/extracts/cross_source_evidence_20261104.md#x28):** sensitivity varies with version, candidate space and metric. Spatial coherence or an improved aggregated score alone does not establish transferability or process fidelity. [P37 pp. 10–11/20](../provenance/normalized/P37/paper.md#pdf-page-10); [P36](../provenance/extracts/source_cards/P36.md); [P43](../provenance/extracts/source_cards/P43.md).

## Where to read next

- [Parameter inventory and Provenance check](../parameters/README.md), then the relevant equation and parameter card; [O21](../provenance/extracts/source_cards/O21.md), [O22](../provenance/extracts/source_cards/O22.md) and [O23](../provenance/extracts/source_cards/O23.md) retain definition/equation evidence.
- [Product details](../data-context/merit-and-vicglobal-products.md), [P13](../provenance/extracts/source_cards/P13.md) and [P15](../provenance/extracts/source_cards/P15.md) for data provenance and area/connectivity evidence.
- [Calibration and diagnostic reasoning](calibration-and-diagnostic-reasoning.md) and the [parameter/scale synthesis](../provenance/extracts/paper_synthesis_20261109.md#paper-parameters) for sensitivity, identifiability and spatial transfer.
