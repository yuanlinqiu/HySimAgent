---
parameter: avg_T
tier: 3
vic_version: 5.1.0 Image
unit: "degC"
---
# avg_T — soil temperature at the lower thermal boundary

## Meaning (Documented)

**Documented:** avg_T is the soil temperature used as the lower boundary of soil heat-flux calculations, in degrees Celsius. [O03 Params, line 48](../provenance/normalized/O03/Params.md).

## Where it acts (Documented / Inference)

**Documented:** Definitions locates this temperature at the thermal damping depth, where it supplies the soil-column boundary temperature. [O21 Definitions, line 18](../provenance/normalized/O21/Definitions.md#avg_t); thermal context: [T4 section 5.2](../core-equations.md#52-soil-freezing-liquid-availability-and-infiltration-limitation).

## Documented ranges and starting values

| Source | Version | Statement | Locator |
|---|---|---|---|
| O21 | 5.1.0 Definitions | Documented estimate often assumes the average annual air temperature; no universal numerical temperature or interval is given. | [Line 18](../provenance/normalized/O21/Definitions.md#avg_t) |

## Direction of effect (Inference, with basis)

**Inference:** Increasing avg_T warms the specified lower boundary at fixed dp. The sign and timing of the interior heat flux still depend on the soil-temperature gradient and phase state, so this does not define a monotonic runoff response. Basis: the boundary definition in [O21 line 18](../provenance/normalized/O21/Definitions.md#avg_t) and thermal/phase roles in [T4 section 5.2](../core-equations.md#52-soil-freezing-liquid-availability-and-infiltration-limitation).

## Typical provenance (VICGlobal)

**Documented:** P13 assigns the avg_T source to WorldClim; the VICGlobal product is uncalibrated. [P13 p. 3, Table 1](../provenance/normalized/P13/paper.md#pdf-page-03), [p. 12](../provenance/normalized/P13/paper.md#pdf-page-12). **Unresolved:** Those locators do not establish the exact climatological period or transformation of a selected current array.

## Provenance check before interpreting

Confirm whether the current value is the VICGlobal original, a calibrated value or a manual edit before interpreting it; apply the [three-way provenance distinction](README.md#provenance-check). Identify the climatological support and whether this is a retained dataset boundary value or a later replacement.

## Conditions, conflicts and unresolved items

**Unresolved:** A lower-boundary climatology is not evidence of the current temperature profile or freeze state; its role and the separate phase state are distinguished in [O21 line 18](../provenance/normalized/O21/Definitions.md#avg_t) and [T4 section 5.2](../core-equations.md#52-soil-freezing-liquid-availability-and-infiltration-limitation).

## Related

[dp](dp.md) · [Frozen-soil flag](fs_active.md) · [Depth](depth.md)

