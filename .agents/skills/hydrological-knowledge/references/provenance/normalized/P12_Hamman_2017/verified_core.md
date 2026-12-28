---
source_id: P12
doi: 10.1002/2016JC012323
language: en
status: targeted_visual_review_with_stated_limits
---

# Verified reading companion

The notes below identify what was checked during the historical reading of Hamman et al. A [source record with page locators](paper.md) leads to the publication.

## Routing equations

RVIC separates preprocessing of the response to runoff from application of that response to a time series. Velocity sets a travel-time scale and diffusivity spreads the response; both affect the timing and shape of the outlet hydrograph. In physical [pp. 6–7](paper.md#pdf-page-06), the historical review found ambiguities in the spatial derivative/sign in Eq. 2 and in the order of integration in Eq. 5. The displayed forms cannot be treated as tested code. Check the implementation and the cited routing formulation before using either equation numerically.

## Parameter and table checks

The pan-Arctic RASM experiment selected a velocity of 0.6 m/s and diffusivity of 3,000 m²/s using normalized monthly flows. These are results for its domain, forcing and objective. The comparison includes a coupled control and a different offline routing configuration. Assessing normalized hydrograph shape answers a different question from measuring error in freshwater volume. [Methods and experiment design, pp. 7–8](paper.md#pdf-page-07).

The station results do not all favor the same configuration. Table 2 compares overlap after normalization, but calculates bias and RMSE on unadjusted flows. Read the RMSE heading as multiples of 100 m³/s and check negative bias signs in the publication; the historical text extraction corrupted several minus signs. See [physical p. 11, printed p. 1693, Table 2](paper.md#pdf-page-11) for station-specific results.

## Figure and table locations

| Object | PDF page / printed page | Reading purpose |
|---|---|---|
| Figure 1 | 3 / 1685 | Coupled component context |
| Figure 2 | 4 / 1686 | Domain and observation coverage |
| Figure 3 | 6 / 1688 | High-resolution versus remapped response functions |
| Figure 4 | 8 / 1690 | Parameter ensemble and normalized hydrographs |
| Figure 5 | 10 / 1692 | Time series and seasonal hydrographs |
| Figure 6 | 12 / 1694 | Multi-station performance comparison |
| Figure 7 | 13 / 1695 | Coastal freshwater data comparison |
| Figure 8 | 14 / 1696 | Ocean response time series |
| Figure 9 | 15 / 1697 | Spatial ocean/ice response |
| Table 1 | 8 / 1690 | Experiment definitions |
| Table 2 | 11 / 1693 | Numerical performance, signs and units |

In the historical review, all 19 pages were screened for layout and pages 6, 7, 8 and 11 were inspected at full size. This is not a claim that every sentence and every plotted number has been independently verified. The source card states the scientific reading scope.
