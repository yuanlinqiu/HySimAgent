---
source_id: O21
language: en
commit: 14a371a8dbee7ea834152f8ac65e2d6d54a9c30a
status: project_authored_scientific_summary
---

# Interpreting soil-texture examples in VIC

The [VIC 5.1.0 manual](https://github.com/UW-Hydro/VIC/blob/14a371a8dbee7ea834152f8ac65e2d6d54a9c30a/docs/Documentation/soiltext.md) attributes its soil-class example to J. Schaake's February 2000 draft, *Average hydraulic properties of ARS soil texture classes*. Consult that source through the manual for the table and its original notes. A soil class can guide interpretation of site data, but actual porosity, retention and conductivity also depend on local conditions.

## Converting measurements to model inputs

- Convert bulk density from g/cm³ to kg/m³ by multiplying by 1,000.
- Convert saturated hydraulic conductivity from cm/h to mm/day by multiplying by 240 (10 mm/cm and 24 h/day).
- Field capacity and wilting point can be reported as volumes of water per unit soil volume. Where the receiving VIC parameter is a fraction of maximum pore-water storage, divide that volumetric content by the layer porosity. Check the convention and use compatible units before combining values.
- In the relationship documented on this manual page, the retention-curve slope `b` gives a Brooks–Corey exponent of `3 + 2b`. Check the definition of the exponent in the intended input format. A symbol reused by another formulation can represent a different quantity.

The manual's sample header has an ambiguous volume unit. The conversions above use its explanatory note below the table. See the [expert source card](../../extracts/source_cards/O21.md) for other parameter-definition and version boundaries.
