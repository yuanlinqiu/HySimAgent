# Third-party software notices

This inventory identifies third-party software included in, adapted by, or required by the candidate repository. Each component retains its own license and copyright notices. HySimAgent-authored code, documentation and Skills use [GPL-3.0-only](LICENSE), as selected by the project author. This inventory does not relicense third-party components or grant rights beyond their applicable terms.

## Bundled and adapted components

| Component | Location and version | License and attribution | Source and local changes |
| --- | --- | --- | --- |
| RVIC | `src/rvic/`; model version `1.1.1-x`, package version `1.1.1+x` | GNU GPL v3.0; UW-Hydro/RVIC and its contributors. Full text: [src/rvic/LICENSE.txt](src/rvic/LICENSE.txt). | [Official project](https://github.com/UW-Hydro/RVIC); [official rvic.1.1.1 reference](https://github.com/UW-Hydro/RVIC/tree/rvic.1.1.1). This is a locally modified copy. The exact original vendor commit has not been established; the official tag is a version reference, not a claimed import baseline. See [local RVIC provenance and modifications](src/rvic/README.md). |
| MetSim | `src/metsim/`; model version `2.4.4-x`, package version `2.4.4+x` | GPL-3.0-or-later. Copyright 2017, Computational Hydrology Group, Department of Civil and Environmental Engineering, University of Washington; retain the individual source notices. Full text: [src/metsim/LICENSE](src/metsim/LICENSE). | [Official project](https://github.com/UW-Hydro/MetSim); upstream 2.4.4, commit `a4b4c52ce310c80dfd4d5f37c98e1fdbb9e4a676`. [Recorded provenance](src/metsim/UPSTREAM.json) and [maintained changes](src/metsim/README.md) describe this modified copy. |
| SPOTPY-derived calibration code | `scripts/calibration/optimizer.py` and `scripts/calibration/parallel_sceua.py`; adaptation references SPOTPY 1.6.7 | MIT; the preserved notice names Copyright 2015 Tobias Houska. The adapted-code comments also credit Stijn Van Hoey. Full text: [scripts/calibration/LICENSE.spotpy](scripts/calibration/LICENSE.spotpy). | [Official project](https://github.com/thouska/spotpy). Local constrained and parallel SCE-UA handling reuses the documented SPOTPY selection/evolution behavior; keep its attribution with these files. The installed dependency version is governed by the environment specification. |
| Leaflet | `frontend/public/vendor/`; 1.9.4 | BSD 2-Clause. Copyright 2010–2023 Volodymyr Agafonkin and 2010–2011 CloudMade. Full text: [frontend/public/vendor/LICENSE.txt](frontend/public/vendor/LICENSE.txt). | [Official project](https://github.com/Leaflet/Leaflet/tree/v1.9.4). Preserve the license and existing asset notices. |

The root Python packaging configuration builds the modified **RVIC** component. Its license metadata applies to that distribution; it is not a license declaration for all HySimAgent code, documentation, Skills or data. MetSim has separate package metadata and its own license.

## External model dependency

VIC Image is obtained separately, rather than bundled as C source or a portable executable. The deployment reference is [VIC 5.1.0](https://github.com/UW-Hydro/VIC/releases/tag/5.1.0), commit `14a371a8dbee7ea834152f8ac65e2d6d54a9c30a`. The [LICENSE.txt at that exact commit](https://raw.githubusercontent.com/UW-Hydro/VIC/14a371a8dbee7ea834152f8ac65e2d6d54a9c30a/LICENSE.txt) is MIT, Copyright 2021 VIC Developers. Do not apply an older VIC version's GPL designation to this release. Any redistributed VIC copy must retain its applicable copyright and license text. Follow the [source-build instructions](docs/setup/bootstrap.md#3-vic-image-and-fonts).

The environment specifications name other independently installed libraries and tools. They retain their respective licenses; this file is an inventory of the bundled/adapted components above and the separately obtained VIC model, not a complete dependency bill of materials. Do not replace the maintained RVIC or MetSim with an upstream package merely to resolve a notice or installation issue.

## Workflow figure

The [HySimAgent workflow diagram](docs/assets/hysimagent-workflow.png) uses the DeepSeek, OpenAI and Gemini icons from [Lobe Icons 1.107.0](https://www.npmjs.com/package/@lobehub/icons-static-svg/v/1.107.0), copyright © 2023 LobeHub ([MIT license](docs/assets/LICENSE-LobeHub.txt)).

The harness icons come from [Claude Code for VS Code](https://marketplace.visualstudio.com/items?itemName=anthropic.claude-code) (2.1.327, Clawd), [OpenCode](https://opencode.ai/brand#logo) and [DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness/blob/841f76d3c51966375ebed9b25512ebce4ac02079/apps/desktop/resources/icon-windows.svg). These marks identify example configurations and belong to their respective owners.

## Data and reference material

For BLUMENAU, see the [dataset credits and terms](examples/blumenau/DATA.md#source-attribution-and-component-terms) and retain the archive's `ATTRIBUTION.md` and `LICENSES/`. Review the [weather redistribution terms](examples/blumenau/DATA.md#weather-data-redistribution) and [MERIT-Basins notices](examples/blumenau/DATA.md#merit-basins-notices) before sharing the archive.

Software licenses do not authorize redistribution of model inputs, observations, maps, paper reading copies or other reference material. MERIT products, VICGlobal, MSWEP, MSWX and GRDC have separate access and redistribution conditions. Case archives require their own per-source provenance, attribution, license texts and permitted-use notices. In particular, this software notice does not authorize distribution of GRDC daily observations or imply that an entire Case archive has been cleared for public release.

The hydrological knowledge references have a separate [source-rights and availability record](.agents/skills/hydrological-knowledge/references/provenance/SOURCE_RIGHTS.md). Access records retain source identifiers and page anchors but do not contain or verify the omitted original text. Follow that record for attribution, retained open-license copies and unresolved source-specific conditions.

Notice prepared on 2026-12-09. Data references updated on 2026-12-28. Existing third-party license texts and source copyright notices remain authoritative.
