"""fda_device_clearances input and output types. See ``README.md``."""

from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field, field_validator


class FdaDeviceClearancesInput(BaseModel):
    """A company whose cleared or approved devices to find."""

    company_name: str = Field(description="The company's name, as the FDA is likely to list it.")
    state: str | None = Field(None, description="Two-letter US state code, such as CA.")
    city: str | None = Field(None, description="The company's city, to help pick the right one.")
    max_devices: int = Field(50, ge=1, description="The most devices to return, newest first.")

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
            raise ValueError("state must be a two-letter code, such as CA")
        return state.strip().upper()


class Device(BaseModel):
    """One device: a 510(k), a De Novo, or a PMA with its supplements."""

    device_name: str | None = Field(None, description="The device's name; a PMA's trade name.")
    fda_number: str = Field(description="The FDA's number, such as K221659 or P120005.")
    pathway: Literal["510k", "de_novo", "pma"] = Field(description="How it reached the market.")
    decision: str | None = Field(None, description="The FDA's decision.")
    decision_date: date = Field(description="When the FDA decided.")
    medical_specialty: str | None = Field(None, description="The FDA's review panel.")
    url: str = Field(description="The device's page on fda.gov.")
    supplements: int = Field(
        0, description="For a PMA, how many later changes were approved; otherwise 0."
    )
    applicant_name: str = Field(description="The applicant, as listed.")
    applicant_city: str | None = Field(None, description="The applicant's city, as listed.")
    applicant_state: str | None = Field(None, description="The applicant's state, as listed.")
    match_confidence: Literal["high", "medium", "low"] = Field(
        description="How likely this applicant is the company searched for."
    )
    match_reason: str = Field(description="Why it was given that confidence.")


class FdaDeviceClearancesOutput(BaseModel):
    """The devices found. Metrics come separately, in Result.metrics."""

    ok: bool = Field(description="False when openFDA could not be searched or read.")
    failure: str | None = Field(None, description="Why it failed; None when ok.")
    devices: list[Device] = Field([], description="Matching devices, newest first.")
    total_found: int = Field(0, description="Matching devices before max_devices.")
