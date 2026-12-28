# P24: verified core and conversion limits

- Review date: 2026-11-04.
- Complete page text is a search/reading aid, not a verified mathematical edition.
- Review applies only to the scope below; it is not exhaustive scientific verification.

## Visually checked scope

Original KGE and mean-flow benchmark derivation, equations 2-6.

- [Physical PDF page 2](../../index.md#p24)

## Checked interpretation and unresolved content

The checked mean-flow benchmark uses an explicit convention:

```text
simulation = mean(observations)
alpha = 0
beta = 1
r = 0  # convention used in the paper, not ordinary correlation of a constant series
KGE_mean = 1 - sqrt(2)  # approximately -0.4142
```

The correlation is mathematically undefined for a constant simulation. A finite benchmark therefore depends on stating this convention; the paper does not establish whether any particular evaluation software applies it. This does not imply a universal KGE acceptance threshold.

## Reading boundary

The mean-flow result uses a mathematical convention for otherwise undefined correlation. It does not imply that arbitrary evaluation software applies that convention or establish a universal acceptance cutoff.

Other formulas, tables, figures and peripheral passages remain outside this targeted visual review. Do not promote them to exact numerical rules without checking the original page and applicability.

[Complete reading copy](paper.md) · [Page map](../../index.md#p24)


## T3 source-page verification (2026-11-11)

- Latest verification date: **2026-11-11**.
- Original PDF SHA-256: `0c14bfa461740b8d56148b9818145a701d5f5aa899d547546ab36dea5aca2f6e`. Original bytes were not edited.
- Text located in [paper.md](paper.md); targeted body pages this pass: 1, 2, 3, 4, 5, 6, 7. This is not a claim of a new complete full-text review.
- Original-page visual checks this pass: [p1](../../index.md#p24), [p2](../../index.md#p24), [p3](../../index.md#p24), [p4](../../index.md#p24), [p7](../../index.md#p24) (5 unique physical pages).
- Checked objects: Eqs.1-6,A1; skill score; Figures1,A1; constant-predictor convention.
- Source equation inventory: 7 numbered equations + 1 selected unnumbered/table expressions = 8 equation objects. Lettered branches count as one source equation. Inferences and O23 comparison expressions are not added to the paper count.
- Complete transcriptions, units, definitions and semantic VIC5.1.0 correspondences are in the dated [source-card supplement](../../extracts/source_cards/P24.md). Historical values are not modern defaults.
- Source issues/conditions carried: No new issue ID; existing KGE constant-predictor condition X11 retained..
- Reading level remains `prior_targeted_core`; `equations_checked: true` is scoped to this dated supplement. For P47 this flag records completion of its requested table/figure review, not the existence of a transcribed equation.
- Earlier statements that no formula/table had been approved describe the earlier review only. This T3 record supersedes that restriction for the specifically listed source transcriptions, while preserving unresolved printed forms and all implementation limits.
- No source was repaired. No current module Skill/code, model run, external data product or publisher erratum was inspected. Unlisted equations and numerical plot points remain outside this certification.
