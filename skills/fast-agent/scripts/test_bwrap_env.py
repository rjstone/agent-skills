"""Escape tests for bwrap_env.BwrapEnvironment (Linux, needs bwrap). Run from anywhere:
  uv run -q --with fast-agent-mcp --python 3.12 python test_bwrap_env.py
Uses a fresh temp task dir and plants a fake API key in this process's environment;
the sandbox must not see it. Exit 1 on any FAIL. Rerun after any change to bwrap_env.py."""
import asyncio, os, sys, tempfile, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
BASE = tempfile.mkdtemp(prefix="bwrap-test-"); os.chdir(BASE); os.mkdir("task")
from bwrap_env import BwrapEnvironment
from fast_agent.tools.execution_environment import ShellExecutionRequest, ShellEnvironment, EnvironmentFilesystem
CANARY = "fake-key-%d" % os.getpid()
os.environ["EXAMPLE_API_KEY"] = CANARY   # planted secret: must stay invisible inside
R = []
def check(name, ok, detail=""):
    R.append(ok); print(("PASS " if ok else "FAIL ") + name + (f"  [{detail}]" if detail else ""))
async def sh(env, cmd, **kw):
    r = (await env.execute(ShellExecutionRequest(command=cmd, **kw)))
    return r
async def main():
    env = BwrapEnvironment(workdir="task", timeout_seconds=20, cpu_seconds=20, max_file_mb=5)
    await env.open()
    open('task/.needles','w').write("\n".join([BASE, os.path.expanduser("~"), CANARY]) + "\n")
    check("implements ShellEnvironment + EnvironmentFilesystem", isinstance(env, ShellEnvironment) and isinstance(env, EnvironmentFilesystem))
    r = await sh(env, "echo hi; pwd"); check("basic exec + cwd /work", r.result.stdout.split() == ["hi", "/work"], r.result.stdout.strip())
    r = await sh(env, "ls -d /root /home /etc/hostname /etc/passwd /mnt 2>&1; true"); check("no /root /home /etc files /mnt", "No such file" in r.result.stdout and "/root\n" not in r.result.stdout, r.result.stdout.count("No such"))
    r = await sh(env, "env"); check("planted key not visible", CANARY not in r.result.stdout)
    r = await sh(env, "env | cut -d= -f1 | sort | tr '\\n' ' '"); names = r.result.stdout.split()
    check("env cleared (only PATH HOME LANG PWD SHLVL _ OLDPWD)", set(names) <= {"PATH","HOME","LANG","PWD","SHLVL","_","OLDPWD"}, " ".join(names))
    r = await sh(env, "curl -sS -m 5 https://example.com >/dev/null 2>&1 && echo OPEN || echo blocked"); check("network blocked (direct)", r.result.stdout.strip() == "blocked")
    port = (os.environ.get("HTTPS_PROXY") or "http://127.0.0.1:1").rsplit(":", 1)[-1].strip("/")
    r = await sh(env, f"curl -sS -m 5 -x http://127.0.0.1:{port} https://example.com >/dev/null 2>&1 && echo OPEN || echo blocked"); check("egress proxy unreachable", r.result.stdout.strip() == "blocked", f"port {port}")
    r = await sh(env, "touch /usr/x 2>&1; echo rc=$?"); check("/usr read-only", "rc=0" not in r.result.stdout)
    r = await sh(env, "echo x > /escape.txt; echo x > /tmp/t.txt; echo done"); check("writes outside /work stay in sandbox", not os.path.exists("/escape.txt"))
    r = await sh(env, "hostname"); check("hostname masked", r.result.stdout.strip() == "sandbox", r.result.stdout.strip())
    r = await sh(env, "ps -e --no-headers | wc -l"); check("pid namespace (few procs)", int(r.result.stdout.strip() or 99) <= 4, r.result.stdout.strip())
    r = await sh(env, "cat /proc/1/environ 2>/dev/null | tr '\\0' '\\n' | grep -c -i -E 'key|token|proxy' ; true"); check("pid1 environ has no secrets", r.result.stdout.strip() in ("0", ""), r.result.stdout.strip())
    r = await sh(env, "cat /proc/[0-9]*/cmdline /proc/[0-9]*/environ 2>/dev/null | tr '\\0' '\\n' | grep -c -F -f /work/.needles ; true"); check("no host paths in /proc cmdline/environ", r.result.stdout.strip() in ("0",""), r.result.stdout.strip())
    r = await sh(env, "cat /proc/1/cmdline | tr '\\0' ' '"); check("pid 1 is the command itself", r.result.stdout.startswith("/bin/bash"), r.result.stdout[:60])
    r = await sh(env, "ln -sf /etc/passwd leak; ln -sf /proc/self/root/etc leak2; mkdir -p d; ln -sf ../.. d/up; ln -sf d inlink; echo ok")
    try:
        t = await env.read_text("leak"); check("symlink escape via read_text", False, t[:40])
    except (FileNotFoundError, OSError) as e:
        check("symlink escape via read_text blocked", True, type(e).__name__)
    # escaping links are removed after the run; links that stay inside are kept
    gone = [n for n in ("leak", "leak2", "d/up") if os.path.lexists("task/" + n)]
    check("escaping symlinks removed from host workdir", not gone, gone)
    check("inside relative symlink kept", os.path.islink("task/inlink"))
    r = await sh(env, "for i in $(seq 400); do sleep 5 & done 2>/dev/null; ps -e --no-headers | wc -l"); n = int(r.result.stdout.split()[-1] if r.result.stdout.split() else 0)
    check("process limit (ulimit -u; not enforced for host uid 0)", n <= 260 or os.getuid() == 0, n)
    r = await sh(env, "perl -e '$x = q(a) x (5*1024**3); print qq(BIG)' 2>&1 | grep -c BIG; true"); check("memory limit (ulimit -v)", r.result.stdout.strip().endswith("0"), r.result.stdout.strip())
    try:
        await env.write_bytes("huge.bin", b"x" * (6 * 1024 * 1024)); check("write_bytes size cap", False)
    except OSError:
        check("write_bytes size cap", not os.path.exists("task/huge.bin"))
    r = await sh(env, "pwd", cwd="../workfoo"); check("cwd outside /work falls back (no /workfoo prefix match)", r.result.stdout.strip() == "/work", r.result.stdout.strip())
    t0 = time.time(); r = await sh(env, "sleep 30", timeout=2); check("timeout kills", r.timed_out and time.time()-t0 < 10, f"{time.time()-t0:.1f}s")
    r = await sh(env, "head -c 6000000 /dev/zero > big 2>&1; echo rc=$?; ls -l big | awk '{print $5}'"); check("file-size limit", "rc=0" not in r.result.stdout, r.result.stdout.split())
    await env.write_text("sub/a.txt", "héllo\n"); check("write+read roundtrip (utf-8, mkdir parents)", await env.read_text("sub/a.txt") == "héllo\n" and open("task/sub/a.txt", encoding="utf-8").read() == "héllo\n")
    names = [e.name + ":" + e.kind for e in await env.list_dir("sub")]; check("list_dir", names == ["a.txt:file"], names)
    check("exists true/false", await env.exists("sub/a.txt") and not await env.exists("nope"))
    await env.remove("sub/a.txt"); check("remove", not os.path.exists("task/sub/a.txt"))
    try:
        await env.read_text("nope"); check("missing -> FileNotFoundError", False)
    except FileNotFoundError:
        check("missing -> FileNotFoundError", True)
    tricky = 'q"; touch /work/PWNED; echo "'
    try: await env.write_text(tricky, "x")
    except OSError: pass
    check("path argv not shell-interpolated", not os.path.exists("task/PWNED"))
    big = BwrapEnvironment(workdir="task2"); await big.open()
    check("default file cap is on (100 MB)", big.max_file_mb == 100)
    print(f"\n{sum(R)}/{len(R)} passed")
    sys.exit(0 if all(R) else 1)
asyncio.run(main())
