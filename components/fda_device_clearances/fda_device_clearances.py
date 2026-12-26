"""fda_device_clearances implementation. See ``README.md``."""

from __future__ import annotations

import time

from components.fda_device_clearances import openfda
from components.fda_device_clearances.component_signature import (
    Device,
    FdaDeviceClearancesInput,
    FdaDeviceClearancesOutput,
)
from components.fda_device_clearances.matching import words
from components.fda_device_clearances.records import devices_510k, devices_pma
from components.metrics import Metrics, Result


def fda_device_clearances(input: FdaDeviceClearancesInput) -> Result[FdaDeviceClearancesOutput]:
    """Find the medical devices the FDA has cleared or approved for a company.

    Returns 510(k) clearances, De Novo decisions and PMAs, newest first, of applicants whose name
    is, or starts with, ``company_name``. Check ``match_confidence`` before using one. No devices
    is ``ok=True`` with an empty list. A refused, failed or malformed response, or a used-up
    request limit, is ``ok=False`` with the reason and no devices.
    """
    start = time.perf_counter()
    requests = 0
    try:
        client = openfda.new_client()
    except ValueError as exc:  # a key that can't be sent in a header
        failure = f"{openfda.KEY_VAR} can't be sent ({type(exc).__name__})"
        output = FdaDeviceClearancesOutput(ok=False, failure=failure)
    else:
        with client:
            api = openfda.OpenFda(client)
            try:
                found = _devices(input, api)
                output = FdaDeviceClearancesOutput(
                    ok=True, devices=found[: input.max_devices], total_found=len(found)
                )
            except openfda.OpenFdaError as exc:
                output = FdaDeviceClearancesOutput(ok=False, failure=str(exc))
            requests = api.requests
    metrics = Metrics(
        duration_s=time.perf_counter() - start,
        service_calls={"openfda": requests} if requests else {},
    )
    return Result(output=output, metrics=metrics)


def _devices(input: FdaDeviceClearancesInput, api: openfda.OpenFda) -> list[Device]:
    """Every matching device from both endpoints, newest first."""
    devices = []
    for endpoint, read in (("510k", devices_510k), ("pma", devices_pma)):
        records = _search(api, endpoint, input.company_name)
        try:
            devices += read(input, records)
        except (KeyError, TypeError, ValueError, AttributeError):
            raise openfda.OpenFdaError(
                f"A {endpoint} record was not in the expected form"
            ) from None
    devices.sort(key=lambda d: (d.decision_date, d.fda_number), reverse=True)
    return devices


def _search(api: openfda.OpenFda, endpoint: str, company_name: str) -> list[dict]:
    """Search broadly: any applicant with a word starting like the name's first word.

    openFDA indexes "Paige.Ai" as one word, so an exact search for "Paige" would miss it. If that
    is too broad to read, every word of the name is required.
    """
    terms = [f"applicant:{word}*" for word in words(company_name.replace(".", " "))]
    try:
        return api.search(endpoint, terms[0])
    except openfda.TooManyResults:
        if len(terms) == 1:
            raise
        return api.search(endpoint, " AND ".join(terms))
