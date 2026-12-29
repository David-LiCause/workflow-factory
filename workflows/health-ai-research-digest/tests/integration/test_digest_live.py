"""Integration test for digest: the whole workflow on 2 real papers, with the real model.

Checks that it runs and writes the digest, not output quality (that's what the evals are for).
Run: `uv run pytest -m integration workflows/health-ai-research-digest`
Needs Claude credentials; fails without them. Costs well under a cent.
"""

from __future__ import annotations

import time

import pytest

from health_ai_research_digest.context import Context
from health_ai_research_digest.digest.graph import graph

pytestmark = pytest.mark.integration


def test_two_papers_live(tmp_path, require_anthropic_credentials, record_property) -> None:
    time.sleep(3)  # arXiv allows one request every 3 seconds, and test_arxiv_live.py makes one
    context = Context(
        storage_root=str(tmp_path / "storage"),
        database_url=f"sqlite:///{tmp_path}/live.db",
        max_papers=2,
    )

    state = graph.invoke({}, context=context)
    record_property("cost_usd", sum(m.cost_usd for m in state.get("metrics", [])))

    assert not state.get("errors")
    assert len(state["papers"]) == 2
    assert not [item for item in state["review_queue"] if item.kind == "llm_error"]
    assert len(state["rows"]) + len(state["review_queue"]) == 2
    assert context.storage.read_text(state["digest_path"]).startswith("# Health AI research digest")
