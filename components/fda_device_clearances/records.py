"""Turn openFDA records into devices, one for each 510(k), De Novo or PMA."""

from __future__ import annotations

from datetime import date

from components.fda_device_clearances.component_signature import Device, FdaDeviceClearancesInput
from components.fda_device_clearances.matching import check_location, name_match

_PAGES = "https://www.accessdata.fda.gov/scripts/cdrh/cfdocs"
_URLS = {
    "510k": _PAGES + "/cfpmn/pmn.cfm?ID={}",
    "de_novo": _PAGES + "/cfpmn/denovo.cfm?ID={}",
    "pma": _PAGES + "/cfpma/pma.cfm?id={}",
}
# openFDA describes a De Novo decision as "Unknown" and gives PMA decisions only as codes.
_DECISIONS = {
    "DENG": "De Novo granted",
    "APPR": "Approved",
    "APRL": "Reclassified after approval",
    "APWD": "Withdrawn after approval",
    "APCV": "Converted after approval",
}


def devices_510k(input: FdaDeviceClearancesInput, records: list[dict]) -> list[Device]:
    """510(k) clearances and De Novo decisions, which share an endpoint."""
    devices = []
    for record in records:
        match = name_match(input.company_name, record["applicant"])
        if not match:
            continue
        number = record["k_number"]
        code = record.get("decision_code")
        devices.append(
            _device(
                input,
                match,
                record,
                number=number,
                pathway="de_novo" if number.startswith("DEN") else "510k",
                device_name=record.get("device_name"),
                decision=_DECISIONS.get(code) or record.get("decision_description") or code,
            )
        )
    return devices


def devices_pma(input: FdaDeviceClearancesInput, records: list[dict]) -> list[Device]:
    """One device for each PMA number, described by its original approval."""
    by_number: dict[str, list[tuple[dict, tuple]]] = {}
    for record in records:
        match = name_match(input.company_name, record["applicant"])
        if match:
            by_number.setdefault(record["pma_number"], []).append((record, match))

    devices = []
    for number, found in by_number.items():
        # The original has no supplement number. Without it, use the earliest record.
        record, match = min(
            found,
            key=lambda pair: (bool(pair[0].get("supplement_number")), pair[0]["decision_date"]),
        )
        code = record.get("decision_code")
        devices.append(
            _device(
                input,
                match,
                record,
                number=number,
                pathway="pma",
                device_name=record.get("trade_name") or record.get("generic_name"),
                decision=_DECISIONS.get(code, code),
                supplements=len(
                    {r["supplement_number"] for r, _ in found if r.get("supplement_number")}
                ),
            )
        )
    return devices


def _device(input, match, record, *, number, pathway, **fields) -> Device:
    city, state = record.get("city") or None, record.get("state") or None
    confidence, reason = check_location(
        match, state=input.state, city=input.city, listed_state=state, listed_city=city
    )
    return Device(
        fda_number=number,
        pathway=pathway,
        decision_date=date.fromisoformat(record["decision_date"]),
        medical_specialty=record.get("advisory_committee_description") or None,
        url=_URLS[pathway].format(number),
        applicant_name=record["applicant"],
        applicant_city=city,
        applicant_state=state,
        match_confidence=confidence,
        match_reason=reason,
        **fields,
    )
