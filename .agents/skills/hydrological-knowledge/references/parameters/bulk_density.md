---
parameter: [bulk_density, soil_density]
tier: 3
vic_version: 5.1.0 Image
unit: "kg/m3"
---
# bulk_density and soil_density — bulk and soil-particle densities

## Meaning (Documented)

**Documented:** bulk_density describes a soil layer's bulk density, while soil_density describes soil-particle density; both are in kg/m3. [O03 Params, lines 52–53](../provenance/normalized/O03/Params.md); [O22 SoilParam, lines 49–50](../provenance/normalized/O22/SoilParam.md).

## Where it acts (Documented / Inference)

**Inference:** Their ratio controls the mineral-soil pore-space normalization represented by 1-bd/sd in P37's moisture-consistency relation; pore space and depth jointly determine water capacity. [P37 p. 9, Eq. 1](../provenance/normalized/P37/paper.md#pdf-page-09); [T4 section 1.2](../core-equations.md#12-maximum-capacity-porosity-and-soil-thickness).

## Documented ranges and starting values

| Source | Version | Statement | Locator |
|---|---|---|---|
| O21 | 5.1.0 Definitions | Documented soil-particle density 2685 kg/m3 is typically used. | [Line 182](../provenance/normalized/O21/Definitions.md#soil_density) |
| O21 | 5.1.0 soiltext | Documented lookup bulk density is g/cm3; multiplying by 1000 gives kg/m3. | [original normalized lines 18 and 38 (project notes)](../provenance/normalized/O21/soiltext.md) |
| P37 | VIC 4.1.2.g | Documented sampled bulk density 1200–1609 kg/m3 for each layer. | [p. 8, Table 3](../provenance/normalized/P37/paper.md#pdf-page-08) |

## Direction of effect (Inference, with basis)

**Inference:** At fixed particle density and mineral-soil convention, increasing bulk density lowers 1-bd/sd and reduces capacity at fixed thickness; increasing particle density has the opposite pore-space effect at fixed bulk density. Basis: [P37 p. 9, Eq. 1](../provenance/normalized/P37/paper.md#pdf-page-09) combined with [T4 section 1.2](../core-equations.md#12-maximum-capacity-porosity-and-soil-thickness).

## Typical provenance (VICGlobal)

**Documented:** P13 obtains bulk density from HWSD, including spatial resampling and gap filling, while particle density is fixed at 2685 kg/m3 from VIC documentation. The VICGlobal product is uncalibrated. [P13 pp. 2](../provenance/normalized/P13/paper.md#pdf-page-02), [3, Table 1](../provenance/normalized/P13/paper.md#pdf-page-03), [12](../provenance/normalized/P13/paper.md#pdf-page-12).

## Provenance check before interpreting

Confirm whether the current value is the VICGlobal original, a calibrated value or a manual edit before interpreting it; apply the [three-way provenance distinction](README.md#provenance-check). Identify the layer, unit and whether mineral and organic constituents have been distinguished.

## Conditions, conflicts and unresolved items

**Unresolved:** Optional organic fractions and organic densities have separate documented meanings ([O03 lines 54–56](../provenance/normalized/O03/Params.md)); the mineral ratio above does not establish an organic mixing implementation. The thermal specific-heat ambiguity remains [X49](../provenance/extracts/cross_source_evidence_20261104.md#x49).

## Related

[Depth](depth.md) · [Quartz](quartz.md) · [Critical moisture](wcr_fract.md) · [Residual moisture](resid_moist.md)

