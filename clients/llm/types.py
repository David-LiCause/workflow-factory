"""The data and errors of ``LLM.search``, and the client's errors."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class Source(BaseModel):
    """A web page behind the answer."""

    url: str = Field(description="The page's address.")
    title: str = Field("", description="The page's title.")
    quoted_text: str = Field(
        "", description="The text the answer quotes. Empty if the answer only links the page."
    )


class SearchError(BaseModel):
    """A web search or page fetch that failed."""

    tool: Literal["web_search", "web_fetch"] = Field(description="What failed.")
    code: str = Field(description="OpenRouter's reason, e.g. 'url_not_accessible'.")


class SearchResult(BaseModel):
    """An answer from the web."""

    answer: str = Field("", description="The answer text.")
    sources: list[Source] = Field(
        [], description="The pages the answer quotes or links. Empty if none."
    )
    searches: int = Field(0, ge=0, description="Searches that ran; failed ones aren't counted.")
    errors: list[SearchError] = Field([], description="Searches and page fetches that failed.")


class LLMError(RuntimeError):
    """The model declined or could not finish the request, or no API key is set."""


class BudgetExceededError(RuntimeError):
    """The OpenRouter spending limit or credits are used up. Stop: trying again won't help."""


class WebSearchUnsupportedError(RuntimeError):
    """The model can't search the web."""
