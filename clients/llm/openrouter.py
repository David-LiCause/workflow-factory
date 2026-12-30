"""OpenRouter's Responses API: the requests and replies behind ``LLM``'s methods."""

from __future__ import annotations

import os
import re
from typing import Any

from pydantic import BaseModel

from clients.llm.types import (
    BudgetExceededError,
    LLMError,
    SearchError,
    SearchResult,
    Source,
    WebSearchUnsupportedError,
)

BASE_URL = "https://openrouter.ai/api/v1"
MAX_FETCHES = 5  # pages opened per call
MAX_FETCH_TOKENS = 20_000  # content kept from each page

# JSON Schema keywords that Claude doesn't enforce.
_LIMITS = (
    "default",
    "exclusiveMaximum",
    "exclusiveMinimum",
    "maxItems",
    "maxLength",
    "maximum",
    "minItems",
    "minLength",
    "minimum",
    "multipleOf",
    "pattern",
)
# Refusals for lack of money that last, unlike "openrouter_in_flight_budget".
_SPENT = (
    "openrouter_credits",
    "openrouter_guardrail_budget",
    "openrouter_key_limit",
    "openrouter_workspace_budget",
)


def connect(api_key: str | None) -> Any:
    """An SDK client for OpenRouter. ``.env`` must already be loaded."""
    try:
        import openai
    except ImportError as exc:
        raise ImportError("LLM needs more packages. Install them: uv sync --extra llm") from exc
    key = api_key or os.environ.get("OPENROUTER_API_KEY")
    if not key:
        raise LLMError("No OpenRouter API key: set OPENROUTER_API_KEY in .env, or pass api_key=")
    return openai.OpenAI(api_key=key, base_url=BASE_URL)


def build_request(model: str, max_tokens: int, messages: list[Any]) -> dict[str, Any]:
    """The arguments every call shares."""
    # Only hosts that support everything in the request, so that nothing is silently ignored.
    hosts: dict[str, Any] = {"require_parameters": True}
    if _is_claude(model):
        hosts["only"] = ["anthropic"]  # not a cloud's copy, which can behave differently
    request: dict[str, Any] = {
        "model": model,
        "max_output_tokens": max_tokens,
        "store": False,
        "input": [{"role": m.role, "content": m.content} for m in messages if m.role != "system"],
        "extra_body": {"provider": hosts},
    }
    system = "\n\n".join(m.content for m in messages if m.role == "system")
    if system:
        request["instructions"] = system
    return request


def schema_format(schema: type[BaseModel]) -> dict[str, Any]:
    """The ``text`` argument that makes the reply follow ``schema``."""
    from openai import pydantic_function_tool

    json_schema = pydantic_function_tool(schema)["function"]["parameters"]
    _describe_limits(json_schema)
    return {
        "format": {
            "type": "json_schema",
            "name": re.sub(r"[^a-zA-Z0-9_-]", "_", schema.__name__)[:64],
            "schema": json_schema,
            "strict": True,
        }
    }


def web_tools(
    model: str,
    max_searches: int,
    allowed_domains: list[str] | None,
    blocked_domains: list[str] | None,
) -> list[dict[str, Any]]:
    """The web search and page fetch tools. Claude uses Anthropic's, which quote their sources.
    Other models use engines that keep every limit, which their own search tools don't."""
    claude = _is_claude(model)
    search: dict[str, Any] = {"engine": "native" if claude else "exa", "max_uses": max_searches}
    fetch: dict[str, Any] = {
        "engine": "native" if claude else "openrouter",
        "max_uses": MAX_FETCHES,
        "max_content_tokens": MAX_FETCH_TOKENS,
    }
    if allowed_domains:
        search["allowed_domains"] = fetch["allowed_domains"] = allowed_domains
    if blocked_domains:
        search["excluded_domains"] = fetch["blocked_domains"] = blocked_domains
    return [
        {"type": "openrouter:web_search", "parameters": search},
        {"type": "openrouter:web_fetch", "parameters": fetch},
    ]


def send(client: Any, request: dict[str, Any]) -> Any:
    """Make the call, turning a spent budget or a model without web tools into our errors."""
    from openai import APIStatusError

    try:
        return client.responses.create(**request)
    except APIStatusError as exc:
        error = exc.body if isinstance(exc.body, dict) else {}
        limit = (error.get("metadata") or {}).get("limit_source")
        if limit in _SPENT or (limit is None and exc.status_code == 402):
            raise BudgetExceededError(
                f"OpenRouter's spending limit is reached: {error.get('message') or exc}"
            ) from exc
        if exc.status_code == 404 and "support tool use" in str(exc):
            raise WebSearchUnsupportedError(
                f"Web search is not available for model {request['model']!r}: {exc}"
            ) from exc
        raise


def check_reply(response: Any) -> None:
    """Raise if the reply was refused, cut off or failed."""
    if response.status == "failed":
        reason = response.error.message if response.error else "no reason given"
        raise LLMError(f"The request failed: {reason}")
    if response.status == "incomplete":
        reason = response.incomplete_details and response.incomplete_details.reason
        if reason == "max_output_tokens":
            raise LLMError(
                "The reply was cut off at max_tokens; raise max_tokens or send less at once"
            )
        raise LLMError(f"The reply is incomplete (reason={reason})")
    if any(part.type == "refusal" for part in _parts(response.output)):
        raise LLMError("The model declined the request (refusal)")


def reply_text(response: Any) -> str:
    return "".join(p.text for p in _parts(response.output) if p.type == "output_text")


def count_searches(response: Any) -> int:
    """The searches that ran and were billed."""
    details = getattr(response.usage, "server_tool_use_details", None) or {}
    return details.get("web_search_requests") or 0


def read_search(response: Any) -> SearchResult:
    """The answer is the text after the last search or fetch, and its sources the pages it quotes
    or links."""
    output = response.output
    tools = [i for i, item in enumerate(output) if item.type.startswith("openrouter:web_")]
    answer = [p for p in _parts(output[max(tools, default=-1) + 1 :]) if p.type == "output_text"]
    text = "".join(p.text for p in answer).strip()

    quoted: dict[tuple[str, str], Source] = {}
    read: dict[str, Source] = {}  # pages the model saw but didn't quote
    errors: list[SearchError] = []
    for item in (output[i] for i in tools):
        if item.status != "completed":
            code = getattr(item, "error", None) or item.status
            errors.append(SearchError(tool=item.type.removeprefix("openrouter:"), code=code))
        elif item.type == "openrouter:web_fetch":
            read[item.url] = Source(url=item.url, title=getattr(item, "title", None) or "")
    for note in (note for part in answer for note in part.annotations):
        if note.type != "url_citation":
            continue
        source = Source(url=note.url, title=note.title or "")
        if getattr(note, "uncited", False):
            read.setdefault(note.url, source)
        else:
            source.quoted_text = getattr(note, "content", None) or ""
            quoted.setdefault((source.url, source.quoted_text), source)

    quoted_urls = {url for url, _ in quoted}
    linked = [s for url, s in read.items() if url not in quoted_urls and _links(text, url)]
    return SearchResult(
        answer=text,
        sources=[*quoted.values(), *linked],
        searches=count_searches(response),
        errors=errors,
    )


def _is_claude(model: str) -> bool:
    return model.startswith("anthropic/")


def _describe_limits(node: Any) -> None:
    """Add each field's limits to its description, as Anthropic's SDK does."""
    if isinstance(node, list):
        for item in node:
            _describe_limits(item)
    elif isinstance(node, dict):
        # A field that is named like a limit has a schema here, not a plain value.
        limits = [
            f"{key}: {node[key]}" for key in _LIMITS if isinstance(node.get(key), str | int | float)
        ]
        for value in node.values():
            _describe_limits(value)
        if limits:
            note = "{" + ", ".join(limits) + "}"
            node["description"] = "\n\n".join(filter(None, [node.get("description"), note]))


def _links(text: str, url: str) -> bool:
    """True if ``text`` has this exact address, not just a longer one that starts with it."""
    return re.search(re.escape(url.rstrip("/")) + r"/?(?![\w/?#=&%-])", text) is not None


def _parts(output: list[Any]) -> list[Any]:
    return [part for item in output if item.type == "message" for part in item.content]
