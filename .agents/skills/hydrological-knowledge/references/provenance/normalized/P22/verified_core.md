# P22: verified core and conversion limits

- Review date: 2026-11-04.
- The published work can be located from the source record below. These notes describe an earlier reading of the original.
- Review applies only to the scope below; it is not exhaustive scientific verification.

## Visually checked scope

Equations 3, 4, 9, 10 and 12-14; ratios, signs and squared terms.

- [Source locator for physical PDF page 2](../../index.md#p22)
- [Source locator for physical PDF page 4](../../index.md#p22)

## Checked interpretation and unresolved content

For nondegenerate paired observations o and simulations s, the checked decomposition is:

```text
alpha = std(s) / std(o)
beta_n = (mean(s) - mean(o)) / std(o)
NSE = 2 * alpha * r - alpha**2 - beta_n**2

beta = mean(s) / mean(o)
KGE_2009 = 1 - sqrt((r - 1)**2 + (alpha - 1)**2 + (beta - 1)**2)
```

The normalized bias beta_n in the NSE decomposition is different from the mean ratio beta in KGE. Equations (3), (4), (9), (10) and (12)-(14) were visually checked on physical pages 2 and 4. The expression above is an explanatory transcription, not an executed validator. Missing pairs, zero observed variance/mean and constant simulation require explicit handling in the eventual implementation. Do not substitute the coefficient-of-variation KGE variant without its own primary evidence.

## Reading boundary

Equations used here were visually checked and recorded in verified_core.md. Degenerate or missing-value inputs require declared evaluation conventions; the paper alone does not determine software handling.

Other formulas, tables, figures and peripheral passages remain outside this targeted visual review. Do not promote them to exact numerical rules without checking the original page and applicability.

[Source record and original-page locators](paper.md) · [Page map](../../index.md#p22)


## T3 source-page verification (2026-11-11)

- Latest verification date: **2026-11-11**.
- Original PDF SHA-256: `ea852d91877a635c60471ff71490672bb29b6a9c8408908c2113cb89ebb06272`. Original bytes were not edited.
- The historical review used the original publication. [Original-page locators](paper.md) for that review: 1, 2, 3, 4. This is not a claim of a new complete full-text review.
- Original-page visual checks this pass: [p1](../../index.md#p22), [p2](../../index.md#p22), [p3](../../index.md#p22), [p4](../../index.md#p22) (4 unique physical pages).
- Checked objects: Eqs.1-14; Figures1-2; mean-flow baseline and seasonal limitation.
- Source equation inventory: 14 numbered equations + 0 selected unnumbered/table expressions = 14 equation objects. Lettered branches count as one source equation. Inferences and O23 comparison expressions are not added to the paper count.
- The [source card](../../extracts/source_cards/P22.md) explains the scientific interpretation and limits of the comparison with VIC 5.1.0. Consult the publication for the original table or equation.
- Source issues/conditions carried: [X75](../../extracts/cross_source_evidence_20261104.md#x75).
- Reading level remains `prior_targeted_core`; `equations_checked: true` is scoped to this dated supplement.
- Earlier statements that no formula/table had been approved describe the earlier review only. The later review covered the specific objects listed here. Exact values must be checked in the publication. Unresolved differences are recorded above.
- No source was repaired. No current module Skill/code, model run, external data product or publisher erratum was inspected. Unlisted equations and numerical plot points remain outside this certification.
