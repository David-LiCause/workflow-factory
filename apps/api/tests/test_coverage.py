"""Coverage routes against temp SQLite files written by `metrics.store`, as `make coverage` does."""

import json
import subprocess
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from metrics import store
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


def test_main_shows_the_latest_finished_run_on_main(workspace: Path) -> None:
    shared = workspace / "shared.db"
    save(shared, "old", day=1)
    save(shared, "new", day=2, status="failed", failed=1)
    save(shared, "running", day=3, status="running")
    save(shared, "other-branch", day=4, branch="my-branch")
    body = get()
    assert datetime.fromisoformat(body["main"].pop("run_at")) == START + timedelta(days=2)
    assert body["main"] == {
        "percent": 90,
        "lines_covered": 9,
        "lines_total": 10,
        "tests_passed": 5,
        "tests_failed": 1,
        "branch": "main",
        "commit_sha": "sha-new",
    }
    assert body["local"] is None


def test_local_shows_any_branch(workspace: Path) -> None:
    save(local_db(workspace), "mine", branch="my-branch")
    body = get()
    assert body["local"]["branch"] == "my-branch"
    assert body["main"] is None


def test_runs_saved_before_tests_were_counted(workspace: Path) -> None:
    import sqlite3

    save(workspace / "shared.db", "old")
    with sqlite3.connect(workspace / "shared.db") as conn:
        conn.execute("drop table test_results")
    assert get()["main"]["tests_passed"] is None
    assert get()["main"]["percent"] == 90


def test_workflow_uses_its_folder_name(workspace: Path) -> None:
    save(workspace / "shared.db", "r", kind="workflow", name="news-digest")
    assert get("workflow/news-digest")["main"]["percent"] == 90


@pytest.mark.parametrize("path", ["client/nope", "component/llm", "workflow/news"])
def test_unknown_name_404(path: str) -> None:
    assert client.get(f"/api/coverage/{path}").status_code == 404
    assert client.post(f"/api/coverage/{path}/runs").status_code == 404


def test_unreachable_database_still_shows_local(
    workspace: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    save(local_db(workspace), "mine")
    monkeypatch.setenv(coverage.URL_VAR, "postgresql+psycopg://u:secret@127.0.0.1:1/x")
    body = get()
    assert "Can't read" in body["main_error"]
    assert "secret" not in str(body)
    assert body["local"]["commit_sha"] == "sha-mine"


def test_run_returns_the_new_result(workspace: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (workspace / ".env").write_text("SOME_KEY=from-env-file\n")
    monkeypatch.setenv("SOME_KEY", "from-env-file")
    monkeypatch.setenv(store.WRITE_URL_VAR, "postgresql://shared")
    calls = []

    def run(command: list[str], **kwargs: object) -> SimpleNamespace:
        calls.append((command, kwargs))
        save(local_db(workspace), "mine", status="failed", failed=2)
        return SimpleNamespace(returncode=1)

    monkeypatch.setattr(subprocess, "run", run)
    response = client.post("/api/coverage/client/llm/runs")
    assert response.status_code == 200
    assert response.json()["local"]["tests_failed"] == 2
    ((command, kwargs),) = calls
    assert command[1:] == ["-m", "tests.run_coverage", "clients/llm"]
    assert not {"SOME_KEY", store.WRITE_URL_VAR} & set(kwargs["env"])


def test_run_that_could_not_start_is_an_error(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: SimpleNamespace(returncode=2))
    assert client.post("/api/coverage/client/llm/runs").status_code == 500


def test_only_one_run_at_a_time() -> None:
    with coverage._running:
        assert client.post("/api/coverage/client/llm/runs").status_code == 409


def test_run_is_refused_when_hosted_or_from_another_site(monkeypatch: pytest.MonkeyPatch) -> None:
    headers = {"Sec-Fetch-Site": "cross-site"}
    assert client.post("/api/coverage/client/llm/runs", headers=headers).status_code == 403
    monkeypatch.delenv(coverage.CAN_RUN_VAR)
    assert client.post("/api/coverage/client/llm/runs").status_code == 403
    assert get()["can_run"] is False
