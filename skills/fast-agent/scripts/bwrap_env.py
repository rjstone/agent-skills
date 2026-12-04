"""bwrap_env.py - a fast-agent execution environment that runs the agent's shell AND file
tools inside bubblewrap (Linux). The model call itself stays outside (it needs the
network); only what the model *does* is sandboxed. Tested with fast-agent-mcp 0.10.78.

Inside every call the sandbox sees:
  /work            the task directory (read-write; the only writable host path)
  /usr             read-only (plus /bin, /lib, /lib64 symlinks into it)
  /etc/alternatives read-only (some /usr/bin tools are links through it); no other /etc
  /tmp             fresh tmpfs per call (not persistent between calls)
  /proc, /dev      private
No /root, /home, repos or host env vars; network, IPC, PID, UTS and user namespaces are
unshared; hostname is "sandbox"; all capabilities dropped; new session (no TIOCSTI).
bwrap itself is started with an empty env and --as-pid-1, so no host env or host path is
readable through /proc (without --as-pid-1, bwrap's helper exposes the host env as pid 1).

File tools (read/write/list/exists/mkdir/remove) also run inside bwrap, with paths passed
as argv (never interpolated into a shell string), so a symlink planted in /work cannot
make a host-side read follow it out.

Config (fastagent.config.yaml; put this file's directory on PYTHONPATH):
  environments:
    box:
      type: custom
      class: bwrap_env:BwrapEnvironment
      params: {workdir: ./task, timeout_seconds: 60, cpu_seconds: 60, max_file_mb: 50}
Python API: fast.run(environment=BwrapEnvironment(workdir="./task")).

Default limits per call: 90 s wall time, 256 processes, 4096 MB address space, 100 MB per
file (set any to None to lift it). The process limit is not enforced when the host user is
root (the kernel exempts root's user from RLIMIT_NPROC).

NOT a defence against kernel exploits; it is a containment layer for untrusted model
actions. Do not add --share-net: a networked sandbox can reach anything your machine can,
including local services and any proxy that adds credentials to requests.
Escape tests: test_bwrap_env.py (rerun after any change).
"""
from __future__ import annotations

import asyncio
import os
import posixpath
import shutil
import signal
from pathlib import Path

from fast_agent.tools.execution_environment import (
    EnvironmentFileEntry,
    ShellExecution,
    ShellExecutionOptions,
    ShellExecutionRequest,
    ShellExecutionResult,
    ShellRuntimeInfo,
)

INNER_ROOT = "/work"
_PATH = "/usr/local/bin:/usr/bin:/bin"
_MISSING, _ISDIR, _NOTDIR = 44, 45, 46


class BwrapEnvironment:
    def __init__(self, workdir: str, cwd: str = INNER_ROOT, timeout_seconds: float = 90,
                 cpu_seconds: int | None = None, max_file_mb: int | None = 100,
                 env: dict[str, str] | None = None, extra_ro_binds: list[str] | None = None,
                 max_procs: int | None = 256, max_mem_mb: int | None = 4096):
        self.workdir = str(Path(workdir).expanduser().resolve())
        self._cwd = self._inner(cwd)
        self.timeout_seconds = timeout_seconds
        self.cpu_seconds = cpu_seconds
        self.max_file_mb = max_file_mb
        # process / virtual-memory caps on by default (fork bomb, memory blow-up).
        # RLIMIT_NPROC is not enforced when the host uid is 0 (kernel exempts root's user).
        self.max_procs = max_procs
        self.max_mem_mb = max_mem_mb
        self.env = dict(env or {})  # opt-in only; host env is never copied in
        self.extra_ro_binds = list(extra_ro_binds or [])
        self._bwrap = None

    # ---- lifecycle -------------------------------------------------------------
    async def open(self) -> None:
        self._bwrap = shutil.which("bwrap")
        if not self._bwrap:
            raise RuntimeError("bwrap not found: install bubblewrap (e.g. apt-get install bubblewrap)")
        Path(self.workdir).mkdir(parents=True, exist_ok=True)

    async def close(self) -> None:
        return None

    @property
    def cwd(self) -> str:
        return self._cwd

    def runtime_info(self) -> ShellRuntimeInfo:
        return ShellRuntimeInfo(name="bash", path="/bin/bash", kind="bwrap", provider="bwrap")

    # ---- sandbox argv ----------------------------------------------------------
    def _inner(self, path: str | None) -> str:
        p = posixpath.normpath(posixpath.join(INNER_ROOT, path or "."))
        return p

    def _argv(self, inner_cwd: str, extra_env: dict[str, str] | None) -> list[str]:
        # nosec B108 - "/tmp" below is a tmpfs mount point inside the sandbox, not a host temp file
        a = [self._bwrap or "bwrap",  # nosec B108
             "--ro-bind", "/usr", "/usr",
             "--symlink", "usr/bin", "/bin", "--symlink", "usr/lib", "/lib",
             "--symlink", "usr/lib64", "/lib64",
             "--proc", "/proc", "--dev", "/dev", "--tmpfs", "/tmp",  # nosec B108
             "--bind", self.workdir, INNER_ROOT,
             "--unshare-all", "--as-pid-1", "--hostname", "sandbox", "--cap-drop", "ALL",
             "--die-with-parent", "--new-session", "--clearenv",
             "--setenv", "PATH", _PATH, "--setenv", "HOME", INNER_ROOT,
             "--setenv", "LANG", "C.UTF-8"]
        if os.path.isdir("/etc/alternatives"):
            a += ["--ro-bind", "/etc/alternatives", "/etc/alternatives"]
        for p in self.extra_ro_binds:
            a += ["--ro-bind", p, p]
        for k, v in {**self.env, **(extra_env or {})}.items():
            a += ["--setenv", k, v]
        # chdir to the requested dir if it is /work or below it (exact prefix,
        # not "/workfoo"), else /work; bwrap fails the call if that dir does not exist
        inside = inner_cwd == INNER_ROOT or inner_cwd.startswith(INNER_ROOT + "/")
        a += ["--chdir", inner_cwd if inside else INNER_ROOT]
        return a

    def _limits(self) -> str:
        s = ""
        if self.cpu_seconds:
            s += f"ulimit -t {int(self.cpu_seconds)}; "
        if self.max_file_mb:
            s += f"ulimit -f {int(self.max_file_mb) * 1024}; "
        if self.max_procs:
            s += f"ulimit -u {int(self.max_procs)}; "
        if self.max_mem_mb:
            s += f"ulimit -v {int(self.max_mem_mb) * 1024}; "
        return s

    def _drop_escaping_links(self) -> None:
        # Symlinks made in /work persist on the host. Remove every link whose
        # HOST-side resolution lands outside the workdir (absolute targets incl. /work/...,
        # ../ escapes, chains); relative links that stay inside (e.g. node_modules/.bin) are kept.
        root = os.path.realpath(self.workdir)
        for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
            for name in dirnames + filenames:
                p = os.path.join(dirpath, name)
                if os.path.islink(p):
                    t = os.path.realpath(p)
                    if t != root and not t.startswith(root + os.sep):
                        try:
                            os.unlink(p)
                        except OSError:
                            pass

    async def _run(self, inner_argv: list[str], *, cwd: str | None = None, stdin: bytes | None = None,
                   env: dict[str, str] | None = None, timeout: float | None = None,
                   callbacks=None) -> tuple[int, bytes, bytes, bool]:
        argv = self._argv(self._inner(cwd) if cwd else self._cwd, env) + inner_argv
        proc = await asyncio.create_subprocess_exec(
            *argv, stdin=asyncio.subprocess.PIPE if stdin is not None else asyncio.subprocess.DEVNULL,
            stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE, start_new_session=True,
            env={"PATH": _PATH})  # bwrap's own env is readable in the sandbox's /proc: keep it empty
        if callbacks is not None and hasattr(callbacks, "on_started"):
            await callbacks.on_started(proc.pid)
        timed_out = False
        try:
            out, err = await asyncio.wait_for(proc.communicate(stdin), timeout=timeout or self.timeout_seconds)
        except asyncio.TimeoutError:
            timed_out = True
            self._kill(proc)
            out, err = await proc.communicate()
            if callbacks is not None and hasattr(callbacks, "on_timeout"):
                await callbacks.on_timeout()
        except asyncio.CancelledError:
            self._kill(proc)
            raise
        finally:
            self._drop_escaping_links()  # sandbox is gone (pid ns): clean /work
        return proc.returncode if not timed_out else -9, out, err, timed_out

    @staticmethod
    def _kill(proc) -> None:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass

    # ---- shell -----------------------------------------------------------------
    async def execute(self, request: ShellExecutionRequest, *, callbacks=None) -> ShellExecution:
        if request.detach:
            raise RuntimeError("BwrapEnvironment does not support detached commands")
        code, out, err, timed_out = await self._run(
            ["/bin/bash", "-c", self._limits() + request.command],
            cwd=request.cwd, env=dict(request.env) if request.env else None,
            timeout=request.timeout, callbacks=callbacks)
        so, se = out.decode("utf-8", "replace"), err.decode("utf-8", "replace")
        if callbacks is not None:
            if so and hasattr(callbacks, "on_stdout"):
                await callbacks.on_stdout(so)
            if se and hasattr(callbacks, "on_stderr"):
                await callbacks.on_stderr(se)
        return ShellExecution(
            result=ShellExecutionResult(stdout=so if request.retain_output else "",
                                        stderr=se if request.retain_output else "", exit_code=code),
            options=ShellExecutionOptions(timeout_seconds=request.timeout or self.timeout_seconds),
            timed_out=timed_out)

    # ---- filesystem (all inside the sandbox; paths as argv) ----------------------
    def resolve_path(self, path: str) -> str:
        return posixpath.normpath(posixpath.join(self._cwd, path))

    async def _fs(self, script: str, path: str, stdin: bytes | None = None) -> bytes:
        p = self.resolve_path(path)
        code, out, err, _ = await self._run(["/bin/sh", "-c", script, "sh", p], stdin=stdin)
        if code == _MISSING:
            raise FileNotFoundError(p)
        if code == _ISDIR:
            raise IsADirectoryError(p)
        if code == _NOTDIR:
            raise NotADirectoryError(p)
        if code != 0:
            raise OSError(f"{p}: {err.decode('utf-8', 'replace').strip()[:300]}")
        return out

    async def read_text(self, path: str) -> str:
        out = await self._fs(f'[ -e "$1" ] || exit {_MISSING}; [ -d "$1" ] && exit {_ISDIR}; exec cat -- "$1"', path)
        return out.decode("utf-8")

    async def read_bytes(self, path: str) -> bytes:
        return await self._fs(f'[ -e "$1" ] || exit {_MISSING}; [ -d "$1" ] && exit {_ISDIR}; exec cat -- "$1"', path)

    async def write_text(self, path: str, content: str) -> None:
        await self.write_bytes(path, content.encode("utf-8"))

    async def write_bytes(self, path: str, content: bytes) -> None:
        if self.max_file_mb and len(content) > int(self.max_file_mb) * 1024 * 1024:
            raise OSError(f"{self.resolve_path(path)}: content exceeds max_file_mb={self.max_file_mb}")
        await self._fs('mkdir -p -- "$(dirname -- "$1")" && exec cat > "$1"', path, stdin=content)

    async def exists(self, path: str) -> bool:
        try:
            await self._fs(f'[ -e "$1" ] || [ -L "$1" ] || exit {_MISSING}', path)
            return True
        except FileNotFoundError:
            return False

    async def list_dir(self, path: str) -> list[EnvironmentFileEntry]:
        out = await self._fs(f'[ -e "$1" ] || exit {_MISSING}; [ -d "$1" ] || exit {_NOTDIR}; '
                             "exec find \"$1\" -mindepth 1 -maxdepth 1 -printf '%y\\t%f\\n'", path)
        base = self.resolve_path(path)
        kinds = {"f": "file", "d": "directory"}
        entries = []
        for line in out.decode("utf-8", "replace").splitlines():
            t, _, name = line.partition("\t")
            entries.append(EnvironmentFileEntry(path=posixpath.join(base, name), name=name,
                                                kind=kinds.get(t, "other")))
        return sorted(entries, key=lambda e: e.name)

    async def mkdir(self, path: str) -> None:
        await self._fs('exec mkdir -p -- "$1"', path)

    async def remove(self, path: str) -> None:
        await self._fs(f'[ -e "$1" ] || [ -L "$1" ] || exit {_MISSING}; [ -d "$1" ] && exit {_ISDIR}; exec rm -f -- "$1"', path)
