---
parameter: Wpwp_FRACT
tier: 2
vic_version: 5.1.0 Image
unit: "1 (fraction of maximum moisture)"
---
# Wpwp_FRACT — wilting moisture threshold relative to maximum storage

## Meaning (Documented)

**Documented:** Wpwp_FRACT is wilting-point water as a fraction of maximum layer moisture, not water volume divided by soil volume. [O03 Params, lines 59 and 63](../provenance/normalized/O03/Params.md); [O21 Definitions, lines 129 and 169](../provenance/normalized/O21/Definitions.md#wpwp_fract).

## Where it acts (Documented / Inference)

**Inference:** It supplies the lower water threshold of the historical transpiration stress function, whose inverse multiplier tends to zero at wilting. [T4 section 4.5](../core-equations.md#45-canopy-resistance-and-soil-water-stress).

## Documented ranges and starting values

| Source | Version | Statement | Locator |
|---|---|---|---|
| O21 | 5.1.0 Definitions | Documented texture-based wilting water at a tension of 1500 kPa as printed; no numerical fraction or universal start is given. | [Line 169](../provenance/normalized/O21/Definitions.md#wpwp_fract) |
| O21 | 5.1.0 soiltext | Documented wilting condition 15 bar; volumetric lookup values are divided by porosity to express fractions of maximum moisture. | [original normalized lines 32 and 39 (project notes)](../provenance/normalized/O21/soiltext.md) |
| P37 | VIC 4.1.2.g | Documented joint consistency theta_cr >= theta_wp >= theta_r/(1-bd/sd); no independent sampled Wpwp interval is asserted here. | [p. 9, Eq. 1](../provenance/normalized/P37/paper.md#pdf-page-09) |

## Direction of effect (Inference, with basis)

**Inference:** Increasing Wpwp_FRACT moves complete moisture limitation toward wetter storage and reduces the inverse stress multiplier when actual water stays between the compared thresholds. Hold critical water and maximum storage fixed. Basis: numerator and denominator of the intermediate branch in [T4 section 4.5](../core-equations.md#45-canopy-resistance-and-soil-water-stress).

## Typical provenance (VICGlobal)

**Documented:** P13 estimates wilting moisture from HWSD-derived texture and the hydraulic lookup; it belongs to the uncalibrated VICGlobal product. [P13 p. 3, methods/Table 1](../provenance/normalized/P13/paper.md#pdf-page-03), [p. 12](../provenance/normalized/P13/paper.md#pdf-page-12).

## Provenance check before interpreting

Confirm whether the current value is the VICGlobal original, a calibrated value or a manual edit before interpreting it; apply the [three-way provenance distinction](README.md#provenance-check). Identify the layer, normalization denominator and corresponding critical and residual water values.

## Conditions, conflicts and unresolved items

**Unresolved:** The malformed lookup-unit header remains [X43](../provenance/extracts/cross_source_evidence_20261104.md#x43); stress-factor notation remains [X73](../provenance/extracts/cross_source_evidence_20261104.md#x73). Equal critical and wilting thresholds require a limiting convention absent from the printed intermediate formula ([T4 section 4.5](../core-equations.md#45-canopy-resistance-and-soil-water-stress)).

**Unresolved:** P13 Table 2 and O21's sample pair some texture labels with different hydraulic rows; their exact correspondence is unverified under [X83](../provenance/extracts/cross_source_evidence_20261104.md#x83). [P13 p. 4](../provenance/normalized/P13/paper.md#pdf-page-04); [O21 soiltext, original normalized lines 22–27 (project notes)](../provenance/normalized/O21/soiltext.md).

## Related

[Critical moisture](wcr_fract.md) · [Residual moisture](resid_moist.md) · [Root zones](root_zones.md)

