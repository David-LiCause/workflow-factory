"""Security rules that pipeline-factory and workflow-factory share.

This file is the same in both, so change them together. It only reads files, and never imports the
repo's code. Rules for this repo alone are in test_security_repo.py.
"""

import json
import re
import subprocess
import tomllib
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).parents[2]
GATE = "pr-manual-approval-gate.yml"
SETTINGS_LOGIN = "REPO_SETTINGS_READ_TOKEN"
PYPROJECT = tomllib.loads((ROOT / "pyproject.toml").read_text())
# BaseLoader keeps every value as text, so the key `on` isn't read as true.
WORKFLOWS = {
    file.name: yaml.load(file.read_text(), yaml.BaseLoader)
    for file in sorted((ROOT / ".github/workflows").glob("*.y*ml"))
}


def in_git() -> list[str]:
    """Every file in git, and new ones that aren't ignored."""
    command = ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"]
    listed = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, check=True).stdout
    return [path for path in listed.split("\0") if path and (ROOT / path).is_file()]


FILES = in_git()


def text(path: str) -> str:
    return (ROOT / path).read_text(errors="ignore")


# Packages


def test_python_packages_come_from_pypi():
    for package in tomllib.loads(text("uv.lock"))["package"]:
        source = package["source"]
        if "editable" in source or "virtual" in source:  # this repo's own code
            continue
        assert source == {"registry": "https://pypi.org/simple"}, package["name"]
        for file in [*package.get("wheels", []), *filter(None, [package.get("sdist")])]:
            assert file["url"].startswith("https://files.pythonhosted.org/"), package["name"]


def test_web_packages_come_from_npm():
    for name, package in json.loads(text("apps/web/package-lock.json"))["packages"].items():
        if name and "inBundle" not in package:  # not the web app, or part of another package
            assert package["resolved"].startswith("https://registry.npmjs.org/"), name
            assert package["integrity"], name


def test_new_releases_wait_a_week():
    assert PYPROJECT["tool"]["uv"]["exclude-newer"] == "7 days"


def test_every_workflow_uses_the_same_uv():
    versions = {
        f"{file}, {job}": step.get("with", {}).get("version", "")
        for file, workflow in WORKFLOWS.items()
        for job, settings in workflow["jobs"].items()
        for step in settings.get("steps", [])
        if step.get("uses", "").startswith("astral-sh/setup-uv@")
    }
    assert versions
    loose = [job for job, given in versions.items() if not re.fullmatch(r"\d+\.\d+\.\d+", given)]
    assert not loose, f"Give setup-uv an exact version in {loose}"
    assert len(set(versions.values())) == 1, versions


# Workflows


def test_only_the_gate_uses_pull_request_target():
    """It runs with the repo's own permissions, on any pull request."""
    used_by = [name for name, flow in WORKFLOWS.items() if "pull_request_target" in flow["on"]]
    assert used_by == [GATE]


def test_the_gate_never_fetches_the_pull_requests_code():
    for name, job in WORKFLOWS[GATE]["jobs"].items():
        assert "uses" not in job, name
        for step in job["steps"]:
            assert "uses" not in step, name
            fetches = r"\bgit\b|gh pr (checkout|diff)|gh repo clone|\bcurl\b|\bwget\b"
            assert not re.search(fetches, step["run"]), name


def test_only_the_collaborators_check_can_read_the_repos_settings():
    job = WORKFLOWS[GATE]["jobs"]["collaborators"]
    assert (job["name"], job["environment"]) == ("Collaborators only", "repo-settings")
    assert job["permissions"] == {}
    (step,) = job["steps"]
    # A skipped job counts as passed, and so does one that may fail.
    assert not {"if", "needs", "continue-on-error"} & {*job, *step}
    assert step["env"]["GH_TOKEN"] == f"${{{{ secrets.{SETTINGS_LOGIN} }}}}"

    everything = json.dumps(WORKFLOWS)
    assert everything.count(SETTINGS_LOGIN) == 2, "Only its env and its error message name it"
    assert everything.count('"repo-settings"') == 1
    assert json.dumps(WORKFLOWS[GATE]).count("secrets.") == 1, "The gate needs no other secret"


def test_every_secret_is_used_by_name():
    """Passing on all of them at once would hide which job gets which."""
    for name, workflow in WORKFLOWS.items():
        content = json.dumps(workflow)
        assert not re.search(r"toJSON\(\s*secrets|secrets\s*\[", content, re.I), name
        assert all(job.get("secrets") != "inherit" for job in workflow["jobs"].values()), name


def test_no_comment_turns_off_a_workflow_check():
    workflows = [path for path in FILES if path.startswith(".github/")]
    found = [path for path in workflows if "zizmor: ignore" in text(path)]
    assert not found, "Exceptions go in .github/zizmor.yml"


# Secrets

SECRET_FILES = re.compile(
    r"""(^|/)(
        \.env(\.(?!example$)[^/]*)?   # .env and .env.local, but not .env.example
      | [^/]*\.(tfvars|tfstate|pem|key|p12|pfx|jks)(\.(?!example$)[^/]*)?
      | id_(rsa|dsa|ecdsa|ed25519)
      | \.(netrc|npmrc|pypirc|pgpass)
      | secrets\.toml
      | [^/]*(credentials|service[-_]account)[^/]*\.json
    )$""",
    re.VERBOSE,
)


def test_no_file_that_holds_secrets_is_in_git():
    assert not [path for path in FILES if SECRET_FILES.search(path)]


def holds_a_password(content: str) -> bool:
    """Whether .gitleaks.toml would find a database address with a real password in this."""
    rules = tomllib.loads(text(".gitleaks.toml"))["rules"]
    (rule,) = [rule for rule in rules if rule["id"] == "database-url-password"]
    example = rule["allowlists"][0]["regexes"][0]
    return any(not re.search(example, found[0]) for found in re.finditer(rule["regex"], content))


@pytest.mark.parametrize(
    ("host", "refused"),
    [
        ("db.abc.supabase.co", True),
        ("aws-0.pooler.supabase.com:6543", True),
        ("db.example.com", False),
        ("localhost", False),
        ("127.0.0.1:5432", False),
        ("<pooler-host>", False),
    ],
)
def test_the_secret_scan_knows_a_real_database_address(host, refused):
    password = "made-up-" * 2  # put together here, so that this file passes its own check
    assert holds_a_password(f"postgresql+psycopg://writer:{password}@{host}/postgres") == refused


def test_no_database_address_in_git_has_a_password():
    assert not [path for path in FILES if holds_a_password(text(path))]


def test_the_secret_scan_keeps_its_default_rules():
    assert tomllib.loads(text(".gitleaks.toml"))["extend"] == {"useDefault": True}


# Database migrations


def migration_problems(sql: str) -> list[str]:
    """What a migration does that Supabase could make public."""
    sql = re.sub(r"--[^\n]*|/\*.*?\*/", " ", sql, flags=re.S).lower().replace('"', "")
    problems = []
    created = r"create\s+(?:or\s+replace\s+)?(?:unlogged\s+|materialized\s+)?(?:table|view)\s+"
    for name in re.findall(created + r"(?:if\s+not\s+exists\s+)?([\w.]+)", sql):
        if "." not in name or name.startswith("public."):
            problems.append(f"{name} needs its own schema, because Supabase can expose public")
    if re.search(r"set\s+schema\s+public\b", sql):
        problems.append("it moves something to the public schema")
    for roles in re.findall(r"\bgrant\b[^;]*?\bto\s+([^;]+)", sql):
        if public := {"anon", "authenticated", "public"} & set(re.findall(r"\w+", roles)):
            problems.append(f"it gives access to {', '.join(sorted(public))}")
    if re.search(r"\bpassword\s+'", sql):
        problems.append("it holds a password. Set it by hand instead")
    return problems


MIGRATIONS = [path for path in FILES if re.search(r"(^|/)migrations/.*\.sql$", path)]


def test_there_are_migrations_to_check():
    assert MIGRATIONS


@pytest.mark.parametrize("path", MIGRATIONS)
def test_migrations_keep_their_tables_private(path):
    assert migration_problems(text(path)) == []


@pytest.mark.parametrize(
    "sql",
    [
        "create table runs (id text);",
        "CREATE TABLE IF NOT EXISTS public.runs (id text);",
        'create view "public"."runs" as select 1;',
        "alter table metrics.runs set schema public;",
        "grant select on all tables in schema metrics to metrics_reader, anon;",
        "alter default privileges in schema metrics grant select on tables to authenticated;",
        "create role reader with login password 'made-up';",
    ],
)
def test_a_migration_that_makes_something_public_is_refused(sql):
    assert migration_problems(sql)
