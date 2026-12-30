"""Check routes against a temp SQLite file written by `utils.metrics.store`, and a fake GitHub."""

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
README = """# x

## Integration tests

- **Works:** yes.

## Evals

| Metric | What it measures | Target |
| --- | --- | --- |
| `Correct` | Right answers | 90% |
| `duration_s` | Time | 5 s |
| `New` | Not measured yet | 90% |

## Cost metrics

| Metric | What it measures | Target |
| --- | --- | --- |
| `cost_usd` | Cost | TBD |
"""


@pytest.fixture(autouse=True)
def workspace(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A temp workspace with one workflow, two components and a shared database."""
    files = {
        "workflows/news-digest/src/news_digest/__init__.py": "",
        "workflows/news-digest/README.md": README,
        "components/web_research/README.md": README,
        "components/web_research/evals/eval_x.py": "",
        "components/web_research/tests/integration/test_x.py": "",
        "components/web_scraper/README.md": README.split("## Evals")[0]
        + "## Evals\n\n**Not applicable:** no AI.\n\n## Cost metrics"
        + README.split("## Cost metrics")[1],
        "components/web_scraper/tests/integration/test_x.py": "",
        "langgraph.json": json.dumps(
            {
                "dependencies": ["./workflows/news-digest"],
                "graphs": {"news": "news_digest.digest.graph:graph"},
            }
        ),
    }
    for path, text in files.items():
        (tmp_path / path).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / path).write_text(text)
    monkeypatch.setenv(registry.ROOT_VAR, str(tmp_path))
    monkeypatch.setenv(coverage.URL_VAR, f"sqlite:///{tmp_path / 'shared.db'}")
    monkeypatch.setenv(coverage.CAN_RUN_VAR, "1")
    monkeypatch.setenv("GITHUB_TOKEN", "secret-token")
    monkeypatch.setenv("GITHUB_REPOSITORY", "o/r")
    return tmp_path


def save(
    workspace: Path,
    check: str,
    folder: str,
    values: dict[str, float],
    day: int = 0,
    tests: tuple[int, int] | None = None,
    **changes: Any,
) -> None:
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv(store.WRITE_URL_VAR, f"sqlite:///{workspace / 'shared.db'}")
        db = store.open_store()
    fields = {"branch": "main", "status": "passed", "cost_usd": 0.5} | changes
    run = store.Run(
        id=f"{check}-{folder}-{day}",
        type=check,
        target=folder,
        commit_sha="abc",
        started_at=START + timedelta(days=day),
        **fields,
    )
    db.upsert("runs", [run])
    key = store.key(run, folder)
    db.upsert(
        "measurements",
        [store.Measurement(**key, metric=m, value=v, target=None) for m, v in values.items()],
    )
    if tests:
        db.upsert("test_results", [store.TestResults(**key, passed=tests[0], failed=tests[1])])
    db.close()


def get(path: str) -> dict:
    response = client.get(f"/api/checks/{path}")
    assert response.status_code == 200
    return response.json()


def test_evals_show_every_metric_and_which_missed(workspace: Path) -> None:
    values = {"Correct": 0.8, "duration_s": 4, "cost_usd": 0.05, "cases": 10, "crashed_cases": 1}
    save(workspace, "evals", "components/web_research", values, day=1)
    save(workspace, "evals", "components/web_research", {"Correct": 1}, day=2, branch="mine")
    save(workspace, "evals", "components/web_research", {}, day=3, status="failed")  # no results
    body = get("component/web_research/evals")
    assert [(m["name"], m["value"], m["missed"]) for m in body["metrics"]] == [
        ("Correct", 0.8, True),
        ("duration_s", 4, False),  # under its target
        ("New", None, False),
    ]
    assert (body["latest"]["cases"], body["latest"]["crashed_cases"]) == (10, 1)
    assert body["latest"]["cost_usd"] == 0.5
    assert body["can_run"] is True


def test_where_the_cost_comes_from(workspace: Path) -> None:
    save(workspace, "evals", "components/web_research", {"cost_usd": 0.05})
    save(workspace, "evals", "workflows/news-digest", {"cost_usd": 0.1})
    save(workspace, "workflow_run", "workflows/news-digest", {"cost_usd": 0.9, "errors": 2})
    component = get("component/web_research/cost")
    assert (component["check"], component["metrics"][0]["value"]) == ("evals", 0.05)
    workflow = get("workflow/news-digest/cost")
    assert (workflow["check"], workflow["metrics"][0]["value"]) == ("workflow_run", 0.9)
    assert workflow["latest"]["errors"] == 2
    assert get("component/web_scraper/cost")["check"] == "integration_tests"


def test_integration_tests_count_passed_and_failed(workspace: Path) -> None:
    folder = "components/web_scraper"
    save(workspace, "integration_tests", folder, {}, tests=(3, 1), status="failed", cost_usd=None)
    body = get("component/web_scraper/integration")
    assert (body["latest"]["tests_passed"], body["latest"]["tests_failed"]) == (3, 1)
    assert (body["latest"]["cost_usd"], body["metrics"]) == (None, [])


def test_not_applicable_gives_the_reason_and_cannot_run() -> None:
    body = get("component/web_scraper/evals")
    assert (body["not_applicable"], body["can_run"], body["latest"]) == ("no AI.", False, None)
    assert client.post("/api/checks/component/web_scraper/evals/runs").status_code == 404


def test_disabled_tests_give_the_reason_and_cannot_run(workspace: Path) -> None:
    readme = workspace / "components/web_scraper/README.md"
    bullet = "- **Works:** yes."
    readme.write_text(README.replace(bullet, f"{bullet}\n\n**Disabled for now:** one test."))
    body = get("component/web_scraper/integration")
    assert (body["disabled"], body["all_disabled"], body["can_run"]) == ("one test.", False, True)
    readme.write_text(README.replace(bullet, f"**Disabled for now:** no key.\n\n{bullet}"))
    body = get("component/web_scraper/integration")
    assert (body["disabled"], body["all_disabled"], body["can_run"]) == ("no key.", True, False)


def test_nothing_to_run_and_no_results_yet() -> None:
    assert get("workflow/news-digest/evals")["can_run"] is False  # it has no eval files
    assert get("workflow/news-digest/cost")["can_run"] is True
    assert get("workflow/news-digest/cost")["latest"] is None


def test_unknown_name_404() -> None:
    assert client.get("/api/checks/component/nope/evals").status_code == 404
    assert client.get("/api/checks/component/nope/evals/runs/latest").status_code == 404
    assert client.post("/api/checks/component/nope/evals/runs").status_code == 404


def test_start_then_follow_a_run(monkeypatch: pytest.MonkeyPatch) -> None:
    runs: list[dict[str, Any]] = []
    started: list[dict[str, Any]] = []

    def request(method: str, url: str, **kwargs: Any) -> httpx.Response:
        assert "/repos/o/r/actions/workflows/" in url
        if method == "GET":
            return httpx.Response(200, json={"workflow_runs": runs if "/evals.yml/" in url else []})
        assert "/evals.yml/" in url
        started.append(kwargs["json"])
        inputs = kwargs["json"]["inputs"]
        run = {"id": len(started), "display_title": f"Evals: {inputs['name']}"}
        run |= {"status": "queued", "html_url": "https://x", "created_at": START.isoformat()}
        runs.insert(0, run)
        return httpx.Response(204)

    monkeypatch.setattr(httpx, "request", request)
    path = "/api/checks/component/web_research"
    first = client.post(f"{path}/evals/runs").json()
    assert first["status"] == "running"
    assert client.post(f"{path}/cost/runs").json() == first  # the same check: not started twice
    assert started == [{"ref": "main", "inputs": {"name": "components/web_research"}}]
    assert client.get(f"{path}/integration/runs/latest").json() is None  # another check


def test_run_is_refused_when_hosted_or_from_another_site(monkeypatch: pytest.MonkeyPatch) -> None:
    path = "/api/checks/component/web_research/evals/runs"
    assert client.post(path, headers={"Sec-Fetch-Site": "cross-site"}).status_code == 403
    monkeypatch.delenv(coverage.CAN_RUN_VAR)
    assert client.post(path).status_code == 403


@pytest.mark.parametrize("check", ["integration_tests", "evals", "workflow_run"])
def test_job_title_matches_the_workflow_file(check: str) -> None:
    file, title = github.JOBS[check]
    job = Path(__file__).resolve().parents[3] / ".github/workflows" / file
    assert f'run-name: "{title}: ${{{{ inputs.name }}}}"' in job.read_text()
