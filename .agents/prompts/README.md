# Using HySimAgent with a coding agent

Open the repository in an agent with terminal access. Paste the [setup request](quickstart.md) to check the installation, or start with the [BLUMENAU case study](../../examples/blumenau/README.md#run-the-example).

## Choose a task

| Goal | Example requests | Skill |
| --- | --- | --- |
| Model a basin | [Start a request](modeling-request.md) · [Prepare inputs](prepare-basin.md) · [Simulate](run-basin.md) | [basin-modeling](../skills/basin-modeling/SKILL.md) |
| Calibrate a station | [Check GRDC coverage](check-grdc.md) · [Calibrate](calibrate-basin.md) | [Station and observation checks](../skills/basin-modeling/references/calibration.md) |
| Inspect an existing run | [Recover a run](recover-run.md) · [Share evidence](handoff.md) | [model-run-diagnostics](../skills/model-run-diagnostics/SKILL.md) |
| Interpret results | [Ask a hydrological question](expert-knowledge.md) · [Analyze BLUMENAU](../../examples/blumenau/prompts/analysis.md) | [hydrological-knowledge](../skills/hydrological-knowledge/SKILL.md) |

Use the Skill name or ask the agent to read its linked file. Replace placeholders with your station ID or coordinates, dates, local paths and any run budget. Keep credentials and large datasets outside the repository.

For a new basin, [review the reach and outlet](../../docs/orchestration/WORKBENCH.md#requirements-spatial-review-and-final-configuration) before authorizing execution. Keep the confirmed settings, run ID and result paths. For an existing run, give the agent that ID so it can inspect the recorded evidence.
