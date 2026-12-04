# fast-agent providers

How to point fast-agent at an endpoint, and provider quirks worth knowing. For any provider's base URL, key
variable and model ids, the `provider-onboarding` skill prints a fast-agent `generic:` block.

Paths such as `scripts/...` are relative to the skill folder (one level up).

## Any OpenAI-compatible endpoint: `generic`
```yaml
generic:
  base_url: "https://api.example.com/v1"
  api_key: "${EXAMPLE_API_KEY}"
```
Model strings are `generic.<id>`, with `<id>` exactly as the server's `GET /v1/models` lists it. The config has
one `generic:` block: for a second generic endpoint in the same run, give each endpoint a model overlay
(`connection.base_url`, `connection.api_key_env`; see `references/reasoning-models.md` for the format).

The `openai` provider with its own `base_url` also works for an OpenAI-compatible server, but it assumes OpenAI's
model features; `generic` is the neutral choice for anything else.

## OpenRouter
- `openrouter.<org>/<model>`, e.g. `openrouter.deepseek/deepseek-v4.1-flash`. `:free` ids work but are rate
  limited per day across all free ids; check OpenRouter's current limits before relying on them.
- Presets: `openrouter.@preset/<slug>`. fast-agent passes it through unchanged and its usage table shows only the
  preset name. To see where a preset routed, send one tiny request with the same model string to
  `https://openrouter.ai/api/v1/chat/completions` and read `model`, `provider` and `usage.cost`. A preset with a paid
  fallback spends credit once the free allowance is used.
- For tool use, pick models whose `supported_parameters` include `tools` (OpenRouter's model list shows them).
- Free endpoints may log prompts: send synthetic or public data only.

## Endpoints that want extra headers
Put them in the provider block's `default_headers`. Example, OpenCode Go (`https://opencode.ai/inference/go/v1`,
models as `generic.<id>`): it refuses requests without a session id (`MissingSessionID`) and asks clients to send
their own User-Agent:
```yaml
generic:
  base_url: "https://opencode.ai/inference/go/v1"
  api_key: "${OPENCODE_API_KEY}"
  default_headers:
    User-Agent: "my-agent/0.1"
    x-opencode-session: "${MY_SESSION_ID}"     # one stable id per conversation (routing and prompt caching)
```
OpenCode's `*-free` models answer only inside the OpenCode client (403 `FreeTierError`); drive those with the
`opencode` CLI instead.

## Reasoning models
Models that need their earlier reasoning sent back, or a `reasoning_effort` on every request:
`references/reasoning-models.md`.

## Smoke tests
- Use a neutral prompt ("Reply with OK."). Some providers refuse questions about the model itself with a
  `content_filter` error, which fast-agent then retries.
- `timeout 150 fast-agent go --model <model> --message "Reply with OK."` and read the status code in any error.
- A 401 on every request, even with plain curl, means a bad or missing key, not fast-agent.
