"""Clients routes read the real `clients` package."""

from fastapi.testclient import TestClient

from workflow_factory_api.contracts.catalog import CatalogDetail, CatalogSummary
from workflow_factory_api.main import app

client = TestClient(app)


def get_detail(name: str) -> CatalogDetail:
    return CatalogDetail.model_validate(client.get(f"/api/clients/{name}").json())


def test_lists_every_client():
    entries = [CatalogSummary.model_validate(c) for c in client.get("/api/clients").json()]
    assert {c.name: c.extra for c in entries} == {
        "database": "db",
        "llm": "llm",
        "storage": "storage",
    }
    assert all(c.summary for c in entries)


def test_detail_has_readme_spec_and_signatures():
    detail = get_detail("database")
    assert detail.readme.startswith("# database")  # without its `---` header
    assert detail.spec
    assert "Database.upsert" in {s.name for s in detail.signatures}


def test_client_without_a_spec():
    detail = get_detail("llm")
    assert detail.spec == ""
    assert "LLM.complete" in {s.name for s in detail.signatures}


def test_class_signatures():
    sigs = {s.name: s for s in get_detail("storage").signatures}
    assert "Storage" in sigs
    # self dropped, string annotations unquoted
    assert sigs["Storage.write_text"].signature == "(path: str, text: str) -> None"
    assert "PathEscapesRootError" not in sigs  # exceptions skipped


def test_unknown_client_404():
    assert client.get("/api/clients/nope").status_code == 404
