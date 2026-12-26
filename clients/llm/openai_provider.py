"""OpenAI, through the Responses API: the requests and replies behind ``LLM``'s methods."""

from __future__ import annotations

import os
import re
from collections.abc import Callable
from typing import Any

from pydantic import BaseModel

from clients.llm.types import (
    LLMError,
    SearchError,
    SearchResult,
    Source,
    WebSearchUnsupportedError,
)


def openai_client(api_key: str | None) -> Any:
    """An SDK client. ``.env`` must already be loaded."""
    try:
        import openai
    except ImportError as exc:
        raise ImportError(
            "OpenAI models need the OpenAI SDK. Install the extra: uv sync --extra openai"
        ) from exc
    if api_key:
        return openai.OpenAI(api_key=api_key)
    if not os.environ.get("OPENAI_API_KEY"):
        raise LLMError("No OpenAI API key: set OPENAI_API_KEY in .env, or pass api_key=")
    return openai.OpenAI()


def build_request(model: str, max_tokens: int, messages: list[Any]) -> dict[str, Any]:
    """The arguments every call shares. ``store=False``: OpenAI keeps nothing to retrieve."""
    request: dict[str, Any] = {
        "model": model,
        "max_output_tokens": max_tokens,
        "store": False,
        "input": [{"role": m.role, "content": m.content} for m in messages if m.role != "system"],
    }
    system = "\n\n".join(m.content for m in messages if m.role == "system")
    if system:
        request["instructions"] = system
    return request


def schema_format(schema: type[BaseModel]) -> dict[str, Any]:
    """The ``text`` argument that makes the reply follow ``schema``."""
    from openai import pydantic_function_tool

    return {
        "format": {
            "type": "json_schema",
            "name": re.sub(r"[^a-zA-Z0-9_-]", "_", schema.__name__)[:64],
            "schema": pydantic_function_tool(schema)["function"]["parameters"],
            "strict": True,
        }
    }


def check_reply(response: Any) -> None:
    """Raise if the reply was refused, cut off or failed."""
    if response.status == "failed":
        reason = response.error.message if response.error else "no reason given"
        raise LLMError(f"OpenAI's request failed: {reason}")
    if response.status == "incomplete":
        reason = response.incomplete_details and response.incomplete_details.reason
        if reason == "max_output_tokens":
            raise LLMError("OpenAI's reply was cut off at max_tokens; raise max_tokens")
        raise LLMError(f"OpenAI's reply is incomplete (reason={reason})")
    if any(part.type == "refusal" for part in _parts(response.output)):
        raise LLMError("OpenAI declined the request (refusal)")


def reply_text(response: Any) -> str:
    return "".join(p.text for p in _parts(response.output) if p.type == "output_text")


def search_openai(
    client: Any,
    request: dict[str, Any],
    *,
    max_searches: int,
    allowed_domains: list[str] | None,
    blocked_domains: list[str] | None,
    record: Callable[[Any, int], None],
) -> SearchResult:
    """Run ``request`` with the web search tool.

    ``record`` gets the response and the number of searches billed in it.
    """
    tool: dict[str, Any] = {"type": "web_search"}
    if allowed_domains:
        tool["filters"] = {"allowed_domains": allowed_domains}
    if blocked_domains:
        tool["filters"] = {"blocked_domains": blocked_domains}
    # The cap covers opening and reading pages too, so searches can't go over it.
    response = _create(client, {**request, "tools": [tool], "max_tool_calls": max_searches})
    calls = [item for item in response.output if item.type == "web_search_call"]
    # Billed per search call, however many queries it holds. Opening a page isn't a search.
    searches = sum(c.action.type == "search" and c.status == "completed" for c in calls)
    record(response, searches)
    errors = [
        SearchError(tool="web_search" if c.action.type == "search" else "web_fetch", code=c.status)
        for c in calls
        if c.status == "failed"
    ]
    return _read(response.output, searches, errors)


def _create(client: Any, request: dict[str, Any]) -> Any:
    try:
        return client.responses.create(**request)
    except Exception as exc:
        # A 400 naming web search as unsupported or turned off. Anything else is left alone.
        message = str(exc).lower().replace("_", " ")
        if (
            getattr(exc, "status_code", None) == 400
            and "web search" in message
            and ("not support" in message or "not enabled" in message)
        ):
            raise WebSearchUnsupportedError(
                f"Web search is not available for model {request['model']!r}: {exc}"
            ) from exc
        raise


def _parts(output: list[Any]) -> list[Any]:
    return [part for item in output if item.type == "message" for part in item.content]


def _read(output: list[Any], searches: int, errors: list[SearchError]) -> SearchResult:
    """The answer is the text after the last search; its citations are the sources."""
    last = max((i for i, item in enumerate(output) if item.type == "web_search_call"), default=-1)
    answer = [p for p in _parts(output[last + 1 :]) if p.type == "output_text"]
    sources: dict[str, Source] = {}
    for part in answer:
        for note in part.annotations:
            if note.type == "url_citation":
                # A citation marks a place in the answer; it quotes nothing from the page.
                sources.setdefault(note.url, Source(url=note.url, title=note.title or ""))
    return SearchResult(
        answer="".join(p.text for p in answer).strip(),
        sources=list(sources.values()),
        searches=searches,
        errors=errors,
    )
