---
parameter: init_moist
tier: 3
vic_version: 5.1.0 Image
unit: "mm"
---
# init_moist — initial water amount in each soil layer

## Meaning (Documented)

**Documented:** init_moist is the initial layer moisture amount in mm, used when no initial state is supplied. [O03 Params, lines 21–25 and 45](../provenance/normalized/O03/Params.md); [O22 SoilParam, lines 18 and 42](../provenance/normalized/O22/SoilParam.md).

## Where it acts (Documented / Inference)

**Inference:** It provides the initial storage from which saturation deficit, drainage and moisture stress evolve; it is a state quantity, distinct from layer capacity or relative saturation. [T4 sections 1.3](../core-equations.md#13-direct-runoff-below-and-above-the-capacity-limit), [3.1](../core-equations.md#31-moisture-dependent-hydraulic-drainage) and [4.5](../core-equations.md#45-canopy-resistance-and-soil-water-stress).

## Documented ranges and starting values

| Source | Version | Statement | Locator |
|---|---|---|---|
| O21 | 5.1.0 Definitions | Documented suggestion to begin at critical moisture, without a universal numerical initial amount; the printed conversion is ambiguous. | [Line 66](../provenance/normalized/O21/Definitions.md#init_moist); [X42](../provenance/extracts/cross_source_evidence_20261104.md#x42) |
| P13 | VICGlobal 2021 product | Documented Eq. 2 uses critical fraction, porosity and individual layer thickness to express initial water; its depth units must remain explicit. | [pp. 3](../provenance/normalized/P13/paper.md#pdf-page-03) and [4, Eq. 2 explanation](../provenance/normalized/P13/paper.md#pdf-page-04); [X05](../provenance/extracts/cross_source_evidence_20261104.md#x05) |

## Direction of effect (Inference, with basis)

**Inference:** At fixed capacity, a greater initial water amount reduces the remaining saturation deficit, can increase drainage and can relieve moisture stress within the relevant interval. These are initial-state effects, not a guaranteed long-term runoff increase. Basis: [T4 sections 1.3](../core-equations.md#13-direct-runoff-below-and-above-the-capacity-limit), [3.1](../core-equations.md#31-moisture-dependent-hydraulic-drainage) and [4.5](../core-equations.md#45-canopy-resistance-and-soil-water-stress).

## Typical provenance (VICGlobal)

**Documented:** VICGlobal derives initial moisture from its HWSD-related critical-water estimate and layer geometry, assuming the critical point; the product is uncalibrated. [P13 p. 3, Table 1/Eq. 2](../provenance/normalized/P13/paper.md#pdf-page-03), [pp. 4–5, explanation](../provenance/normalized/P13/paper.md#pdf-page-04), [p. 12](../provenance/normalized/P13/paper.md#pdf-page-12).

## Provenance check before interpreting

Trace the [preparation and edit history](README.md#provenance-check) for each layer. If the Run reads an initial state file, that file supplies the starting moisture. Check its units, layer and liquid/ice convention before interpreting plant-available water. [O06 StateFile](../provenance/normalized/O06/StateFile.md).

## Computing initial relative saturation

**Inference.** For a mineral-soil layer, calculate the fraction of pore capacity occupied by the initial water using fields from the same active cell and layer.

    porosity = 1 - bulk_density / soil_density
    capacity_mm = 1000 × depth_m × porosity
    initial_relative_saturation = init_moist_mm / capacity_mm

Use bulk and particle density in the same units and the individual layer thickness in metres. Check for positive thickness and particle density, physically valid porosity and moisture consistent with the stated capacity. Flag missing inputs or inconsistent values. For organic soil, verify the applicable density formulation first. Calculate cell-level fractions before summarizing each layer. Separate spatial summaries of the inputs cannot recover those fractions. [Layer capacity](../core-equations.md#12-maximum-capacity-porosity-and-soil-thickness) and [density interpretation](bulk_density.md).

VIC defines `phi_s` as a soil-moisture diffusion coefficient. Use the layer porosity in the capacity calculation. A starting saturation describes initialization. Assess spin-up using subsequent state evolution and the recorded initialization history. [O21 definition of phi_s](../provenance/normalized/O21/Definitions.md#phi_s) and [state convergence](../topics/model-processes-and-states.md).

A back-calculated porosity can suggest a construction hypothesis; it does not verify which formula generated the accepted product. Initial saturation alone cannot establish observed local drought or spin-up convergence.

## Conditions, conflicts and unresolved items

**Unresolved:** O21's fraction/porosity wording remains [X42](../provenance/extracts/cross_source_evidence_20261104.md#x42); P13's mixed depth units remain [X05](../provenance/extracts/cross_source_evidence_20261104.md#x05). Neither is silently repaired into a verified dataset-generation formula.

## Related

[Critical moisture](wcr_fract.md) · [Depth](depth.md) · [Residual moisture](resid_moist.md) · [Bulk density](bulk_density.md)

