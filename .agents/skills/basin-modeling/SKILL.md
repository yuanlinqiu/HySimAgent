---
name: basin-modeling
description: Turn a natural-language request for a VIC simulation or calibration into a shared configuration, review basin and outlet, submit an explicitly authorized engineering trial or calibration from a native Harness, and deliver the verified terminal result.
---

# Basin modeling and calibration

Use `backend.run_cli` as described in the [shared backend guide](../../../docs/orchestration/WORKBENCH.md).
Check `capabilities` for local data, supported operations and the default calibration plan. Record missing requirements for the operator to resolve.
When the user requests a new execution, deliver against that request's plan and submission receipt, even if a historical Run has the same basin and configuration. When the user asks for old results or explicitly accepts reuse, read and derive results from that Run. After an interruption of the same execution request, check its existing submission receipt and Run first.

1. Write the scope, routing outlet, task name, purpose and dates already specified by the user into the input JSON. Always set `space.extraction_mode` to `merit`, then call `draft`.
   For unspecified settings, use project-defined defaults that apply to the current task, and state the actual values in the configuration summary.
   Confirm missing required fields and conflicts with the user. Write proposed values into the configuration only after the user explicitly adopts them.
   A custom reference area may explicitly be left blank.

   The native `draft` tool wraps its arguments in `values`. The following fictional reach trial assumes that the user has specified the reach and dates. In an actual call, populate the fields from the current request and verified records.

   ```json
   {
     "values": {
       "task_name": "Example short reach trial",
       "purpose": "engineering",
       "space": {"extraction_mode": "merit", "outlet_mode": "reach", "comid": 1234567},
       "period": {"start": "2005-06-01", "end": "2005-06-07"}
     }
   }
   ```

   When calling the Python CLI with `draft --input` directly, the file contains only the object inside `values`. For a GRDC station, use `space.outlet_mode="point"`, a string `space.grdc_station_id` and `space.name`; the registered catalog resolves coordinates and reference area.
   If information is incomplete, save the known fields first, for example `{"values":{"task_name":"Example short reach trial"}}`, then check the receipt's `missing` fields. For a revision, include the still-valid fields from the previous version together with the changes: each revision is a complete snapshot. Empty `values` neither saves nor creates a revision.
2. After calling `candidates`, call `prepare` with the recommendation first; pass `--candidate-id` only when the user explicitly selects a reach.
   `auto_pass` means spatial checks passed and configuration confirmation can proceed. For `needs_merit_review`, show the candidates and maps, ask the user to select a MERIT reach, then run `prepare` again.
   For `outlet_review_required` or `needs_recheck`, explain the failure evidence, ask the user to check the information or select another reach, and repeat verification.
3. Show the draft revision, spatial review map link, COMID, outlet coordinates and snapping settings. Prefer the CLI's structured summary.
   Call `confirm` after obtaining explicit confirmation of this configuration. If the initial request explicitly authorized submission and the actual configuration fully matches its scope, cite the actual authorization in that request; `auto_pass` requires no extra authorization to select the point. If the spatial state is still `needs_confirmation`, use `--spatial-authorization` to record the user's confirmation of the selected reach and outlet.
   When the draft, evidence or source information changes, show the differences and create a new revision. Reference the relevant authorization for the wall-clock budget. After the user agrees to execution, call `plan` and `submit`.
4. Save the Run ID. The independent execution host handles computation and waiting; call `status` and `result` on a terminal-state notification or user inquiry.
   In the terminal reply, provide the full absolute paths to formal products as required by the [result delivery guidance](references/result-delivery.md). After delivering results to the user, `delivery` can record the receipt.

When asked to check GRDC suitability, bind user-provided observations or perform calibration, first read [single-station calibration and acceptance](references/calibration.md), then check the periods, observations, resources and final rerun receipts as specified there.
Use the calibration parameters and bounds in `capabilities` by default. Save `parameter_overrides` only after an explicit request to change parameters.
For status checks, supplementary diagnosis or recovery only, use [model-run-diagnostics](../model-run-diagnostics/SKILL.md).
