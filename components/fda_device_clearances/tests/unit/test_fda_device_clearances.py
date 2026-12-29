"""Unit tests for fda_device_clearances. No network: openFDA is faked, with saved responses for 8
of the cases and hand-written records for everything else."""

from __future__ import annotations

import base64
import importlib.util
import json
import logging
from datetime import date
from pathlib import Path

import httpx
import pytest
from pydantic import ValidationError

from components.fda_device_clearances import FdaDeviceClearancesInput, fda_device_clearances
from components.fda_device_clearances import openfda as openfda_module

HERE = Path(__file__).parent
KEY = "secret-test-key"
NOT_FOUND = {"error": {"code": "NOT_FOUND", "message": "No matches found!"}}

_spec = importlib.util.spec_from_file_location(
    "fda_device_clearances_checks", HERE.parent / "checks.py"
)
checks = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(checks)


@pytest.fixture
def fda(monkeypatch: pytest.MonkeyPatch):
    """Serve openFDA from a fake. ``fda(k=..., pma=...)`` returns the requests it gets."""
    monkeypatch.delenv("OPENFDA_API_KEY", raising=False)
    monkeypatch.setattr(openfda_module, "MIN_INTERVAL_S", 0.0)
    real_client = httpx.Client

    def serve(k: list[dict] = (), pma: list[dict] = (), respond=None) -> list[httpx.Request]:
        requests: list[httpx.Request] = []

        def handle(request: httpx.Request) -> httpx.Response:
            requests.append(request)
            if respond:
                return respond(request)
            rows = list(k if request.url.path.endswith("510k.json") else pma)
            skip = int(request.url.params["skip"])
            page = rows[skip : skip + int(request.url.params["limit"])]
            if not page:
                return httpx.Response(404, json=NOT_FOUND)
            meta = {"results": {"total": len(rows)}}
            return httpx.Response(200, json={"meta": meta, "results": page})

        monkeypatch.setattr(
            openfda_module.httpx,
            "Client",
            lambda **kwargs: real_client(transport=httpx.MockTransport(handle), **kwargs),
        )
        return requests

    return serve


def k_record(applicant: str, number: str = "K240001", decided: str = "2024-01-02", **extra) -> dict:
    return {
        "applicant": applicant,
        "k_number": number,
        "decision_date": decided,
        "decision_code": "SESE",
        "decision_description": "Substantially Equivalent",
        "device_name": "Example Device",
        "advisory_committee_description": "Radiology",
        "city": "Boston",
        "state": "MA",
        "contact": "Pat Contactperson",
    } | extra


def pma_record(supplement: str, decided: str, applicant: str = "Example, Inc.", **extra) -> dict:
    return {
        "applicant": applicant,
        "pma_number": "P240001",
        "supplement_number": supplement,
        "decision_date": decided,
        "decision_code": "APPR",
        "trade_name": f"Device {supplement or 'original'}",
        "generic_name": "Sensor",
        "city": "Boston",
        "state": "MA",
    } | extra


def run(name: str = "Example", **values):
    return fda_device_clearances(FdaDeviceClearancesInput(company_name=name, **values))


@pytest.mark.parametrize("name", sorted(p.stem for p in (HERE / "responses").glob("*.json")))
def test_eval_case_with_saved_responses(fda, monkeypatch, name: str) -> None:
    saved = json.loads((HERE / "responses" / f"{name}.json").read_text())
    case = checks.CASES[name]
    if "page_size" in case:
        monkeypatch.setattr(openfda_module, "PAGE_SIZE", case["page_size"])
    requests = fda(k=saved["510k"], pma=saved["pma"])
    output = fda_device_clearances(checks.case_input(case)).output
    checks.check(case, output)
    assert {r.url.params["search"] for r in requests} == {saved["search"]}
    if "pma_records" in case:
        pmas = [d for d in output.devices if d.pathway == "pma"]
        assert sum(1 + d.supplements for d in pmas) == case["pma_records"]


@pytest.mark.parametrize(
    ("searched", "listed", "confidence"),
    [
        ("Viz.ai", "Viz. Ai, Inc.", "high"),
        ("Paige", "Paige.Ai, Inc.", "medium"),
        ("Aidoc", "Aidoc Medical , Ltd.", "medium"),
        ("HeartFlow", "HeartFlow, Inc.", "high"),
        ("HeartFlow", "Heartflow", "high"),
        ("Eko", "Eko Devices, Inc.", "medium"),
        ("Eko", "Eko Health, Inc.", "medium"),
        ("Eko", "Eko Scann AB", "low"),
        ("Eko", "Eko.Ai Pte Ltd. D/B/A Us2.Ai", "low"),
        ("Us2.ai", "Eko.Ai Pte Ltd. D/B/A Us2.Ai", "high"),
        ("Example", "Example, L.L.C.", "high"),
    ],
)
def test_name_matching(fda, searched: str, listed: str, confidence: str) -> None:
    fda(k=[k_record(listed)])
    (device,) = run(searched).output.devices
    assert (device.applicant_name, device.match_confidence) == (listed, confidence)


@pytest.mark.parametrize("listed", ["Ekos Corp.", "Ekonic Company, Ltd.", "The Eko Group"])
def test_other_names_are_not_matches(fda, listed: str) -> None:
    fda(k=[k_record(listed)])
    output = run("Eko").output
    assert (output.ok, output.devices, output.total_found) == (True, [], 0)


@pytest.mark.parametrize(
    ("place", "confidence"),
    [
        ({"state": "ma", "city": "BOSTON"}, "high"),
        ({"state": "CA"}, "medium"),
        ({"city": "Austin"}, "medium"),
    ],
)
def test_a_place_that_disagrees_lowers_confidence(fda, place: dict, confidence: str) -> None:
    fda(k=[k_record("Example Inc.")])
    assert run(**place).output.devices[0].match_confidence == confidence


def test_all_three_pathways_newest_first(fda) -> None:
    de_novo = k_record(
        "Example Inc.",
        "DEN240001",
        "2024-05-01",
        decision_code="DENG",
        decision_description="Unknown",
    )
    fda(k=[k_record("Example Inc."), de_novo], pma=[pma_record("", "2024-03-01")])
    result = run()
    devices = result.output.devices
    assert [d.pathway for d in devices] == ["de_novo", "pma", "510k"]
    assert [d.decision for d in devices] == [
        "De Novo granted",
        "Approved",
        "Substantially Equivalent",
    ]
    first = devices[-1]
    assert (first.device_name, first.fda_number) == ("Example Device", "K240001")
    assert (first.decision_date, first.medical_specialty) == (date(2024, 1, 2), "Radiology")
    assert (first.applicant_city, first.applicant_state) == ("Boston", "MA")
    assert first.url.endswith("cfpmn/pmn.cfm?ID=K240001")
    assert result.output.total_found == 3
    assert result.metrics.service_calls == {"openfda": 2}
    assert result.metrics.cost_usd == 0.0


def test_a_pma_and_its_supplements_are_one_device(fda) -> None:
    fda(
        pma=[
            pma_record("S002", "2024-03-01"),
            pma_record("", "2020-01-01"),
            pma_record("S001", "2023-01-01"),
        ]
    )
    (device,) = run().output.devices
    assert (device.supplements, device.device_name) == (2, "Device original")
    assert device.decision_date == date(2020, 1, 1)


def test_a_pma_without_its_original_uses_the_earliest_record(fda) -> None:
    fda(pma=[pma_record("S002", "2024-03-01"), pma_record("S001", "2023-01-01")])
    (device,) = run().output.devices
    assert (device.supplements, device.decision_date) == (2, date(2023, 1, 1))


def test_max_devices_keeps_the_newest(fda) -> None:
    fda(k=[k_record("Example", f"K{n}", f"202{n}-01-01") for n in range(5)])
    output = run(max_devices=2).output
    assert [d.fda_number for d in output.devices] == ["K4", "K3"]
    assert output.total_found == 5


def test_reads_every_page(fda, monkeypatch) -> None:
    monkeypatch.setattr(openfda_module, "PAGE_SIZE", 2)
    requests = fda(k=[k_record("Example", f"K{n}") for n in range(5)])
    result = run()
    assert result.output.total_found == 5
    assert [r.url.params["skip"] for r in requests] == ["0", "2", "4", "0"]
    assert result.metrics.service_calls == {"openfda": 4}


def test_no_results(fda) -> None:
    fda()
    output = run().output
    assert (output.ok, output.failure, output.devices, output.total_found) == (True, None, [], 0)


def test_too_broad_a_search_requires_every_word(fda) -> None:
    def respond(request: httpx.Request) -> httpx.Response:
        if " AND " in request.url.params["search"]:
            return httpx.Response(404, json=NOT_FOUND)
        meta = {"results": {"total": 30000}}
        return httpx.Response(200, json={"meta": meta, "results": [k_record("K Other")]})

    requests = fda(respond=respond)
    assert run("K Health").output.ok
    assert requests[1].url.params["search"] == "applicant:k* AND applicant:health*"
    output = run("K").output
    assert not output.ok and "Too many records" in output.failure


@pytest.mark.parametrize(
    ("response", "reason"),
    [
        (httpx.Response(500, json={"error": {"code": "SERVER_ERROR"}}), "HTTP 500"),
        (httpx.Response(404, text="<html>gone</html>"), "expected form"),
        (httpx.Response(200, json={"unexpected": True}), "expected form"),
        (httpx.Response(429, json={"error": {"code": "OVER_RATE_LIMIT"}}), "limit is used up"),
    ],
)
def test_a_bad_response_is_a_failure(fda, response: httpx.Response, reason: str) -> None:
    fda(respond=lambda request: response)
    result = run()
    assert not result.output.ok and reason in result.output.failure
    assert result.output.devices == []
    assert result.metrics.service_calls == {"openfda": 1}


def test_a_failed_request_is_a_failure(fda) -> None:
    def respond(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("down", request=request)

    fda(respond=respond)
    assert "ConnectError" in run().output.failure


def test_a_malformed_record_is_a_failure(fda) -> None:
    fda(k=[{"applicant": "Example"}])
    output = run().output
    assert not output.ok and "expected form" in output.failure


def test_the_key_is_sent_but_never_shown(fda, monkeypatch, caplog) -> None:
    requests = fda(respond=lambda r: httpx.Response(403, json={"error": {"code": KEY}}))
    monkeypatch.setenv("OPENFDA_API_KEY", KEY)
    caplog.set_level(logging.DEBUG)
    result = run()
    sent = base64.b64encode(f"{KEY}:".encode()).decode()
    assert requests[0].headers["Authorization"] == f"Basic {sent}"
    assert KEY not in str(requests[0].url)
    for text in (result.model_dump_json(), caplog.text):
        assert KEY not in text and sent not in text


def test_no_key_sends_none_and_contacts_are_left_out(fda) -> None:
    requests = fda(k=[k_record("Example")])
    result = run()
    assert "Authorization" not in requests[0].headers
    assert "Contactperson" not in result.model_dump_json()


@pytest.mark.parametrize(
    "values",
    [{"company_name": " .-"}, {"company_name": "A", "state": "Mass"}, {"max_devices": 0}],
)
def test_bad_input_is_refused(values: dict) -> None:
    with pytest.raises(ValidationError):
        FdaDeviceClearancesInput(**{"company_name": "Example"} | values)
