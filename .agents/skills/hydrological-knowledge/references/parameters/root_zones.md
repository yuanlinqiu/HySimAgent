---
parameter: [root_depth, root_fract]
tier: 2
vic_version: 5.1.0 Image
unit: "root_depth: m; root_fract: 1"
---
# root_depth and root_fract — root-zone thicknesses and fractions of roots

## Meaning (Documented)

- **Documented:** root_depth is each root-zone thickness in m; the sum is total penetration depth. root_fract is the fraction of roots in that zone. [O03 Params, lines 91–92](../provenance/normalized/O03/Params.md); [O22 VegParam, lines 34–35](../provenance/normalized/O22/VegParam.md).
- **Documented:** The root-zone definition is independent of hydrologic layer thickness; Definitions describes linear redistribution of roots when those layer thicknesses change. [O21 Definitions, lines 136–144](../provenance/normalized/O21/Definitions.md#root_zone).

## Where it acts (Documented / Inference)

**Inference:** Root distribution links atmospheric transpiration demand to water at different depths; hydrologic-layer weights and root-zone fractions must be distinguished. [T4 section 4.6](../core-equations.md#46-root-access-and-layer-contributions).

## Documented ranges and starting values

| Source | Version | Statement | Locator |
|---|---|---|---|
| O21 | 5.1.0 Definitions | Documented zone-thickness and root-fraction meanings; no numerical depth interval or default zone count at these locators. | [Lines 136–144](../provenance/normalized/O21/Definitions.md#root_zone) |
| P37 | VIC 4.1.2.g | Documented sampled thickness 0.1–3 m for each of three zones; each root fraction 0–1. Marginal intervals do not define arbitrary joint distributions. | [p. 9, Table 3](../provenance/normalized/P37/paper.md#pdf-page-09); [T4 section 4.6](../core-equations.md#46-root-access-and-layer-contributions) |

## Direction of effect (Inference, with basis)

- **Inference:** Moving root weight toward a wetter, less-stressed layer can increase supported transpiration within the historical weighted regime, with fractions redistributed consistently. Deeper zones help only where they reach additional available water. [T4 section 4.6, Direction of effect](../core-equations.md#46-root-access-and-layer-contributions).
- **Documented:** P28's VIC 4.0.4 root-redistribution experiment increased first-layer and reduced second-layer thickness sensitivity when roots were moved upward in the driest basin; effects were weaker in the wettest basin. [P28 p. 12 (locator)](../provenance/normalized/P28/paper.md#pdf-page-12).

## Typical provenance (VICGlobal)

**Documented:** VICGlobal uses IGBP-class root distributions based on the Zeng method, with class-dependent penetration and root fractions; O16 identifies the same method. The product is uncalibrated. [P13 p. 6](../provenance/normalized/P13/paper.md#pdf-page-06), [p. 12](../provenance/normalized/P13/paper.md#pdf-page-12); [O16 block 14, lines 48–49](../provenance/normalized/O16/page_01.md#block-0014).

## Provenance check before interpreting

Confirm whether the current value is the VICGlobal original, a calibrated value or a manual edit before interpreting it; apply the [three-way provenance distinction](README.md#provenance-check). Identify the zone and vegetation tile/class, current soil-layer thicknesses and whether root redistribution accompanied their change.

## Conditions, conflicts and unresolved items

**Unresolved:** Historical weighted-layer uptake does not certify the current allocation algorithm ([T4 section 4.6](../core-equations.md#46-root-access-and-layer-contributions)). P28's bottom-layer availability discrepancy remains [X67](../provenance/extracts/cross_source_evidence_20261104.md#x67); tile/class identity remains [X59](../provenance/extracts/cross_source_evidence_20261104.md#x59).

## Related

[Depth](depth.md) · [LAI](lai.md) · [Critical moisture](wcr_fract.md) · [Wilting moisture](wpwp_fract.md)

