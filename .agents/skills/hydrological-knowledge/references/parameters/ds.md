---
parameter: Ds
tier: 1
vic_version: 5.1.0 Image
unit: "1"
---
# Ds — fraction of maximum baseflow at nonlinear onset

## Meaning (Documented)

- **Documented:** Ds is the fraction of Dsmax at the onset of nonlinear baseflow under the ordinary ARNO interpretation. [O03 Params, lines 38 and 69](../provenance/normalized/O03/Params.md).
- **Inference:** The transition discharge is Ds times Dsmax, whereas the transition storage is set by Ws. [T4 section 2.1, transition geometry](../core-equations.md#21-linear-recession-and-nonlinear-wet-branch).

## Where it acts (Documented / Inference)

- **Inference:** Ds enters the low-moisture slope and the wet-branch coefficient of the documented ARNO curve. [T4 section 2.1](../core-equations.md#21-linear-recession-and-nonlinear-wet-branch).
- **Documented:** Ds enters the top three for TRMSE in P37's humid, humid-subhumid and dry-subhumid classes, for VIC 4.1.2.g reference simulations. [P37 p. 20, Table 6](../provenance/normalized/P37/paper.md#pdf-page-20).

## Documented ranges and starting values

| Source | Version | Statement | Locator |
|---|---|---|---|
| O21 | 5.1.0 Definitions | Documented initial 0.001 may be used; values are typically small and <1. | [Line 55](../provenance/normalized/O21/Definitions.md#ds) |
| O08 | Historical 4.2.d | Documented interval >0 to 1; illustrative cases A/B use 0.100/0.300. | [Blocks 3](../provenance/normalized/O08/calibrate_soil_4.2.d.md#block-0003), [10](../provenance/normalized/O08/calibrate_soil_4.2.d.md#block-0010), [14](../provenance/normalized/O08/calibrate_soil_4.2.d.md#block-0014) |
| P37 | VIC 4.1.2.g | Documented sampled interval 0.00005–1. | [p. 8, Table 3](../provenance/normalized/P37/paper.md#pdf-page-08) |

## Direction of effect (Inference, with basis)

- **Inference:** Increasing Ds raises the low-moisture slope and transition discharge at fixed Dsmax, Ws, capacity and lower-layer storage, within the historical Ds <= Ws geometry. [T4 section 2.1, Direction of effect](../core-equations.md#21-linear-recession-and-nonlinear-wet-branch).
- **Inference:** In the historical snowmelt example, greater low-moisture drainage can slow spring storage filling and postpone the nonlinear transition; this timing conclusion depends on snowmelt-driven filling, not Ds alone. Basis: [O08 historical 4.2.d, blocks 11 and 14](../provenance/normalized/O08/calibrate_soil_4.2.d.md#block-0011).

## Typical provenance (VICGlobal)

**Documented:** P13 assigns Ds = 0.001 from the VIC documentation. The released VICGlobal parameters are uncalibrated, distinct from the paper's separately calibrated basin demonstrations. [P13 pp. 3](../provenance/normalized/P13/paper.md#pdf-page-03) and [12](../provenance/normalized/P13/paper.md#pdf-page-12).

## Provenance check before interpreting

Confirm whether the current value is the VICGlobal original, a calibrated value or a manual edit before interpreting it; apply the [three-way provenance distinction](README.md#provenance-check). Establish the baseflow formulation and the accompanying Dsmax and Ws values.

## Conditions, conflicts and unresolved items

**Unresolved:** Alternative NIJSSEN2001 meanings are named but their transformation to P28's d1–d4 is unverified. Do not read P28's d1 range as an ARNO Ds range; see [T4 section 2.2](../core-equations.md#22-historical-alternative-coefficients-and-the-nijssen2001-interpretation), [X65](../provenance/extracts/cross_source_evidence_20261104.md#x65) and [X66](../provenance/extracts/cross_source_evidence_20261104.md#x66).

## Related

[Dsmax](dsmax.md) · [Ws](ws.md) · [c](c.md) · [Depth](depth.md)

