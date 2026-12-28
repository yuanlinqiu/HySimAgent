---
parameter: annual_prec
tier: 3
vic_version: 5.1.0 Image
unit: "mm (annual climatological amount)"
---
# annual_prec — average annual precipitation

## Meaning (Documented)

**Documented:** annual_prec is average annual precipitation for the cell, with the semantic table's unit mm. [O03 Params, line 62](../provenance/normalized/O03/Params.md); [O21 Definitions, line 15](../provenance/normalized/O21/Definitions.md#annual_prec).

## Where it acts (Documented / Inference)

**Documented:** Definitions uses this quantity in the named Kimball regression for dew-point estimation in dry regions. This is a documented meteorological-estimation role, separate from time-varying precipitation entering direct runoff. [O21 line 15](../provenance/normalized/O21/Definitions.md#annual_prec); [T4 section 1.3, precipitation definition](../core-equations.md#13-direct-runoff-below-and-above-the-capacity-limit).

## Documented ranges and starting values

| Source | Version | Statement | Locator |
|---|---|---|---|
| O21 | 5.1.0 Definitions | Documented negative values select the stated daily-minimum-temperature dew-point fallback; no positive interval or start is supplied. | [Line 15](../provenance/normalized/O21/Definitions.md#annual_prec) |

## Direction of effect (Inference, with basis)

**Inference:** Crossing to a negative value changes the documented estimation pathway rather than representing negative physical annual rainfall. No monotonic response for positive values can be derived because the regression coefficients are absent at this locator. Basis: [O21 line 15](../provenance/normalized/O21/Definitions.md#annual_prec).

## Typical provenance (VICGlobal)

**Documented:** P13 Table 1 attributes annual_prec to WorldClim in the uncalibrated VICGlobal product. [P13 p. 3](../provenance/normalized/P13/paper.md#pdf-page-03), [p. 12](../provenance/normalized/P13/paper.md#pdf-page-12). **Unresolved:** These passages do not specify the averaging period of a selected current array.

## Provenance check before interpreting

Confirm whether the current value is the VICGlobal original, a calibrated value or a manual edit before interpreting it; apply the [three-way provenance distinction](README.md#provenance-check). Identify the climatological period and whether the current value is physical precipitation or a documented fallback marker.

## Conditions, conflicts and unresolved items

**Unresolved:** Current consumption by an external meteorological workflow is unverified. [O21 Definitions, line 15](../provenance/normalized/O21/Definitions.md#annual_prec).

## Related

[off_gmt](off_gmt.md) · [avg_T](avg_t.md) · [Atmospheric demand](../core-equations.md#43-penman-monteith-potential-evaporation-as-printed)

