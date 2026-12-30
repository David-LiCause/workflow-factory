"""Tests for utils/run_workflow.py: finding workflows, isolating them, and what a run saves."""

import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
from pydantic import BaseModel

from components.metrics import Metrics
from utils import run_workflow
from utils.folders import ROOT
from utils.metrics import store


def test_finds_every_workflow() -> None:
    folders = {p.parent.relative_to(ROOT).as_posix() for p in _readmes()}
    assert set(run_workflow.graphs()) == folders
    assert run_workflow.find_workflow("irl_events_digest") == "workflows/irl-events-digest"
    with pytest.raises(SystemExit, match="irl-events-digest"):
        run_workflow.find_workflow("nope")


def _readmes() -> list[Path]:
    return sorted((ROOT / "workflows").glob("*/README.md"))


def fake_package(monkeypatch: pytest.MonkeyPatch, context_class: type) -> list[BaseModel]:
    """A workflow package whose graph only records the context it's given."""
    seen: list[BaseModel] = []
    graph = SimpleNamespace(invoke=lambda state, context: seen.append(context) or {})
    monkeypatch.setitem(sys.modules, "fake_flow", SimpleNamespace())
    monkeypatch.setitem(sys.modules, "fake_flow.context", SimpleNamespace(Context=context_class))
    monkeypatch.setitem(sys.modules, "fake_flow.graph", SimpleNamespace(graph=graph))
    return seen


def test_runs_in_temporary_storage_without_email(monkeypatch: pytest.MonkeyPatch) -> None:
    class Context(BaseModel):
        storage_root: str = "real"
        database_url: str = "real"
        send_email: bool = True
        max_items: int = 50

    seen = fake_package(monkeypatch, Context)
    run_workflow.invoke("fake_flow.graph:graph", "/tmp/x")
    assert seen[0].model_dump() == {
        "storage_root": "/tmp/x/storage",
        "database_url": "sqlite:////tmp/x/run.db",
        "send_email": False,
        "max_items": 50,  # other settings keep their defaults
    }


def test_refuses_a_workflow_it_cannot_isolate(monkeypatch: pytest.MonkeyPatch) -> None:
    class Context(BaseModel):
        storage_root: str = "real"

    seen = fake_package(monkeypatch, Context)
    with pytest.raises(ValueError, match="database_url"):
        run_workflow.invoke("fake_flow.graph:graph", "/tmp/x")
    assert seen == []


def test_saves_cost_and_errors(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(store.WRITE_URL_VAR, f"sqlite:///{tmp_path / 'metrics.db'}")
    db = store.open_store()
    state = {"metrics": [Metrics(cost_usd=0.1), Metrics(cost_usd=0.2)], "errors": ["x"]}
    monkeypatch.setattr(run_workflow, "invoke", lambda target, tmp: state)
    assert run_workflow.main("irl-events-digest") == 0
    (run,) = db.read("runs", store.Run)
    assert (run.type, run.target, run.status) == (
        "workflow_run",
        "workflows/irl-events-digest",
        "passed",
    )
    saved = {m.metric: m.value for m in db.read("measurements", store.Measurement)}
    assert saved == {"cost_usd": pytest.approx(0.3), "errors": 1}
