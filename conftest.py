"""Shared test fixtures, for tests/ and for tests inside client and component folders.

Unit tests run by default. Integration tests (marked ``integration``, in each component's
``integration/`` folder) only run with ``uv run pytest -m integration``. They fail, rather than
skip, when a required env var is missing, so an unrun test is easy to see.
"""

from __future__ import annotations

import os
from collections.abc import Callable
from pathlib import Path

import pytest
from dotenv import load_dotenv

# This file sits at the workspace root, next to .env.
ENV_FILE = Path(__file__).resolve().parent / ".env"


@pytest.fixture
def require_env() -> Callable[..., dict[str, str]]:
    """Return ``require(*names)``: the env vars' values, or fail the test if any are missing.

    Loads the project ``.env`` first (existing env vars win).
    """
    load_dotenv(ENV_FILE, override=False)

    def require(*names: str) -> dict[str, str]:
        missing = [n for n in names if not os.environ.get(n)]
        if missing:
            pytest.fail(
                f"Missing env var(s): {', '.join(missing)}. Set them in .env (see .env.example).",
                pytrace=False,
            )
        return {n: os.environ[n] for n in names}

    return require


@pytest.fixture
def require_openrouter_key(require_env: Callable[..., dict[str, str]]) -> None:
    """Pass if the key for LLM calls is set; otherwise FAIL (never skip)."""
    require_env("OPENROUTER_API_KEY")
