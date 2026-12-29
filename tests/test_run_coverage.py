"""Tests for tests/run_coverage.py: totals per folder, and what a run saves."""

from pathlib import Path
from typing import Any

import pytest

from metrics import store
from tests import run_coverage


def report(**files: tuple[int, int]) -> dict[str, Any]:
    return {
        "files": {
            path: {"summary": {"covered_lines": covered, "num_statements": total}}
            for path, (covered, total) in files.items()
        }
    }


def test_totals_each_folder_without_tests_and_evals() -> None:
    files = {
        "clients/llm/llm.py": (8, 10),
        "clients/llm/prices.py": (1, 10),
        "clients/llm/tests/unit/test_llm.py": (50, 50),
        "components/metrics.py": (5, 5),
        "workflows/news-digest/src/news_digest/models.py": (3, 3),
        "workflows/news-digest/evals/eval_digest.py": (0, 9),
    }
    rows = run_coverage.by_folder(report(**files), ["clients/llm", "workflows/news-digest"], "r1")
    assert [(r.kind, r.name, r.lines_covered, r.lines_total, r.percent) for r in rows] == [
        ("client", "llm", 9, 20, 45.0),
        ("workflow", "news-digest", 3, 3, 100.0),
    ]


def test_folder_with_no_measured_code_is_an_error() -> None:
    with pytest.raises(ValueError, match="clients/llm"):
        run_coverage.by_folder(report(), ["clients/llm"], "r1")


def test_failed_tests_save_a_failed_run_without_coverage(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def fail() -> dict[str, Any]:
        raise run_coverage.TestsFailed

    monkeypatch.setenv(store.WRITE_URL_VAR, f"sqlite:///{tmp_path / 'metrics.db'}")
    monkeypatch.setattr(run_coverage, "measure", fail)
    assert run_coverage.main() == 1
    db = store.open_store()
    assert [r.status for r in db.read("runs", store.Run)] == ["failed"]
    assert db.read("coverage", store.Coverage) == []
