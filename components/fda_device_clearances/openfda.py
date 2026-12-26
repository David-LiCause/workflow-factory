"""Requests to openFDA: the optional key, the rate limit and paging."""

from __future__ import annotations

import os
import threading
import time

try:
    import httpx
except ImportError as exc:
    raise ImportError(
        "fda_device_clearances needs httpx. Install the `fda` extra: `uv sync --extra fda`."
    ) from exc

KEY_VAR = "OPENFDA_API_KEY"
URL = "https://api.fda.gov/device/{}.json"
PAGE_SIZE = 1000
MAX_SKIP = 25000  # openFDA refuses to skip further

# openFDA allows 240 requests a minute. 200, shared by every call in the process.
MIN_INTERVAL_S = 0.3

_lock = threading.Lock()
_next_request = 0.0


class OpenFdaError(Exception):
    """A request openFDA refused, or a response that couldn't be used."""


class TooManyResults(OpenFdaError):
    """More records than openFDA lets a search page through."""


def new_client() -> httpx.Client:
    # The key goes in a header, never the URL, which httpx logs.
    key = os.environ.get(KEY_VAR, "").strip()
    return httpx.Client(auth=(key, "") if key else None, timeout=30.0)


def _wait_for_turn() -> None:
    global _next_request
    with _lock:
        now = time.monotonic()
        start = max(now, _next_request)
        _next_request = start + MIN_INTERVAL_S
    if start > now:
        time.sleep(start - now)


class OpenFda:
    """The requests of one component call, counted for its metrics."""

    def __init__(self, client: httpx.Client) -> None:
        self._client = client
        self.requests = 0

    def search(self, endpoint: str, query: str) -> list[dict]:
        """Every record of ``endpoint`` ("510k" or "pma") that matches ``query``."""
        records: list[dict] = []
        while True:
            total, page = self._page(endpoint, query, len(records))
            if total > MAX_SKIP + PAGE_SIZE:
                raise TooManyResults("Too many records to read them all; use a more specific name")
            records.extend(page)
            if len(records) >= total:
                return records
            if not page:
                raise OpenFdaError("openFDA returned fewer records than it reported")

    def _page(self, endpoint: str, query: str, skip: int) -> tuple[int, list[dict]]:
        _wait_for_turn()
        self.requests += 1
        params = {"search": query, "limit": str(PAGE_SIZE), "skip": str(skip)}
        try:
            response = self._client.get(URL.format(endpoint), params=params)
        except (httpx.HTTPError, ValueError) as exc:
            # Only the type: the message can quote a header, which holds the key.
            raise OpenFdaError(f"The {endpoint} request failed ({type(exc).__name__})") from None
        if response.status_code == 429:
            raise OpenFdaError(
                f"openFDA's request limit is used up (HTTP 429); {KEY_VAR} raises the daily limit"
            )
        try:
            body = response.json()
            if response.status_code == 404 and body["error"]["code"] == "NOT_FOUND":
                return 0, []
            if response.status_code != 200:
                raise OpenFdaError(
                    f"openFDA refused the {endpoint} request (HTTP {response.status_code})"
                )
            total = int(body["meta"]["results"]["total"])
            page = body["results"]
            if not all(isinstance(record, dict) for record in page):
                raise TypeError
        except (ValueError, KeyError, TypeError):
            raise OpenFdaError(
                f"The {endpoint} response was not in the expected form "
                f"(HTTP {response.status_code})"
            ) from None
        return total, page
