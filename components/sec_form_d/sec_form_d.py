"""sec_form_d implementation. See ``README.md``."""

from __future__ import annotations

import time

from components.metrics import Metrics, Result
from components.sec_form_d import edgar
from components.sec_form_d.component_signature import Filing, SecFormDInput, SecFormDOutput
from components.sec_form_d.filing import FilingError, parse_filing
from components.sec_form_d.matching import check_location, is_vehicle_name, name_match

_FUND_INDUSTRY = "Pooled Investment Fund"
_NO_USER_AGENT = (
    f"{edgar.USER_AGENT_VAR} is not set. The SEC requires a User-Agent with a contact email: "
    f'set {edgar.USER_AGENT_VAR} to your name or app and email, such as "Example Co '
    'admin@example.com".'
)


def sec_form_d(input: SecFormDInput) -> Result[SecFormDOutput]:
    """Find a company's Form D filings: its notices to the SEC of money raised privately.

    Returns the filings of companies whose name is, or starts with, ``company_name``, newest
    first, leaving out investment funds. Check ``match_confidence`` before using one. No filings
    is ``ok=True`` with an empty list. A missing SEC_USER_AGENT, or a refused, failed or
    malformed response, is ``ok=False`` with the reason and no filings.
    """
    start = time.perf_counter()
    requests = 0
    agent = edgar.user_agent()
    if agent is None:
        output = SecFormDOutput(ok=False, failure=_NO_USER_AGENT)
    else:
        try:
            client = edgar.new_client(agent)
        except ValueError as exc:  # a User-Agent that can't be sent as a header
            failure = f"{edgar.USER_AGENT_VAR} is not a valid header ({type(exc).__name__})"
            output = SecFormDOutput(ok=False, failure=failure)
        else:
            with client:
                sec = edgar.Edgar(client)
                try:
                    output = SecFormDOutput(ok=True, filings=_filings(input, sec))
                except edgar.EdgarError as exc:
                    output = SecFormDOutput(ok=False, failure=str(exc))
                requests = sec.requests
    metrics = Metrics(
        duration_s=time.perf_counter() - start,
        service_calls={"sec": requests} if requests else {},
    )
    return Result(output=output, metrics=metrics)


def _filings(input: SecFormDInput, sec: edgar.Edgar) -> list[Filing]:
    """Read the filings of matching names, newest first, until there are enough."""
    likely = []
    for hit in sec.search(input.company_name):
        match = name_match(input.company_name, hit.filer_name)
        if match and not is_vehicle_name(hit.filer_name):
            likely.append((hit, match))
    likely.sort(key=lambda pair: (pair[0].filing_date, pair[0].accession), reverse=True)

    filings: list[Filing] = []
    seen: set[str] = set()
    for hit, match in likely:
        if len(filings) == input.max_filings:
            break
        if hit.accession in seen:  # one filing with two matching filers
            continue
        seen.add(hit.accession)
        try:
            fields = parse_filing(sec.document(hit))
        except FilingError as exc:
            raise edgar.EdgarError(f"Could not read filing {hit.accession}: {exc}") from None
        if fields["industry_group"] == _FUND_INDUSTRY:
            continue
        address = fields["business_address"]
        confidence, reason = check_location(
            match,
            state=input.state,
            city=input.city,
            filed_state=address["state"],
            filed_city=address["city"],
        )
        filings.append(
            Filing(
                filer_name=hit.filer_name,
                cik=hit.cik,
                filing_date=hit.filing_date,
                url=hit.url,
                match_confidence=confidence,
                match_reason=reason,
                **fields,
            )
        )
    return filings
