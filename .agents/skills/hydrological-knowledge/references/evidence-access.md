# Accessing existing evidence

The project provides a catalog entry outside the skill. It may be a JSON index, a documented tool, or a project CLI exposing the same records. Resolve it from project instructions or supplied context; never guess a latest directory.

1. Bind the intended Run, basin/outlet, period and purpose. The current saved draft, an earlier run and a fitted candidate are distinct identities.
2. Find the owning module and registered artifact. Look for parameters/domain, source mappings and transformations, meteorology/forcing, runtime configuration, VIC states/fluxes, routing/outlet weights, observations, calibration selections and cleanup records only as needed.
3. Check availability and read metadata. A listed but missing path is not readable evidence. A file that changed after registration requires a new version or explicit inconsistency report. Do not present the directory entry itself as having inspected numerical values.
4. Read or calculate with the available Harness tools. A local Harness with filesystem/Python access can do this directly; a restricted webpage Harness can use shared scientific tools. The task manager is not the only path to the data.
5. Preserve input Run/file identities, units and their source, mask/selection/weighting, time and area support, calculation expression or method, and derived output location. Store derived results outside source products. Do not launch preceding modules to recreate evidence.

Different projects may expose different tool names. Discover the provided capabilities rather than assuming a shell, NetCDF library or API exists. A bounded array calculator can support summaries and diagnostics without arbitrary Python execution; explain any unsupported operation honestly.

Use a provided file index or documented links to discover source files. After a path or operation fails, distinguish an invalid argument or missing file from a denied capability. Correct the former using tool metadata or an available index; do not keep guessing alternate paths after the same access boundary is clear. An index lists candidates, not their contents. If the required implementation cannot be inspected, use accessible versioned references for what they establish and leave the implementation-specific claim open. Inspect dimensions before combining arrays; use explicit layer/coordinate selections when the calculator does not support broadcasting.

## Conditions that matter scientifically

- Count active cells using the parameter/domain mask agreement; exclude fill values and retain layers. A rectangular file extent is not the active domain. State whether a spatial statistic is weighted.
- Distinguish file attributes from units inferred from versioned model documentation. A missing units attribute is a metadata gap, not a license to infer from magnitude alone.
- Distinguish time labels from represented bounds, rates from interval sums, and mean states from end-of-interval states. Report incomplete groups. Do not silently shift dates, align unlike coordinates or sum means as totals.
- Match parent-domain land-surface quantities to the contributing area of a station outlet before water-budget comparisons. A routing-grid center is not the outlet's geographic identity. Do not apply contribution weights twice.
- An absent observation series prevents observed-skill metrics; a station number is not a time series. Missing canopy/surface/routing storage and inadequate temporal output may prevent full balance closure even when partial budgets are computable.
- A single initial soil-water value or a short meteorological prehistory does not establish VIC spin-up adequacy. Volumetric moisture is not saturation: for a compatible layer, saturation also requires porosity and the relevant liquid/ice convention.
- A fixed value of infilt across cells still represents within-cell infiltration-capacity variability. Literature sensitivity rankings and annual precipitation alone do not establish local parameter importance or baseflow fraction.

These are interpretation conditions, not a new model-acceptance checklist. State only the limitations relevant to the question.
