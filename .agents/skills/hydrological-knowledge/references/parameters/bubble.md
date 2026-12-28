---
parameter: bubble
tier: 3
vic_version: 5.1.0 Image
unit: "cm"
---
# bubble — soil bubbling pressure

## Meaning (Documented)

**Documented:** bubble is soil bubbling pressure in cm; the Image table specifies positive values. [O03 Params, line 50](../provenance/normalized/O03/Params.md).

## Where it acts (Documented / Inference)

**Documented:** Definitions identifies bubbling pressure as necessary for energy-balance or frozen-soil calculations. [O21 Definitions, lines 24–26](../provenance/normalized/O21/Definitions.md#bubble). Thermal and liquid-water context is summarized in [T4 section 5.2](../core-equations.md#52-soil-freezing-liquid-availability-and-infiltration-limitation).

## Documented ranges and starting values

| Source | Version | Statement | Locator |
|---|---|---|---|
| O21 | 5.1.0 Definitions | Documented constraint >0; estimate bubble = 0.32*expt + 4.3 from a reported regression of hydraulic-property data. This is an estimate, not a universal measured relation. | [Lines 24–30](../provenance/normalized/O21/Definitions.md#bubble) |

## Direction of effect (Inference, with basis)

**Inference:** Within the documented estimate alone, increasing expt increases estimated bubble because the fitted slope is positive. This is a dependence between estimates, not a verified direction of frozen-soil or runoff response to independently varied bubble. Basis: [O21 Definitions, lines 28–30](../provenance/normalized/O21/Definitions.md#bubble).

## Typical provenance (VICGlobal)

**Documented:** P13 labels bubble HWSD-derived and describes its calculation from expt through a regression; the product is uncalibrated. [P13 p. 3, Table 1](../provenance/normalized/P13/paper.md#pdf-page-03), [p. 5, opening paragraph](../provenance/normalized/P13/paper.md#pdf-page-05), [p. 12](../provenance/normalized/P13/paper.md#pdf-page-12).

## Provenance check before interpreting

Confirm whether the current value is the VICGlobal original, a calibrated value or a manual edit before interpreting it; apply the [three-way provenance distinction](README.md#provenance-check). Identify the layer and whether bubble remains coupled to the original expt-based estimate.

## Conditions, conflicts and unresolved items

**Unresolved:** Air-entry potential sign, historical exponent and cm-versus-m correspondence remain [X50](../provenance/extracts/cross_source_evidence_20261104.md#x50). A signed thermal/hydraulic effect is not inferred from the regression alone.

## Related

[expt](expt.md) · [Frozen-soil flag](fs_active.md) · [Soil freezing](../core-equations.md#52-soil-freezing-liquid-availability-and-infiltration-limitation)

