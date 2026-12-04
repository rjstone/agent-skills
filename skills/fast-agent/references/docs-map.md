# fast-agent docs map

Every page of https://fast-agent.ai, from its `sitemap.xml` (100 pages, 2026-12-04). Use it to find the page for a
topic, then read that one page. The site follows the newest release; for an older pinned version, check details
against that version's source.

**Reading a page:** open `https://fast-agent.ai/<path>/`, or read the Markdown source from the repo:
`https://raw.githubusercontent.com/evalstate/fast-agent/main/docs/docs/<path>.md`, or `<path>/index.md` for a
section root such as `agents/`. The site has no `llms.txt`. If a path here is gone, fetch
`https://fast-agent.ai/sitemap.xml` for the current list.

## Getting started
- `getting_started/`
- `getting_started/installation/` - install with uv

## Welcome
- `welcome/`

## Agents
- `agents/`
- `agents/defining/`
- `agents/defining/agent_cards/` - Markdown + YAML agent definitions
- `agents/defining/harness-api/` - embedding fast-agent in your own harness
- `agents/defining/python_api/` - decorators, `fast.run()`, `send()`
- `agents/environments/` - where shell and file tools run (local, docker, huggingface, custom)
- `agents/instructions/`
- `agents/plugins/`
- `agents/prompting/`
- `agents/running/`
- `agents/tool_runner/` - tool loop control
- `agents/workflows/` - chain, parallel, router, evaluator-optimizer

## Models and providers
- `models/`
- `models/integration/`
- `models/integration/beam-1/` - example of a model that needs its reasoning echoed
- `models/integration/inkling-2-small/`
- `models/internal_models/`
- `models/llm_providers/` - provider list and model strings
- `models/model_overlays/` - per-model settings files (`.fast-agent/model-overlays/`)
- `models/models_reference/` - model database: limits, reasoning modes
- `models/providers/additional/` - `generic` (any OpenAI-compatible endpoint) and others
- `models/providers/anthropic/`
- `models/providers/azure/`
- `models/providers/bedrock/`
- `models/providers/copilot/`
- `models/providers/deepseek/`
- `models/providers/google/`
- `models/providers/huggingface/`
- `models/providers/llamacpp/`
- `models/providers/metaai/`
- `models/providers/moonshot/`
- `models/providers/openai/`
- `models/providers/tencent-eval/`
- `models/providers/xai/`
- `models/providers/zai/`

## MCP
- `mcp/`
- `mcp/client-servers/` - connecting MCP servers to agents
- `mcp/elicitations/`
- `mcp/events/`
- `mcp/fastmcp-apps/`
- `mcp/harness-adapter/`
- `mcp/huggingface-spaces/`
- `mcp/mcp-apps/`
- `mcp/mcp-inspect-transport/`
- `mcp/mcp-oauth/`
- `mcp/mcp-server/` - serving agents as an MCP server
- `mcp/migration/`
- `mcp/openai-apps-sdk/`
- `mcp/resources/`
- `mcp/skills-over-mcp/`

## Guides
- `guides/batch-processing/` - many prompts in one run
- `guides/cache_warming/`
- `guides/codex/`
- `guides/compaction/` - context compaction
- `guides/core-concepts/` - home, workspace, environments, cards, skills
- `guides/gepa/`
- `guides/herdr/`
- `guides/hf-dev/`
- `guides/migrate-automations/`
- `guides/migrating-to-0-10/` - breaking changes in 0.10
- `guides/privacy_filter/`
- `guides/responses-caching/` - prompt caching (Responses API only)
- `guides/skills/`
- `guides/structured-outputs/` - typed replies
- `guides/subagents/`
- `guides/tui/`

## Reference
- `ref/about/`
- `ref/azure-config/`
- `ref/batch/`
- `ref/class_reference/` - Python classes
- `ref/cmd_switches/` - CLI switches
- `ref/config_file/` - every `fastagent.config.yaml` field
- `ref/docs_automation/`
- `ref/export_command/`
- `ref/extension_reference/`
- `ref/fast_agent_ai_articles/`
- `ref/generated_docs/`
- `ref/go_command/` - `fast-agent go` flags
- `ref/open_telemetry/`
- `ref/reasoning_replay_canonicalization/` - how earlier reasoning is sent back
- `ref/shell_runtime_budgeting/` - shell output and time budgets

## ACP (editor integration)
- `acp/`
- `acp/customizing_agents/`

## A2A (agent-to-agent)
- `a2a/api/`
- `a2a/client/`
- `a2a/getting-started/`
- `a2a/host-on-hf/`
- `a2a/protocol-compliance/`
- `a2a/server/`

## Benchmarks
- `benchmarks/`
- `benchmarks/compare/`
- `benchmarks/methodology/terminal-bench-2-1/`
- `benchmarks/methodology/terminal-bench-4-1-subset/`
- `benchmarks/methodology/terminal-bench-4-subset/`
- `benchmarks/run/`
- `benchmarks/six-hour/`
