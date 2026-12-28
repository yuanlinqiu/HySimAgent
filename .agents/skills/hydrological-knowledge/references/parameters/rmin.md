---
parameter: rmin
tier: 2
vic_version: 5.1.0 Image
unit: "s/m"
---
# rmin — minimum stomatal resistance

## Meaning (Documented)

**Documented:** rmin is the minimum stomatal resistance of a vegetation type, in s/m. [O03 Params, line 130](../provenance/normalized/O03/Params.md); [O22 VegLib, line 23](../provenance/normalized/O22/VegLib.md).

## Where it acts (Documented / Inference)

- **Inference:** It supplies the minimum-resistance role in canopy resistance before leaf-area and stress scaling. [T4 section 4.5](../core-equations.md#45-canopy-resistance-and-soil-water-stress).
- **Documented:** Rmin enters the RR and TRANSP top three in P37's humid and humid-subhumid classes. Section 4.3.2 associates its influence with weak root-zone moisture limitation in that VIC 4.1.2.g experiment. [P37 p. 20](../provenance/normalized/P37/paper.md#pdf-page-20).

## Documented ranges and starting values

| Source | Version | Statement | Locator |
|---|---|---|---|
| O21 | 5.1.0 Definitions | Documented typical value approximately 100 s/m. | [Line 209](../provenance/normalized/O21/Definitions.md#rmin) |
| P37 | VIC 4.1.2.g | Documented sampled interval 30–300 s/m. | [p. 8, Table 3](../provenance/normalized/P37/paper.md#pdf-page-08) |

## Direction of effect (Inference, with basis)

**Inference:** Increasing rmin increases canopy resistance and reduces transpiration demand at fixed LAI, atmospheric factors and moisture stress, retaining the minimum-resistance scaling convention. Basis: multiplicative minimum resistance and the transpiration denominator in [T4 sections 4.5](../core-equations.md#45-canopy-resistance-and-soil-water-stress) and [4.4](../core-equations.md#44-transpiration-during-wet-and-dry-parts-of-the-interval).

## Typical provenance (VICGlobal)

**Documented:** P13 selects SiB-based minimum stomatal resistances rather than its alternative historical LDAS resistance set. O16 records that the v1.6c Image update changed rmin consistently with Classic; VICGlobal remains uncalibrated. [P13 p. 7, resistance discussion/Table 4](../provenance/normalized/P13/paper.md#pdf-page-07), [p. 12](../provenance/normalized/P13/paper.md#pdf-page-12); [O16 lines 36–39, block 11](../provenance/normalized/O16/page_01.md#block-0011).

## Provenance check before interpreting

Confirm whether the current value is the VICGlobal original, a calibrated value or a manual edit before interpreting it; apply the [three-way provenance distinction](README.md#provenance-check). Identify the vegetation class/tile, release and whether a class value or a multiplier was replaced.

## Conditions, conflicts and unresolved items

**Unresolved:** Minimum leaf/canopy resistance scaling is not fully identified by a matching symbol ([T4 section 4.5](../core-equations.md#45-canopy-resistance-and-soil-water-stress)); P37's resistance-versus-conductance wording remains [X73](../provenance/extracts/cross_source_evidence_20261104.md#x73). Tile/class support remains [X59](../provenance/extracts/cross_source_evidence_20261104.md#x59).

## Related

[LAI](lai.md) · [rarc](rarc.md) · [Critical moisture](wcr_fract.md) · [Wilting moisture](wpwp_fract.md)

