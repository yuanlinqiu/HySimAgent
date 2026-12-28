---
parameter: rarc
tier: 2
vic_version: 5.1.0 Image
unit: "s/m"
---
# rarc — vegetation architectural resistance

## Meaning (Documented)

**Documented:** rarc is vegetation architectural resistance in s/m. P13 describes its r0 counterpart as resistance between leaves and canopy top. [O03 Params, line 129](../provenance/normalized/O03/Params.md); [P13 p. 7, resistance discussion](../provenance/normalized/P13/paper.md#pdf-page-07).

## Where it acts (Documented / Inference)

**Inference:** The architectural-resistance role occurs in both wet-canopy evaporation and transpiration denominators; it differs from minimum stomatal resistance. [T4 sections 4.2](../core-equations.md#42-wet-canopy-evaporation-and-exhaustion-of-intercepted-water) and [4.4](../core-equations.md#44-transpiration-during-wet-and-dry-parts-of-the-interval).

## Documented ranges and starting values

| Source | Version | Statement | Locator |
|---|---|---|---|
| O21 | 5.1.0 Definitions | Documented typical value approximately 2 s/m. | [Line 206](../provenance/normalized/O21/Definitions.md#rarc) |
| P37 | VIC 4.1.2.g | Documented sampled Rarc interval 2–50 s/m. | [p. 8, Table 3](../provenance/normalized/P37/paper.md#pdf-page-08) |

## Direction of effect (Inference, with basis)

**Inference:** Increasing rarc reduces maximum canopy evaporation and transpiration demand at fixed potential demand, aerodynamic resistance and canopy wetness. Available water can cap actual flux, so the response is conditional. Basis: resistance denominators in [T4 sections 4.2](../core-equations.md#42-wet-canopy-evaporation-and-exhaustion-of-intercepted-water) and [4.4](../core-equations.md#44-transpiration-during-wet-and-dry-parts-of-the-interval).

## Typical provenance (VICGlobal)

**Documented:** P13 selects SECHIBA-based r0 values for VICGlobal; O16's v1.6c Image update explicitly includes changed r0. These are literature-derived values in an uncalibrated product. [P13 p. 7, Table 4 and prose](../provenance/normalized/P13/paper.md#pdf-page-07), [p. 12](../provenance/normalized/P13/paper.md#pdf-page-12); [O16 block 11, lines 36–39](../provenance/normalized/O16/page_01.md#block-0011).

## Provenance check before interpreting

Confirm whether the current value is the VICGlobal original, a calibrated value or a manual edit before interpreting it; apply the [three-way provenance distinction](README.md#provenance-check). Identify the class/tile and the r0-to-rarc naming correspondence in the supplied product.

## Conditions, conflicts and unresolved items

**Unresolved:** Architectural resistance is not interchangeable with the various aerodynamic resistance symbols; their exact correspondence is qualified in [T4 section 4.3](../core-equations.md#43-penman-monteith-potential-evaporation-as-printed). The matching class may appear in multiple tiles ([X59](../provenance/extracts/cross_source_evidence_20261104.md#x59)).

## Related

[rmin](rmin.md) · [LAI](lai.md) · [Wind height](wind_h.md)

