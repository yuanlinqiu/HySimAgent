---
parameter: off_gmt
tier: 3
vic_version: 5.1.0 Image
unit: "hours"
---
# off_gmt — offset between gmt and the represented local time

## Meaning (Documented)

**Documented:** Definitions describes off_gmt as hours added to GMT/UTC to obtain local time; the Image table gives hours. [O21 Definitions, line 89](../provenance/normalized/O21/Definitions.md#off_gmt); [O03 Params, line 57](../provenance/normalized/O03/Params.md).

## Where it acts (Documented / Inference)

**Documented:** The Classic supplement's explicitly VIC 4.1.2-labelled note relates the parameter to model-start time, subdaily timing and the daily forcing diurnal cycle. [O22 SoilParam, line 54](../provenance/normalized/O22/SoilParam.md).

## Documented ranges and starting values

| Source | Version | Statement | Locator |
|---|---|---|---|
| O22 | 5.1.0 manual, VIC 4.1.2 historical note | Documented examples: 0 references GMT; longitude*24/360 references local time. These are time-reference conventions, not calibration bounds. | [SoilParam line 54](../provenance/normalized/O22/SoilParam.md) |
| O21 | 5.1.0 Definitions | Documented signed examples GMT-5 and GMT-4; the daylight-saving prose conflicts with them. | [Line 89](../provenance/normalized/O21/Definitions.md#off_gmt); [X44](../provenance/extracts/cross_source_evidence_20261104.md#x44) |

## Direction of effect (Inference, with basis)

**Inference:** Under Definitions' additive convention, increasing off_gmt increases the local clock reading assigned to one UTC instant. A shift in physical flux timing cannot be inferred without establishing the actual driver/forcing convention. Basis: [O21 line 89](../provenance/normalized/O21/Definitions.md#off_gmt).

## Typical provenance (VICGlobal)

**Documented:** P13 Table 1 attributes offgmt to longitude; the VICGlobal product is uncalibrated. [P13 p. 3](../provenance/normalized/P13/paper.md#pdf-page-03), [p. 12](../provenance/normalized/P13/paper.md#pdf-page-12). **Unresolved:** Table 1 does not specify rounding or civil-time-zone assignment.

## Provenance check before interpreting

Confirm whether the current value is the VICGlobal original, a calibrated value or a manual edit before interpreting it; apply the [three-way provenance distinction](README.md#provenance-check). Identify the parameter's time convention and the temporal support of the forcing and comparison series.

## Conditions, conflicts and unresolved items

**Unresolved:** Retain the sign/example discrepancy [X44](../provenance/extracts/cross_source_evidence_20261104.md#x44). O03's inherited daily-disaggregation wording and O22's historical note do not establish current Image behavior ([O03 line 57](../provenance/normalized/O03/Params.md); [O22 line 54](../provenance/normalized/O22/SoilParam.md)).

## Related

[Annual precipitation](annual_prec.md) · [Wind height](wind_h.md)

