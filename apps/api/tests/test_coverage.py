"""Coverage routes against temp SQLite files written by `utils.metrics.store`, as
`make coverage` does, and a fake GitHub."""

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient

from utils.metrics import store
from workflow_factory_api import github
from workflow_factory_api.main import app
from workflow_factory_api.routes import coverage
from workflow_factory_api.workflows import registry

client = TestClient(app)
START = datetime(2026, 12, 1, tzinfo=UTC)


@pytest.fixture(autouse=True)
def workspace(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A temp workspace with one workflow, a shared database and a local one."""
    (tmp_path / "workflows/news-digest/src/news_digest").mkdir(parents=True)
    config = {
        "dependencies": ["./workflows/news-digest"],
        "graphs": {"news": "news_digest.digest.graph:graph"},
    }
    (tmp_path / "langgraph.json").write_text(json.dumps(config))
    monkeypatch.setenv(registry.ROOT_VAR, str(tmp_path))
    monkeypatch.setenv(coverage.URL_VAR, f"sqlite:///{tmp_path / 'shared.db'}")
    monkeypatch.setenv(coverage.CAN_RUN_VAR, "1")
    monkeypatch.setenv("GITHUB_TOKEN", "secret-token")
    monkeypatch.setenv("GITHUB_REPOSITORY", "o/r")
    return tmp_path


def save(
    path: Path,
    run_id: str,
    day: int = 0,
    status: str = "passed",
    branch: str = "main",
    kind: str = "client",
    name: str = "llm",
    failed: int = 0,
) -> None:
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv(store.WRITE_URL_VAR, f"sqlite:///{path}")
        db = store.open_store()
    run = store.Run(
        id=run_id,
        type="unit_tests",
        target="all",
        branch=branch,
        commit_sha=f"sha-{run_id}",
        actions_url=f"https://github.com/o/r/actions/runs/{run_id}",
        status=status,
        started_at=START + timedelta(days=day),
    )
    key = {"run_id": run_id, "kind": kind, "name": name}
    db.upsert("runs", [run])
    db.upsert("coverage", [store.Coverage(**key, lines_covered=9, lines_total=10, percent=90)])
    db.upsert("test_results", [store.TestResults(**key, passed=5, failed=failed)])
    db.close()


def local_db(workspace: Path) -> Path:
    return workspace / "data/db/metrics/metrics.db"


def get(path: str = "client/llm") -> dict:
    response = client.get(f"/api/coverage/{path}")
    assert response.status_code == 200
    return response.json()


def test_latest_finished_run_on_main(workspace: Path) -> None:
    shared = workspace / "shared.db"
    save(shared, "old", day=1)
    save(shared, "new", day=2, status="failed", failed=1)
    save(shared, "running", day=3, status="running")
    save(shared, "other-branch", day=4, branch="my-branch")
    body = get()
    assert datetime.fromisoformat(body["latest"].pop("run_at")) == START + timedelta(days=2)
    assert body["latest"] == {
        "percent": 90,
        "lines_covered": 9,
        "lines_total": 10,
        "tests_passed": 5,
        "tests_failed": 1,
        "branch": "main",
        "commit_sha": "sha-new",
        "actions_url": "https://github.com/o/r/actions/runs/new",
        "parts": [],
    }
    assert body["can_run"] is True


def test_without_a_shared_database_shows_local_runs(
    workspace: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    save(local_db(workspace), "mine", branch="my-branch")
    assert get()["latest"] is None
    monkeypatch.delenv(coverage.URL_VAR)
    assert get()["latest"]["branch"] == "my-branch"
    assert get()["can_run"] is False


def test_runs_saved_before_tests_were_counted(workspace: Path) -> None:
    import sqlite3

    save(workspace / "shared.db", "old")
    with sqlite3.connect(workspace / "shared.db") as conn:
        conn.execute("drop table test_results")
    assert get()["latest"]["tests_passed"] is None
    assert get()["latest"]["percent"] == 90


def test_workflow_adds_up_the_parts_it_uses(workspace: Path) -> None:
    (workspace / "workflows/news-digest/src/news_digest/nodes.py").write_text(
        "from clients.llm import LLM\nfrom clients.storage import Storage\n"
    )
    for name in ("llm", "storage"):
        (workspace / "clients" / name).mkdir(parents=True)
        (workspace / "clients" / name / "README.md").touch()
    shared = workspace / "shared.db"
    save(shared, "r", day=1, kind="workflow", name="news-digest")
    save(shared, "r", day=1, kind="client", name="llm", failed=2)
    save(shared, "r", day=1, kind="client", name="database")  # not used by the workflow
    save(shared, "later", day=2, kind="client", name="llm")  # another run
    latest = get("workflow/news-digest")["latest"]
    assert [(p["name"], p["tests_failed"]) for p in latest["parts"]] == [
        ("news-digest", 0),
        ("llm", 2),  # storage has no results in this run
    ]
    assert (latest["lines_covered"], latest["lines_total"], latest["percent"]) == (18, 20, 90)
    assert (latest["tests_passed"], latest["tests_failed"]) == (10, 2)


@pytest.mark.parametrize("path", ["client/nope", "component/llm", "workflow/news"])
def test_unknown_name_404(path: str) -> None:
    assert client.get(f"/api/coverage/{path}").status_code == 404
    assert client.post(f"/api/coverage/{path}/runs").status_code == 404


def test_unreachable_database_503(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(coverage.URL_VAR, "postgresql+psycopg://u:secret@127.0.0.1:1/x")
    response = client.get("/api/coverage/client/llm")
    assert response.status_code == 503
    assert "secret" not in response.text


class FakeGitHub:
    """Lists runs, and adds one when the job is started."""

    def __init__(self) -> None:
        self.runs: list[dict[str, Any]] = []
        self.started: list[dict[str, Any]] = []

    def add(self, title: str, status: str = "queued") -> None:
        run = {"id": len(self.runs) + 1, "display_title": title, "status": status}
        run |= {"html_url": "https://github.com/run", "created_at": START.isoformat()}
        self.runs.insert(0, run)  # newest first

    def request(self, method: str, url: str, **kwargs: Any) -> httpx.Response:
        assert "/repos/o/r/actions/workflows/unit-tests.yml/" in url
        if method == "GET":
            return httpx.Response(200, json={"workflow_runs": self.runs})
        self.started.append(kwargs["json"])
        self.add(f"Unit tests: {kwargs['json']['inputs']['name']}")
        return httpx.Response(204)


@pytest.fixture
def fake_github(monkeypatch: pytest.MonkeyPatch) -> FakeGitHub:
    fake = FakeGitHub()
    monkeypatch.setattr(httpx, "request", fake.request)
    return fake


def test_start_then_follow_a_run(fake_github: FakeGitHub) -> None:
    fake_github.add("Unit tests: clients/llm", status="completed")
    fake_github.add("Unit tests: clients/storage")
    started = client.post("/api/coverage/client/llm/runs").json()
    assert (started["id"], started["status"]) == (3, "running")
    assert fake_github.started == [{"ref": "main", "inputs": {"name": "clients/llm"}}]
    fake_github.runs[0]["status"] = "completed"
    assert client.get("/api/coverage/client/llm/runs/latest").json()["status"] == "completed"


def test_start_while_running_returns_the_same_run(fake_github: FakeGitHub) -> None:
    first = client.post("/api/coverage/client/llm/runs").json()
    assert client.post("/api/coverage/client/llm/runs").json() == first
    assert len(fake_github.started) == 1


def test_no_run_yet(fake_github: FakeGitHub) -> None:
    fake_github.add("Unit tests: all")
    assert client.get("/api/coverage/client/llm/runs/latest").json() is None


def test_github_refusal_is_explained(monkeypatch: pytest.MonkeyPatch) -> None:
    refusal = httpx.Response(422, json={"message": "No workflow_dispatch trigger"})
    monkeypatch.setattr(httpx, "request", lambda *a, **k: refusal)
    response = client.post("/api/coverage/client/llm/runs")
    assert response.status_code == 502
    assert "No workflow_dispatch trigger" in response.text
    assert "secret-token" not in response.text


def test_run_is_refused_when_hosted_or_from_another_site(
    fake_github: FakeGitHub, monkeypatch: pytest.MonkeyPatch
) -> None:
    headers = {"Sec-Fetch-Site": "cross-site"}
    assert client.post("/api/coverage/client/llm/runs", headers=headers).status_code == 403
    monkeypatch.delenv(coverage.CAN_RUN_VAR)
    assert client.post("/api/coverage/client/llm/runs").status_code == 403
    assert get()["can_run"] is False
    assert fake_github.started == []


def test_job_title_matches_the_workflow_file() -> None:
    file, title = github.JOBS[github.UNIT_TESTS]
    job = Path(__file__).resolve().parents[3] / ".github/workflows" / file
    assert f'run-name: "{title}: ${{{{ inputs.name ||' in job.read_text()
