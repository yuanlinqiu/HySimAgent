---
parameter: Ws
tier: 1
vic_version: 5.1.0 Image
unit: "1"
---
# Ws — fraction of maximum lower-layer storage at nonlinear baseflow onset

## Meaning (Documented)

- **Documented:** Ws is the fraction of maximum soil moisture where nonlinear baseflow begins; the historical calibration description specifies the lowest layer. [O03 Params, line 40](../provenance/normalized/O03/Params.md); [O08 historical 4.2.d, block 5](../provenance/normalized/O08/calibrate_soil_4.2.d.md#block-0005).
- **Inference:** The absolute onset store is Ws times lower-layer capacity, and can change when depth changes even if Ws stays fixed. [T4 section 2.1](../core-equations.md#21-linear-recession-and-nonlinear-wet-branch).

## Where it acts (Documented / Inference)

- **Inference:** Ws determines the branch transition and divides the linear recession slope. [T4 section 2.1](../core-equations.md#21-linear-recession-and-nonlinear-wet-branch).
- **Documented:** Ws enters the top three for RMSE in P37's humid, humid-subhumid and dry-subhumid classes, and for TRMSE in its humid class; these are VIC 4.1.2.g reference-simulation results. [P37 p. 20, Table 6](../provenance/normalized/P37/paper.md#pdf-page-20).

## Documented ranges and starting values

| Source | Version | Statement | Locator |
|---|---|---|---|
| O21 | 5.1.0 Definitions | Documented typical values >0.5; initial 0.9 can be used. | [Line 176](../provenance/normalized/O21/Definitions.md#ws) |
| O08 | Historical 4.2.d | Documented interval >0 to 1; case A 0.60, case C 0.85, Waneta example 0.7. | [Blocks 5](../provenance/normalized/O08/calibrate_soil_4.2.d.md#block-0005), [10](../provenance/normalized/O08/calibrate_soil_4.2.d.md#block-0010), [14](../provenance/normalized/O08/calibrate_soil_4.2.d.md#block-0014) |
| P37 | VIC 4.1.2.g | Documented sampled interval 0.0009–1. | [p. 8, Table 3](../provenance/normalized/P37/paper.md#pdf-page-08) |

## Direction of effect (Inference, with basis)

**Inference:** Increasing Ws moves nonlinear onset toward wetter storage and lowers the linear slope at fixed Ds, Dsmax and capacity, comparing states below both thresholds. A later hydrograph peak additionally requires an appropriate filling history. Basis: [T4 section 2.1, Direction of effect](../core-equations.md#21-linear-recession-and-nonlinear-wet-branch) and the snowmelt condition in [O08 historical 4.2.d, block 11](../provenance/normalized/O08/calibrate_soil_4.2.d.md#block-0011).

## Typical provenance (VICGlobal)

**Documented:** P13 assigns Ws = 0.9 from VIC documentation; released VICGlobal values are uncalibrated. [P13 pp. 3](../provenance/normalized/P13/paper.md#pdf-page-03) and [12](../provenance/normalized/P13/paper.md#pdf-page-12).

## Provenance check before interpreting

Confirm whether the current value is the VICGlobal original, a calibrated value or a manual edit before interpreting it; apply the [three-way provenance distinction](README.md#provenance-check). Identify lower-layer capacity and baseflow formulation as well as the current fraction.

## Conditions, conflicts and unresolved items

**Unresolved:** Retain the historical case-C threshold mismatch ([X56](../provenance/extracts/cross_source_evidence_20261104.md#x56)); the printed Ws = 1 endpoint needs a limiting convention ([T4 section 2.1](../core-equations.md#21-linear-recession-and-nonlinear-wet-branch)). P28's absolute d3 threshold is not Ws ([X66](../provenance/extracts/cross_source_evidence_20261104.md#x66)); no conversion is supplied here.

## Related

[Ds](ds.md) · [Dsmax](dsmax.md) · [Depth](depth.md) · [c](c.md)

