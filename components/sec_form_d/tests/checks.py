"""Score a result against a case in ``cases.json``, for the unit and integration tests."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from components.sec_form_d import SecFormDInput, SecFormDOutput

_DATA = json.loads((Path(__file__).parent / "cases.json").read_text())
CUTOFF = date.fromisoformat(_DATA["counted_up_to"])
CASES = {case["name"]: case for case in _DATA["cases"]}


def case_input(case: dict) -> SecFormDInput:
    # Enough for every filing of these cases, so ones filed after the cutoff push none out.
    return SecFormDInput(**case["input"], max_filings=50)


def check(case: dict, output: SecFormDOutput) -> None:
    assert output.ok, output.failure
    filings = [f for f in output.filings if f.filing_date <= CUTOFF]

    for filing in filings:
        for unwanted in case.get("no_filer_containing", []):
            assert unwanted not in filing.filer_name
    for name in case.get("found_but_never_high", []):
        confidences = {f.match_confidence for f in filings if f.filer_name == name}
        assert confidences and "high" not in confidences, name

    if "accessions" not in case:
        return
    by_accession = {f.url.split("/")[-2]: f for f in filings}
    expected = {a.replace("-", ""): d for a, d in case["accessions"].items()}
    if case["only_these"]:
        assert set(by_accession) == set(expected)
    for accession, filed in expected.items():
        filing = by_accession[accession]
        assert filing.filing_date.isoformat() == filed
        assert filing.cik == case["cik"]
        assert filing.url == (
            f"https://www.sec.gov/Archives/edgar/data/{int(case['cik'])}/{accession}/primary_doc.xml"
        )
    for accession in case.get("amendments", []):
        assert by_accession[accession.replace("-", "")].is_amendment
