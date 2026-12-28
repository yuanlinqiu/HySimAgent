---
tier: reference
source_ids: [P17, P18]
---
# ERA5 and ERA5-Land: reference-tier product identity

This reference preserves the already collected P17/P18 product distinctions.
It supports the [ERA5 daily forcing route](../topics/meteorological-forcing.md#parallel-product-routes); ERA5-Land remains a contrast reference.
Documented marks source statements; Inference marks support/provenance interpretation; Unresolved marks a source issue.
The 2020/2021 papers retain their publication context.
[P17 scope](../provenance/extracts/source_cards/P17.md#reading-and-verification-scope); [P18 scope](../provenance/extracts/source_cards/P18.md#limitations-and-reading-scope).

## ERA5 identity and support

**Documented:** P17 is Hersbach et al. (2020), The ERA5 global reanalysis.
The retained reading covers selected land-assimilation, product-format, precipitation and known-issue sections.
[P17 identity and collection role](../provenance/extracts/source_cards/P17.md#source-identity-and-collection-role).

**Documented:** native model support differs from the regular grid distributed through the service.
Analyses and short forecasts contribute to different fields.
[P17 pp. 5/8/10](../provenance/normalized/P17/paper.md#pdf-page-05).

**Inference:** field type and support are part of the product's identity.
Land assimilation also means that reanalysis variables are not all independent observations.
[P17 pp. 5/8/10](../provenance/normalized/P17/paper.md#pdf-page-08).

**Documented:** publication-time aggregate improvements coexist with regional precipitation/snow and temporal-discontinuity issues.
ERA5-Land is described as a distinct land replay product.
[P17 pp. 37/40/41](../provenance/normalized/P17/paper.md#pdf-page-37).

## ERA5-Land contrast

**Documented:** P18 is Muñoz-Sabater et al. (2021), ERA5-Land: a state-of-the-art global reanalysis dataset for land applications.
It describes offline land replay driven by ERA5 atmospheric information.
[P18 identity and context](../provenance/extracts/source_cards/P18.md#context-and-decision-question).

**Documented:** finer-resolution land simulations use ERA5 atmospheric forcing with elevation-related corrections.
This production description is distinct from independent direct assimilation of all land observations.
[P18 pp. 2–3](../provenance/normalized/P18/paper.md#pdf-page-03).

**Inference:** ERA5-Land evidence does not identify an ERA5 dataset's processing history.
The product name, field and temporal support remain separate evidence.
[P18 production discussion](../provenance/normalized/P18/paper.md#pdf-page-03); [P17 product context](../provenance/normalized/P17/paper.md#pdf-page-10).

## Table-unit reference

**Documented:** P18 Table A1 lists accumulated radiation in J/m², precipitation in m and pressure in Pa.
Those source units retain their product/quantity context.
[P18 p. 28, Table A1](../provenance/normalized/P18/paper.md#pdf-page-28).

**Unresolved — X08:** Table A2 has suspect unit entries, including lake ice depth labelled K and snow density with a positive m³ exponent.
Those entries remain excluded from variable-unit authority; lake modeling is outside the topic scope.
[P18 p. 28, Table A2](../provenance/normalized/P18/paper.md#pdf-page-28); [X08](../provenance/extracts/cross_source_evidence_20261104.md#x08).

## Daily statistics and uncertainty

The separate [ECMWF accumulation/daily-statistics reference](ecmwf-accumulation-and-daily-statistics.md) retains O13's product-specific interval evidence.
It distinguishes already processed daily values from hourly or forecast-cumulative quantities.
[O13 lines 47–52](../provenance/normalized/O13/page_01.md#block-0013); [daily guide, lines 44–51](../provenance/normalized/O13/page_02.md#block-0013).

**Inference:** published global or regional skill does not establish unbiased precipitation at a selected basin.
The product/field/support distinction remains useful before interpreting a hydrological response.
[P17 pp. 37/40/41](../provenance/normalized/P17/paper.md#pdf-page-37).

## Evidence boundary and reading route

**Documented qualification:** P17 is targeted reading of a 51-page article; P18's full global evaluation was not exhaustively reviewed.
Publication-time availability and known issues are historical evidence, not assertions about the current service.
[P17 reading scope](../provenance/extracts/source_cards/P17.md#reading-and-verification-scope); [P18 limitations](../provenance/extracts/source_cards/P18.md#limitations-and-reading-scope).

[Forcing mechanisms](../topics/meteorological-forcing.md) retains estimator uncertainty and parameter compensation.
[MSWEP/MSWX products](mswep-mswx-products.md) is the parallel product reference.
[Data-context index](index.md).
