"""Unit tests for sec_form_d. No network: searches are saved responses for the eval cases, and
filings are filled in from ``form_d.xml``, which is hand-written."""

from __future__ import annotations

import importlib.util
import json
import logging
from datetime import date
from pathlib import Path

import httpx
import pytest
from pydantic import ValidationError

from components.sec_form_d import SecFormDInput, sec_form_d
from components.sec_form_d import edgar as edgar_module

HERE = Path(__file__).parent
AGENT = "Example Tests contact@example.com"
TEMPLATE = (HERE / "form_d.xml").read_text()

_spec = importlib.util.spec_from_file_location("sec_form_d_checks", HERE.parent / "checks.py")
checks = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(checks)


def saved(case: str) -> dict:
    return json.loads((HERE / "responses" / f"{case}.json").read_text())


def search_body(*filings: tuple[str, int, str]) -> dict:
    """A search response for (filer name, CIK, filing date) filings."""
    hits = [
        {
            "_id": f"{cik:010d}-24-{n:06d}:primary_doc.xml",
            "_source": {"display_names": [f"{name}  (CIK {cik:010d})"], "file_date": filed},
        }
        for n, (name, cik, filed) in enumerate(filings)
    ]
    return {"hits": {"total": {"value": len(hits)}, "hits": hits}}


def document(**values: str) -> str:
    fields = {
        "submission_type": "D",
        "amendment": "false",
        "cik": "0000000001",
        "name": "Example",
        "city": "Boston",
        "state": "MA",
        "industry": "Other Technology",
        "first_sale": "<value>2024-01-02</value>",
        "total": "5000000",
        "sold": "3000000",
        "remaining": "2000000",
    }
    return TEMPLATE.format(**fields | values)


def document_for(search: dict, url: str) -> str:
    """The sample filing behind a URL, from what the saved search says about it."""
    accession = url.split("/")[-2]
    for item in search["hits"]["hits"]:
        if item["_id"].split(":")[0].replace("-", "") == accession:
            source = item["_source"]
            name = source["display_names"][0]
            city, _, state = source.get("biz_locations", ["Boston, MA"])[0].rpartition(", ")
            amendment = source.get("form") == "D/A"
            return document(
                name=name.split("  (CIK")[0],
                city=city,
                state=state,
                submission_type="D/A" if amendment else "D",
                amendment=str(amendment).lower(),
                industry="Pooled Investment Fund" if "Fund" in name else "Other Technology",
            )
    raise AssertionError(f"unexpected filing: {url}")


@pytest.fixture
def sec(monkeypatch: pytest.MonkeyPatch):
    """Serve the SEC from a fake. ``sec(search, filing=...)`` returns the requests it gets."""
    monkeypatch.setenv("SEC_USER_AGENT", AGENT)
    monkeypatch.setattr(edgar_module, "MIN_INTERVAL_S", 0.0)

    def serve(search: dict, filing=None, respond=None) -> list[httpx.Request]:
        requests: list[httpx.Request] = []

        def handle(request: httpx.Request) -> httpx.Response:
            requests.append(request)
            if respond:
                return respond(request)
            if request.url.host == "efts.sec.gov":
                return httpx.Response(200, json=search)
            url = str(request.url)
            return httpx.Response(200, text=filing(url) if filing else document_for(search, url))

        monkeypatch.setattr(
            edgar_module,
            "new_client",
            lambda agent: httpx.Client(
                transport=httpx.MockTransport(handle), headers={"User-Agent": agent}
            ),
        )
        return requests

    return serve


def run(**values):
    return sec_form_d(SecFormDInput(**{"company_name": "Example"} | values))


@pytest.mark.parametrize("name", list(checks.CASES))
def test_eval_case_with_saved_search(sec, name: str) -> None:
    sec(saved(name))
    case = checks.CASES[name]
    checks.check(case, sec_form_d(checks.case_input(case)).output)


def test_one_match_has_every_field(sec) -> None:
    requests = sec(search_body(("Example, Inc.", 7, "2024-02-03")), lambda url: document())
    result = run()
    (filing,) = result.output.filings
    assert (filing.filer_name, filing.cik) == ("Example, Inc.", "0000000007")
    assert filing.filing_date == date(2024, 2, 3)
    assert filing.date_of_first_sale == date(2024, 1, 2)
    assert not filing.is_amendment
    assert filing.total_offering_amount == 5_000_000
    assert not filing.offering_amount_indefinite
    assert (filing.amount_sold, filing.amount_remaining) == (3_000_000, 2_000_000)
    assert (filing.business_address.city, filing.business_address.state) == ("Boston", "MA")
    assert filing.year_of_incorporation == 2015
    assert filing.industry_group == "Other Technology"
    assert filing.match_confidence == "high"
    assert result.metrics.service_calls == {"sec": 2}
    assert result.metrics.cost_usd == 0.0
    assert all(r.headers["User-Agent"] == AGENT for r in requests)
    assert requests[0].url.params["q"] == '"Example"'
    assert requests[0].url.params["forms"] == "D"


def test_newest_first_up_to_max_filings(sec) -> None:
    filings = [("Example Inc.", 7, f"202{n}-01-01") for n in range(5)]
    requests = sec(search_body(*filings), lambda url: document())
    result = run(max_filings=2)
    assert [f.filing_date.year for f in result.output.filings] == [2024, 2023]
    assert len(requests) == 3


def test_amendment(sec) -> None:
    sec(
        search_body(("Example Inc.", 7, "2024-01-01")),
        lambda url: document(submission_type="D/A", amendment="true"),
    )
    assert run().output.filings[0].is_amendment


def test_indefinite_amount_is_null_and_flagged(sec) -> None:
    sec(
        search_body(("Example Inc.", 7, "2024-01-01")),
        lambda url: document(total="Indefinite", remaining="Indefinite"),
    )
    filing = run().output.filings[0]
    assert filing.total_offering_amount is None
    assert filing.offering_amount_indefinite
    assert filing.amount_remaining is None


def test_no_sale_yet(sec) -> None:
    sec(
        search_body(("Example Inc.", 7, "2024-01-01")),
        lambda url: document(first_sale="<yetToOccur>true</yetToOccur>"),
    )
    assert run().output.filings[0].date_of_first_sale is None


def test_investment_vehicles_are_dropped(sec) -> None:
    requests = sec(
        search_body(
            ("Example SPV, LLC", 1, "2024-01-01"),
            ("Example Holdings a Series of CGF LLC", 2, "2024-01-02"),
            ("Example Capital, LP", 3, "2024-01-03"),
        ),
        lambda url: document(industry="Pooled Investment Fund"),
    )
    assert run().output.filings == []
    assert len(requests) == 2  # vehicle names aren't even opened


def test_a_name_that_only_mentions_the_company_is_not_a_match(sec) -> None:
    requests = sec(search_body(("Gaingels Example LLC", 1, "2024-01-01")))
    assert run().output.filings == []
    assert len(requests) == 1


@pytest.mark.parametrize(
    ("values", "confidence"),
    [
        ({}, "high"),
        ({"state": "ma", "city": "boston"}, "high"),
        ({"state": "AZ"}, "medium"),
        ({"city": "Phoenix"}, "medium"),
    ],
)
def test_same_name_company_elsewhere_is_lowered(sec, values: dict, confidence: str) -> None:
    sec(search_body(("Example Inc.", 7, "2024-01-01")), lambda url: document())
    assert run(**values).output.filings[0].match_confidence == confidence


@pytest.mark.parametrize("filer", ["EXAMPLE, L.L.C.", "Ex-ample Co.", "Example Corporation"])
def test_case_punctuation_and_suffixes_are_ignored(sec, filer: str) -> None:
    sec(search_body((filer, 7, "2024-01-01")), lambda url: document())
    name = "Ex ample" if "-" in filer else "Example"
    assert run(company_name=name).output.filings[0].match_confidence == "high"


def test_no_results(sec) -> None:
    sec(saved("warby_parker"))
    result = run(company_name="Warby Parker")
    assert result.output.ok
    assert result.output.filings == []


def test_reads_every_page_of_the_search(sec) -> None:
    pages = [
        search_body(("Other Inc.", 1, "2024-01-01")),
        search_body(("Example", 2, "2020-01-01")),
    ]
    for page in pages:
        page["hits"]["total"]["value"] = 2

    def respond(request: httpx.Request) -> httpx.Response:
        if request.url.host == "efts.sec.gov":
            return httpx.Response(200, json=pages[int(request.url.params.get("from", 0))])
        return httpx.Response(200, text=document())

    requests = sec({}, respond=respond)
    assert [f.cik for f in run().output.filings] == ["0000000002"]
    assert len(requests) == 3


@pytest.mark.parametrize("value", [None, "  "])
def test_missing_user_agent(sec, monkeypatch: pytest.MonkeyPatch, value: str | None) -> None:
    requests = sec(search_body())
    if value is None:
        monkeypatch.delenv("SEC_USER_AGENT")
    else:
        monkeypatch.setenv("SEC_USER_AGENT", value)
    result = run()
    assert not result.output.ok
    assert "set SEC_USER_AGENT" in result.output.failure
    assert requests == []


@pytest.mark.parametrize("host", ["efts.sec.gov", "www.sec.gov"])
def test_refused_request(sec, host: str) -> None:
    def respond(request: httpx.Request) -> httpx.Response:
        if request.url.host == host:
            return httpx.Response(403, text=f"Undeclared tool: {request.headers['User-Agent']}")
        return httpx.Response(200, json=search_body(("Example Inc.", 7, "2024-01-01")))

    sec({}, respond=respond)
    result = run()
    assert not result.output.ok
    assert "HTTP 403" in result.output.failure
    assert result.output.filings == []
    assert "contact@example.com" not in result.model_dump_json()


def test_failed_request_never_shows_the_email(sec, caplog: pytest.LogCaptureFixture) -> None:
    def respond(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError(f"could not send {AGENT}")

    sec({}, respond=respond)
    with caplog.at_level(logging.DEBUG):
        result = run()
    assert result.output.failure == "The search request failed (ConnectError)"
    assert "contact@example.com" not in result.model_dump_json() + caplog.text


def test_user_agent_that_cannot_be_sent(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SEC_USER_AGENT", "Exämple contact@example.com")
    result = run()
    assert not result.output.ok
    assert "contact@example.com" not in result.model_dump_json()


@pytest.mark.parametrize("body", ["not json", '{"hits": {}}'])
def test_malformed_search(sec, body: str) -> None:
    sec({}, respond=lambda request: httpx.Response(200, text=body))
    result = run()
    assert not result.output.ok
    assert "search response" in result.output.failure


@pytest.mark.parametrize(
    "xml",
    [
        "<edgarSubmission><primaryIssuer>",
        "<html></html>",
        '<!DOCTYPE x [<!ENTITY a "aaaa">]><edgarSubmission>&a;</edgarSubmission>',
        '<!DOCTYPE edgarSubmission SYSTEM "file:///etc/passwd"><edgarSubmission/>',
        document(total="lots"),
        document(first_sale="<value>soon</value>"),
    ],
)
def test_malformed_filing(sec, xml: str) -> None:
    sec(search_body(("Example Inc.", 7, "2024-01-01")), lambda url: xml)
    result = run()
    assert not result.output.ok
    assert "Could not read filing 0000000007-24-000000" in result.output.failure
    assert result.output.filings == []


def test_rate_limit_is_shared_across_calls(monkeypatch: pytest.MonkeyPatch) -> None:
    sleeps: list[float] = []
    monkeypatch.setattr(edgar_module.time, "monotonic", lambda: 100.0)
    monkeypatch.setattr(edgar_module.time, "sleep", sleeps.append)
    monkeypatch.setattr(edgar_module, "_next_request", 0.0)
    for _ in range(3):
        edgar_module._wait_for_turn()
    assert sleeps == pytest.approx([0.2, 0.4])
    assert edgar_module.MIN_INTERVAL_S > 0.1  # under the SEC's 10 a second


@pytest.mark.parametrize("values", [{"company_name": " . "}, {"state": "Mass"}, {"max_filings": 0}])
def test_bad_input_raises(values: dict) -> None:
    with pytest.raises(ValidationError):
        SecFormDInput(**{"company_name": "Example"} | values)
