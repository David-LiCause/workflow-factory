"""web_research input and output types. See ``README.md``."""

from __future__ import annotations

from typing import Self

from pydantic import BaseModel, Field, field_validator, model_validator

from clients.llm import Source


class WebResearchInput(BaseModel):
    """A question to answer from the web."""

    question: str = Field(description="The question to answer.")
    instructions: str | None = Field(
        None, description="Extra guidance: what to look for, or how to answer."
    )
    max_searches: int = Field(3, ge=1, description="The most web searches to run.")
    allowed_domains: list[str] | None = Field(
        None, description="Search only these sites. Not with blocked_domains."
    )
    blocked_domains: list[str] | None = Field(
        None, description="Never use these sites. Not with allowed_domains."
    )

    @field_validator("question")
    @classmethod
    def _not_blank(cls, question: str) -> str:
        if not question.strip():
            raise ValueError("question must not be blank")
        return question

    @model_validator(mode="after")
    def _one_domain_filter(self) -> Self:
        if self.allowed_domains and self.blocked_domains:
            raise ValueError("Set allowed_domains or blocked_domains, not both")
        return self


class WebResearchOutput(BaseModel):
    """The answer and where it came from. Metrics come separately, in Result.metrics."""

    found: bool = Field(description="Whether the web gave a sourced answer.")
    answer: str = Field("", description="The answer; empty when not found.")
    sources: list[Source] = Field(
        [], description="The pages the answer quotes or links: url, title and quoted_text."
    )
    failure: str | None = Field(None, description="Why there is no answer; None when found.")
