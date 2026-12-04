---
name: fast-agent
description: Use when a task needs a lightweight, scriptable agent loop around a chat model (fast-agent, fast-agent-mcp) - several turns, Python function tools or MCP servers, a second model to review or critique, an OpenAI-compatible endpoint driven from Python or the `fast-agent go` CLI, an agent whose shell and file tools must be sandboxed without Docker, or a reasoning model that fails on turn 2 with missing `reasoning_content` or ignores `reasoning_effort`.
compatibility: "Python 3.12+ and uv. The bundled sandbox (scripts/bwrap_env.py) is Linux-only and needs bubblewrap with unprivileged user namespaces."
license: MIT
metadata:
  author: Robert Stone
  source: https://github.com/rjstone/agent-skills
  version: "0.1.0"
  credits: "fast-agent"
---

# fast-agent

`fast-agent-mcp` is a script-oriented agent harness (CLI, Python API, minimal TUI) by evalstate. Tested here with
0.10.78; the docs at https://fast-agent.ai follow the newest release. Page list: `references/docs-map.md`.

| Need | Use |
|---|---|
| One question, one answer | a plain HTTP request to the endpoint |
| Tools, several turns, a reviewer model, scripted runs | **fast-agent** (this skill) |
| A full coding agent with its own TUI | a coding-agent CLI (opencode, Codex, Claude Code) |

## Quick start
Work in a scratch or project subdirectory, not a repo root: fast-agent loads skills from the workspace's
`.agents/skills` and `.claude/skills`.
```bash
uv tool install fast-agent-mcp -U --python 3.12        # or pinned, nothing installed:
uv run --with fast-agent-mcp==0.10.78 --python 3.12 python script.py
```
`fastagent.config.yaml` (keys only as `${VAR}`):
```yaml
generic:                       # any OpenAI Chat Completions endpoint; models are generic.<id>
  base_url: "https://api.example.com/v1"
  api_key: "${GENERIC_API_KEY}"
llm_retries: 0                 # default retries wait ~20 s each
logger: {progress_display: false, show_chat: true}
```
For a specific provider's base URL, key variable and model ids, the `provider-onboarding` skill prints this block.
One-shot from the CLI: `timeout 150 fast-agent go --model generic.<id> --message "Reply with OK."`.

A function tool from Python; the `calls` list proves the tool really ran:
```python
import asyncio, sys
from fast_agent import FastAgent
fast = FastAgent("tooltest", parse_cli_args=False, quiet=True)
calls = []
def add(a: int, b: int) -> int:
    """Add two integers and return the sum."""
    calls.append((a, b)); return a + b
@fast.agent(name="t", instruction="Always use the add tool for arithmetic.", model=sys.argv[1], function_tools=[add])
async def main():
    async with fast.run() as app:
        print(await app.t.send("What is 48213 + 91877? Use the add tool."), "| calls:", calls)
asyncio.run(main())
```
`uv run --with fast-agent-mcp --python 3.12 python tooltest.py generic.<id>`. MCP servers, tool filters, history,
usage and agent cards: `references/python-api.md`.

## Sandboxing the agent's shell and file tools
- The default `local` environment is **not** a sandbox: file tools reach any absolute path, and the shell is yours.
- Without Docker, use `scripts/bwrap_env.py` (`BwrapEnvironment`): shell AND file tools run inside bubblewrap, only
  the task dir is writable, no network, limits on by default. Don't hand-roll a bwrap wrapper: the easy-to-miss
  escapes (host env through `/proc/1/environ`, file tools following planted symlinks, escaping symlinks left on the
  host, no memory or file-size caps) are handled and tested there.
- After any change, run its escape tests: `uv run -q --with fast-agent-mcp --python 3.12 python scripts/test_bwrap_env.py`.
- Setup, Docker and other environments: `references/sandboxing.md`. For bubblewrap outside fast-agent (nested agent
  CLIs, test harnesses), use the `sandboxing` skill.

## Reasoning models
Turn 2 fails with 400 about `reasoning_content`, or `reasoning_effort` isn't sent: write a model overlay with
`profile:` (a built-in model with the right reasoning mode) and `connection.reasoning_field`. Template:
`scripts/model-overlays/reasoning-example.yaml`. Fallback for older versions: `scripts/extra_models.py` and the
`scripts/fa.py` CLI launcher. Details and a request logger to prove the echo: `references/reasoning-models.md`.

## Must-know quirks
- Provider errors come back as reply text (`I hit an internal error while calling the model: ...`), not exceptions.
- `asyncio.wait_for(agent.send(...))` can overrun its timeout: use `ensure_future` + `asyncio.wait` and abandon the task.
- An agent with no tools sends `"tools": []`, which some servers reject.
- Never give untrusted text (fetched pages, user posts) to an agent with tools.

All quirks with workarounds: `references/quirks.md`.

## Reference files
| File | Read when |
|---|---|
| `references/setup.md` | installing or pinning, writing the config, workspace and home, where the docs are |
| `references/providers.md` | pointing at an endpoint: `generic`, OpenRouter, extra headers, smoke tests |
| `references/reasoning-models.md` | reasoning echo (`reasoning_content`), `reasoning_effort`, model overlays |
| `references/python-api.md` | MCP tools, tool filters, history, usage, message_history, agent cards |
| `references/sandboxing.md` | letting the agent run a shell or edit files |
| `references/quirks.md` | a call hangs, fails oddly, or a tool result is ignored |
| `references/docs-map.md` | finding the fast-agent.ai page for a topic |

## Credits
fast-agent by evalstate: https://github.com/evalstate/fast-agent (https://fast-agent.ai).
