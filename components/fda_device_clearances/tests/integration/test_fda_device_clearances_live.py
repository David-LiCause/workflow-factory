"""Run the eval cases in ``../cases.json`` against the real openFDA. No paid service.

Run all 8: ``uv run pytest -m integration components/fda_device_clearances``
Run one:   ``uv run pytest -m integration components/fda_device_clearances -k "live[eko]"``
Needs no key. OPENFDA_API_KEY is sent if it's set.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

from components.fda_device_clearances import fda_device_clearances, openfda

# Test folders aren't packages, so load the shared checks by path.
_spec = importlib.util.spec_from_file_location(
    "fda_device_clearances_checks", Path(__file__).parents[1] / "checks.py"
)
checks = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(checks)

pytestmark = pytest.mark.integration


@pytest.mark.parametrize("name", list(checks.CASES))
def test_eval_case_live(name: str, monkeypatch: pytest.MonkeyPatch) -> None:
    case = checks.CASES[name]
    if "page_size" in case:
        monkeypatch.setattr(openfda, "PAGE_SIZE", case["page_size"])
    result = fda_device_clearances(checks.case_input(case))
    checks.check(case, result.output)
    assert result.metrics.service_calls["openfda"] >= 2
    assert result.metrics.cost_usd == 0.0
