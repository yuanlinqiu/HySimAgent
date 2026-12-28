# MERIT and VICGlobal product distinctions

Tier: reference for product details; sources: O16 and P13–P15.
This page retains details moved from the [spatial-parameter topic](../topics/spatial-parameters.md).
Documented denotes the captured provider description or retained paper; Inference denotes support reasoning; Unresolved denotes a source discrepancy.
The pages describe captured releases rather than a verified latest version.
[O16 product evidence](../provenance/extracts/source_cards/O16.md#purpose-and-version-boundary).

## Product roles

| Product | Retained role | Evidence |
|---|---|---|
| VICGlobal | Soil/vegetation/elevation-band parameter information | [O16 page 01, lines 30–51](../provenance/normalized/O16/page_01.md); [P13 pp. 3–4](../provenance/normalized/P13/paper.md#pdf-page-03) |
| MERIT DEM | Terrain elevation | [O16 page 02, lines 15–30 (locator)](../provenance/normalized/O16/page_02.md); [P14 p. 3 (locator)](../provenance/normalized/P14/paper.md#pdf-page-03) |
| MERIT Hydro | Hydrologically adjusted elevation and flow-network attributes | [O16 page 03, lines 166–205 (locator)](../provenance/normalized/O16/page_03.md); [P15 p. 4 (locator)](../provenance/normalized/P15/paper.md#pdf-page-04) |
| MERIT-Basins | Reaches, local unit catchments and cumulative upstream support | [O16 page 04, lines 21–51 and 66–75 (locator)](../provenance/normalized/O16/page_04.md) |

**Inference:** terrain elevation, an adjusted drainage surface and model parameters have different roles even when used for the same basin.
The product's role and provenance remain part of the physical interpretation.
[O16 product descriptions](../provenance/extracts/source_cards/O16.md#product-roles-and-parameter-provenance).

## VICGlobal provenance

**Documented:** the retained release description is v1.6d, with 1/16-degree inputs over 60°S–85°N.
Vegetation seasonality uses 2017 MODIS information and separate hemispheric libraries.
[O16 page 01, lines 30–51](../provenance/normalized/O16/page_01.md).

**Inference:** those temporal and spatial choices matter when interpreting another simulation period.
They establish provenance, not local calibration or suitability for every period.
[O16 page 01, lines 48–51](../provenance/normalized/O16/page_01.md).

**Documented:** P13 explains parameter-data provenance, including soil-product and pedotransfer assumptions.
Its parameter meaning and current-value interpretation remain in the [Provenance check](../parameters/README.md#provenance-check).
[P13 pp. 3–4](../provenance/normalized/P13/paper.md#pdf-page-03); [p. 12](../provenance/normalized/P13/paper.md#pdf-page-12).

**Unresolved — X04:** P13 gives both 0.05 degree and 1/4 degree for the resampled HWSD source support.
Neither wording establishes which support a selected released field used.
[P13 pp. 2–3](../provenance/normalized/P13/paper.md#pdf-page-02); [X04](../provenance/extracts/cross_source_evidence_20261104.md#x04).

**Unresolved / dimensional condition — X05:** P13's conductivity units and initial-water depth calculation require consistent units.
The source's pedotransfer-table units and model-parameter units are distinct.
[P13 pp. 3–4, Tables 1–2/Eqs. 1–2](../provenance/normalized/P13/paper.md#pdf-page-04); [X05](../provenance/extracts/cross_source_evidence_20261104.md#x05).

## Terrain height and drainage support

**Documented:** MERIT DEM and Hydro use angular 3-arc-second grids and an EGM96 height reference.
The approximate 90 m description refers to the equator.
[O16 DEM, lines 15–30 and 96–108 (locator)](../provenance/normalized/O16/page_02.md); [Hydro, lines 166–205 (locator)](../provenance/normalized/O16/page_03.md).

**Documented:** Hydro's adjusted elevation and HAND are different height quantities.
HAND measures height above drainage pixels, defined on the captured page using upstream area greater than 0.5 km².
[O16 Hydro, lines 166–175 and 199–205 (locator)](../provenance/normalized/O16/page_03.md).

**Inference:** a terrain height, an adjusted height and height above drainage use different reference surfaces.
The HAND drainage definition is a product-construction threshold, not a universal channel-initiation law.
[O16 Hydro, lines 166–205 (locator)](../provenance/normalized/O16/page_03.md).

## Basin and reach attributes

**Documented:** MERIT-Basins separates cumulative upstream area from local unit-catchment area.
Its main vector network uses a 25 km² drainage-area threshold.
Smaller coastal/endorheic non-channelized areas are outside that main product, with a separate coastal-hillslope product.
[O16 Basins, lines 21–51 and 66–75 (locator)](../provenance/normalized/O16/page_04.md).

**Inference:** a basin-boundary difference can therefore concern product support as well as outlet location.
Cumulative and incremental areas answer different accounting questions.
[O16 Basins, lines 66–75 (locator)](../provenance/normalized/O16/page_04.md); [P15 p. 18 (locator)](../provenance/normalized/P15/paper.md#pdf-page-18).

## Encoding and attribute conflicts

**Unresolved — X20:** the Hydro page describes signed int8 storage while listing positive 128 as a direction code.
The two statements are retained without choosing a replacement datatype or a complete decoder.
[O16 Hydro, lines 113–163 (locator)](../provenance/normalized/O16/page_03.md); [X20](../provenance/extracts/cross_source_evidence_20261104.md#x20).

**Unresolved — X21:** the summary labels upg as an upstream gradient, whereas a later section describes upstream-pixel count without an unambiguous mapping.
Gradient, count and physical contributing area remain separate quantities.
[O16 Hydro, lines 113–118 and 184–187 (locator)](../provenance/normalized/O16/page_03.md); [X21](../provenance/extracts/cross_source_evidence_20261104.md#x21).

## Provider limitations

**Documented:** one downstream direction cannot represent bifurcations.
The provider also identifies below-sea-level terrain, glacier flow paths, intermittent basin connectivity and underground flow among its limitations.
[O16 Hydro, line 39 and lines 280–322 (locator)](../provenance/normalized/O16/page_03.md).

**Inference:** these are competing explanations for an area/network mismatch, not evidence that a particular gauge is affected.
P15 supplies the paper route for the area/connectivity comparison; P14 supplies the distinct terrain-data route.
[P15 pp. 18/21 (locator)](../provenance/normalized/P15/paper.md#pdf-page-18); [P14 p. 10 (locator)](../provenance/normalized/P14/paper.md#pdf-page-10).

## Read next

[Spatial parameters](../topics/spatial-parameters.md) keeps physical parameter meaning and provenance.
[Routing](../topics/routing-interpretation.md) keeps the implications for response and outlet volume.
[P13](../provenance/extracts/source_cards/P13.md), [P14](../provenance/extracts/source_cards/P14.md) and [P15](../provenance/extracts/source_cards/P15.md) retain the existing paper-reading scope.
[Data-context index](index.md).
