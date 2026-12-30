"""The API as Vercel runs it: from source, without installing the workspace's own packages.

The API reads READMEs and `langgraph.json` from the repo, and installed packages leave those out.
"""

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

sys.path[:0] = [
    str(folder) for folder in (ROOT, ROOT / "apps/api/src", *sorted(ROOT.glob("workflows/*/src")))
]
os.environ.setdefault("WORKFLOW_FACTORY_ROOT", str(ROOT))

from workflow_factory_api.main import app  # noqa: E402 - needs the paths above

__all__ = ["app"]
