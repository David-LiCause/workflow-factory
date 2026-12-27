"""Web search with Claude: the Anthropic-specific requests and replies behind ``LLM.search``."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from clients.llm.types import (
    ClaudeError,
    SearchError,
    SearchResult,
    Source,
    WebSearchUnsupportedError,
)

# The basic tool versions: Claude calls them directly, so every search and error is in the reply
# and ``max_uses`` holds across continuations. Every model with web search supports them.
SEARCH_TOOL = "web_search_20250305"
FETCH_TOOL = "web_fetch_20250910"
MAX_FETCHES = 5  # pages opened per call
MAX_FETCH_TOKENS = 20_000  # content kept from each page
MAX_CONTINUATIONS = 5  # times a paused turn is resumed


def search_claude(
    client: Any,
    request: dict[str, Any],
    *,
    max_searches: int,
    allowed_domains: list[str] | None,
    blocked_domains: list[str] | None,
    record: Callable[[Any, int], None],
) -> SearchResult:
    """Run ``request`` with the web tools, resuming paused turns.

    ``record`` gets each response and the number of searches that ran in it.
    """
    domains: dict[str, Any] = {}
    if allowed_domains:
        domains["allowed_domains"] = allowed_domains
    if blocked_domains:
        domains["blocked_domains"] = blocked_domains
    # Sent unchanged on every continuation: the API counts the turn's earlier uses against
    # max_uses, and editing the tools would break the conversation so far.
    tools = [
        {"type": SEARCH_TOOL, "name": "web_search", "max_uses": max_searches, **domains},
        {
            "type": FETCH_TOOL,
            "name": "web_fetch",
            "max_uses": MAX_FETCHES,
            "max_content_tokens": MAX_FETCH_TOKENS,
            "citations": {"enabled": True},
            **domains,
        },
    ]

    messages = list(request["messages"])
    blocks: list[Any] = []
    for _ in range(MAX_CONTINUATIONS + 1):
        response = _create(client, {**request, "messages": messages, "tools": tools})
        record(response, sum(_is_search(block) for block in response.content))
        blocks.extend(response.content)
        if response.stop_reason != "pause_turn":
            return _read(blocks)
        messages = [*messages, {"role": "assistant", "content": response.content}]
    raise ClaudeError(
        f"Claude's turn was still paused (pause_turn) after {MAX_CONTINUATIONS} continuations"
    )


def _create(client: Any, request: dict[str, Any]) -> Any:
    try:
        return client.messages.create(**request)
    except Exception as exc:
        # A 400 naming a web tool as unsupported or turned off. Anything else is left alone.
        message = str(exc).lower().replace("_", " ")
        if (
            getattr(exc, "status_code", None) == 400
            and ("web search" in message or "web fetch" in message)
            and ("not support" in message or "not enabled" in message)
        ):
            raise WebSearchUnsupportedError(
                f"Web search is not available for model {request['model']!r}: {exc}"
            ) from exc
        raise


def _is_search(block: Any) -> bool:
    """A search that ran. A failed one has an error object, not a list, and isn't billed."""
    return block.type == "web_search_tool_result" and isinstance(block.content, list)


def _read(blocks: list[Any]) -> SearchResult:
    """The answer is the text after the last tool block; its citations are the sources."""
    errors: list[SearchError] = []
    pages: list[Any] = []  # fetch results, in order
    last_tool = -1
    for i, block in enumerate(blocks):
        if block.type == "server_tool_use":
            last_tool = i
        elif block.type in ("web_search_tool_result", "web_fetch_tool_result"):
            last_tool = i
            code = getattr(block.content, "error_code", None)
            if code:
                errors.append(SearchError(tool=block.type.removesuffix("_tool_result"), code=code))
            elif block.type == "web_fetch_tool_result":
                pages.append(block.content)

    answer = [block for block in blocks[last_tool + 1 :] if block.type == "text"]
    sources: dict[tuple[str, str], Source] = {}
    for block in answer:
        for citation in block.citations or []:
            source = _source(citation, pages)
            if source:
                sources.setdefault((source.url, source.quoted_text), source)
    return SearchResult(
        answer="".join(block.text for block in answer).strip(),
        sources=list(sources.values()),
        searches=sum(_is_search(block) for block in blocks),
        errors=errors,
    )


def _source(citation: Any, pages: list[Any]) -> Source | None:
    if citation.type == "web_search_result_location":
        url, title = citation.url, citation.title
    else:
        # A quote from a fetched page names the document, not its URL. Find the page holding
        # the quoted text; a PDF has no text to search, so fall back to the document's number.
        page = next(
            (
                p
                for p in pages
                if p.content.source.type == "text" and citation.cited_text in p.content.source.data
            ),
            None,
        )
        if page is None:
            index = getattr(citation, "document_index", len(pages))
            if index >= len(pages):
                return None
            page = pages[index]
        url, title = page.url, page.content.title
    return Source(url=url, title=title or "", quoted_text=citation.cited_text)
