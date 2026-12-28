---
parameter: expt
tier: 2
vic_version: 5.1.0 Image
unit: "1"
---
# expt — layer hydraulic-conductivity exponent

## Meaning (Documented)

**Documented:** expt is the dimensionless conductivity exponent n = 3 + 2/lambda, where lambda is a pore-size distribution parameter; it is layer-specific. [O03 Params, line 42](../provenance/normalized/O03/Params.md).

## Where it acts (Documented / Inference)

- **Inference:** It is the power on residual-normalized wetness in interlayer drainage. [T4 section 3.1](../core-equations.md#31-moisture-dependent-hydraulic-drainage).
- **Documented:** Expt2 enters the RMSE top three in P37's semiarid, arid and hyperarid classes and the TRANSP top three in all except humid-subhumid; section 4.3.2 relates this to second-layer moisture stress. These are VIC 4.1.2.g reference-simulation results. [P37 p. 20, Table 6 and section 4.3.2](../provenance/normalized/P37/paper.md#pdf-page-20).

## Documented ranges and starting values

| Source | Version | Statement | Locator |
|---|---|---|---|
| O21 | 5.1.0 Definitions / soiltext | Documented constraint >3; estimate n = 3 + 2b uses the table's retention-curve slope b, not infilt. | [Definitions line 61](../provenance/normalized/O21/Definitions.md#expt), [soiltext original normalized lines 34 and 41 (project notes)](../provenance/normalized/O21/soiltext.md) |
| P28 | VIC 4.0.4 | Documented sampled exp 8–30, shared across soil layers in that experiment. | [p. 6, Table 2 and design (locator)](../provenance/normalized/P28/paper.md#pdf-page-06) |
| P37 | VIC 4.1.2.g | Documented sampled Expt1, Expt2, Expt3 each 5–30. | [p. 8, Table 3](../provenance/normalized/P37/paper.md#pdf-page-08) |

## Direction of effect (Inference, with basis)

**Inference:** At fixed effective wetness strictly between zero and one, increasing expt reduces drainage; the saturated endpoint is unchanged. Basis: the power term in [T4 section 3.1, Direction of effect](../core-equations.md#31-moisture-dependent-hydraulic-drainage). This fixed-state result does not select between P28's inconsistent basin-baseflow directions ([X68](../provenance/extracts/cross_source_evidence_20261104.md#x68)).

## Typical provenance (VICGlobal)

**Documented:** VICGlobal estimates expt from HWSD-derived texture classes and a hydraulic-property lookup; the product is uncalibrated. [P13 p. 3, methods/Table 1](../provenance/normalized/P13/paper.md#pdf-page-03), [p. 12](../provenance/normalized/P13/paper.md#pdf-page-12).

## Provenance check before interpreting

Confirm whether the current value is the VICGlobal original, a calibrated value or a manual edit before interpreting it; apply the [three-way provenance distinction](README.md#provenance-check). Identify the layer and whether a shared exponent or layer-specific replacement is being interpreted.

## Conditions, conflicts and unresolved items

**Unresolved:** Campbell/Brooks–Corey names and pore-index conventions remain [X45](../provenance/extracts/cross_source_evidence_20261104.md#x45). Historical sampled responses also precede the integration change documented in [T4 section 3.1, Conditions](../core-equations.md#31-moisture-dependent-hydraulic-drainage); they are not verified current implementation responses.

**Unresolved:** P13 Table 2 and O21's sample pair some texture labels with different hydraulic rows; their exact correspondence is unverified under [X83](../provenance/extracts/cross_source_evidence_20261104.md#x83). [P13 p. 4](../provenance/normalized/P13/paper.md#pdf-page-04); [O21 soiltext, original normalized lines 22–27 (project notes)](../provenance/normalized/O21/soiltext.md).

## Related

[Ksat](ksat.md) · [Residual moisture](resid_moist.md) · [Depth](depth.md) · [Bubble](bubble.md)

