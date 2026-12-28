# Hand off a session or machine

```text
Use $model-run-diagnostics, or read .agents/skills/model-run-diagnostics/SKILL.md directly.
Prepare a self-contained handoff for another session or a fresh machine using
current repository files and exact runtime evidence.

Checkout: {absolute path}
Scope: {machine setup | exact task/run path}
Destination: {new ignored local report path or data-disk path}
Receiving platform, if known: {platform | unknown}

Include the following verified facts, marking unavailable items explicitly:
- Repository revision, dirty files relevant to the task and entrypoint.
- Intended basin/station, dates, purpose, forcing mode, execution mode and limits.
- Each required Conda prefix/specification, package inventory and import source;
  VIC binary/version, native extension, GIS setup and plotting font.
- Shared source roots, source versions and regional VICGlobal pair; distinguish
  registered inputs from missing data and avoid copying complete originals.
- Exact local request/registry/INI paths and how their relative paths resolve.
- Task directory, current effective state, active executor/job if any, exact
  attempts, manifests, logs and outputs; distinguish configured/validated/executed.
- Root causes, unresolved questions and the next exact command with prerequisites.
- Items not evaluated, including hydrological accuracy and spin-up sufficiency.

For a new machine, give a path-remapping list and environment recreation steps;
do not copy Conda prefixes or assume old absolute paths remain valid. Moving
inputs/environments can invalidate resume fingerprints and may require a new run.
Keep private paths and detailed logs in the local handoff; exclude credentials.
Do not launch, resume, promote, publish or delete a run while preparing this report.
```
