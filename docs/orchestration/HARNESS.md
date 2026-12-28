# Harness models and chat sessions

Web chat, standalone conversations and expert diagnostics use [local Harness configuration](../configuration/harness.md). Managed simulation/calibration starts from [basin-modeling](../../.agents/skills/basin-modeling/SKILL.md).

## Standalone conversations

Run from the repository root. List registered models, then substitute an authorized profile for `CHAT_PROFILE_ID`. Listing models/sessions reads local records only; sending a message calls the selected model.

```bash
.venv/route-prep/bin/python -B -m backend profiles
.venv/route-prep/bin/python -B -m backend sessions
.venv/route-prep/bin/python -B -m backend chat --profile CHAT_PROFILE_ID
.venv/route-prep/bin/python -B -m backend chat --session SESSION_ID
```

For scripts, add `--message 'Explain the project modeling workflow' --json`; the final JSONL `result` includes the full reply and session ID. Ordinary sessions support interactive continuation. Historical task-bound sessions appear as `task_bound: true`; `chat --session SESSION_ID` only reads their messages with status `archived`. Read old staged-task contracts, receipts and logs under their original versions.

Global `--config`, `--shared-config` and `--runtime` precede the subcommand. Standalone conversations default to `backend/.cache/assistant/` on storage supporting POSIX permissions. Native configuration and write locks are isolated by session ID.

A Python client uses the same service. Close the connection with a context manager and consume events during execution:

```python
from backend.service import Assistant

with Assistant() as assistant:
    print(assistant.id)  # Continue later with Assistant(session_id=...).
    assistant.connect(profile="CHAT_PROFILE_ID")  # Use the authorized profile.
    assistant.send("Explain the project modeling workflow")
    cursor = 0
    while assistant.snapshot()["status"] == "running":
        for event in assistant.wait_events(cursor, timeout=1):
            cursor = event["id"]
    print(assistant.snapshot()["messages"])
```

## Web chat

1. Set the shared URL, key-variable name and `model` list in `config/harness/shared.local.toml`; the first model is the default. Register each Harness once in `launcher.local.json` `profiles`, referencing that TOML. Set `default_profile`; add future models to the TOML list.
2. Run `bash frontend/launch.sh` and open `http://localhost:8876`. Do not launch another instance if the service is already running.
3. Select an existing basin-extraction record, open chat, choose the Harness/Model and reconnect. The title shows the connected Harness; hover for the model name. Refresh the list after changing configuration.

The backend saves the selection for each delineation across page reloads and service restarts. A record follows `default_profile` until you make a selection. Selecting the current default by name saves that specific profile. Refreshing the list leaves the selection unchanged. An ongoing reply keeps its original Harness until completion. Invalid configurations produce an error.

Switching preserves messages and associated model Runs and passes recent dialogue to the new Harness. Non-Codex CLIs start a separate native process per turn and continue from up to the latest 64,000 characters; complete local records remain saved.

The parent service binds fixed web tools to the current extraction record and configuration version. Claude, OpenCode and DeepSeek access these tools and restricted `project_read_file` through private MCP, without arbitrary shell, file modification or arbitrary HTTP forwarding. Codex retains app-server integration and its read-only command sandbox. Stopping a reply terminates only that turn's Harness; submitted numerical tasks continue independently.

Saved basin configurations, simulations and status belong to their extraction records. New web sessions use `frontend/.cache/chat/chat-runtime/`. Redacted non-Codex events/receipts are under configured `output_root` at `chat/<record>/<turn>/`; shared caches use `chat-cache/`.

| Local interface | Purpose |
| --- | --- |
| `GET /api/harnesses` | Registered models, default selection and local availability |
| `POST /api/chat/connect` | Connect an extraction record using `job_id` and optional `profile` |

A registered `profile` saves that record's selection; `null` restores `default_profile`; omission keeps the current selection. Requests do not accept separate model IDs or keys that could bypass registration. Switching during connection/reply is rejected. Unknown/unavailable profiles do not overwrite the previous selection.
