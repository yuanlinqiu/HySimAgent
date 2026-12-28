---
source_id: O04
source_type: official_documents
language: en
review_status: manual_core_extracted
reviewed_on: 2026-11-05
candidate_rule_ids: []
---

# O04 — VIC Image forcing quantities, units and interval support

## Source identity and reviewed scope

The preserved VIC 5.1.0 Image manual is pinned to commit `14a371a8dbee7ea834152f8ac65e2d6d54a9c30a`. Supporting evidence from O02 and O08 is identified at each use. This is a specification comparison, not verification of the executable reader.

| Local material | Original source index | Identity |
|---|---|---|
| [ForcingData.md](../../normalized/O04/ForcingData.md) | [Source index (ForcingData.md)](../../index.md#o04) | 14a371a8dbee7ea834152f8ac65e2d6d54a9c30a |

Read the complete short ForcingData page, including its NetCDF header; cross-checked the required-variable table and unit strings against the original Markdown. Reviewed only the forcing-example and timestamp sections of supporting O02/O08. The page explicitly leaves non-meteorological forcing documentation unfinished.

## Decision question

What must a forcing value mean physically and temporally before it can be interpreted as a VIC Image meteorological input?

## Extracted knowledge

### O04.01 — Forcing grid and time resolution

**Documented.** The Image driver documentation describes gridded, subdaily NetCDF forcing. Its forcing step must equal the snow-model step, identified by SNOW_STEPS_PER_DAY. This statement specifies the forcing interval, not a universal ordering of all model time steps.

Evidence: [Forcing grid and time resolution](../../normalized/O04/ForcingData.md), normalized lines 12–14.

### O04.02 — Required physical quantities

**Documented.** Every simulation requires AIR_TEMP, PREC, PRESSURE, SWDOWN, LWDOWN, VP and WIND. The dedicated table specifies degrees Celsius, mm, kPa, W m^-2, W m^-2, kPa and m s^-1, respectively. AIR_TEMP is described as average air temperature, and PREC includes rain and snow.

Evidence: [Required physical quantities](../../normalized/O04/ForcingData.md), normalized lines 16–26.

### O04.03 — Precipitation is an interval amount

**Documented.** The table gives PREC in mm and the embedded NetCDF header explicitly gives prcp units as mm/step. Taken together, these describe a water-equivalent amount over a forcing interval; they do not describe a rate per second.

Evidence: [Precipitation is an interval amount](../../normalized/O04/ForcingData.md), normalized lines 18–56.

### O04.04 — Pressure and energy have different conversion semantics

**Inference.** The example repeats kPa for atmospheric and vapor pressure and W/m2 for incoming shortwave and longwave. A pressure prefix conversion changes the numerical unit; turning accumulated radiation energy into a flux also requires an integration duration. The latter is a dimensional interpretation, not a reader feature.

Evidence: [Pressure and energy have different conversion semantics](../../normalized/O04/ForcingData.md), normalized lines 64–87.

### O04.05 — Coordinate example is an example

**Documented.** The illustrated header has time in hours since 1949-01-01, calendar proleptic_gregorian, and one-dimensional longitude/latitude coordinates in degrees_east/degrees_north. The page does not establish that every calendar or coordinate arrangement allowed by CF is accepted by Image.

Evidence: [Coordinate example is an example](../../normalized/O04/ForcingData.md), normalized lines 33–51.

### O04.06 — A dedicated specification conflicts with the global-file example

**Unresolved.** O02 labels AIR_TEMP as K, PREC as kg/m2/s and PRESSURE as Pa in its example, whereas the dedicated O04 table states C, mm and kPa. Stray hyphens also occur in several FORCE_TYPE example rows. Preserve the discrepancy; do not infer automatic conversion from these comments.

Evidence: [A dedicated specification conflicts with the global-file example](../../normalized/O02/GlobalParam.md), normalized lines 355–362.

### O04.07 — Beginning-of-period labels in the VIC FAQ

**Documented.** The version-pinned FAQ states that VIC forcing is period-beginning: an hourly average for 00:00–01:00 is assigned to 00:00. This documented convention must be distinguished from the upstream product timestamp. It is not evidence that a local dataset has already been shifted correctly.

Evidence: [Beginning-of-period labels in the VIC FAQ](../../normalized/O08/FAQ.md), normalized lines 86–88.

### O04.08 — Historical header metadata and missing topics

**Unresolved.** Although retained in the 5.1.0 documentation tree, the example header contains version VIC.4.2.b and conventions CF-1.6. Its illustrative provenance is not the identity of the current reader. The final section says vegetation, lake and carbon-cycle forcing documentation will be added later.

Evidence: [Historical header metadata and missing topics](../../normalized/O04/ForcingData.md), normalized lines 95–113.

## Diagnostic synthesis — extractor inference

Before attributing a runoff or energy discrepancy to a hydrological parameter, establish the forcing quantity, numerical unit, interval duration, label position, calendar and spatial location. For example, a precipitation rate needs interval integration to become an amount, while an existing mm/step amount must not be integrated again. These are consistency deductions, not a documented automatic VIC conversion.

## Limitations and unresolved questions

- The dedicated forcing table is the usable documentation statement, but the conflicting GlobalParam example remains unresolved at implementation level.
- O02 and O08 also disagree about the ordering of model, snow and runoff steps; this card does not select either inequality.
- The page provides no validated missing-value replacement, station-to-grid correction, wind-height adjustment or non-meteorological forcing recipe.
- The example alone does not determine interval averaging for every variable. Product documentation and actual metadata remain necessary.

## Review boundary

This is an English expert-knowledge reading card. It is not an executable configuration, a claim about a local installation, an approved universal rule, or the final Skill. Statements were extracted from the preserved official documents; no implementation source code, developer discussions or papers were used in this refinement. Line numbers refer to the linked normalized copy; the original snapshot and source map preserve provenance.
