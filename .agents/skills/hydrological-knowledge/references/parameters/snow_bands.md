---
parameter: [AreaFract, Pfactor, elevation]
tier: 3
vic_version: 5.1.0 Image
unit: "AreaFract and Pfactor: 1; elevation: m"
---
# AreaFract, Pfactor and elevation — elevation-band area, precipitation share and height

## Meaning (Documented)

- **Documented:** AreaFract is a band's fraction of cell area; Pfactor is its share of cell precipitation; elevation is its mean or median height in m. [O03 Params, lines 166–168](../provenance/normalized/O03/Params.md); [O22 SnowBand, lines 27–29](../provenance/normalized/O22/SnowBand.md).
- **Documented:** Area and precipitation fractions each sum to one; equal Pfactor and AreaFract represent uniform precipitation depth across bands. [O03 Params, lines 166–168](../provenance/normalized/O03/Params.md).

## Where it acts (Documented / Inference)

**Documented:** Elevation bands represent subgrid meteorological differences and return area-weighted fluxes, supporting distinct snow accumulation and ablation histories within a cell. [T4 section 5.1](../core-equations.md#51-snow-accumulation-energy-exchange-and-meltwater-supply); [O22 SnowBand, lines 14–16 and 28](../provenance/normalized/O22/SnowBand.md).

## Documented ranges and starting values

| Source | Version | Statement | Locator |
|---|---|---|---|
| O03 / O22 | 5.1.0 Image / Classic semantics | Documented sums of 1 for area and precipitation fractions; zero-area bands may have zero elevation and precipitation share. These are consistency conditions, not sampled priors. | [Params lines 159 and 166–168](../provenance/normalized/O03/Params.md), [SnowBand lines 20 and 27–29](../provenance/normalized/O22/SnowBand.md) |
| O03 | 5.1.0 Image semantics | Documented area-weighted band elevation matches cell elevation; no universal band-height interval supplied. | [Params line 17](../provenance/normalized/O03/Params.md) |

## Direction of effect (Inference, with basis)

- **Inference:** At fixed nonzero band area and cell precipitation, increasing its Pfactor increases that band's precipitation depth, with compensating shares elsewhere; changing AreaFract changes flux weighting toward the represented band state. Basis: distinct denominators in [O03 lines 166–168](../provenance/normalized/O03/Params.md) and [T4 section 5.1](../core-equations.md#51-snow-accumulation-energy-exchange-and-meltwater-supply).
- **Inference:** Higher band elevation favors cooler local conditions when the documented elevation-temperature relation applies; snow response also depends on the resulting phase partition and energy supply. Basis: [P13 p. 5, Elevation bands](../provenance/normalized/P13/paper.md#pdf-page-05) and [T4 section 5.1](../core-equations.md#51-snow-accumulation-energy-exchange-and-meltwater-supply).

## Typical provenance (VICGlobal)

**Documented:** P13 derives five bands from MERIT-based elevations at two aggregation scales and assumes precipitation evenly distributed within a cell; the VICGlobal product is uncalibrated. O16 identifies elevation-band inputs in v1.6d. [P13 p. 5](../provenance/normalized/P13/paper.md#pdf-page-05), [p. 12](../provenance/normalized/P13/paper.md#pdf-page-12); [O16 lines 27–45](../provenance/normalized/O16/page_01.md#block-0010).

## Provenance check before interpreting

Confirm whether the current value is the VICGlobal original, a calibrated value or a manual edit before interpreting it; apply the [three-way provenance distinction](README.md#provenance-check). Identify band support, elevation reference and whether area shares, precipitation shares or elevations were changed.

## Conditions, conflicts and unresolved items

**Unresolved:** Pfactor's documented precipitation share is not a generic multiplicative correction; the interpretation of an actual transformed product requires its metadata. Basis: [O03 lines 166–168](../provenance/normalized/O03/Params.md). No implementation renormalization or tolerance is established by the [O03 card](../provenance/extracts/source_cards/O03.md#domain-active-cells-and-different-fractions).

## Related

[Roughness](rough.md) · [Wind height](wind_h.md) · [Snow processes](../core-equations.md#51-snow-accumulation-energy-exchange-and-meltwater-supply)

