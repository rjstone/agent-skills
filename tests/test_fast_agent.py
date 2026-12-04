"""Tests for skills/fast-agent. The unit tests are pure: they load the scripts with a
stub `fast_agent` package, so they need no fast-agent install, no bwrap and no network.
The integration test runs scripts/test_bwrap_env.py (the 30 escape tests) only when
bwrap and uv are installed (opt-in, since it downloads fast-agent-mcp: set
FAST_AGENT_BWRAP_TESTS=1). Run from the repo root: python3 -m unittest discover -s tests -v
"""
import importlib.util
import os
import shutil
import subprocess  # nosec B404 - runs the opt-in escape tests with a fixed argv
import sys
import types
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _select import selected  # noqa: E402

if not selected("fast-agent"):
    raise unittest.SkipTest("fast-agent not selected (SKILLS)")

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.join(REPO_ROOT, "skills", "fast-agent")
SCRIPTS = os.path.join(SKILL, "scripts")


def _stub_fast_agent():
    """Install a minimal fake fast_agent package so the scripts import without it."""
    if "fast_agent" in sys.modules and getattr(sys.modules["fast_agent"], "_is_stub", False):
        return sys.modules["fast_agent.llm.model_database"]
    pkg = types.ModuleType("fast_agent"); pkg._is_stub = True; pkg.__path__ = []
    tools = types.ModuleType("fast_agent.tools"); tools.__path__ = []
    ee = types.ModuleType("fast_agent.tools.execution_environment")
    for name in ("EnvironmentFileEntry", "ShellExecution", "ShellExecutionOptions",
                 "ShellExecutionRequest", "ShellExecutionResult", "ShellRuntimeInfo"):
        setattr(ee, name, type(name, (), {"__init__": lambda self, **kw: self.__dict__.update(kw)}))
    llm = types.ModuleType("fast_agent.llm"); llm.__path__ = []
    mdb = types.ModuleType("fast_agent.llm.model_database")

    class ModelParameters:
        def __init__(self, **kw):
            self.__dict__.update(kw)

    class ModelDatabase:
        TEXT_ONLY = ["text/plain"]
        registered = {}

        @classmethod
        def register_runtime_model_params(cls, name, params):
            cls.registered[name] = params

    mdb.ModelParameters, mdb.ModelDatabase = ModelParameters, ModelDatabase
    for mod in (pkg, tools, ee, llm, mdb):
        sys.modules[mod.__name__] = mod
    return mdb


def _load(name):
    _stub_fast_agent()
    spec = importlib.util.spec_from_file_location("fast_agent_skill_" + name, os.path.join(SCRIPTS, name + ".py"))
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class BwrapArgvTest(unittest.TestCase):
    def setUp(self):
        self.mod = _load("bwrap_env")
        self.env = self.mod.BwrapEnvironment(workdir="task-dir-for-tests")
        self.argv = self.env._argv("/work", None)

    def test_isolation_flags_present(self):
        for flag in ("--unshare-all", "--as-pid-1", "--clearenv", "--die-with-parent",
                     "--new-session", "--cap-drop"):
            self.assertIn(flag, self.argv)

    def test_never_shares_network(self):
        self.assertNotIn("--share-net", self.argv)

    def test_workdir_is_the_only_rw_bind(self):
        binds = [self.argv[i + 1] for i, a in enumerate(self.argv) if a == "--bind"]
        self.assertEqual(binds, [self.env.workdir])
        self.assertEqual(self.argv[self.argv.index("--bind") + 2], "/work")

    def test_usr_read_only(self):
        i = self.argv.index("--ro-bind")
        self.assertEqual(self.argv[i + 1:i + 3], ["/usr", "/usr"])

    def test_cwd_outside_work_falls_back(self):
        argv = self.env._argv("/workfoo", None)
        self.assertEqual(argv[argv.index("--chdir") + 1], "/work")
        argv = self.env._argv("/work/sub", None)
        self.assertEqual(argv[argv.index("--chdir") + 1], "/work/sub")

    def test_default_limits_on(self):
        limits = self.env._limits()
        for part in ("ulimit -f 102400", "ulimit -u 256", "ulimit -v 4194304"):
            self.assertIn(part, limits)

    def test_limits_can_be_lifted(self):
        env = self.mod.BwrapEnvironment(workdir="t", max_file_mb=None, max_procs=None, max_mem_mb=None)
        self.assertEqual(env._limits(), "")

    def test_env_is_opt_in(self):
        env = self.mod.BwrapEnvironment(workdir="t", env={"FOO": "bar"})
        argv = env._argv("/work", None)
        i = argv.index("FOO")
        self.assertEqual(argv[i - 1:i + 2], ["--setenv", "FOO", "bar"])

    def test_drop_escaping_links(self):
        import tempfile
        root = tempfile.mkdtemp(prefix="fa-links-")
        os.symlink("/etc/passwd", os.path.join(root, "abs"))
        os.makedirs(os.path.join(root, "d"))
        os.symlink("../..", os.path.join(root, "d", "up"))
        open(os.path.join(root, "f"), "w").close()
        os.symlink("f", os.path.join(root, "inside"))
        env = self.mod.BwrapEnvironment(workdir=root)
        env._drop_escaping_links()
        self.assertFalse(os.path.lexists(os.path.join(root, "abs")))
        self.assertFalse(os.path.lexists(os.path.join(root, "d", "up")))
        self.assertTrue(os.path.islink(os.path.join(root, "inside")))
        shutil.rmtree(root)


class ExtraModelsTest(unittest.TestCase):
    def setUp(self):
        self.mod = _load("extra_models")
        self.db = sys.modules["fast_agent.llm.model_database"].ModelDatabase
        self.db.registered.clear()

    def test_parse_spec(self):
        self.assertEqual(self.mod.parse_spec("a, b:1000, c:2000:300"),
                         [("a", 131072, 32768), ("b", 1000, 32768), ("c", 2000, 300)])
        self.assertEqual(self.mod.parse_spec(""), [])
        with self.assertRaises(ValueError):
            self.mod.parse_spec("a:1:2:3")

    def test_register_sets_reasoning_content(self):
        self.mod.register("my-model", 5000, 600)
        p = self.db.registered["my-model"]
        self.assertEqual((p.context_window, p.max_output_tokens, p.reasoning), (5000, 600, "reasoning_content"))

    def test_register_from_env(self):
        ids = self.mod.register_from_env({self.mod.ENV_VAR: "x:10:2,y"})
        self.assertEqual(ids, ["x", "y"])
        self.assertEqual(set(self.db.registered), {"x", "y"})


class OverlayExampleTest(unittest.TestCase):
    def test_overlay_has_the_fields_the_docs_promise(self):
        text = open(os.path.join(SCRIPTS, "model-overlays", "reasoning-example.yaml"), encoding="utf-8").read()
        for key in ("name:", "provider: generic", "profile:", "base_url:", "api_key_env:",
                    "reasoning_field: reasoning_effort", "reasoning:", "context_window:", "max_output_tokens:"):
            self.assertIn(key, text)
        self.assertNotIn("api_key:", text.replace("api_key_env:", ""), "keys belong in the environment")


@unittest.skipUnless(os.environ.get("FAST_AGENT_BWRAP_TESTS") == "1" and shutil.which("bwrap") and shutil.which("uv"),
                     "set FAST_AGENT_BWRAP_TESTS=1 with bwrap and uv installed to run the escape tests")
class EscapeTestsIntegration(unittest.TestCase):
    def test_escape_tests_pass(self):
        r = subprocess.run(["uv", "run",  # nosec B603 B607 - fixed argv, uv from PATH, no shell
                            "-q", "--with", "fast-agent-mcp==0.10.78", "--python", "3.12", "python",
                            os.path.join(SCRIPTS, "test_bwrap_env.py")], capture_output=True, text=True, timeout=900)
        self.assertEqual(r.returncode, 0, r.stdout[-2000:] + r.stderr[-2000:])


if __name__ == "__main__":
    unittest.main()
