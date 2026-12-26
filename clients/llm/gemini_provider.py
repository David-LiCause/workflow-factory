"""Gemini, through the Gemini Developer API: the requests and replies behind ``LLM``'s methods."""

from __future__ import annotations

import os
from collections.abc import Callable
from typing import Any
from urllib.parse import urlsplit

from clients.llm.types import LLMError, SearchResult, Source, WebSearchUnsupportedError

# Grounding sources link to Google's redirector instead of the page.
REDIRECT_HOST = "vertexaisearch.cloud.google.com"
REDIRECT_TIMEOUT = 5.0  # seconds

# Gemini 3 and newer are billed for each search query, older models once for each prompt that
# searched. Full price: the monthly free allowance isn't subtracted.
QUERY_FEE_USD = 0.014  # $14 per 1,000 search queries
OLD_MODEL_FEE_USD = 0.035  # $35 per 1,000 grounded prompts


def gemini_client(api_key: str | None) -> Any:
    """An SDK client for the Developer API (not Vertex AI). ``.env`` must already be loaded."""
    try:
        from google import genai
    except ImportError as exc:
        raise ImportError(
            "Gemini models need the Google Gen AI SDK. Install the extra: uv sync --extra gemini"
        ) from exc
    key = api_key or os.environ.get("GEMINI_API_KEY")
    if not key:
        raise LLMError("No Gemini API key: set GEMINI_API_KEY in .env, or pass api_key=")
    return genai.Client(api_key=key, vertexai=False)


def build_request(model: str, max_tokens: int, messages: list[Any]) -> dict[str, Any]:
    """The arguments every call shares."""
    config: dict[str, Any] = {"max_output_tokens": max_tokens}
    system = "\n\n".join(m.content for m in messages if m.role == "system")
    if system:
        config["system_instruction"] = system
    contents = [
        {"role": "model" if m.role == "assistant" else "user", "parts": [{"text": m.content}]}
        for m in messages
        if m.role != "system"
    ]
    return {"model": model, "contents": contents, "config": config}


def check_reply(response: Any) -> None:
    """Raise if the prompt or reply was blocked, or the reply was cut off."""
    if not response.candidates:
        feedback = response.prompt_feedback
        reason = feedback and feedback.block_reason
        if reason:
            raise LLMError(f"Gemini blocked the request (block_reason={_name(reason)})")
        raise LLMError("Gemini returned no reply")
    reason = response.candidates[0].finish_reason
    if reason == "MAX_TOKENS":
        raise LLMError("Gemini's reply was cut off at max_tokens; raise max_tokens")
    if reason != "STOP":
        raise LLMError(f"Gemini did not finish the reply (finish_reason={_name(reason)})")


def reply_text(response: Any) -> str:
    """The reply's text, without the model's thoughts."""
    content = response.candidates[0].content
    parts = (content and content.parts) or []
    return "".join(p.text for p in parts if p.text and not p.thought)


def token_counts(response: Any) -> tuple[int, int, dict[str, int]] | None:
    """Input tokens, output tokens and the cached part of the input, as they are billed."""
    usage = response.usage_metadata
    if usage is None:
        return None
    # Tool tokens (search results) are billed as input, thoughts as output.
    tokens_in = (usage.prompt_token_count or 0) + (usage.tool_use_prompt_token_count or 0)
    tokens_out = (usage.candidates_token_count or 0) + (usage.thoughts_token_count or 0)
    return tokens_in, tokens_out, {"cache_read_tokens": usage.cached_content_token_count or 0}


def search_fee(model: str, searches: int) -> float:
    """The fee of one request that ran ``searches``."""
    if model.startswith(("gemini-1", "gemini-2")):
        return OLD_MODEL_FEE_USD if searches else 0.0
    return searches * QUERY_FEE_USD


def search_gemini(
    client: Any,
    request: dict[str, Any],
    *,
    max_searches: int,
    record: Callable[[Any, int], None],
) -> SearchResult:
    """Run ``request`` with Grounding with Google Search.

    ``record`` gets the response and the number of search queries it reports.
    """
    # The API has no setting that caps searches, so the limit can only be asked for.
    limit = f"Run at most {max_searches} web searches."
    config = dict(request["config"])
    system = config.get("system_instruction")
    config["system_instruction"] = f"{system}\n\n{limit}" if system else limit
    config["tools"] = [{"google_search": {}}]

    response = _create(client, {**request, "config": config})
    grounding = response.candidates[0].grounding_metadata if response.candidates else None
    queries = [q for q in (grounding and grounding.web_search_queries) or [] if q]
    searches = len(set(queries))
    record(response, searches)

    warnings = []
    if searches > max_searches:
        warnings.append(f"Gemini ran {searches} searches, over max_searches={max_searches}")
    return SearchResult(
        answer=reply_text(response).strip(),
        sources=_sources(grounding),
        searches=searches,
        warnings=warnings,
    )


def _create(client: Any, request: dict[str, Any]) -> Any:
    try:
        return client.models.generate_content(**request)
    except Exception as exc:
        # A 400 naming search as unsupported or turned off. Anything else is left alone.
        message = str(exc).lower().replace("_", " ")
        if (
            getattr(exc, "code", None) == 400
            and "search" in message
            and ("not support" in message or "not enabled" in message)
        ):
            raise WebSearchUnsupportedError(
                f"Web search is not available for model {request['model']!r}: {exc}"
            ) from exc
        raise


def _sources(grounding: Any) -> list[Source]:
    """The pages the answer is grounded on: the chunks that support some of its text."""
    if grounding is None:
        return []
    chunks = grounding.grounding_chunks or []
    cited = [
        i
        for support in grounding.grounding_supports or []
        for i in support.grounding_chunk_indices or []
    ]
    sources: dict[str, Source] = {}
    for i in dict.fromkeys(cited):
        web = chunks[i].web if i < len(chunks) else None
        if web and web.uri:
            url = _page_url(web.uri)
            sources.setdefault(url, Source(url=url, title=web.title or ""))
    return list(sources.values())


def _page_url(uri: str) -> str:
    """Where a Google redirect link points, or ``uri`` if that can't be found out.

    Only Google's redirector is asked, and its redirect isn't followed, so the page itself (an
    address that came from the web) is never requested.
    """
    if urlsplit(uri).hostname != REDIRECT_HOST:
        return uri
    import httpx

    try:
        location = httpx.head(uri, timeout=REDIRECT_TIMEOUT).headers.get("location", "")
    except httpx.HTTPError:
        return uri
    return location if location.startswith(("https://", "http://")) else uri


def _name(reason: Any) -> str:
    return str(getattr(reason, "value", reason))
