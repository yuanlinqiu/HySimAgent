# CF encoding and support metadata

Tier: reference; source: O15, with the existing O12 unit-spelling comparison.
This page retains the encoding/metadata detail moved from the [forcing topic](../topics/meteorological-forcing.md).
Documented denotes convention statements; Inference denotes support/decoding deductions; Unresolved denotes an unverified consumer behavior.
The source is captured CF Conventions 1.13, not a VIC 5.1.0 reader specification.
[O15 identity and reviewed scope](../provenance/extracts/source_cards/O15.md#source-identity-and-reviewed-scope).

## Quantity, unit and statistic

**Documented:** names, units, coordinates and cell methods describe different attributes of a variable.
A physical name alone does not establish its spatial support or temporal statistic.
[O15 sections 3.1–3.3, lines 1042–1175](../provenance/normalized/O15/page_02.md#block-0324).

**Documented:** cell methods identify the operation applied along the named axis.
An interval mean and an accumulated quantity have different temporal support.
[O15 section 7.3, lines 2999–3014](../provenance/normalized/O15/page_02.md#block-0674).

**Inference:** a precipitation name alone leaves amount versus rate unresolved.
A radiation unit of W m⁻² leaves instantaneous versus interval-mean support unresolved.
Quantity, numerical unit, coordinates, interval/statistic and prior processing therefore remain separate evidence.
[O15 lines 1042–1175](../provenance/normalized/O15/page_02.md#block-0324); [lines 2999–3014](../provenance/normalized/O15/page_02.md#block-0674).

## Stored missing values

**Documented:** missing or invalid packed values are identified in the stored representation before scale/offset transformations.
The validity decision precedes interpretation as a physical number.
[O15 missing-data section, lines 669–684](../provenance/normalized/O15/page_02.md#block-0218).

**Inference:** a missing sentinel converted into a large precipitation amount can contaminate a hydrological diagnosis.
Missing precipitation is distinct from observed zero rain.
[O15 lines 669–684](../provenance/normalized/O15/page_02.md#block-0218).

## Packing relation

**Documented:** valid packed values have the relation:

    decoded value = stored value × scale_factor + add_offset

The units describe decoded values.
[O15 packing section, lines 4039–4054](../provenance/normalized/O15/page_02.md#block-0835).

**Inference:** applying that relation to data already decoded changes the physical values a second time.
Whether a particular reader has already decoded them is separate from the convention.
[O15 lines 4039–4054](../provenance/normalized/O15/page_02.md#block-0835).

## Coordinates and interval bounds

**Documented:** coordinate associations locate values physically.
Matching array dimensions alone does not establish a common grid.
[O15 coordinate section, lines 1777–1877](../provenance/normalized/O15/page_02.md#block-0515).

**Documented:** a representative time coordinate can lie within its bounded interval or at an endpoint.
Bounds and cell methods supply different parts of interval support.
[O15 bounds, lines 2828–2853](../provenance/normalized/O15/page_02.md#block-0646); [cell methods, lines 2999–3014](../provenance/normalized/O15/page_02.md#block-0674).

**Inference:** the same displayed timestamp can accompany different physical intervals.
Likewise, identical array sizes can conceal different cell locations.
[O15 same coordinate/bounds locators](../provenance/normalized/O15/page_02.md#block-0515).

## Unit spelling boundary

**Documented:** the retained MetSim options use the token KPa, while CF unit strings are case-sensitive.
The spellings describe the respective documentation.
[O12 configuration, lines 258–265](../provenance/normalized/O12/configuration.md); [O15 line 1057](../provenance/normalized/O15/page_02.md#block-0328).

**Unresolved:** those spellings do not establish which token or conversion a current module accepts.
The pressure-scale distinction remains [X02](../provenance/extracts/cross_source_evidence_20261104.md#x02), alongside actual output metadata.

## Interpretation boundary

**Unresolved:** CF 1.13 does not establish every feature, calendar or missing-data behavior supported by VIC 5.1.0.
This reference supplies metadata meaning, not a hydrological gap-filling method or a consumer implementation.
[O15 limitations](../provenance/extracts/source_cards/O15.md#limitations-and-unresolved-questions).

## Read next

[Forcing physical diagnosis](../topics/meteorological-forcing.md) · [Output/observation support](../topics/outputs-observations-and-balance.md) · [Data-context index](index.md).
