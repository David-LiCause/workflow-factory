"""The data and errors of ``LLM.search``, and the client's errors. Provider-neutral."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class Source(BaseModel):
    """A web page the answer quotes."""

    url: str = Field(description="The page's address.")
    title: str = Field("", description="The page's title.")
    quoted_text: str = Field(
        "", description="The text the answer quotes from the page. Empty with OpenAI and Gemini."
    )


class SearchError(BaseModel):
    """A web search or page fetch that failed."""

    tool: Literal["web_search", "web_fetch"] = Field(description="What failed.")
    code: str = Field(description="The provider's error code, e.g. 'unavailable'.")


class SearchResult(BaseModel):
    """An answer from the web."""

    answer: str = Field("", description="The answer text.")
    sources: list[Source] = Field([], description="What the answer quotes. Empty if nothing.")
    searches: int = Field(0, ge=0, description="Searches that ran; failed ones aren't counted.")
    errors: list[SearchError] = Field([], description="Searches and page fetches that failed.")
    warnings: list[str] = Field([], description="Limits the provider didn't keep.")


class LLMError(RuntimeError):
    """The model declined or could not finish the request, or the provider isn't set up."""


class ClaudeError(LLMError):
    """Claude declined or could not finish the request."""


class WebSearchUnsupportedError(RuntimeError):
    """The model or provider can't search the web, or web search is turned off."""
