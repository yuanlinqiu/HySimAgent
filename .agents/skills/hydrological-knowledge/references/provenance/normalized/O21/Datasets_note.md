---
source_id: O21
language: en
commit: 14a371a8dbee7ea834152f8ac65e2d6d54a9c30a
raw_path: sources/official/VIC_5.1.0/docs/Datasets/Datasets.md
raw_sha256: d7e03bea2f6e80d65d5f8305a7a7902d67ab4805510feda3cd8c6acf88617a9a
status: reading_aid_review_scope_in_source_card
---

> Original wording retained. See the source card for conflicts, applicability and reviewed scope. Only raw lines 18–19 are retained: the parent dataset label and its dp failure note.

*   [**Global VIC Input Parameters at 0.5-Degree Resolution**](http://www.hydro.washington.edu/SurfaceWaterGroup/Data/vic_global_0.5deg.html)
    *   NOTE: There are some grid cells in this dataset for which total soil depth exceeds the thermal damping depth of 4 meters. This causes VIC 4.1.2 (and later) to crash on those cells. The solution is to either increase the thermal damping depth (dp in the soil parameter file) to be >= total soil depth (= sum of layer depths 1, 2, 3). We are working on fixing this. For most users, this will not be a problem in their basins.
