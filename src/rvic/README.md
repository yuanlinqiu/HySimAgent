# Project-maintained RVIC

This directory contains a locally modified RVIC streamflow-routing package. The displayed model version is `1.1.1-x`; the root Python distribution uses the PEP 440 version `1.1.1+x`. Install this checkout using the project's environment instructions. Replacing it with an upstream wheel can change behavior.

## Upstream attribution and license

- Upstream project: [UW-Hydro/RVIC](https://github.com/UW-Hydro/RVIC), maintained by the upstream project and its contributors.
- Official version reference: [rvic.1.1.1](https://github.com/UW-Hydro/RVIC/tree/rvic.1.1.1). Its README declares GNU GPL v3.0. The accompanying [LICENSE.txt](LICENSE.txt) is the unmodified text retrieved from that fixed tag.
- The exact upstream commit originally copied into this project is **unknown**. The official tag currently resolves to `afde3841d9b8de243c88a9e539cb3bf13b0fe313`, but that does not establish the vendor baseline. No byte-for-byte equivalence to the tag is claimed.
- Preserve upstream attribution, license and notices with redistributed copies. The GPL applies to this component and its covered modifications; the root RVIC package metadata does not choose a license for the entire HySimAgent repository.

## Local maintenance record

This is a modified copy, not an unmodified upstream release. The following are verified features or project-history entries, rather than a complete diff against an unverified upstream baseline.

| Project record | Scope of the maintained copy |
| --- | --- |
| Package metadata | Declares the local `1.1.1+x` package and NumPy 2.x compatibility requirements. |
| `112aa74b`, 2026-10-21 | The current `core/convolution_wrapper.py` locates the project's compiled C convolution extension through its import specification and loads the ctypes interface. |
| `b889ea67`, 2026-10-29 | `core/read_vic.py` reads recorded native VIC NetCDF flux lists directly. `convolution.py` selects this reader, while `core/read_forcing.py` handles declared liquid-flux units and float64 arrays. Current restart handling is covered by project regressions. |
| Release preparation, 2026-12-09 | Plot titles and axis labels were converted to English. `core/plot_style.py` supports the bundled DejaVu Sans fallback when no suitable configured/installed font is found, while retaining the former `setup_chinese_font` helper alias. Scientific calculations were not changed by that presentation edit. License and source notices were restored/documented for the candidate release. |

The dated commits are records in this project's history. They are not statements of original upstream authorship, first modification dates for every line, or proof of the initial vendor commit. Consult the actual project diff and tests when assessing individual changes.

`clib/rvic_convolution.c` is built by the root package's `setup.py` and `scripts/rvic/compile_cext.sh`. The maintained source includes the Python wrapper and C source needed to rebuild it; do not distribute only a machine-specific shared object without the applicable source and notices.

## Verification and packaging

The root `pyproject.toml` builds this RVIC package. RVIC's [LICENSE.txt](LICENSE.txt) and this provenance notice must accompany its source and wheel distributions. MetSim is packaged separately under `src/metsim/`; its license must remain with that component even when the repository source archive also includes it.

Relevant project regressions include `tests/models/test_model_sources.py`, `tests/models/test_rvic_vic_input.py` and `tests/models/test_rvic_restart.py`. Running them verifies their documented behavior, not an unknown upstream-baseline equivalence or hydrological accuracy. Environment setup is described in [the deployment guide](../../docs/setup/bootstrap.md).

See [the repository third-party inventory](../../THIRD_PARTY_NOTICES.md) for MetSim, SPOTPY, Leaflet and separately obtained VIC. Data and observation redistribution are governed separately.
