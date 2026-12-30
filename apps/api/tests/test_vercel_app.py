"""The hosted API leaves out `crawl4ai`, which is too big for Vercel. Every page must work
without it.

Runs in a new Python process, because other tests may have already imported the workflows.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

ENTRY_FILE = Path(__file__).resolve().parents[1] / "vercel_app.py"

# Prints what each page's route returned, as JSON.
SCRIPT = """
import json, os, runpy, sys

sys.modules["crawl4ai"] = None  # makes `import crawl4ai` fail
from fastapi.testclient import TestClient

client = TestClient(runpy.run_path(sys.argv[1])["app"])

def get(path):
    response = client.get(f"/api{path}")
    assert response.status_code == 200, f"{path}: {response.status_code} {response.text}"
    return response.json()

workflows = get("/workflows")
for w in workflows:  # no local data: each database is a file that doesn't exist
    name = w["project"].upper().replace("-", "_")
    os.environ[f"{name}_DATABASE_URL"] = f"sqlite:///{os.getcwd()}/none.db"
print(json.dumps({
    "graphs": {w["project"]: get(f"/workflows/{w['id']}")["graph_mermaid"] for w in workflows},
    "signatures": {
        f"{kind}/{entry['name']}": get(f"/{kind}/{entry['name']}")["signatures"]
        for kind in ("components", "clients")
        for entry in get(f"/{kind}")
    },
    "can_run": get("/coverage/client/llm")["can_run"],
}))
"""


def test_every_page_works_without_crawl4ai(tmp_path):
    hidden = {"ALLOW_TEST_RUNS", "PYTHONPATH", "WORKFLOW_FACTORY_ROOT"}
    env = {k: v for k, v in os.environ.items() if k not in hidden}
    result = subprocess.run(
        [sys.executable, "-c", SCRIPT, str(ENTRY_FILE)],
        cwd=tmp_path,  # it must not depend on the current folder
        env=env | {"METRICS_DATABASE_URL": f"sqlite:///{tmp_path}/none.db"},
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.returncode == 0, result.stderr
    pages = json.loads(result.stdout)

    # The API hides a failed import: the graph or signatures are just empty.
    assert pages["graphs"] and pages["signatures"]
    assert [name for name, graph in pages["graphs"].items() if not graph] == []
    assert [name for name, found in pages["signatures"].items() if not found] == []
    assert pages["can_run"] is False
