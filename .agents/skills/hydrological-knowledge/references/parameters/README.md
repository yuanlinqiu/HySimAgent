# Parameter cards: three tiers

This inventory contains 27 cards covering 32 parameter names: six Tier 1 cards, nine Tier 2 cards and twelve Tier 3 cards. Shared cards retain separate meanings for root-zone thickness/fraction, snow-band quantities, bulk/particle density and bare-soil/snow roughness. Each card uses the VIC 5.1.0 Image semantic baseline, pinned to commit 14a371a8dbee7ea834152f8ac65e2d6d54a9c30a. [O03 identity](../provenance/extracts/source_cards/O03.md#source-identity-and-evidence-package).

## Reading convention

Documented marks source definitions, reported ranges and study results; Inference marks reasoning with its basis and conditions; Unresolved marks an unestablished mapping, missing provenance or retained discrepancy. Follow the [T4 evidence convention](../core-equations.md). Source ranges, starting values and historical sampled intervals remain separate and are not project calibration bounds or recommended values. A reported sensitivity rank does not supply a response sign; P37's rankings depend on climate, metric and reference-simulation design. [P37 checked scope](../provenance/extracts/source_cards/P37.md#equations-tables-and-definitions-checked-t3-2026-11-11).

## Provenance check

For each value, identify the source dataset and release, the extraction or resampling method, any unit or representation changes, subsequent calibration or manual edits, and the field in the accepted Run artifact. An uncalibrated field may already contain normalized root fractions or a new snow-band representation. Use the preparation manifest and the actual parameter file to identify those transformations. Mark undocumented steps Unresolved. [Spatial parameter interpretation](../topics/spatial-parameters.md) and [VICGlobal product history](../data-context/merit-and-vicglobal-products.md).

Report units from the file when present. If a versioned manual supplies the expected unit, cite that source and record the missing file attribute. For a spatial summary, verify agreement between the domain mask and active parameter cells, exclude missing values, preserve the layer, root zone, tile or band, and report the valid count and weighting. [CF quantity and unit metadata](../data-context/cf-encoding.md#quantity-unit-and-statistic).

Missing provenance does not prevent explaining a documented general definition, but limits claims about the current value.

| Confirmed origin | How interpretation differs | Evidence basis |
|---|---|---|
| VICGlobal original | **Documented:** interpret as an uncalibrated product estimate or assumption, preserving its specific generation method. A fixed manual-derived constant, a texture-derived hydraulic property and a vegetation-class estimate carry different information. | [P13 pp. 2–3, soil methods](../provenance/normalized/P13/paper.md#pdf-page-02), [pp. 6–7, vegetation methods](../provenance/normalized/P13/paper.md#pdf-page-06), [p. 12, uncalibrated product](../provenance/normalized/P13/paper.md#pdf-page-12) |
| Calibrated value | **Inference:** interpret as conditional on the actual forcing, objective, fitting period and parameter set, rather than automatically as a direct physical measurement; distinguish it from the original dataset assumption. Establish those conditions before using its magnitude to explain a mechanism. | [P13 pp. 9–10, separate basin calibration experiments](../provenance/normalized/P13/paper.md#pdf-page-09); [P45 p. 15, dependence on priors, tuning and forcing](../provenance/normalized/P45/paper.md#pdf-page-15) |
| Manual edit | **Inference:** interpret through the recorded reason, supporting data and affected parameters. An edit alone does not establish empirical calibration or improvement; if it was a documented manual calibration, use the calibrated interpretation as well. | [P13 p. 9, explicitly documented manual calibration](../provenance/normalized/P13/paper.md#pdf-page-09); [O03 parameter quantities](../provenance/extracts/source_cards/O03.md#soil-and-baseflow-parameters) |

For the VICGlobal release, O16 records v1.6d and the preceding v1.6c Image updates to resistance and seasonal vegetation properties; the label VICGlobal alone does not identify which values were retained. [O16 lines 33–39, blocks 10–11](../provenance/normalized/O16/page_01.md#block-0010). Where the assigned sources do not specify a parameter's generation method, its card states Unresolved rather than extending the dataset's general description to that field.

## Three-tier inventory

Meanings below follow the cited O03 semantic rows; 1 denotes a dimensionless quantity. Shape/exponent interpretations are supported by [T4](../core-equations.md#appendix-symbol-to-parameter-map), while quartz's unit qualification is retained in its card. Tier is this task's reading priority, not a universal sensitivity rank.

| Parameter | Tier | One-sentence meaning | Unit | Card |
|---|---|---|---|---|
| infilt | 1 | Infiltration-capacity curve shape. [O03 line 37](../provenance/normalized/O03/Params.md). | 1 | [infilt](infilt.md) |
| Ds | 1 | Fraction of maximum baseflow at nonlinear onset. [O03 line 38](../provenance/normalized/O03/Params.md). | 1 | [ds](ds.md) |
| Dsmax | 1 | Maximum baseflow velocity. [O03 line 39](../provenance/normalized/O03/Params.md). | mm/day | [dsmax](dsmax.md) |
| Ws | 1 | Fraction of maximum soil moisture at nonlinear onset. [O03 line 40](../provenance/normalized/O03/Params.md). | 1 | [ws](ws.md) |
| c | 1 | Baseflow-curve exponent. [O03 line 41](../provenance/normalized/O03/Params.md). | 1 | [c](c.md) |
| depth | 1 | Individual layer thickness, with distinct surface, middle and bottom roles. [O03 line 47](../provenance/normalized/O03/Params.md). | m | [depth](depth.md) |
| expt | 2 | Layer conductivity exponent. [O03 line 42](../provenance/normalized/O03/Params.md). | 1 | [expt](expt.md) |
| Ksat | 2 | Layer saturated hydraulic conductivity. [O03 line 43](../provenance/normalized/O03/Params.md). | mm/day | [ksat](ksat.md) |
| LAI | 2 | Leaf-area index of the represented vegetation. [O03 line 131](../provenance/normalized/O03/Params.md). | 1 | [lai](lai.md) |
| rmin | 2 | Minimum stomatal resistance. [O03 line 130](../provenance/normalized/O03/Params.md). | s/m | [rmin](rmin.md) |
| rarc | 2 | Vegetation architectural resistance. [O03 line 129](../provenance/normalized/O03/Params.md). | s/m | [rarc](rarc.md) |
| root_depth | 2 | Root-zone thickness; the sum gives total penetration. [O03 line 91](../provenance/normalized/O03/Params.md). | m | [root_zones](root_zones.md) |
| root_fract | 2 | Fraction of roots in a root zone. [O03 line 92](../provenance/normalized/O03/Params.md). | 1 | [root_zones](root_zones.md) |
| Wcr_FRACT | 2 | Critical-point moisture relative to maximum moisture. [O03 line 58](../provenance/normalized/O03/Params.md). | 1; maximum-moisture fraction | [wcr_fract](wcr_fract.md) |
| Wpwp_FRACT | 2 | Wilting-point moisture relative to maximum moisture. [O03 line 59](../provenance/normalized/O03/Params.md). | 1; maximum-moisture fraction | [wpwp_fract](wpwp_fract.md) |
| resid_moist | 2 | Residual water volume divided by soil volume. [O03 line 63](../provenance/normalized/O03/Params.md). | mm/mm; volumetric | [resid_moist](resid_moist.md) |
| AreaFract | 3 | Share of cell area in an elevation band. [O03 line 166](../provenance/normalized/O03/Params.md). | 1 | [snow_bands](snow_bands.md) |
| Pfactor | 3 | Share of cell precipitation assigned to a band. [O03 line 168](../provenance/normalized/O03/Params.md). | 1 | [snow_bands](snow_bands.md) |
| elevation | 3 | Mean or median elevation of a band. [O03 line 167](../provenance/normalized/O03/Params.md). | m | [snow_bands](snow_bands.md) |
| avg_T | 3 | Soil temperature at the lower thermal boundary. [O03 line 48](../provenance/normalized/O03/Params.md). | degC | [avg_t](avg_t.md) |
| dp | 3 | Thermal damping depth. [O03 line 49](../provenance/normalized/O03/Params.md). | m | [dp](dp.md) |
| bubble | 3 | Soil bubbling pressure. [O03 line 50](../provenance/normalized/O03/Params.md). | cm | [bubble](bubble.md) |
| quartz | 3 | Soil quartz content. [O03 line 51](../provenance/normalized/O03/Params.md). | 1; exact fraction basis unresolved | [quartz](quartz.md) |
| bulk_density | 3 | Bulk density of a soil layer. [O03 line 52](../provenance/normalized/O03/Params.md). | kg/m3 | [bulk_density](bulk_density.md) |
| soil_density | 3 | Soil-particle density. [O03 line 53](../provenance/normalized/O03/Params.md). | kg/m3 | [bulk_density](bulk_density.md) |
| rough | 3 | Bare-soil surface roughness length. [O03 line 60](../provenance/normalized/O03/Params.md). | m | [rough](rough.md) |
| snow_rough | 3 | Snow surface roughness length. [O03 line 61](../provenance/normalized/O03/Params.md). | m | [rough](rough.md) |
| wind_h | 3 | Height represented by wind observations. [O03 line 136](../provenance/normalized/O03/Params.md). | m | [wind_h](wind_h.md) |
| off_gmt | 3 | Time offset relative to GMT. [O03 line 57](../provenance/normalized/O03/Params.md). | hours | [off_gmt](off_gmt.md) |
| annual_prec | 3 | Average annual precipitation amount. [O03 line 62](../provenance/normalized/O03/Params.md). | mm | [annual_prec](annual_prec.md) |
| fs_active | 3 | Cell frozen-soil activation indicator. [O03 line 64](../provenance/normalized/O03/Params.md). | 0/1 indicator | [fs_active](fs_active.md) |
| init_moist | 3 | Initial water amount of a soil layer. [O03 line 45](../provenance/normalized/O03/Params.md). | mm | [init_moist](init_moist.md) |

