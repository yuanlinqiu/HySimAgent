---
parameter: dp
tier: 3
vic_version: 5.1.0 Image
unit: "m"
---
# dp — thermal damping depth

## Meaning (Documented)

**Documented:** dp is the soil depth at which temperature is nearly constant through the year, in m. [O03 Params, line 49](../provenance/normalized/O03/Params.md); [O21 Definitions, line 52](../provenance/normalized/O21/Definitions.md#dp).

## Where it acts (Documented / Inference)

**Documented:** Soil thermal calculations extend to dp, with avg_T as the boundary temperature. [O21 Definitions, line 52](../provenance/normalized/O21/Definitions.md#dp); thermal context: [T4 section 5.2](../core-equations.md#52-soil-freezing-liquid-availability-and-infiltration-limitation).

### Documented failure case: total soil depth > dp

- **Documented:** The official note concerns the Global VIC Input Parameters at 0.5-Degree Resolution: some cells have total soil depth exceeding 4 m damping depth, reported to cause crashes in VIC 4.1.2 and later. [O21 Datasets_note, lines 12–13; original Datasets lines 18–19](../provenance/normalized/O21/Datasets_note.md).
- **Inference:** The discriminating comparison is current total thickness of layers 1–3 against current dp, from the same parameter set; this identifies a candidate physical inconsistency, not a reproduced cause. Basis: [Datasets_note line 13](../provenance/normalized/O21/Datasets_note.md) and [Definitions lines 49–52](../provenance/normalized/O21/Definitions.md#depth).

## Documented ranges and starting values

| Source | Version | Statement | Locator |
|---|---|---|---|
| O21 | 5.1.0 Definitions | Documented dp is often 4 m. | [Line 52](../provenance/normalized/O21/Definitions.md#dp) |
| P37 | VIC 4.1.2.g | Documented sampled dp interval 1–3.75 m. | [p. 8, Table 3](../provenance/normalized/P37/paper.md#pdf-page-08) |
| P13 | VICGlobal 2021 product | Documented fixed initial dp = 4 m. | [p. 3](../provenance/normalized/P13/paper.md#pdf-page-03) |

## Direction of effect (Inference, with basis)

**Inference:** Increasing dp moves the specified lower thermal boundary deeper at fixed avg_T; it does not itself add hydrologic storage, which is controlled by layer thickness and porosity. No universal warming/cooling sign follows. Basis: [O21 line 52](../provenance/normalized/O21/Definitions.md#dp) and [T4 section 1.2](../core-equations.md#12-maximum-capacity-porosity-and-soil-thickness).

## Typical provenance (VICGlobal)

**Documented:** P13 takes dp = 4 m from VIC documentation; it is part of the uncalibrated VICGlobal product. [P13 pp. 3](../provenance/normalized/P13/paper.md#pdf-page-03) and [12](../provenance/normalized/P13/paper.md#pdf-page-12).

## Provenance check before interpreting

Confirm whether the current value is the VICGlobal original, a calibrated value or a manual edit before interpreting it; apply the [three-way provenance distinction](README.md#provenance-check). Identify whether dp and any soil-layer thickness were changed independently.

## Conditions, conflicts and unresolved items

**Unresolved:** The failure note describes a different, 0.5-degree dataset and does not verify a current executable's failure or fix. No module/code check or runtime reproduction was performed; retain its dataset/version scope. [O21 Datasets_note, lines 12–13](../provenance/normalized/O21/Datasets_note.md).

## Related

[Depth](depth.md) · [avg_T](avg_t.md) · [Frozen-soil flag](fs_active.md)

