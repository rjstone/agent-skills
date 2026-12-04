"""fast-agent CLI with extra reasoning models registered first (see extra_models.py).

    FAST_AGENT_REASONING_MODELS="my-reasoner:131072:32768" python fa.py go --model generic.my-reasoner ...

Run it with the same interpreter that has fast-agent-mcp, e.g.
    uv run --with fast-agent-mcp --python 3.12 python fa.py go ...
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import extra_models  # noqa: E402

extra_models.register_from_env()
from fast_agent.cli.__main__ import main  # noqa: E402

sys.exit(main())
