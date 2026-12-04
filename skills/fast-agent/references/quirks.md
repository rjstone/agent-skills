# fast-agent quirks and caveats

Harness behavior that surprises people, each with its workaround.

Paths such as `scripts/...` are relative to the skill folder (one level up).

- **Provider errors come back as the reply, not an exception:** a refused call (HTTP 429, a spent daily
  allowance) returns text like `I hit an internal error while calling the model: ... (status=429)` from
  `agent.send()`. Check replies for that prefix before using them, or a dead provider looks like a model that
  answered badly and gets retried every turn.
- **Empty completions raise:** a reply with no content raises `EmptyStreamError` (a `RuntimeError`, in
  `fast_agent.llm.provider.openai.llm_openai`). Catch it and retry or fall back.
- **Retries are slow:** default retries wait ~20 s each. Set `llm_retries: 0` and handle retries yourself.
- **Timeouts can overrun:** `asyncio.wait_for(agent.send(...))` can block far past its timeout because fast-agent
  keeps streaming. Start the call as a task, wait with a timeout, and abandon it:
  ```python
  task = asyncio.ensure_future(agent.send(prompt))
  done, _ = await asyncio.wait({task}, timeout=30)
  reply = task.result() if done else None   # None = stall; cancel() may not stop the stream
  ```
- **An agent with no tools sends `"tools": []`.** Some servers reject that (400 "tools array cannot be empty").
  Give the agent one harmless function tool, or drop the empty fields before the request goes out:
  ```python
  from openai.resources.chat.completions import AsyncCompletions
  _create = AsyncCompletions.create
  async def _no_empty_tools(self, *a, **kw):
      if not kw.get("tools"):
          for k in ("tools", "tool_choice", "parallel_tool_calls"):
              kw.pop(k, None)
      return await _create(self, *a, **kw)
  AsyncCompletions.create = _no_empty_tools   # before fast.run()
  ```
- **Stringified tool arguments:** models often send an array or object argument as a JSON string
  (`{"sections": "[\"visit\"]"}`). fast-agent passes it through and a strict MCP server refuses it. Convert such
  strings in an MCP proxy where the schema wants an array or object.
- **structuredContent wins over text:** when an MCP tool result has `structuredContent`, the model gets that as JSON
  and none of the result's text blocks, though `message_history` still shows them. Drop `structuredContent` (and
  the tool's `outputSchema`, or the MCP client refuses the result) when the text is what the model should read.
  Seen on 0.10.45.
- **Parallel calls of one plain-text tool print a summary line** even with `show_tools: false`; set
  `logger.tool_display.aggregate_parallel: false`.
- **Untrusted text and tools don't mix:** never give fetched pages, user posts or other untrusted text to an
  agent that has shell, file or write tools. Use a tool-less agent for that text, or sandbox the tools
  (`references/sandboxing.md`).
