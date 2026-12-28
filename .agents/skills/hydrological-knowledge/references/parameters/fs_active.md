---
parameter: fs_active
tier: 3
vic_version: 5.1.0 Image
unit: "1 (binary indicator)"
---
# fs_active — cell frozen-soil activation indicator

## Meaning (Documented)

**Documented:** fs_active is the cell-level frozen-soil indicator; 1 activates the algorithm and 0 means it is not computed even below 0 degrees Celsius. [O03 Params, line 64](../provenance/normalized/O03/Params.md); [O22 SoilParam, line 61](../provenance/normalized/O22/SoilParam.md).

## Where it acts (Documented / Inference)

**Inference:** The indicator distinguishes whether soil freezing can participate in modeled thermal/hydraulic feedback; it is not the magnitude of ice content. Basis: [O21 Definitions, line 185](../provenance/normalized/O21/Definitions.md#fs_active) and [T4 section 5.2](../core-equations.md#52-soil-freezing-liquid-availability-and-infiltration-limitation).

## Documented ranges and starting values

| Source | Version | Statement | Locator |
|---|---|---|---|
| O21 | 5.1.0 Definitions | Documented meanings 0 and 1 are categories, not a continuous calibration interval. | [Line 185](../provenance/normalized/O21/Definitions.md#fs_active) |

## Direction of effect (Inference, with basis)

**Inference:** A documented transition from inactive to active allows freezing effects where thermal and water conditions support ice. More ice can reduce mobile liquid water and infiltration/drainage opportunity, but activating the indicator does not itself prescribe ice or a runoff sign. Basis: [O03 line 64](../provenance/normalized/O03/Params.md) and [T4 section 5.2](../core-equations.md#52-soil-freezing-liquid-availability-and-infiltration-limitation).

## Typical provenance (VICGlobal)

**Documented:** P13 Table 1 includes fs_active and describes its frozen-soil role; P13 states the VICGlobal product is uncalibrated. [P13 pp. 3](../provenance/normalized/P13/paper.md#pdf-page-03) and [12](../provenance/normalized/P13/paper.md#pdf-page-12). **Unresolved:** Table 1 does not supply a source or spatial assignment rule for this flag.

## Provenance check before interpreting

Confirm whether the current value is the VICGlobal original, a calibrated value or a manual edit before interpreting it; apply the [three-way provenance distinction](README.md#provenance-check). Identify the flag's assignment history and current modeling context; a recorded calibrated change is still a categorical choice.

## Conditions, conflicts and unresolved items

**Unresolved:** A dataset-generation rule and current activation precedence are not established by the supplied semantics. The active flag alone cannot establish an actual frozen state. [P13 p. 3, Table 1](../provenance/normalized/P13/paper.md#pdf-page-03); [T4 section 5.2](../core-equations.md#52-soil-freezing-liquid-availability-and-infiltration-limitation).

## Related

[avg_T](avg_t.md) · [dp](dp.md) · [Bubble](bubble.md) · [Initial moisture](init_moist.md)

