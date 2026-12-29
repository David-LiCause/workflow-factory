"""Tests for tests/run_integration.py."""

from pathlib import Path

from tests.run_integration import command


def test_command_runs_only_that_folder(tmp_path: Path) -> None:
    assert command(tmp_path / "clients/store")[1:] == [
        *("-m", "pytest", "-v", "-m", "integration"),
        str(tmp_path / "clients/store/tests/integration"),
    ]
