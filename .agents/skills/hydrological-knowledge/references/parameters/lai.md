---
parameter: LAI
tier: 2
vic_version: 5.1.0 Image
unit: "1"
---
# LAI — leaf-area index of the represented vegetation

## Meaning (Documented)

**Documented:** LAI is the vegetation leaf-area index; the Image library lists twelve values, while Definitions describes monthly representation. [O03 Params, line 131](../provenance/normalized/O03/Params.md); [O21 Definitions, line 200](../provenance/normalized/O21/Definitions.md#lai).

## Where it acts (Documented / Inference)

- **Inference:** LAI participates in interception capacity and canopy-resistance scaling, so it affects both wet-canopy evaporation and transpiration. [T4 sections 4.2](../core-equations.md#42-wet-canopy-evaporation-and-exhaustion-of-intercepted-water) and [4.5](../core-equations.md#45-canopy-resistance-and-soil-water-stress).
- **Documented:** LAI enters the TRANSP top three in all six P37 climate classes and RR top three in its humid through semiarid classes, under VIC 4.1.2.g reference simulations. [P37 p. 20, Table 6](../provenance/normalized/P37/paper.md#pdf-page-20).
- **Documented:** The historical other-parameter guide includes LAI in canopy shortwave attenuation. [O08 historical 4.2.d, block 6](../provenance/normalized/O08/calibrate_other_4.2.d.md#block-0006).

## Documented ranges and starting values

| Source | Version | Statement | Locator |
|---|---|---|---|
| O21 | 5.1.0 Definitions | Documented monthly representation; no numerical LAI interval at this locator. | [Line 200](../provenance/normalized/O21/Definitions.md#lai) |
| P37 | VIC 4.1.2.g | Documented sampled monthly-LAI multiplier 0.1–1.16 against underlying LAI 0.01–7; these are distinct quantities. | [p. 9, Table 3](../provenance/normalized/P37/paper.md#pdf-page-09) |

## Direction of effect (Inference, with basis)

- **Inference:** Increasing LAI lowers canopy resistance and raises resistance-limited transpiration at fixed stress factors and wetness; it also increases interception capacity, with no unique integrated-ET sign after feedbacks. [T4 sections 4.5, Direction of effect](../core-equations.md#45-canopy-resistance-and-soil-water-stress) and [4.2](../core-equations.md#42-wet-canopy-evaporation-and-exhaustion-of-intercepted-water).
- **Documented:** P37 explains weaker LAI influence in tested hyperarid bare-soil settings through persistent water stress and limited vegetation. [P37 p. 20, section 4.3.2](../provenance/normalized/P37/paper.md#pdf-page-20).

## Typical provenance (VICGlobal)

**Documented:** P13 derives monthly LAI from 2017 MODIS-based GLASS observations grouped by IGBP cover type, with hemisphere-average seasonality. O16 describes separate hemisphere libraries and the v1.6c Image update to snow-free vegetation values; the product is uncalibrated. [P13 pp. 6](../provenance/normalized/P13/paper.md#pdf-page-06), [12](../provenance/normalized/P13/paper.md#pdf-page-12); [O16 lines 36–51, blocks 11–15](../provenance/normalized/O16/page_01.md#block-0011).

## Provenance check before interpreting

Confirm whether the current value is the VICGlobal original, a calibrated value or a manual edit before interpreting it; apply the [three-way provenance distinction](README.md#provenance-check). Identify the month, vegetation tile/class, dataset release and whether an absolute LAI or a multiplier was changed.

## Conditions, conflicts and unresolved items

**Unresolved:** A class identifier is not universally a unique tile ([X59](../provenance/extracts/cross_source_evidence_20261104.md#x59)). P37's resistance-factor notation remains [X73](../provenance/extracts/cross_source_evidence_20261104.md#x73), and rankings are conditional on that study ([X28](../provenance/extracts/cross_source_evidence_20261104.md#x28)).

## Related

[rmin](rmin.md) · [rarc](rarc.md) · [Root zones](root_zones.md) · [Critical moisture](wcr_fract.md)

