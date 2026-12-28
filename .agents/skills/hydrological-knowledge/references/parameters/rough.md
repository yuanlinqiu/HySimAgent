---
parameter: [rough, snow_rough]
tier: 3
vic_version: 5.1.0 Image
unit: "m"
---
# rough and snow_rough — bare-soil and snow surface roughness lengths

## Meaning (Documented)

**Documented:** Here rough means bare-soil surface roughness and snow_rough means snowpack roughness, both in m. Vegetation-library rough is a separate vegetation roughness length. [O03 Params, lines 60–61 and 134](../provenance/normalized/O03/Params.md); [O22 SoilParam, lines 57–58](../provenance/normalized/O22/SoilParam.md).

## Where it acts (Documented / Inference)

**Documented:** The historical snow guide describes roughness as surface irregularity supporting turbulent energy transport, with effects on sublimation and sensible/latent heat exchange. [O08 historical 4.2.d, snow block 4](../provenance/normalized/O08/calibrate_snow_4.2.d.md#block-0004); qualitative snow context: [T4 section 5.1](../core-equations.md#51-snow-accumulation-energy-exchange-and-meltwater-supply).

## Documented ranges and starting values

| Source | Version | Statement | Locator |
|---|---|---|---|
| O21 | 5.1.0 Definitions | Documented rough 0.001 m can be used; snow_rough initial 0.0005 m can be used. | [Lines 147–150](../provenance/normalized/O21/Definitions.md#rough) |
| O08 | Historical 4.2.d | Documented snow roughness values used: 5 mm–20 cm, retained in the source units. | [Snow block 4](../provenance/normalized/O08/calibrate_snow_4.2.d.md#block-0004) |
| P37 | VIC 4.1.2.g | Documented sampled bare rough 0.0001–0.08 m and z0SNOW 0.0001–0.01 m. | [pp. 8](../provenance/normalized/P37/paper.md#pdf-page-08) and [9, Table 3](../provenance/normalized/P37/paper.md#pdf-page-09) |

## Direction of effect (Inference, with basis)

- **Inference:** Greater snow roughness can strengthen turbulent exchange, increase sublimation under sublimating conditions and advance melt when heat transfer favors melting; the sign depends on atmospheric gradients. Basis: [O08 historical 4.2.d, snow block 4](../provenance/normalized/O08/calibrate_snow_4.2.d.md#block-0004) and [T4 section 5.1](../core-equations.md#51-snow-accumulation-energy-exchange-and-meltwater-supply).
- **Documented:** z0SNOW enters the SUBL top three in every P37 climate class, for that VIC 4.1.2.g reference-simulation experiment. [P37 p. 20, Table 6](../provenance/normalized/P37/paper.md#pdf-page-20).

## Typical provenance (VICGlobal)

**Documented:** P13 assigns bare-soil roughness 0.001 m and snow roughness 0.0005 m from VIC documentation to its uncalibrated product. These differ in provenance from the separate vegetation roughness inherited from LDAS. [P13 pp. 3](../provenance/normalized/P13/paper.md#pdf-page-03), [7, Table 4](../provenance/normalized/P13/paper.md#pdf-page-07), [12](../provenance/normalized/P13/paper.md#pdf-page-12).

## Provenance check before interpreting

Confirm whether the current value is the VICGlobal original, a calibrated value or a manual edit before interpreting it; apply the [three-way provenance distinction](README.md#provenance-check). Identify the represented surface and distinguish a snow/bare-soil value from the vegetation-library field.

## Conditions, conflicts and unresolved items

**Unresolved:** Source intervals remain separate; P37's historical z0SNOW mapping does not certify a current constant/interface assignment ([P37 checked Table 3](../provenance/extracts/source_cards/P37.md#table-3-complete-43-parameter-inventory)). No signed bare-soil flux response is established by [O21 line 147](../provenance/normalized/O21/Definitions.md#rough).

## Related

[Wind height](wind_h.md) · [Snow bands](snow_bands.md) · [LAI](lai.md)

