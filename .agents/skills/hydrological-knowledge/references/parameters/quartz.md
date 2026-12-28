---
parameter: quartz
tier: 3
vic_version: 5.1.0 Image
unit: "1"
---
# quartz — soil quartz content

## Meaning (Documented)

**Documented:** quartz denotes soil quartz content; the Image table labels units N/A, whereas P37 treats its sampled content as dimensionless. [O03 Params, line 51](../provenance/normalized/O03/Params.md); [P37 p. 8, Table 3](../provenance/normalized/P37/paper.md#pdf-page-08).

## Where it acts (Documented / Inference)

**Inference:** Interpret it as a soil-composition descriptor in thermal-property reasoning alongside density and phase state. Basis: its composition definition in [O03 line 51](../provenance/normalized/O03/Params.md) and the separate thermal-property roles in [T4 section 5.2 and symbol map](../core-equations.md#52-soil-freezing-liquid-availability-and-infiltration-limitation). Its documented layer index permits comparison with the matching layer's composition.

## Documented ranges and starting values

| Source | Version | Statement | Locator |
|---|---|---|---|
| P37 | VIC 4.1.2.g | Documented sampled quartz content 0.1–0.82 for each soil layer. | [p. 8, Table 3](../provenance/normalized/P37/paper.md#pdf-page-08) |
| O21 | 5.1.0 Definitions | Documented content meaning; no numerical range or start supplied. | [Line 179](../provenance/normalized/O21/Definitions.md#quartz) |

## Direction of effect (Inference, with basis)

**Unresolved:** A signed thermal or runoff response to quartz is not established by these sources. [O03 line 51](../provenance/normalized/O03/Params.md); [T4 section 5.2](../core-equations.md#52-soil-freezing-liquid-availability-and-infiltration-limitation).

## Typical provenance (VICGlobal)

**Documented:** P13 supplements its HWSD-derived texture classification with a texture-to-quartz lookup attributed to Peters-Lidard et al.; this is provenance reported by P13, not an independently read source. VICGlobal is uncalibrated. [P13 p. 3, soil-property methods](../provenance/normalized/P13/paper.md#pdf-page-03), [p. 12](../provenance/normalized/P13/paper.md#pdf-page-12).

## Provenance check before interpreting

Confirm whether the current value is the VICGlobal original, a calibrated value or a manual edit before interpreting it; apply the [three-way provenance distinction](README.md#provenance-check). Identify the layer, texture assignment and meaning of the content fraction in the selected product.

## Conditions, conflicts and unresolved items

**Unresolved:** The fraction basis and numerical thermal mixing rule are unverified; thermal-capacity notation also retains [X49](../provenance/extracts/cross_source_evidence_20261104.md#x49). [O03 line 51](../provenance/normalized/O03/Params.md).

## Related

[Bulk and particle density](bulk_density.md) · [avg_T](avg_t.md) · [Frozen-soil flag](fs_active.md)

