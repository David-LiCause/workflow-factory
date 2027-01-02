"""Security rules for this repo alone. test_security.py has the ones it shares."""

import json
from pathlib import Path

import yaml

ROOT = Path(__file__).parents[2]
GATE = "pr-manual-approval-gate.yml"  # test_security.py checks the one secret it uses
WORKFLOWS = {
    file.name: yaml.load(file.read_text(), yaml.BaseLoader)
    for file in sorted((ROOT / ".github/workflows").glob("*.y*ml"))
    if file.name != GATE
}


def test_secrets_only_go_to_jobs_with_an_environment_and_never_to_a_pull_request():
    """An environment's secrets are only given to code on main."""
    for name, workflow in WORKFLOWS.items():
        assert "secrets." not in json.dumps({**workflow, "jobs": {}}), name
        for job in workflow["jobs"].values():
            if "secrets." not in json.dumps(job):
                continue
            assert job.get("environment"), f"{name}: {job['name']} should name an environment"
            if {"pull_request", "workflow_call"} & set(workflow["on"]):
                assert job["if"] == "github.event_name != 'pull_request'", name


def test_the_checks_that_the_ruleset_requires_always_run():
    names = [job["name"] for job in WORKFLOWS["unit-tests.yml"]["jobs"].values()]
    assert names[:4] == ["Lint", "Unit tests", "Conformance tests", "Security"]
