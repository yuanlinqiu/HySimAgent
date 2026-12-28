# Local Harness configuration

Standalone conversations, web chat and expert diagnostics use the project's Harness configuration. A numerical CLI run can proceed without a model connection. Complete the [first-run checks](../setup/FIRST_RUN.md) for the scientific environment.

## Connect from the workbench

Open **Settings → Connections** in the workbench header. Enter the API base URL, the provider key and one model ID per line. Enter the model names exactly as the provider lists them. **Test connection** uses the first model to check which API protocols the endpoint accepts. The test can send up to three short requests. Other listed models must also be available to your account. Save the connection to make it available to new conversations.

In a basin conversation, choose a CLI and a model from the two selectors at the top of the chat panel. The workbench matches installed CLIs to the protocols available on the current connection. Use **Refresh list** after installing a CLI or changing the configuration.

Each deployment has one active API connection in Settings. Use a personal deployment for a personal key. Editing the connection changes the choices for new conversations. Existing conversations retain the connection they used. File-based deployments can continue to use the shared TOML and launcher profiles below.

## Configure through files

| Public template under `config/harness/` -> private file in the same directory | Required values |
| --- | --- |
| [launcher.example.json](../../config/harness/launcher.example.json) -> `launcher.local.json` | Set `output_root` to an absolute writable path outside the checkout for chat/diagnostic receipts and logs. In `profiles.local`, specify the adapter, absolute executable path and protocol. `local` is an example profile name; `default_profile` must reference a registered name. |
| [shared.example.toml](../../config/harness/shared.example.toml) -> `shared.local.toml` | Use the provider's API base URL and exact model ID. `api_key_env` names the environment variable containing the key, for example `VIC_MODEL_API_KEY`. Set it in your credential environment and make it available to the launcher process. |

Inspect existing local files before copying templates. Create or fill missing values only within the user's authorization, preserving existing settings. This directory ignores `*.local.json` and `*.local.toml`. Pass credentials through the environment; prompts, examples, command arguments and logs should use variable names, not secret values. An explicit `api_key_env` selects that variable.

## Obtain the selected Harness

The repository contains adapters, not the four external CLI distributions. Install only the Harness needed for the chosen interaction; a numerical CLI run does not require an LLM or all four Harnesses.

| Harness | Official source or installation documentation | Compatibility evidence |
| --- | --- | --- |
| Codex | [Source and installation](https://github.com/openai/codex) | The app-server integration has been used with `0.164.0-alpha.11.1`. The complete `0.167.0` distribution also passed bridge tests with a local mock provider. Verify other versions before use. |
| Claude Code | [Official installation](https://code.claude.com/docs/en/setup) | Confirm the installed version against this adapter; this is an installation link, not a claim that the complete product source is bundled or open. |
| OpenCode | [Official documentation](https://opencode.ai/docs/) | Register the actual version and verify the adapter protocol; current upstream versions are not automatically validated here. |
| DeepSeek Harness | [Official source](https://github.com/deepseek-ai/deepseek-harness) | Register and verify the actual `dsh` version. |

Keep the selected executable/version and provider/model identifiers in deployment records. Follow each provider's installation terms; do not execute a downloaded installer merely because an example links it.

## Tested Codex package installation

The following Linux x86-64 recipe uses the complete official `@openai/codex@0.167.0` package. The tested Node.js and npm versions are 22.23.5 and 10.9.9. Choose an absolute directory outside the checkout.

```bash
HARNESS_PREFIX=/absolute/path/to/tools/codex-0.167.0
npm install --prefix "$HARNESS_PREFIX" --registry=https://registry.npmjs.org/ \
  --no-audit --no-fund @openai/codex@0.167.0
"$HARNESS_PREFIX/node_modules/.bin/codex" --version
```

Keep `package-lock.json` and the complete installed package tree. For this Linux x86-64 distribution, the native executable to register in the launcher is:

```text
<absolute HARNESS_PREFIX>/node_modules/@openai/codex-linux-x64/vendor/x86_64-unknown-linux-musl/bin/codex
```

Resolve the installed path on the actual platform rather than copying this architecture-specific example blindly. Keep the adjacent `codex-package.json`, `codex-path/` and `codex-resources/`, as well as both files in `bin/`. The tested tree includes bundled `rg`, `bwrap` and additional runtime resources. Copying only `vendor/.../bin/codex` is not a complete package installation.

Bridge checks with a local mock Responses provider covered streaming, thread recovery, model tools and read-only sandbox boundaries. For a live service, verify the provider URL, model and credentials for your own installation.

If the launcher reports `bwrap: execvp codex-linux-sandbox: No such file or directory`, check the installation layout and host sandbox environment. This error can occur with the complete vendor tree. The official package has no standalone file named `codex-linux-sandbox`, so that filename alone does not identify an incomplete installation. Keep the configured sandbox policy in place while troubleshooting.

## Adapters, models and protocols

These combinations are accepted by the current project code. Choose an executable installed on the numerical host and confirm the model ID and protocol with the service provider.

| `harness` | Program for `executable` | Supported `protocol` values |
| --- | --- | --- |
| `codex` | Standalone Codex CLI; absolute path required | `responses` |
| `claude` | Claude Code `claude` | `anthropic` |
| `opencode` | `opencode` | `responses`, `anthropic`, `chat_completions` |
| `deepseek` | Official DeepSeek Harness `dsh` | `responses`, `anthropic`, `chat_completions` |

Relative `config_file` paths resolve from the launcher file's directory. Profiles may share a TOML file. `model = ["first-id", "second-id"]` registers several actual models from one service: the first is the base profile; `profiles` lists the IDs of additional selections. Services may use separate TOMLs. Alternatively set `model`, `base_url` and `api_key_env` directly in a profile and omit `config_file`. Claude removes a trailing `/v1` from a base URL inherited from shared TOML; a URL explicitly set in the profile is preserved.

Chat tools and expert diagnostics default to this checkout's `.venv/route-prep/bin/python`; launcher-level `python` can specify another verified absolute path. Numerical stages use the independent Conda environments in scientific configuration. `harness_timeout_seconds` and `max_log_mb` bound calls and logs. Codex options may be in shared TOML or profile `options`; shared options apply only to the first model of the base profile.

Accepted optional Codex keys are `model_reasoning_effort`, `model_context_window`, `model_auto_compact_token_limit`, `model_reasoning_summary`, `model_supports_reasoning_summaries` and `model_verbosity`. Configure only options supported by the selected model and service.

## Read-only registration check

From the repository root:

```bash
.venv/route-prep/bin/python -B -m backend profiles
```

Check `default_profile`, the selected `profiles[].id` and its `available` value. For overall `blocked`, inspect launcher existence, JSON validity, absolute output path and profile names. For `available=false`, check the adapter/protocol, executable permissions, service URL, model ID and key variable, then repeat the same command. This reads local registration without sending an API request. A missing adapter/protocol combination cannot run through this launcher.

## Existing deployments

The web workbench and standalone host can share one launcher. Sessions without an override use `default_profile`. Standalone conversations may select `--profile` when connecting. After a model-catalog change, refresh the web list and reconnect. Existing custom TOML paths remain usable through `config_file`.

A deployment explicitly referencing `codex.local.toml` can keep that reference. To rename it, update both launcher `config_file` and processes using the old name. The legacy private-TOML credential path remains readable; restrict such files to mode `600` on POSIX-capable filesystems.
