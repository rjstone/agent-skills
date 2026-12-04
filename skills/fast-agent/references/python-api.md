# fast-agent Python API and agent cards

Function tools, MCP servers with tool filters, history, usage, message_history, agent cards.

Paths such as `scripts/...` are relative to the skill folder (one level up).

## Function tools
```python
import asyncio, sys
from fast_agent import FastAgent
fast = FastAgent("tooltest", parse_cli_args=False, quiet=True)
calls = []
def add(a: int, b: int) -> int:
    """Add two integers and return the sum."""
    calls.append((a, b)); return a + b
@fast.agent(name="t", instruction="Always use the add tool for arithmetic.",
            model=sys.argv[1], function_tools=[add])
async def main():
    async with fast.run() as app:
        print(await app.t.send("What is 48213 + 91877? Use the add tool."), "| calls:", calls)
asyncio.run(main())
```
`uv run --with fast-agent-mcp --python 3.12 python tooltest.py generic.<model-id>`. The `calls` list proves the
tool ran (a model can also invent a plausible number). `@fast.tool` on a function is an alternative to
`function_tools=[...]`. Type hints and the docstring become the tool schema.

## More of the API
```python
from fast_agent.types import RequestParams
fast = FastAgent("t", parse_cli_args=False, quiet=True)
@fast.agent(name="g", instruction="...", model=sys.argv[1],
            servers=["myserver"], tools={"myserver": ["get_snapshot"]},   # only these MCP tools
            request_params=RequestParams(maxTokens=1000, use_history=False), use_history=False)
async def main():
    async with fast.run() as app:
        await app.g.send("...")
        u = app.g.usage_accumulator.turns[-1].prompt      # one entry per provider call
        print("prompt tokens", u.total, "cached", u.cache_read, "written", u.cache_write)
        for m in app.g.message_history:                   # tool calls and results, e.g. for a log
            for cid, call in (m.tool_calls or {}).items():
                print("call", call.params.name, call.params.arguments)
            for cid, res in (m.tool_results or {}).items():
                print("result", res.is_error, [getattr(c, "text", "") for c in res.content])
```
- `parse_cli_args=False` when the script has its own arguments.
- `tools={"server": [names]}` limits an agent to some of a server's tools: a safe way to test against a live
  service (read-only tools only).
- `use_history=True` keeps one conversation per agent object, so a primary and a fallback agent each see only the
  turns they answered. To fall back mid-conversation, build the context yourself (history off).
- Usage fields are `None` when the provider doesn't report them.
- Read `.is_error` on tool results; `isError` is deprecated in the MCP SDK fast-agent ships with.
- `RequestParams(metadata={...})` is merged into the request as a final layer, e.g.
  `{"reasoning_effort": "high"}`.

## Agent cards
A Markdown file with YAML frontmatter, e.g. `.fast-agent/agent-cards/calc.md`:
```md
---
name: calc
model: generic.<model-id>
function_tools:
  - ../tools.py:add
---
Always use the add tool for arithmetic.
```
Run: `fast-agent go --agent-cards .fast-agent/agent-cards --agent calc --message "..."`. Cards can also list
`servers:` (MCP servers from the config) or `mcp_connect:`.
