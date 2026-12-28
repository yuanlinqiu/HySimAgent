# HySimAgent documentation

[First run](setup/FIRST_RUN.md) · [BLUMENAU case study](../examples/blumenau/README.md) · [Web workbench](../frontend/README.md#launch) · [Coding agents](../.agents/prompts/README.md) · [CLI](orchestration/WORKBENCH.md)

## Start with a basin

**BLUMENAU, Brazil.** Check [data availability](../examples/blumenau/DATA.md), [run the 60-day simulation](../examples/blumenau/README.md#run-the-example) and [compare daily discharge](../examples/blumenau/VERIFICATION.md#check-the-results-of-your-run). To explore model performance without running a calibration, open the [historical analysis](../examples/blumenau/historical/README.md).

**Your own basin.** [Install the model environments](setup/bootstrap.md), [check local data coverage](setup/local-inputs.md) and [register the inputs](configuration/basins.md). Choose a station or an outlet and [review the upstream area](orchestration/WORKBENCH.md#requirements-spatial-review-and-final-configuration) before submitting. Set up a [model connection](configuration/harness.md) for chat.

## Modeling and analysis

| Task | Guides |
| --- | --- |
| Check a modeling request | [Workflow and limits](../MODELING.md) · [GRDC stations](../preprocessing/rvic_route_prep/GRDC.md) |
| Prepare a model domain | [Source selection](orchestration/INPUT_PREPARATION.md) · [Preprocessing order](../preprocessing/README.md) · [Routing](../preprocessing/rvic_route_prep/README.md) |
| Prepare inputs | [VIC parameters and snow bands](../preprocessing/vic_parameter_prep/README.md) · [Meteorology](../preprocessing/met_forcing_prep/README.md) |
| Run a model | [Task configuration](orchestration/README.md) · [Single-station calibration](calibration/README.md) |
| Interpret results | [Discharge and performance metrics](results-analysis.md) · [Diagnostic evidence](diagnostics/EVIDENCE.md) · [Hydrological analysis](../.agents/prompts/expert-knowledge.md) |
| Resume or audit a run | [Status and recovery](orchestration/WORKBENCH.md#independent-execution-retrieval-and-recovery) · [Evidence for an agent](../.agents/skills/hydrological-knowledge/deployment-context.md) |

## Software reference

- **Execution** · [Shared backend](../backend/), [input preparation](../scripts/orchestration/prepare_inputs.py), [task runner](../scripts/orchestration/run_task.py) and [calibration runner](../scripts/calibration/run_calibration.py).
- **Models** · [MetSim](../src/metsim/README.md), [VIC Image build](setup/bootstrap.md#3-vic-image-and-fonts) and [RVIC](../src/rvic/README.md).
- **Workbench** · [Technical reference](../frontend/REFERENCE.md), [agent integration](orchestration/HARNESS.md) and [regression tests](../tests/README.md).

## File organization

Keep portable templates in [config](../config/). Set [local storage paths](configuration/basins.md#local-storage-registration) and [diagnostic directories](diagnostics/EVIDENCE.md#registered-evidence-directories) on each host. Use the files identified by the run ID when reporting results. Generated output under `result/` is untracked.

For contributors, [repository conventions](../AGENTS.md) cover guide placement, the documentation allowlist and private working files.
