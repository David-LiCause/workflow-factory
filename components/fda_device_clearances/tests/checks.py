"""Score a result against a case in ``cases.json``, for the unit and integration tests."""

from __future__ import annotations

import json
from collections import Counter
from datetime import date
from pathlib import Path

from components.fda_device_clearances import FdaDeviceClearancesInput, FdaDeviceClearancesOutput

_DATA = json.loads((Path(__file__).parent / "cases.json").read_text())
CUTOFF = date.fromisoformat(_DATA["counted_up_to"])
CASES = {case["name"]: case for case in _DATA["cases"]}
_PAGES = "https://www.accessdata.fda.gov/scripts/cdrh/cfdocs/"


def case_input(case: dict) -> FdaDeviceClearancesInput:
    # Enough for every device of these cases, so ones decided after the cutoff push none out.
    return FdaDeviceClearancesInput(**case["input"], max_devices=200)


def check(case: dict, output: FdaDeviceClearancesOutput) -> None:
    assert output.ok, output.failure
    dated = [d for d in output.devices if d.decision_date <= CUTOFF]
    for device in dated:
        page = {"510k": "cfpmn/pmn.cfm?ID=", "de_novo": "cfpmn/denovo.cfm?ID="}
        assert device.url == _PAGES + page.get(device.pathway, "cfpma/pma.cfm?id=") + (
            device.fda_number
        )
        if device.applicant_name == case.get("never_above_low"):
            assert device.match_confidence == "low"
    # Wrong companies are dropped, or kept only as "low".
    devices = [d for d in dated if d.match_confidence != "low"]
    wrong = {d.fda_number: d.applicant_name for d in devices}
    wrong = {n: wrong[n] for n in case.get("other_companies", []) if n in wrong}
    assert not wrong, f"Another company's devices were not marked low: {wrong}"

    if "applicants" in case:
        assert {d.applicant_name for d in devices} == set(case["applicants"])
    if "states" in case:
        assert {d.applicant_state for d in devices} == set(case["states"])
    missing = set(case.get("numbers", [])) - {d.fda_number for d in devices}
    assert not missing, f"Expected devices were not found: {sorted(missing)}"
    if "total" in case:
        assert len(devices) == case["total"]
    if "counts" in case:
        counts = Counter(d.pathway for d in devices)
        if "510k_and_de_novo" in case["counts"]:
            counts = {"pma": counts["pma"], "510k_and_de_novo": len(devices) - counts["pma"]}
        assert dict(counts) == case["counts"]
    if "pma_records" in case:
        # At least: supplements approved after the cutoff are counted too.
        pmas = [d for d in devices if d.pathway == "pma"]
        assert sum(1 + d.supplements for d in pmas) >= case["pma_records"]
