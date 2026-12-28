---
parameter: Dsmax
tier: 1
vic_version: 5.1.0 Image
unit: "mm/day"
---
# Dsmax — maximum baseflow velocity

## Meaning (Documented)

- **Documented:** Dsmax is maximum baseflow velocity, in mm/day under the ordinary baseflow interpretation. [O03 Params, lines 39 and 69](../provenance/normalized/O03/Params.md).
- **Documented:** The historical soil-calibration page associates this maximum with the lowest soil layer. [O08 historical 4.2.d, block 4](../provenance/normalized/O08/calibrate_soil_4.2.d.md#block-0004).

## Where it acts (Documented / Inference)

- **Inference:** Dsmax scales both ARNO branches and the fully wet endpoint; Ds controls what fraction is reached at the transition. [T4 section 2.1](../core-equations.md#21-linear-recession-and-nonlinear-wet-branch).
- **Documented:** DsMAX enters the top three for RMSE and TRMSE in P37's humid and humid-subhumid classes, with VIC 4.1.2.g and reference-simulation metrics. [P37 p. 20, Table 6](../provenance/normalized/P37/paper.md#pdf-page-20).

## Documented ranges and starting values

| Source | Version | Statement | Locator |
|---|---|---|---|
| O21 | 5.1.0 Definitions | Documented estimate: Ksat times cell slope; Ksat may be averaged over baseflow-contributing layers and slope distances must have matching units. No numerical interval given. | [Line 58](../provenance/normalized/O21/Definitions.md#dsmax) |
| O08 | Historical 4.2.d | Documented interval >0 to approximately 30 mm/day, dependent on conductivity; case A is 10.0 mm/day. | [Blocks 4](../provenance/normalized/O08/calibrate_soil_4.2.d.md#block-0004) and [10](../provenance/normalized/O08/calibrate_soil_4.2.d.md#block-0010) |
| P37 | VIC 4.1.2.g | Documented sampled interval 1–50 mm/day. | [p. 8, Table 3](../provenance/normalized/P37/paper.md#pdf-page-08) |

## Direction of effect (Inference, with basis)

**Inference:** Increasing Dsmax scales instantaneous baseflow upward at the same relative lower-layer moisture and fixed curve shape. Subsequent depletion can change later flows, so the fixed-state result is not an annual-runoff prediction. Basis: the common maximum-flow factor in [T4 section 2.1, Direction of effect](../core-equations.md#21-linear-recession-and-nonlinear-wet-branch).

## Typical provenance (VICGlobal)

**Documented:** P13 estimates Dsmax from soil-column-average Ksat and terrain slope derived from elevation, with HWSD-based hydraulic properties and MERIT terrain context. This is a generated, uncalibrated estimate in the released product. [P13 p. 3, Table 1](../provenance/normalized/P13/paper.md#pdf-page-03), [p. 4, Eq. 1 explanation](../provenance/normalized/P13/paper.md#pdf-page-04), [p. 12](../provenance/normalized/P13/paper.md#pdf-page-12).

## Provenance check before interpreting

Confirm whether the current value is the VICGlobal original, a calibrated value or a manual edit before interpreting it; apply the [three-way provenance distinction](README.md#provenance-check). Identify the baseflow formulation, time unit and whether the Ksat–slope estimate was subsequently replaced.

## Conditions, conflicts and unresolved items

**Unresolved:** Preserve historical mm/day versus mm/timestep wording ([X51](../provenance/extracts/cross_source_evidence_20261104.md#x51)) and the unverified P28 coefficient conversion ([X65](../provenance/extracts/cross_source_evidence_20261104.md#x65), [X66](../provenance/extracts/cross_source_evidence_20261104.md#x66)). The Ksat unit conversion in [X05](../provenance/extracts/cross_source_evidence_20261104.md#x05) is dimensional reasoning, not verification of a released dataset.

## Related

[Ds](ds.md) · [Ws](ws.md) · [Ksat](ksat.md) · [Depth](depth.md)

