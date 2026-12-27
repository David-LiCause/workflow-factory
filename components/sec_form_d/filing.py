"""Read a Form D ``primary_doc.xml``. The XML is untrusted: DTDs and entities are rejected.

Element names follow the SEC's EDGAR Form D XML Technical Specification.
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from datetime import date
from typing import Any
from xml.parsers import expat


class FilingError(Exception):
    """A filing that can't be read."""


def _reject(*_: object) -> None:
    raise FilingError("it declares a DTD or entities")


def _root(document: bytes) -> ET.Element:
    checker = expat.ParserCreate()
    checker.StartDoctypeDeclHandler = _reject
    checker.EntityDeclHandler = _reject
    try:
        checker.Parse(document, True)
        return ET.fromstring(document)
    except (expat.ExpatError, ET.ParseError, ValueError, LookupError):
        raise FilingError("it is not well-formed XML") from None


def parse_filing(document: bytes) -> dict[str, Any]:
    """The ``Filing`` fields that come from the document."""
    root = _root(document)
    issuer = root.find("primaryIssuer")
    offering = root.find("offeringData")
    if root.tag != "edgarSubmission" or issuer is None or offering is None:
        raise FilingError("it is not a Form D submission")

    def text(element: ET.Element, path: str) -> str | None:
        return (element.findtext(path) or "").strip() or None

    def amount(name: str) -> int | None:
        value = text(offering, f"offeringSalesAmounts/{name}")
        if value is None:
            raise FilingError(f"{name} is missing")
        return None if value == "Indefinite" else int(value)

    try:
        first_sale = text(offering, "typeOfFiling/dateOfFirstSale/value")
        year = text(issuer, "yearOfInc/value")
        total = amount("totalOfferingAmount")
        return {
            "is_amendment": text(root, "submissionType") == "D/A",
            "date_of_first_sale": date.fromisoformat(first_sale) if first_sale else None,
            "total_offering_amount": total,
            "offering_amount_indefinite": total is None,
            "amount_sold": amount("totalAmountSold"),
            "amount_remaining": amount("totalRemaining"),
            "business_address": {
                "street1": text(issuer, "issuerAddress/street1"),
                "street2": text(issuer, "issuerAddress/street2"),
                "city": text(issuer, "issuerAddress/city"),
                "state": text(issuer, "issuerAddress/stateOrCountry"),
                "zip_code": text(issuer, "issuerAddress/zipCode"),
            },
            "year_of_incorporation": int(year) if year else None,
            "industry_group": text(offering, "industryGroup/industryGroupType"),
        }
    except ValueError:
        raise FilingError("a date or number in it is invalid") from None
