"""Conformance tests: every workflow project follows standards/docs/workflow.md and the template.

Run: `make conformance-test`. Each test runs once per project under workflows/; a failure names
the project and what to fix. Header, section and test-file helpers come from test_components.py.

To check another repo's workflows, set WORKFLOW_ROOT to its root (see standards/docs/workflow.md).
"""

from __future__ import annotations

import importlib.util
import re
from fnmatch import fnmatchcase
from pathlib import Path
from types import ModuleType

import pytest
from pydantic import BaseModel, ConfigDict, ValidationError

HERE = Path(__file__).parent


def _load(name: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(f"_conformance_{name}", HERE / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


interface = _load("workflow_interface")
shared = _load("test_components")  # README parsing and test-file helpers

TEMPLATE = interface.STANDARDS_ROOT / "standards/templates/workflow/{{project}}"
DOCS = ("README.md", "AGENTS.md")
REQUIRED_SECTIONS = {
    file: [
        title
        for title, _ in shared.sections(
            shared.split_header((TEMPLATE / f"{file}.jinja").read_text())[1]
        )
    ]
    for file in DOCS
}
WORKFLOW_FILES = ("__init__.py", "__main__.py", "graph.py", "state.py", "nodes.py")


class Header(BaseModel):
    """The AGENTS.md header: which test types the project needs."""

    model_config = ConfigDict(extra="forbid")

    requires_integration_tests: bool
    requires_evals: bool


# --- helpers ---------------------------------------------------------------------------------


def project_dir(project: str) -> Path:
    return interface.WORKFLOWS_DIR / project


def doc_text(project: str, file: str) -> str:
    path = project_dir(project) / file
    if not path.is_file():
        pytest.fail(f"{project}: no {file}")
    return path.read_text()


def header_of(project: str) -> Header:
    """The project's parsed header, or fail pointing at test_agents_header."""
    raw = shared.split_header(doc_text(project, "AGENTS.md"))[0]
    try:
        return Header.model_validate(raw or {})
    except ValidationError:
        pass
    pytest.fail(f"{project}: AGENTS.md header is missing or invalid; see test_agents_header")


def listed_names(readme: str, section: str, column: str) -> list[str]:
    """The `code` names in the first column of a README section's tables headed ``column``."""
    content = dict(shared.sections(shared.split_header(readme)[1])).get(section, "")
    names: list[str] = []
    in_table = False
    for line in content.splitlines():
        if not line.startswith("|"):
            in_table = False
            continue
        cell = line.strip("|").split("|")[0].strip()
        if cell == column:
            in_table = True
        elif in_table:
            names += re.findall(r"`([^`]+)`", cell)
    return names


def workflows_of(project: str) -> list[str]:
    """The project's workflows, or fail pointing at test_required_files."""
    names = interface.workflow_names(project)
    if not names:
        pytest.fail(f"{project}: no workflow folder; see test_required_files")
    return names


# --- tests -----------------------------------------------------------------------------------

pytestmark = pytest.mark.parametrize("project", interface.projects())


def test_required_files(project: str) -> None:
    package = interface.package_dir(project)
    required = [
        *(project_dir(project) / file for file in DOCS),
        package / "__init__.py",
        package / "context.py",
        package / "models.py",
    ]
    names = interface.workflow_names(project)
    required += [package / w / f for w in names for f in WORKFLOW_FILES]
    missing = [str(p.relative_to(project_dir(project))) for p in required if not p.is_file()]
    assert names, f"{project}: needs a workflow folder, src/{package.name}/<workflow>/graph.py"
    assert not missing, f"{project}: missing {', '.join(missing)}"


def test_agents_header(project: str) -> None:
    raw = shared.split_header(doc_text(project, "AGENTS.md"))[0]
    if raw is None:
        pytest.fail(
            f"{project}: AGENTS.md has no header. Start it with a `---` block holding "
            "requires_integration_tests and requires_evals (true/false)."
        )
    try:
        Header.model_validate(raw)
    except ValidationError as e:
        errors = "; ".join(f"{'.'.join(map(str, err['loc']))}: {err['msg']}" for err in e.errors())
    else:
        return
    pytest.fail(f"{project}: AGENTS.md header is invalid: {errors}")


def test_readme_title(project: str) -> None:
    body = shared.split_header(doc_text(project, "README.md"))[1]
    first = next((line.strip() for line in body.splitlines() if line.strip()), "")
    assert first == f"# {project}", (
        f"{project}: README.md must start with the folder name, `# {project}`. Found: {first!r}"
    )


@pytest.mark.parametrize("file", DOCS)
def test_doc_sections(project: str, file: str) -> None:
    text = doc_text(project, file)
    found = shared.sections(shared.split_header(text)[1])
    titles = [title for title, _ in found]
    assert titles == REQUIRED_SECTIONS[file], (
        f"{project}: {file} sections must be, in order: {REQUIRED_SECTIONS[file]}. Found: {titles}"
    )
    empty = [title for title, content in found if not content]
    assert not empty, f"{project}: {file} sections are empty: {empty}"
    assert "TODO" not in text, f"{project}: {file} still has a TODO"


@pytest.mark.parametrize("section", ["Evals", "Cost metrics"])
def test_section_description(project: str, section: str) -> None:
    body = shared.split_header(doc_text(project, "README.md"))[1]
    problem = shared.description_problem(dict(shared.sections(body)).get(section, ""))
    assert not problem, f"{project}: README.md's {section} section {problem}"


def test_steps_cover_every_node(project: str) -> None:
    nodes = interface.node_names(project)
    listed = listed_names(doc_text(project, "README.md"), "Workflow steps", "Node")
    missing = sorted(n for n in nodes if not any(fnmatchcase(n, name) for name in listed))
    assert not missing, (
        f"{project}: README.md's Workflow steps table needs a row for: {', '.join(missing)}. "
        "One row can cover similar nodes, e.g. `scrape_*`."
    )
    unknown = [name for name in listed if not any(fnmatchcase(n, name) for n in nodes)]
    assert not unknown, f"{project}: Workflow steps lists nodes not in a graph: {unknown}"


def test_params_are_settings(project: str) -> None:
    listed = listed_names(doc_text(project, "README.md"), "Workflow params", "Param")
    unknown = [p for p in listed if p not in interface.context_class(project).model_fields]
    assert not unknown, f"{project}: Workflow params aren't fields of Context: {unknown}"


def test_registered(project: str) -> None:
    config = interface.langgraph_config()
    package = interface.package_of(project)
    assert f"./workflows/{project}" in config.get("dependencies", []), (
        f"{project}: add ./workflows/{project} to dependencies in langgraph.json"
    )
    targets = set(config.get("graphs", {}).values())
    unregistered = [w for w in workflows_of(project) if f"{package}.{w}.graph:graph" not in targets]
    assert not unregistered, f"{project}: add to graphs in langgraph.json: " + ", ".join(
        f'"{package}.{w}.graph:graph"' for w in unregistered
    )


def test_context_shape(project: str) -> None:
    found = interface.context_problems(interface.context_class(project))
    assert not found, (
        f"{project}: Context doesn't have the standard shape (standards/docs/workflow.md): "
        + "; ".join(found)
    )


def test_workflow_shape(project: str) -> None:
    context = interface.context_class(project)
    found = [
        f"{w}: {problem}"
        for w in workflows_of(project)
        for problem in interface.workflow_problems(interface.graph_module(project, w), context)
    ]
    assert not found, (
        f"{project}: doesn't have the standard shape (standards/docs/workflow.md): "
        + "; ".join(found)
    )


def test_unit_tests(project: str) -> None:
    files = [
        p
        for p in shared.python_files(project_dir(project) / "tests/unit")
        if p.name.startswith("test_")
    ]
    assert any(shared.has_test_function(p) for p in files), (
        f"{project}: needs unit tests in tests/unit/test_*.py"
    )


def test_integration_tests(project: str) -> None:
    folder = project_dir(project) / "tests/integration"
    files = [p for p in shared.python_files(folder) if p.name.startswith("test_")]
    if header_of(project).requires_integration_tests:
        assert files and all(shared.has_test_function(p) for p in files), (
            f"{project}: requires_integration_tests is true, so it needs tests in "
            "tests/integration/test_*.py"
        )
        unmarked = [p.name for p in files if not shared.marks_integration(p)]
        assert not unmarked, (
            f"{project}: set `pytestmark = pytest.mark.integration` in {', '.join(unmarked)}"
        )
    else:
        assert not files, (
            f"{project}: has tests/integration/ but requires_integration_tests is false. "
            "Fix the header or remove the folder."
        )


def test_evals(project: str) -> None:
    folder = project_dir(project) / "evals"
    files = {p.name for p in shared.python_files(folder) if p.name.startswith("eval_")}
    if header_of(project).requires_evals:
        missing = [f"eval_{w}.py" for w in workflows_of(project) if f"eval_{w}.py" not in files]
        assert not missing, (
            f"{project}: requires_evals is true, so it needs evals/{', evals/'.join(missing)}"
        )
    else:
        assert not files, (
            f"{project}: has evals/ but requires_evals is false. Fix the header or remove them."
        )


@pytest.mark.parametrize("file", DOCS)
def test_generated_docs_current(project: str, file: str) -> None:
    if not interface.conforms(project):
        pytest.fail(f"{project}: fix the shape first; see test_context_shape, test_workflow_shape")
    text = doc_text(project, file)
    if not interface.has_markers(text, file):
        pytest.fail(f"{project}: {file} needs the generated-block markers from the template")
    assert interface.update(text, project, file) == text, (
        f"{project}: {file}'s generated block is out of date. Run: make interface"
    )
