---
parameter: Ksat
tier: 2
vic_version: 5.1.0 Image
unit: "mm/day"
---
# Ksat — layer saturated hydraulic conductivity

## Meaning (Documented)

**Documented:** Ksat is layer saturated hydraulic conductivity in mm/day. [O03 Params, line 43](../provenance/normalized/O03/Params.md); [O21 Definitions, line 69](../provenance/normalized/O21/Definitions.md#ksat).

## Where it acts (Documented / Inference)

- **Inference:** Ksat scales interlayer drainage; the unsaturated flux also depends on effective wetness and expt. [T4 section 3.1](../core-equations.md#31-moisture-dependent-hydraulic-drainage).
- **Documented:** O21 also uses Ksat in an estimate of maximum baseflow based on cell slope. [Definitions, line 58](../provenance/normalized/O21/Definitions.md#dsmax).

## Documented ranges and starting values

| Source | Version | Statement | Locator |
|---|---|---|---|
| O21 | 5.1.0 Definitions / soiltext | Documented texture-based estimate, without a universal starting value; lookup conductivity is in cm/hr, converted to mm/day by multiplication by 240. | [Definitions line 69](../provenance/normalized/O21/Definitions.md#ksat), [soiltext original normalized lines 18 and 40 (project notes)](../provenance/normalized/O21/soiltext.md) |
| P28 | VIC 4.0.4 | Documented sampled ks 1–10000 mm/day, shared across layers. | [p. 6, Table 2 and design (locator)](../provenance/normalized/P28/paper.md#pdf-page-06) |
| P37 | VIC 4.1.2.g | Documented each layer's sampled Ksat 1–10000 mm/day. | [p. 8, Table 3](../provenance/normalized/P37/paper.md#pdf-page-08) |

## Direction of effect (Inference, with basis)

**Inference:** Increasing Ksat increases instantaneous power-law drainage proportionally at fixed effective saturation and expt; evolving water stores can alter the later response. Basis: the leading conductivity factor in [T4 section 3.1, Direction of effect](../core-equations.md#31-moisture-dependent-hydraulic-drainage).

## Typical provenance (VICGlobal)

**Documented:** P13 maps HWSD-derived soil texture to a hydraulic-property lookup for Ksat. The lookup and final parameter table use different units, and the released product is uncalibrated. [P13 pp. 3](../provenance/normalized/P13/paper.md#pdf-page-03), [4, Tables 1–2](../provenance/normalized/P13/paper.md#pdf-page-04), [12](../provenance/normalized/P13/paper.md#pdf-page-12).

## Provenance check before interpreting

Confirm whether the current value is the VICGlobal original, a calibrated value or a manual edit before interpreting it; apply the [three-way provenance distinction](README.md#provenance-check). Identify the layer, value units and any multiplier or replacement after the texture-based estimate.

## Conditions, conflicts and unresolved items

**Unresolved:** Unit arithmetic does not establish that a particular released array was converted correctly ([X05](../provenance/extracts/cross_source_evidence_20261104.md#x05)). P13's source-resolution discrepancy remains [X04](../provenance/extracts/cross_source_evidence_20261104.md#x04); the historical drainage formulation and current integration behavior are qualified in [T4 section 3.1](../core-equations.md#31-moisture-dependent-hydraulic-drainage).

**Unresolved:** P13 Table 2 and O21's sample pair some texture labels with different hydraulic rows; their exact correspondence is unverified under [X83](../provenance/extracts/cross_source_evidence_20261104.md#x83). [P13 p. 4](../provenance/normalized/P13/paper.md#pdf-page-04); [O21 soiltext, original normalized lines 22–27 (project notes)](../provenance/normalized/O21/soiltext.md).

## Related

[expt](expt.md) · [Dsmax](dsmax.md) · [Residual moisture](resid_moist.md)

