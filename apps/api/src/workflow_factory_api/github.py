"""Start a job on GitHub Actions, and follow it. Each check has its own workflow file."""

from __future__ import annotations

import os
import re
import subprocess
import time
from pathlib import Path
from typing import Any

import httpx

from workflow_factory_api.contracts.coverage import TestRun

API_URL_VAR = "GITHUB_API_URL"
UNIT_TESTS = "unit_tests"
# Each check's file in .github/workflows/, and its run-name without the folder.
JOBS = {
    UNIT_TESTS: ("unit-tests.yml", "Unit tests"),
    "integration_tests": ("integration-tests.yml", "Integration tests"),
    "evals": ("evals.yml", "Evals"),
    "workflow_run": ("run-workflow.yml", "Run workflow"),
}
APPEARS_WITHIN_SECONDS = 15


class GitHubError(Exception):
    """GitHub can't be reached, or refused. The message is safe to show."""


def start(root: Path, folder: str, check: str = UNIT_TESTS) -> TestRun:
    """Start a check on main for one folder, such as `clients/llm`, and return its run. If that
    check is already running for the folder, return that run instead."""
    before = latest(root, folder, check)
    if before and before.status != "completed":
        return before
    body = {"ref": "main", "inputs": {"name": folder}}
    _request(root, check, "POST", "dispatches", json=body)
    # GitHub lists a new run a few seconds after accepting it.
    deadline = time.monotonic() + APPEARS_WITHIN_SECONDS
    while time.monotonic() < deadline:
        run = latest(root, folder, check)
        if run and (before is None or run.id != before.id):
            return run
        time.sleep(1)
    raise GitHubError("GitHub accepted the run but hasn't listed it yet. Reload in a minute.")


def latest(root: Path, folder: str, check: str = UNIT_TESTS) -> TestRun | None:
    """The latest run of a check started from the app (or the Actions page) for this folder."""
    title = f"{JOBS[check][1]}: {folder}"
    params = {"event": "workflow_dispatch", "per_page": 50}
    for run in _request(root, check, "GET", "runs", params=params).json()["workflow_runs"]:
        if run["display_title"] == title:
            return TestRun(
                id=run["id"],
                status="completed" if run["status"] == "completed" else "running",
                url=run["html_url"],
                started_at=run["created_at"],
            )
    return None


def _request(root: Path, check: str, method: str, path: str, **kwargs: Any) -> httpx.Response:
    base = os.environ.get(API_URL_VAR) or "https://api.github.com"
    file, _ = JOBS[check]
    url = f"{base}/repos/{_repository(root)}/actions/workflows/{file}/{path}"
    headers = {"Authorization": f"Bearer {_token()}", "Accept": "application/vnd.github+json"}
    try:
        response = httpx.request(method, url, headers=headers, timeout=15, **kwargs)
    except httpx.HTTPError:
        raise GitHubError("Can't reach GitHub.") from None
    if response.is_error:
        try:
            reason = response.json()["message"]
        except (ValueError, KeyError, TypeError):
            reason = f"status {response.status_code}"
        raise GitHubError(f"GitHub refused: {reason}")
    return response


def _token() -> str:
    """`GITHUB_TOKEN`, else the token of the `gh` command, if you're signed in with it."""
    token = os.environ.get("GITHUB_TOKEN") or _output("gh", "auth", "token")
    if not token:
        raise GitHubError("Not signed in to GitHub: run `gh auth login`, or set GITHUB_TOKEN.")
    return token


def _repository(root: Path) -> str:
    """`GITHUB_REPOSITORY`, else owner/name from the git remote."""
    if name := os.environ.get("GITHUB_REPOSITORY"):
        return name
    remote = _output("git", "-C", str(root), "remote", "get-url", "origin")
    match = re.search(r"github\.com[:/]([^/]+/[^/]+?)(\.git)?$", remote)
    if not match:
        raise GitHubError("Can't tell which GitHub repo this is: set GITHUB_REPOSITORY.")
    return match.group(1)


def _output(*command: str) -> str:
    """What a command prints, or "" if it fails or isn't installed."""
    try:
        return subprocess.run(command, capture_output=True, text=True, timeout=10).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""
