"""Requests to the SEC's EDGAR: the required User-Agent, the rate limit and the full-text search."""

from __future__ import annotations

import os
import threading
import time
from dataclasses import dataclass
from datetime import date

try:
    import httpx
except ImportError as exc:
    raise ImportError(
        "sec_form_d needs httpx. Install the `sec` extra: `uv sync --extra sec`."
    ) from exc

USER_AGENT_VAR = "SEC_USER_AGENT"
SEARCH_URL = "https://efts.sec.gov/LATEST/search-index"
ARCHIVE_URL = "https://www.sec.gov/Archives/edgar/data"

# The SEC allows 10 requests a second. Half that, shared by every call in the process.
MIN_INTERVAL_S = 0.2
MAX_SEARCH_PAGES = 10

_lock = threading.Lock()
_next_request = 0.0


class EdgarError(Exception):
    """A request the SEC refused, or a response that couldn't be used."""


@dataclass(frozen=True)
class SearchHit:
    """One filing in the search results, for one of its filers."""

    filer_name: str
    cik: str
    filing_date: date
    accession: str

    @property
    def url(self) -> str:
        folder = self.accession.replace("-", "")
        return f"{ARCHIVE_URL}/{int(self.cik)}/{folder}/primary_doc.xml"


def user_agent() -> str | None:
    return os.environ.get(USER_AGENT_VAR, "").strip() or None


def new_client(agent: str) -> httpx.Client:
    return httpx.Client(headers={"User-Agent": agent}, timeout=30.0)


def _wait_for_turn() -> None:
    global _next_request
    with _lock:
        now = time.monotonic()
        start = max(now, _next_request)
        _next_request = start + MIN_INTERVAL_S
    if start > now:
        time.sleep(start - now)


class Edgar:
    """The requests of one component call, counted for its metrics."""

    def __init__(self, client: httpx.Client) -> None:
        self._client = client
        self.requests = 0

    def _get(self, url: str, what: str, params: dict[str, str] | None = None) -> httpx.Response:
        _wait_for_turn()
        self.requests += 1
        try:
            response = self._client.get(url, params=params)
        except (httpx.HTTPError, ValueError) as exc:
            # Only the type: the message can quote the User-Agent, which holds an email address.
            raise EdgarError(f"The {what} request failed ({type(exc).__name__})") from None
        if response.status_code != 200:
            raise EdgarError(f"The SEC refused the {what} request (HTTP {response.status_code})")
        return response

    def search(self, company_name: str) -> list[SearchHit]:
        """Every Form D whose text holds the quoted name, one hit for each of its filers."""
        phrase = company_name.replace('"', " ")
        hits: list[SearchHit] = []
        read = 0
        for _ in range(MAX_SEARCH_PAGES):
            params = {"q": f'"{phrase}"', "forms": "D"}
            if read:
                params["from"] = str(read)
            response = self._get(SEARCH_URL, "search", params)
            try:
                found = response.json()["hits"]
                total = int(found["total"]["value"])
                page = found["hits"]
                for item in page:
                    source = item["_source"]
                    for listed in source["display_names"]:
                        name, _, cik = listed.rpartition("(CIK ")
                        hits.append(
                            SearchHit(
                                filer_name=name.strip(),
                                cik=f"{int(cik.rstrip(') ')):010d}",
                                filing_date=date.fromisoformat(source["file_date"]),
                                accession=_accession(item["_id"]),
                            )
                        )
            except (ValueError, KeyError, TypeError, AttributeError):
                raise EdgarError("The search response was not in the expected form") from None
            read += len(page)
            if read >= total:
                return hits
            if not page:
                raise EdgarError("The search returned fewer results than it reported")
        raise EdgarError("Too many search results to read them all; use a more specific name")

    def document(self, hit: SearchHit) -> bytes:
        return self._get(hit.url, "filing").content


def _accession(hit_id: str) -> str:
    accession = hit_id.split(":")[0]
    if not accession.replace("-", "").isdigit():  # it becomes part of a URL
        raise ValueError("bad accession number")
    return accession
