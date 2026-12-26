"""Run the eval cases in ``../cases.json`` against the real SEC. No paid service.

Run all 8: ``uv run pytest -m integration components/sec_form_d``
Run one:   ``uv run pytest -m integration components/sec_form_d -k "live[figma]"``
Needs: SEC_USER_AGENT in .env (see .env.example). Missing, the test fails rather than skips.
"""

from __future__ import annotations

import importlib.util
from collections.abc import Callable
from pathlib import Path

import pytest

from components.sec_form_d import sec_form_d

# Test folders aren't packages, so load the shared checks by path.
_spec = importlib.util.spec_from_file_location(
    "sec_form_d_checks", Path(__file__).parents[1] / "checks.py"
)
checks = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(checks)

pytestmark = pytest.mark.integration


@pytest.mark.parametrize("name", list(checks.CASES))
def test_eval_case_live(name: str, require_env: Callable[..., dict[str, str]]) -> None:
    require_env("SEC_USER_AGENT")
    case = checks.CASES[name]
    result = sec_form_d(checks.case_input(case))
    checks.check(case, result.output)
    assert result.metrics.service_calls["sec"] >= 1
    assert result.metrics.cost_usd == 0.0
