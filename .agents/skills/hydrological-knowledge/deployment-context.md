# Project integration contract

This portable file contains no current project configuration or data paths. Installing the skill does not install an LLM, Harness, numerical model or task service.

## Owner mapping

The project declares its diagnostic-catalog entry in its own instructions/configuration/context. It maintains Run identities, module ownership, artifact locations, availability and provenance. The Harness reads those artifacts through its actual tools or a shared CLI. An optional webpage backend manages independent tasks, cancellation, status, source records and reports; it is not required for a command-line Harness to use the knowledge or catalog.

The project may map preparation, recovery, calibration and evaluation to existing owners. Missing owners do not require a formal hand-off or stop a useful interpretation. State the outstanding evidence and any recommended action; do not claim an action was executed.

## Evidence entry

Consult [evidence-access.md](references/evidence-access.md). The skill does not choose a global directory name, assume a particular backend, or carry deployment paths. If no entry is supplied, inspect the project's documented configuration or ask for the missing entry. Do not scan unrelated basins or global raw archives.

Recommendations and diagnostic calculations use existing evidence. Model execution and changes require the owning workflow and appropriate user authorization. The independent diagnostic role never reruns preceding stages to fill gaps.

Where the host provides Run-configuration receipts, inspect the exact Run, component and recorded file identity to establish whether forcing was generated or reused and which model options were executed. For calibration, use the accepted best rerun. Older Runs without a receipt remain unknown. Use aligned cell-level fields for derived quantities when the available tools permit; identify any inaccessible input. Project-specific tool names and paths belong in the host integration documentation.

## Installation provenance

The installed project skill identifies itself as `hydrological-knowledge-v1-public-rc2`. To verify a checkout, first match the SHA-256 of the [installed file manifest](references/provenance/manifest.json) to `installed_manifest_sha256` in [installation.json](installation.json). Then check the listed paths and hashes against the files in the skill directory. The manifest and installation record are excluded from the payload count. The Git commit identifies the version of both metadata files.

The installation record also identifies the original `vic-expert-knowledge` archive, release `20261116-r1`. Its source manifest path, checksum and file count describe that archived package. The seven integration records track guides adapted when the skill was brought into the project. For the complete installed contents, use the installed file manifest. To find which original sources are available alongside the skill and how edited reading aids may be used, consult the [source rights and access notes](references/provenance/SOURCE_RIGHTS.md).
