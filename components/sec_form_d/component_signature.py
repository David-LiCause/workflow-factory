"""sec_form_d input and output types. See ``README.md``."""

from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field, field_validator


class SecFormDInput(BaseModel):
    """A company whose Form D filings to find."""

    company_name: str = Field(description="The company's name, as it is likely to file.")
    state: str | None = Field(
        None, description="Two-letter state or country code as EDGAR uses it, such as MA."
    )
    city: str | None = Field(None, description="The company's city, to help pick the right one.")
    max_filings: int = Field(10, ge=1, description="The most filings to return, newest first.")

    @field_validator("company_name")
    @classmethod
    def _has_a_name(cls, name: str) -> str:
        if not any(c.isalnum() for c in name):
            raise ValueError("company_name must contain a letter or a digit")
        return name.strip()

    @field_validator("state")
    @classmethod
    def _state_code(cls, state: str | None) -> str | None:
        if state is None or not state.strip():
            return None
        if len(state.strip()) != 2:
            raise ValueError("state must be a two-letter code, such as MA")
        return state.strip().upper()


class Address(BaseModel):
    """The business address given in a filing."""

    street1: str | None = Field(None, description="First street line.")
    street2: str | None = Field(None, description="Second street line.")
    city: str | None = Field(None, description="City.")
    state: str | None = Field(None, description="Two-letter state or country code.")
    zip_code: str | None = Field(None, description="ZIP or postal code.")


class Filing(BaseModel):
    """One Form D filing."""

    filer_name: str = Field(description="The name the company filed under.")
    cik: str = Field(description="The filer's SEC ID (CIK), 10 digits.")
    filing_date: date = Field(description="When it was filed.")
    is_amendment: bool = Field(description="Whether it amends an earlier filing (Form D/A).")
    url: str = Field(description="The filing's XML document on sec.gov.")
    date_of_first_sale: date | None = Field(
        None, description="Date of first sale; None when no sale has happened yet."
    )
    total_offering_amount: int | None = Field(
        None, description="Total offering amount in USD; None when indefinite."
    )
    offering_amount_indefinite: bool = Field(
        False, description="Whether the total offering amount is filed as Indefinite."
    )
    amount_sold: int | None = Field(None, description="Amount sold so far, in USD.")
    amount_remaining: int | None = Field(
        None, description="Amount left to sell, in USD; None when indefinite."
    )
    business_address: Address = Field(description="The filer's business address.")
    year_of_incorporation: int | None = Field(None, description="Year of incorporation, if given.")
    industry_group: str | None = Field(None, description="The industry group the filer chose.")
    match_confidence: Literal["high", "medium", "low"] = Field(
        description="How likely this filer is the company searched for."
    )
    match_reason: str = Field(description="Why it was given that confidence.")


class SecFormDOutput(BaseModel):
    """The filings found. Metrics come separately, in Result.metrics."""

    ok: bool = Field(description="False when the SEC could not be searched or read.")
    failure: str | None = Field(None, description="Why it failed; None when ok.")
    filings: list[Filing] = Field([], description="Matching filings, newest first.")
