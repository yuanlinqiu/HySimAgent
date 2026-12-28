---
parameter: infilt
tier: 1
vic_version: 5.1.0 Image
unit: "1"
---
# infilt — shape of the variable infiltration-capacity distribution

## Meaning (Documented)

- **Documented:** The Image parameter describes the variable infiltration curve; the semantic table labels its unit N/A. [O03 Params, line 37](../provenance/normalized/O03/Params.md).
- **Inference:** Treat it as a dimensionless shape, on the basis of the exponent in [T4 section 1.1](../core-equations.md#11-distribution-of-infiltration-capacity); it is distinct from a conductivity or rainfall rate.

## Where it acts (Documented / Inference)

- **Inference:** It controls the subgrid capacity distribution and therefore the direct-runoff partition, through the shape exponent and associated capacity relationship. [T4 sections 1.1](../core-equations.md#11-distribution-of-infiltration-capacity) and [1.3](../core-equations.md#13-direct-runoff-below-and-above-the-capacity-limit).
- **Documented:** In P37's VIC 4.1.2.g reference-simulation experiment, INFILT enters the top three for RMSE in dry-subhumid, semiarid, arid and hyperarid classes. [P37 p. 20, Table 6](../provenance/normalized/P37/paper.md#pdf-page-20).

## Documented ranges and starting values

| Source | Version | Statement | Locator |
|---|---|---|---|
| O21 | 5.1.0 Definitions | Documented range 1e-5–0.4; 0.2 is often used as a start. | [Line 21](../provenance/normalized/O21/Definitions.md#b_infilt) |
| O08 | Historical 4.2.d | Documented interval >0 to approximately 0.4. | [Soil block 6](../provenance/normalized/O08/calibrate_soil_4.2.d.md#block-0006) |
| P28 | VIC 4.0.4 | Documented sampled b interval 0.001–0.8. | [p. 6, Table 2 (locator)](../provenance/normalized/P28/paper.md#pdf-page-06) |
| P37 | VIC 4.1.2.g | Documented sampled INFILT interval 0.001–0.4. | [p. 8, Table 3](../provenance/normalized/P37/paper.md#pdf-page-08) |

## Direction of effect (Inference, with basis)

- **Inference:** Increasing infilt increases low-capacity area and direct-runoff tendency when soil capacity, antecedent storage and water input remain comparable; this follows the curve exponent, not a change in saturated conductivity. [T4 section 1.1, Direction of effect](../core-equations.md#11-distribution-of-infiltration-capacity).
- **Documented:** P28's nonsnow, daily VIC 4.0.4 experiment identifies b most clearly near its lower bound in the driest basin and weakly in the wettest; this is conditional identifiability evidence, not an instruction to lower it. [P28 p. 9, paragraph 28 (locator)](../provenance/normalized/P28/paper.md#pdf-page-09).

## Typical provenance (VICGlobal)

**Documented:** P13 assigns 0.2 from VIC documentation to the original VICGlobal product, whose parameters are uncalibrated; it is a starting assumption rather than a basin-derived estimate. [P13 p. 3](../provenance/normalized/P13/paper.md#pdf-page-03), [p. 12, Usage Notes](../provenance/normalized/P13/paper.md#pdf-page-12).

## Provenance check before interpreting

Confirm whether the current value is the VICGlobal original, a calibrated value or a manual edit before interpreting it; apply the [three-way provenance distinction](README.md#provenance-check). Identify the current value and any spatial scaling or post-calibration substitution.

## Conditions, conflicts and unresolved items

**Unresolved:** [X19](../provenance/extracts/cross_source_evidence_20261104.md#x19) preserves the example's mm/day label against the shape definition. Sensitivity remains specific to P37's candidate space and reference metrics ([X28](../provenance/extracts/cross_source_evidence_20261104.md#x28)); dry-basin calibration difficulty in P45 does not supply a unique infilt correction ([P45 p. 14](../provenance/normalized/P45/paper.md#pdf-page-14)).

## Related

[Depth](depth.md) · [Ksat](ksat.md) · [Direct runoff](../core-equations.md#13-direct-runoff-below-and-above-the-capacity-limit)

