"""Coverage route against temp SQLite files written by `metrics.store`, as `make coverage` does."""

from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from metrics import store
from workflow_factory_api.main import app
from workflow_factory_api.routes.coverage import URL_VAR

client = TestClient(app)
START = datetime(2026, 12, 1, tzinfo=UTC)


@pytest.fixture
def url(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> str:
    url = f"sqlite:///{tmp_path / 'metrics.db'}"
    monkeypatch.setenv(URL_VAR, url)
    monkeypatch.setenv(store.WRITE_URL_VAR, url)
    return url


def save(run_id: str, day: int, status: str, kind: str, name: str, covered: int) -> None:
    db = store.open_store()
    run = store.Run(
        id=run_id,
        type="unit_tests",
        target="all",
        branch="my-branch",
        commit_sha=f"sha-{run_id}",
        status=status,
        started_at=START + timedelta(days=day),
    )
    row = store.Coverage(
        run_id=run_id, kind=kind, name=name, lines_covered=covered, lines_total=100, percent=covered
    )
    db.upsert("runs", [run])
    db.upsert("coverage", [row])
    db.close()


def test_latest_passed_run(url: str) -> None:
    save("new", 2, "passed", "client", "llm", 90)
    save("old", 1, "passed", "client", "llm", 50)
    save("broken", 3, "failed", "client", "llm", 10)
    body = client.get("/api/coverage/client/llm").json()
    assert (
        datetime.fromisoformat(body["latest"].pop("run_at")).date() == datetime(2026, 12, 3).date()
    )
    assert body == {
        "kind": "client",
        "name": "llm",
        "latest": {
            "percent": 90,
            "lines_covered": 90,
            "lines_total": 100,
            "branch": "my-branch",
            "commit_sha": "sha-new",
        },
    }


def test_workflow_uses_its_folder_name(url: str) -> None:
    save("r", 1, "passed", "workflow", "irl-events-digest", 80)
    body = client.get("/api/coverage/workflow/irl-events-digest").json()
    assert body["latest"]["percent"] == 80


def test_no_data_before_the_first_run(url: str) -> None:
    response = client.get("/api/coverage/component/web_scraper")
    assert response.status_code == 200
    assert response.json()["latest"] is None


@pytest.mark.parametrize("path", ["client/nope", "component/llm", "workflow/irl_events_digest"])
def test_unknown_name_404(url: str, path: str) -> None:
    assert client.get(f"/api/coverage/{path}").status_code == 404


def test_unreachable_database_503(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(URL_VAR, "postgresql+psycopg://u:secret@127.0.0.1:1/x")
    response = client.get("/api/coverage/client/llm")
    assert response.status_code == 503
    assert "secret" not in response.text
