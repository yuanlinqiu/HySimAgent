---
parameter: c
tier: 1
vic_version: 5.1.0 Image
unit: "1"
---
# c — exponent of the baseflow curve

## Meaning (Documented)

- **Documented:** c is the baseflow-curve exponent; the manual says it is normally set to 2. [O03 Params, line 41](../provenance/normalized/O03/Params.md); [O22 SoilParam, line 38](../provenance/normalized/O22/SoilParam.md).
- **Inference:** Its exponent role is dimensionless, as in the normalized wetness power documented in [T4 section 2.1](../core-equations.md#21-linear-recession-and-nonlinear-wet-branch).

## Where it acts (Documented / Inference)

- **Documented:** T4's historical ARNO sources print a literal square, while the modern semantic manual names c. [T4 section 2.1, equation and variable table](../core-equations.md#21-linear-recession-and-nonlinear-wet-branch).
- **Documented:** P28 uses d4 as a power in a different VIC 4.0.4 baseflow formulation; this is a historical counterpart by role, not a verified c assignment. [P28 p. 3, Eq. 1 (locator)](../provenance/normalized/P28/paper.md#pdf-page-03); [T4 section 2.2](../core-equations.md#22-historical-alternative-coefficients-and-the-nijssen2001-interpretation).

## Documented ranges and starting values

| Source | Version | Statement | Locator |
|---|---|---|---|
| O03 / O22 | 5.1.0 Image / Classic semantics | Documented usual value 2; source wording, not a calibrated default. | [Params line 41](../provenance/normalized/O03/Params.md), [SoilParam line 38](../provenance/normalized/O22/SoilParam.md) |
| P37 | VIC 4.1.2.g | Documented sampled c interval 1–4. | [p. 8, Table 3](../provenance/normalized/P37/paper.md#pdf-page-08) |
| P28 | VIC 4.0.4 | Documented d4 interval 1–4 in the alternative historical equation; mapping to ordinary ARNO c is Unresolved. | [p. 6, Table 2 (locator)](../provenance/normalized/P28/paper.md#pdf-page-06); [T4 section 2.2](../core-equations.md#22-historical-alternative-coefficients-and-the-nijssen2001-interpretation) |

## Direction of effect (Inference, with basis)

**Inference:** A larger positive exponent reduces an interior normalized wetness-power term if its argument remains between zero and one and its coefficient is positive and fixed. This conditional mathematical effect does not verify a free-c implementation in VIC 5.1.0. Basis: the squared wet-branch term and manual exponent role in [T4 section 2.1, Direction of effect](../core-equations.md#21-linear-recession-and-nonlinear-wet-branch).

## Typical provenance (VICGlobal)

**Documented:** P13 assigns c = 2 from VIC documentation to the uncalibrated VICGlobal product. [P13 pp. 3](../provenance/normalized/P13/paper.md#pdf-page-03) and [12](../provenance/normalized/P13/paper.md#pdf-page-12).

## Provenance check before interpreting

Confirm whether the current value is the VICGlobal original, a calibrated value or a manual edit before interpreting it; apply the [three-way provenance distinction](README.md#provenance-check). Establish the formulation and any intentional departure from the original exponent.

## Conditions, conflicts and unresolved items

**Unresolved:** The arbitrary-c ARNO formula is not established by the fixed-square sources ([T4 section 2.1](../core-equations.md#21-linear-recession-and-nonlinear-wet-branch)); NIJSSEN2001 reinterpretation and P28's nonlinear-coefficient dimensions remain [X65](../provenance/extracts/cross_source_evidence_20261104.md#x65). P28's weak nonlinear-parameter sensitivity belongs to its four nonsnow daily experiments ([P28 pp. 11 (locator)](../provenance/normalized/P28/paper.md#pdf-page-11) and [14 (locator)](../provenance/normalized/P28/paper.md#pdf-page-14)).

## Related

[Ds](ds.md) · [Dsmax](dsmax.md) · [Ws](ws.md)

