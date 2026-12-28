---
parameter: resid_moist
tier: 2
vic_version: 5.1.0 Image
unit: "mm/mm (water volume / soil volume)"
---
# resid_moist — residual volumetric soil moisture

## Meaning (Documented)

**Documented:** resid_moist is residual water volume divided by total layer volume; Definitions describes this water as unavailable to drainage or ET. Its denominator differs from critical and wilting fractions. [O03 Params, line 63](../provenance/normalized/O03/Params.md); [O21 Definitions, lines 127–129](../provenance/normalized/O21/Definitions.md#resid_moist).

## Where it acts (Documented / Inference)

**Inference:** Residual water sets the reference interval for effective saturation in hydraulic drainage; a volumetric parameter cannot be substituted directly for a water-depth term. [T4 section 3.1](../core-equations.md#31-moisture-dependent-hydraulic-drainage).

## Documented ranges and starting values

| Source | Version | Statement | Locator |
|---|---|---|---|
| O21 | 5.1.0 Definitions | Documented special case 0 mm/mm, where the text says the conductivity relation reduces to Campbell; not a universal measured residual value. | [Lines 127–129](../provenance/normalized/O21/Definitions.md#resid_moist) |
| P37 | VIC 4.1.2.g | Documented sampled volumetric residual water 0.02–0.109 in each layer, with joint threshold consistency in Eq. 1. | [p. 8, Table 3](../provenance/normalized/P37/paper.md#pdf-page-08), [p. 9, Eq. 1](../provenance/normalized/P37/paper.md#pdf-page-09) |
| P13 | VICGlobal 2021 product | Documented residual water assumed zero. | [p. 5](../provenance/normalized/P13/paper.md#pdf-page-05) |

## Direction of effect (Inference, with basis)

**Inference:** Increasing residual water reduces effective saturation and power-law drainage at fixed actual water, capacity and layer thickness, provided residual water remains below actual water and both are expressed on one depth basis. Basis: residual-normalized ratio in [T4 section 3.1, Direction of effect](../core-equations.md#31-moisture-dependent-hydraulic-drainage).

## Typical provenance (VICGlobal)

**Documented:** VICGlobal assumes residual moisture zero; it is a product assumption, not a soil-texture observation, and the product is uncalibrated. [P13 p. 3, Table 1](../provenance/normalized/P13/paper.md#pdf-page-03), [p. 5](../provenance/normalized/P13/paper.md#pdf-page-05), [p. 12](../provenance/normalized/P13/paper.md#pdf-page-12).

## Provenance check before interpreting

Confirm whether the current value is the VICGlobal original, a calibrated value or a manual edit before interpreting it; apply the [three-way provenance distinction](README.md#provenance-check). Identify the layer and distinguish a volumetric residual from any fraction-of-capacity or water-depth representation.

## Conditions, conflicts and unresolved items

**Unresolved:** Campbell/Brooks–Corey naming and residual conventions remain [X45](../provenance/extracts/cross_source_evidence_20261104.md#x45); initial-water conversion ambiguity remains [X42](../provenance/extracts/cross_source_evidence_20261104.md#x42). No exact implementation mapping of historical residual terms is asserted ([T4 section 3.1](../core-equations.md#31-moisture-dependent-hydraulic-drainage)).

## Related

[expt](expt.md) · [Ksat](ksat.md) · [Critical moisture](wcr_fract.md) · [Wilting moisture](wpwp_fract.md)

