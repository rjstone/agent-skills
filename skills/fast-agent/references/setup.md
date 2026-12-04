# fast-agent setup and config

Install (latest or pinned), the config file, where docs live, and the workspace layout.

Paths such as `scripts/...` are relative to the skill folder (one level up).

## Install
Needs Python >= 3.12 and [uv](https://docs.astral.sh/uv/).
```bash
uv tool install fast-agent-mcp -U --python 3.12      # puts `fast-agent` in ~/.local/bin
fast-agent --version && fast-agent check
```
**Pinned, nothing installed** (what project code should do; never into the system Python):
```bash
uv run --with fast-agent-mcp==0.10.78 --python 3.12 python script.py        # Python API
uvx --from fast-agent-mcp==0.10.78 --python 3.12 fast-agent check           # CLI
```
fast-agent changes quickly. Keep code on its pin until you retest it on a newer version. When a flag or field is in
doubt, read the installed source: `uv run --with fast-agent-mcp ... python -c "import fast_agent; print(fast_agent.__file__)"`
(provider settings are the `*Settings` classes in `fast_agent/config.py`).

## Config
`fastagent.config.yaml` in the working directory. Reference keys as `${VAR}`, never as literals; a config that holds
only `${VAR}` references can be committed.
```yaml
generic:                       # any OpenAI Chat Completions endpoint; models are generic.<id>
  base_url: "https://example.com/v1"
  api_key: "${GENERIC_API_KEY}"
  default_headers:             # sent on every request (every provider block has this field)
    User-Agent: "my-client/0.1"
openrouter:
  api_key: "${OPENROUTER_API_KEY}"
llm_retries: 0                 # default retries wait ~20 s each; retry and fall back yourself
logger:
  progress_display: false
  show_chat: false             # true prints the replies; false prints only the usage table
mcp:
  servers:
    myserver:                  # agents use it with servers=["myserver"]
      command: "python3"
      args: ["-I", "server.py"]
```
One-off endpoint without a config: `GENERIC_API_KEY=... fast-agent go --model generic.<id> --base-url https://host/v1 --message "..."`.
`fast-agent.secrets.yaml` next to the config can hold keys instead of the environment; keep it out of version control.
For a new provider, the `provider-onboarding` skill prints a ready `generic:` block for it.

## Workspace and home
- The "home" is `<workspace>/.fast-agent/` (agent cards, model overlays, sessions, skills).
- fast-agent also loads skills from the workspace's `.agents/skills` and `.claude/skills`, so `fast-agent go`
  started in a repo root picks up that repo's skills. Work in a scratch or project subdirectory, or pass `config_path=`.
- Newer docs name the config `fast-agent.yaml` in the home; `fastagent.config.yaml` next to the script still loads
  (0.10.45 to 0.10.78).

## Docs
- Site: https://fast-agent.ai (follows the newest release). Page list with paths: `references/docs-map.md`.
- Source and Markdown docs: https://github.com/evalstate/fast-agent (`docs/docs/`, runnable `examples/`).
  Read docs by cloning into a scratch directory; don't run their scripts from inside the clone.
- `evalstate/fast-agent-docs` is an older docs repo; prefer the main repo.
