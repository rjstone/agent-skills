# Reasoning models: echoing reasoning back, and setting the effort

Two problems show up with reasoning models on an OpenAI-compatible endpoint (`generic` provider):

1. **Turn 2 fails with 400** (often `missing_required_parameter`): the server wants every earlier assistant
   message to carry its `reasoning_content`. fast-agent always records the reasoning, but sends it back only for
   models whose *reasoning mode* in its model database is `reasoning_content`. An unknown model id has no mode,
   so nothing is echoed.
2. **The effort isn't sent:** the `generic` provider sends `reasoning_effort` (or another field) only when an
   overlay names the field.

Paths such as `scripts/...` are relative to the skill folder (one level up).

## Fix both with a model overlay (fast-agent >= 0.10.64)

`.fast-agent/model-overlays/<name>.yaml` in the workspace (next to `fastagent.config.yaml`); use `<name>` as the
model string in Python and in `fast-agent go --model <name>`. Template: `scripts/model-overlays/reasoning-example.yaml`.

```yaml
name: my-reasoner
provider: generic
model: my-reasoner-v1                         # the id the server expects
profile: deepseek-ai/deepseek-v4-flash-0731   # copy settings, incl. reasoning mode, from a built-in model
connection:
  base_url: "https://api.example.com/v1"
  auth: env
  api_key_env: MY_REASONER_API_KEY
  reasoning_field: reasoning_effort
defaults:
  reasoning: high
metadata: {context_window: 131072, max_output_tokens: 32768}
```

- **`profile:`** copies a built-in model's parameters, then `metadata` overrides the limits. Pick a profile whose
  reasoning mode is `reasoning_content` and whose stream mode is `openai`, unless you know your server needs
  another. Some built-ins with that pair: `deepseek-ai/deepseek-v4-flash-0731`, `moonshotai/kimi-k2.6`,
  `reflection/beam-1.0-501b-a23b`. GLM, MiniMax M2 and Kimi K3 entries use a `manual` stream mode, which
  changes how replies are parsed. List the candidates on your installed version:
  ```bash
  uv run --with fast-agent-mcp --python 3.12 python -c "
  from fast_agent.llm.model_database import ModelDatabase as M
  for n, p in M.MODELS.items():
      if p.reasoning == 'reasoning_content': print(n, p.stream_mode)"
  ```
- If the model is already built in under another name (fast-agent 0.10.78 knows
  `reflection/beam-1.0-501b-a23b`), use that entry as the profile and put the server's own id in `model:`.
- `profile:` is not in 0.10.45. On an older version, use the fallback below.

## Fallback: register the model at runtime

`scripts/extra_models.py` adds a model id to fast-agent's runtime model database with
`reasoning="reasoning_content"`. Use it when no built-in model makes a good profile, or before 0.10.64.

- Python, before `FastAgent(...)`:
  ```python
  import sys; sys.path.insert(0, "<skill>/scripts")
  import extra_models
  extra_models.register("my-reasoner-v1", context_window=131072, max_output_tokens=32768)
  ```
  Then use `model="generic.my-reasoner-v1"`, or an overlay without `profile:` whose `model:` is that id.
- CLI: `FAST_AGENT_REASONING_MODELS="my-reasoner-v1:131072:32768" python scripts/fa.py go --model my-reasoner ...`
  (`fa.py` registers, then runs the normal CLI). Send the effort through an overlay: on the CLI nothing else sets it.
- Python can also send the effort without an overlay:
  `request_params=RequestParams(metadata={"reasoning_effort": "high"})` (import from `fast_agent.types`).

## Check it, don't assume it

Echo problems hide until turn 2 of a tool loop. Test with two tool calls in one prompt and log what goes out:
```python
from openai.resources.chat.completions import AsyncCompletions
_create = AsyncCompletions.create
async def logged(self, *a, **kw):
    asst = [m for m in kw.get("messages", []) if isinstance(m, dict) and m.get("role") == "assistant"]
    print("assistant msgs", len(asst), "with reasoning", sum(bool(m.get("reasoning_content")) for m in asst),
          "effort", (kw.get("extra_body") or {}).get("reasoning_effort", kw.get("reasoning_effort")))
    return await _create(self, *a, **kw)
AsyncCompletions.create = logged     # before fast.run()
```
Every request after the first should show `with reasoning` equal to `assistant msgs`. Checked on 0.10.78 with
Reflection's Beam (overlay with `profile:` only: echo 0, 1, 2 over a two-tool loop, effort sent each time) and
against a strict mock server for both the overlay and the fallback.

Related: `ref/reasoning_replay_canonicalization/` and `models/model_overlays/` in `references/docs-map.md`.
