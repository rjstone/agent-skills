# fast-agent execution environments and sandboxing

Where the agent's shell and file tools run: local (not a sandbox), docker, huggingface, custom, and the bundled
bubblewrap environment. For bubblewrap in general (nested agent CLIs, test harnesses), use the `sandboxing` skill.

Paths such as `scripts/...` are relative to the skill folder (one level up).

## Execution environments
Environments decide where the shell tool and the file tools (`read_text_file`, `write_text_file`, `edit_file`,
`apply_patch`) run. Define them under `environments:` in the config, then pick one with
`fast-agent go --environment <name> -x` (`-x` = `--shell`), `fast.run(environment=...)` or `fast.harness(environment=...)`. The agent
must be declared with `shell=True`. Docs: `agents/environments/` in `references/docs-map.md`.
```yaml
default_environment: box
environments:
  box:
    type: docker
    image: python:3.12-slim
    cwd: /workspace
    mounts:
      - {source: ./task, target: /workspace, mode: rw}      # only this dir is visible
      - {source: ./fixtures, target: /fixtures, mode: ro}
    docker_args: ["--network=none"]
```
- **`local` is NOT a sandbox.** Its `cwd` is only the default directory: the file tools resolve absolute paths
  anywhere on the host, and the shell is your shell. Use it only with trusted prompts.
- **`docker`**: the file tools see only the mounts (`ro` or `rw`); `--network=none` in `docker_args` cuts the
  network. Volume and lifecycle flags in `docker_args` are rejected: use `mounts:`. Needs a running Docker daemon.
- **`huggingface`**: a remote Hugging Face sandbox (`flavor`, `volume_mounts: hf://...:/workspace:rw`, idle timeout).
  May cost credits.
- **Environment variables are opt-in** in docker and huggingface environments: host variables (API keys) are not
  copied in; only the environment's `env:` and per-call `env` are.
- **`type: custom`** loads your own class; the bundled bubblewrap environment is one.

## Bubblewrap environment: `scripts/bwrap_env.py`
For Linux without Docker. Runs the shell AND the file tools inside bubblewrap; the model call stays outside.

- Inside: `/work` = the task directory (the only writable host path), `/usr` read-only, a fresh `/tmp` per call,
  private `/proc` and `/dev`. No `/root`, `/home`, host environment variables or network; hostname `sandbox`.
- Hardening that a hand-written bwrap wrapper usually misses (each has a test):
  - bwrap starts with an empty environment and `--as-pid-1`, so the host environment can't be read through
    `/proc/1/environ` or other `/proc` entries;
  - file-tool paths are passed as argv inside the sandbox, never through a host-side `open()`, so a symlink the
    model plants (`leak -> /etc/passwd`) can't be read through `read_text`;
  - symlinks in `/work` that resolve outside it are deleted after every call (they would persist on the host);
  - per-call limits: 90 s wall time, 256 processes, 4096 MB address space, 100 MB per file (pass `None` to lift one;
    the process limit doesn't apply when the host user is root).
- Install bubblewrap (`apt-get install bubblewrap` or your distribution's package); it needs unprivileged user
  namespaces (some distributions restrict them through AppArmor).
- Python API:
  ```python
  import sys; sys.path.insert(0, "<skill>/scripts")
  from bwrap_env import BwrapEnvironment
  @fast.agent(name="coder", instruction="...", model="...", shell=True)
  async def main():
      async with fast.run(environment=BwrapEnvironment(workdir="./task", timeout_seconds=60, cpu_seconds=60)) as app:
          await app.coder.send("Write and run fizzbuzz.py")
  ```
- Config: `environments: {box: {type: custom, class: bwrap_env:BwrapEnvironment, params: {workdir: ./task,
  timeout_seconds: 60, cpu_seconds: 60}}}`, then `PYTHONPATH=<skill>/scripts fast-agent go --environment box --shell`.
- `/tmp` is per call: keep state in `/work`. Never add `--share-net`: a networked sandbox reaches everything your
  machine can, including local services and any proxy that adds credentials to requests.
- **Escape tests:** `uv run -q --with fast-agent-mcp --python 3.12 python scripts/test_bwrap_env.py` (30 checks:
  environment, network, `/proc`, symlinks, limits, argv quoting, file tools). Rerun after any change.
- Containment for model actions, not a boundary against kernel exploits. MCP servers and function tools you attach
  run on the host, outside the sandbox.
