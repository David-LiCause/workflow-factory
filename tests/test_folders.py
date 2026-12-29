"""Tests for tests/folders.py: finding what to run."""

from pathlib import Path

import pytest

from tests import folders


@pytest.fixture
def root(tmp_path: Path) -> Path:
    for file in (
        "clients/store/tests/integration/test_store_live.py",
        "clients/files/tests/unit/test_files.py",
        "components/research/evals/eval_research.py",
        "components/store/evals/eval_store.py",
        "workflows/news-digest/evals/eval_digest.py",
    ):
        path = tmp_path / file
        path.parent.mkdir(parents=True)
        path.touch()
        (tmp_path / Path(*Path(file).parts[:2]) / "README.md").touch()
    return tmp_path


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("research", "components/research"),
        ("news-digest", "workflows/news-digest"),
        ("news_digest", "workflows/news-digest"),
        ("components/store", "components/store"),
        ("workflows/news-digest/", "workflows/news-digest"),
    ],
)
def test_finds_folder(root: Path, name: str, expected: str) -> None:
    assert folders.find(name, "evals", root) == root / expected


@pytest.mark.parametrize(
    ("name", "check", "message"),
    [
        ("", "evals", "make evals name=<name>"),
        ("nope", "evals", "is called 'nope'(.|\n)*components/research"),
        ("store", "evals", "name=clients/store or name=components/store"),
        ("files", "evals", "clients/files has no evals. Clients never do."),
        ("files", "integration-test", "clients/files has no integration tests."),
    ],
)
def test_nothing_to_run_exits_with_reason(root: Path, name: str, check: str, message: str) -> None:
    with pytest.raises(SystemExit, match=message):
        folders.find(name, check, root)
