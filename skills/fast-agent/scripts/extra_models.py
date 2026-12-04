"""Register models that fast-agent's model database doesn't know, so it sends their earlier
reasoning back to the server on every turn.

Some reasoning models reject a request (often 400 `missing_required_parameter` on the second
turn of a tool loop) unless every earlier assistant message carries its `reasoning_content`.
fast-agent echoes that only for models whose reasoning mode is "reasoning_content" in its model
database. Prefer a model overlay with `profile:` (fast-agent >= 0.10.64, see
references/reasoning-models.md); use this module when no built-in model makes a good profile, or
on older versions.

Python API, before FastAgent(...):
    import extra_models
    extra_models.register("my-reasoner", context_window=131072, max_output_tokens=32768)
CLI: set FAST_AGENT_REASONING_MODELS and start the CLI through fa.py:
    FAST_AGENT_REASONING_MODELS="my-reasoner:131072:32768" python fa.py go --model generic.my-reasoner
The id is the model name the server expects (what follows `generic.`), not an overlay name.
"""
from __future__ import annotations

import os

ENV_VAR = "FAST_AGENT_REASONING_MODELS"
DEFAULT_CONTEXT = 131072
DEFAULT_MAX_OUTPUT = 32768


def register(model_id: str, context_window: int = DEFAULT_CONTEXT,
             max_output_tokens: int = DEFAULT_MAX_OUTPUT, reasoning: str = "reasoning_content") -> None:
    """Add one model to fast-agent's runtime model database."""
    from fast_agent.llm.model_database import ModelDatabase, ModelParameters

    ModelDatabase.register_runtime_model_params(
        model_id,
        ModelParameters(context_window=context_window, max_output_tokens=max_output_tokens,
                        tokenizes=list(ModelDatabase.TEXT_ONLY), reasoning=reasoning))


def parse_spec(spec: str) -> list[tuple[str, int, int]]:
    """Parse "id[:context[:max_output]],id2..." into (id, context, max_output) tuples."""
    out = []
    for item in (spec or "").split(","):
        item = item.strip()
        if not item:
            continue
        parts = item.split(":")
        if len(parts) > 3 or not parts[0]:
            raise ValueError(f"bad {ENV_VAR} entry {item!r}: use id[:context[:max_output]]")
        ctx = int(parts[1]) if len(parts) > 1 and parts[1] else DEFAULT_CONTEXT
        mx = int(parts[2]) if len(parts) > 2 and parts[2] else DEFAULT_MAX_OUTPUT
        out.append((parts[0], ctx, mx))
    return out


def register_from_env(environ=os.environ) -> list[str]:
    """Register every model named in FAST_AGENT_REASONING_MODELS; return their ids."""
    entries = parse_spec(environ.get(ENV_VAR, ""))
    for model_id, ctx, mx in entries:
        register(model_id, ctx, mx)
    return [e[0] for e in entries]
