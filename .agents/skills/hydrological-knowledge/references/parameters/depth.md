---
parameter: depth
tier: 1
vic_version: 5.1.0 Image
unit: "m"
---
# depth — thickness of each soil-moisture layer

## Meaning (Documented)

- **Documented:** depth is each individual soil-moisture layer's thickness, in m. [O03 Params, line 47](../provenance/normalized/O03/Params.md); [O22 SoilParam, line 44](../provenance/normalized/O22/SoilParam.md).
- **Inference:** At fixed porosity, thicker layers have greater water-storage capacity; an interface depth and an individual thickness require different interpretation. [T4 section 1.2](../core-equations.md#12-maximum-capacity-porosity-and-soil-thickness).

## Where it acts (Documented / Inference)

- **Inference — layer 1:** The thin surface store represents rapid shallow wetness and bare-soil evaporation, with the process-specific capacity distinguished from the combined upper runoff region. [T4 sections 1.2](../core-equations.md#12-maximum-capacity-porosity-and-soil-thickness) and [4.7](../core-equations.md#47-bare-soil-evaporation-over-saturated-and-unsaturated-area).
- **Inference — layer 2:** Its capacity and drainage affect root-accessible water and moisture stress; P37's mechanism discussion specifically connects Depth2 to second-layer moisture and transpiration. [T4 section 4.6](../core-equations.md#46-root-access-and-layer-contributions); [P37 p. 20, section 4.3.2](../provenance/normalized/P37/paper.md#pdf-page-20).
- **Inference — layer 3:** The lowest store supplies ARNO baseflow and its absolute transition capacity; water can also support transpiration where roots access it. [T4 sections 2.1](../core-equations.md#21-linear-recession-and-nonlinear-wet-branch) and [4.6](../core-equations.md#46-root-access-and-layer-contributions).
- **Documented:** In P37's VIC 4.1.2.g Table 6, Depth3 enters the RMSE top three in humid/humid-subhumid classes, Depth2 in semiarid/arid/hyperarid classes, and Depth1 enters the RR top three in arid/hyperarid classes. [P37 p. 20](../provenance/normalized/P37/paper.md#pdf-page-20).

## Documented ranges and starting values

| Source | Version | Statement | Locator |
|---|---|---|---|
| O21 | 5.1.0 Definitions | Documented thin top-layer context 5–15 cm in the energy-balance layer discussion; not an all-layer interval. | [Line 83](../provenance/normalized/O21/Definitions.md#nlayer) |
| O08 | Historical 4.2.d | Documented typical thickness 0.1–1.5 m for each layer. | [Soil block 7](../provenance/normalized/O08/calibrate_soil_4.2.d.md#block-0007) |
| P28 | VIC 4.0.4 | Documented sampled thick1 0.01–0.5 m; thick2 and thick3 each 0.1–2 m. | [p. 6, Table 2 (locator)](../provenance/normalized/P28/paper.md#pdf-page-06) |
| P37 | VIC 4.1.2.g | Documented Depth1 0.01–0.5 m; Depth2 from Depth1+0.1 to Depth1+4 m; Depth3 0.1–4 m, retaining the printed dependent bounds. | [p. 8, Table 3](../provenance/normalized/P37/paper.md#pdf-page-08) |
| P13 | VICGlobal 2021 product | Documented initial thicknesses 0.1, 0.2, 0.7 m from top to bottom. | [p. 2, Soil texture data](../provenance/normalized/P13/paper.md#pdf-page-02) |

## Direction of effect (Inference, with basis)

- **Inference:** Greater thickness increases capacity at fixed porosity; at fixed initial water amount it reduces capacity-exceeded direct runoff and changes normalized drainage moisture. [T4 sections 1.2](../core-equations.md#12-maximum-capacity-porosity-and-soil-thickness), [1.3](../core-equations.md#13-direct-runoff-below-and-above-the-capacity-limit) and [3.1](../core-equations.md#31-moisture-dependent-hydraulic-drainage).
- **Inference:** Extra root-accessible storage can sustain transpiration when water and demand are available; slower seasonal peaks in the historical guide depend on baseflow-dominated filling. [T4 section 4.6](../core-equations.md#46-root-access-and-layer-contributions); [O08 historical 4.2.d, blocks 7 and 11](../provenance/normalized/O08/calibrate_soil_4.2.d.md#block-0007).

## Typical provenance (VICGlobal)

**Documented:** VICGlobal divides HWSD's 0.3 m topsoil into 0.1/0.2 m layers and retains 0.7 m subsoil as layer 3; these are uncalibrated starting estimates. [P13 p. 2](../provenance/normalized/P13/paper.md#pdf-page-02), [p. 12](../provenance/normalized/P13/paper.md#pdf-page-12).

## Provenance check before interpreting

Confirm whether the current value is the VICGlobal original, a calibrated value or a manual edit before interpreting it; apply the [three-way provenance distinction](README.md#provenance-check). Identify each layer separately, and the associated root distribution, porosity and damping depth.

## Conditions, conflicts and unresolved items

**Unresolved:** Do not generalize P28's conflicting bottom-layer ET wording ([X67](../provenance/extracts/cross_source_evidence_20261104.md#x67)) or relabel the historical depth units recorded in [X76](../provenance/extracts/cross_source_evidence_20261104.md#x76). See [dp's documented failure case](dp.md#documented-failure-case-total-soil-depth--dp) for total thickness versus thermal depth. Dimensional conversion remains distinct from product verification ([X05](../provenance/extracts/cross_source_evidence_20261104.md#x05)).

## Related

[Root zones](root_zones.md) · [dp](dp.md) · [Initial moisture](init_moist.md) · [Bulk density](bulk_density.md)

