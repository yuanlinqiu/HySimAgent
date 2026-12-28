---
parameter: wind_h
tier: 3
vic_version: 5.1.0 Image
unit: "m"
---
# wind_h — height represented by wind observations

## Meaning (Documented)

**Documented:** wind_h is wind-observation height above ground, in m; Definitions discusses its relation to vegetation height. [O03 Params, line 136](../provenance/normalized/O03/Params.md); [O21 Definitions, line 163](../provenance/normalized/O21/Definitions.md#wind_h).

## Where it acts (Documented / Inference)

**Documented:** Definitions assumes observations above vegetation and describes exponential/logarithmic profiles through and below the canopy; the historical other-parameter guide separately identifies canopy attenuation, displacement and roughness controls. [O21 lines 163–165](../provenance/normalized/O21/Definitions.md#wind_h); [O08 historical 4.2.d, blocks 2–5](../provenance/normalized/O08/calibrate_other_4.2.d.md#block-0002).

## Documented ranges and starting values

| Source | Version | Statement | Locator |
|---|---|---|---|
| O21 | 5.1.0 Definitions | Documented observations typically at 2 m in clearings; source guidance discusses approximately 2 m above short vegetation and at least 10 m above overstory. These refer to different vegetation/height contexts, not one numerical start. | [Lines 163–165](../provenance/normalized/O21/Definitions.md#wind_h) |

## Direction of effect (Inference, with basis)

**Inference:** Changing wind_h changes the height context of the same reported speed and thus its canopy-profile interpretation; a universal increasing/decreasing flux sign is not established without the profile and canopy geometry. Basis: [O21 line 163](../provenance/normalized/O21/Definitions.md#wind_h). **Documented:** That passage reports possible large negative winter evaporation/sublimation when overstory winds are interpreted only just above the trees.

## Typical provenance (VICGlobal)

**Documented:** P13 Table 4 attributes WindH to LDAS, with vegetation-library class remapping described in the adjoining text. VICGlobal parameters are uncalibrated. [P13 p. 7, Table 4 and prose](../provenance/normalized/P13/paper.md#pdf-page-07), [p. 12](../provenance/normalized/P13/paper.md#pdf-page-12).

## Provenance check before interpreting

Confirm whether the current value is the VICGlobal original, a calibrated value or a manual edit before interpreting it; apply the [three-way provenance distinction](README.md#provenance-check). Identify the source observation height, canopy height and whether a library remap or later change altered their relationship.

## Conditions, conflicts and unresolved items

**Unresolved:** Historical canopy-height guidance does not prove the height convention of a supplied forcing or current Image implementation; the semantic definition alone does not resolve that correspondence. [O21 lines 163–165](../provenance/normalized/O21/Definitions.md#wind_h); [O03 line 136](../provenance/normalized/O03/Params.md).

## Related

[Roughness](rough.md) · [rarc](rarc.md) · [Snow bands](snow_bands.md)

