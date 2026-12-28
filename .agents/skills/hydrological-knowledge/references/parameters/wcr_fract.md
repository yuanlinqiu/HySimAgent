---
parameter: Wcr_FRACT
tier: 2
vic_version: 5.1.0 Image
unit: "1 (fraction of maximum moisture)"
---
# Wcr_FRACT — critical moisture threshold relative to maximum storage

## Meaning (Documented)

**Documented:** Wcr_FRACT is critical-point moisture divided by maximum layer moisture; the Image semantic table spells it Wcr_fract. The denominator differs from that of volumetric residual water. [O03 Params, lines 58 and 63](../provenance/normalized/O03/Params.md); [O21 Definitions, lines 129 and 153](../provenance/normalized/O21/Definitions.md#wcr_fract).

## Where it acts (Documented / Inference)

**Inference:** It sets the upper boundary of the intermediate moisture-stress interval, above which the historical transpiration factor no longer imposes moisture limitation. [T4 section 4.5](../core-equations.md#45-canopy-resistance-and-soil-water-stress).

## Documented ranges and starting values

| Source | Version | Statement | Locator |
|---|---|---|---|
| O21 | 5.1.0 Definitions | Documented critical water is 70% of texture-dependent field capacity, defined at -33 kPa; this is not Wcr_FRACT = 0.7. | [Line 153](../provenance/normalized/O21/Definitions.md#wcr_fract) |
| O21 | 5.1.0 soiltext | Documented conversion of volumetric water to a fraction of maximum moisture divides by porosity; the critical-point relation still comes from Definitions. | [original normalized line 39 (project notes)](../provenance/normalized/O21/soiltext.md) |
| P37 | VIC 4.1.2.g | Documented joint consistency theta_cr >= theta_wp >= theta_r/(1-bd/sd), rather than an independent sampled Wcr interval. | [p. 9, Eq. 1](../provenance/normalized/P37/paper.md#pdf-page-09) |

## Direction of effect (Inference, with basis)

**Inference:** Increasing Wcr_FRACT moves stress-free onset to wetter storage and reduces the inverse stress multiplier at the same intermediate water amount, holding maximum storage and wilting threshold fixed. Basis: the upper threshold and denominator in [T4 section 4.5, Direction of effect](../core-equations.md#45-canopy-resistance-and-soil-water-stress).

## Typical provenance (VICGlobal)

**Documented:** VICGlobal estimates critical moisture from HWSD-derived texture and the lookup's field capacity, described as about 70% of field capacity; the product is uncalibrated. [P13 p. 3, methods/Table 1](../provenance/normalized/P13/paper.md#pdf-page-03), [p. 12](../provenance/normalized/P13/paper.md#pdf-page-12).

## Provenance check before interpreting

Confirm whether the current value is the VICGlobal original, a calibrated value or a manual edit before interpreting it; apply the [three-way provenance distinction](README.md#provenance-check). Identify the layer and denominator of any recorded critical water content, including calibrated or manually entered values.

## Conditions, conflicts and unresolved items

**Unresolved:** Preserve the initial-water ambiguity ([X42](../provenance/extracts/cross_source_evidence_20261104.md#x42)), malformed lookup-unit header ([X43](../provenance/extracts/cross_source_evidence_20261104.md#x43)) and historical field-capacity normalization issue ([X61](../provenance/extracts/cross_source_evidence_20261104.md#x61)). P37's stress-factor convention remains [X73](../provenance/extracts/cross_source_evidence_20261104.md#x73).

**Unresolved:** P13 Table 2 and O21's sample pair some texture labels with different hydraulic rows; their exact correspondence is unverified under [X83](../provenance/extracts/cross_source_evidence_20261104.md#x83). [P13 p. 4](../provenance/normalized/P13/paper.md#pdf-page-04); [O21 soiltext, original normalized lines 22–27 (project notes)](../provenance/normalized/O21/soiltext.md).

## Related

[Wilting moisture](wpwp_fract.md) · [Residual moisture](resid_moist.md) · [Initial moisture](init_moist.md) · [rmin](rmin.md)

