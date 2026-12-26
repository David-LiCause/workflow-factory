"""The LLM client. Claude calls are here; OpenAI's are in ``openai_provider.py``."""

from __future__ import annotations

import logging
import threading
from typing import Any, Literal, TypeVar

from pydantic import BaseModel, Field

from clients.llm.claude_search import search_claude
from clients.llm.openai_provider import (
    build_request,
    check_reply,
    openai_client,
    reply_text,
    schema_format,
    search_openai,
)
from clients.llm.types import ClaudeError, LLMError, SearchResult

S = TypeVar("S", bound=BaseModel)

DEFAULT_MODEL = "claude-haiku-5-5"
SEARCH_FEE_USD = 0.01  # $10 per 1,000 web searches, on top of tokens

_logger = logging.getLogger(__name__)

# One price updater for the process, started by the first LLM with a real client.
_price_updates: Any = None
_price_updates_lock = threading.Lock()


class Message(BaseModel):
    """One message in a conversation with the model."""

    role: Literal["system", "user", "assistant"] = Field(description="Who the message is from.")
    content: str = Field("", description="The message text.")


class Usage(BaseModel):
    """Tokens and estimated cost, added up over the calls it is passed to."""

    input_tokens: int = Field(0, ge=0, description="Input tokens.")
    output_tokens: int = Field(0, ge=0, description="Output tokens, including thinking.")
    searches: int = Field(0, ge=0, description="Web searches that ran and were billed.")
    cost_usd: float = Field(0.0, ge=0, description="Estimated cost in USD, with search fees.")


class LLM:
    """Claude (the default) or an OpenAI model, chosen by the model name.

    ``"openai:<model>"`` uses the OpenAI Responses API; a name without a prefix is Claude,
    through the Anthropic Messages API. ``.env`` is loaded first if present. Claude credentials
    are resolved by the Anthropic SDK, in order: ``api_key`` (if you pass one),
    ``ANTHROPIC_API_KEY``, ``ANTHROPIC_AUTH_TOKEN``, the active ``ant auth login`` profile. So a
    key is optional on a machine signed in with ``ant``; set ``ANTHROPIC_API_KEY`` for unattended
    runs (CI, cloud jobs). OpenAI needs ``api_key`` or ``OPENAI_API_KEY``. Retries and timeouts
    are the SDK's defaults.
    """

    def __init__(
        self,
        model: str = DEFAULT_MODEL,
        *,
        api_key: str | None = None,
        max_tokens: int = 16000,
        client: Any = None,
    ) -> None:
        self.model = model
        self.max_tokens = max_tokens
        self._provider, self._api_model = _choose_provider(model)
        if client is None:
            try:
                import genai_prices  # noqa: F401  (checked here, used for costs)
                from dotenv import find_dotenv, load_dotenv
            except ImportError as exc:  # pragma: no cover
                raise ImportError(
                    "LLM needs more packages. Install the extra: uv sync --extra llm "
                    "(Claude) or uv sync --extra openai (OpenAI)"
                ) from exc
            load_dotenv(find_dotenv(usecwd=True))
            if self._provider == "openai":
                client = openai_client(api_key)
            else:
                try:
                    import anthropic
                except ImportError as exc:  # pragma: no cover
                    raise ImportError(
                        "Claude models need the Anthropic SDK. Install the extra: "
                        "uv sync --extra llm"
                    ) from exc
                client = anthropic.Anthropic(api_key=api_key) if api_key else anthropic.Anthropic()
            _start_price_updates()
        self._client = client

    def complete(self, messages: list[Message], *, usage: Usage | None = None) -> Message:
        """Answer ``messages`` with a text reply from the assistant.

        The call's tokens and cost are added to ``usage``, if given.
        """
        if self._provider == "openai":
            reply = self._ask_openai(messages, usage)
            return Message(role="assistant", content=reply_text(reply))
        response = self._client.messages.create(
            model=self.model, max_tokens=self.max_tokens, **_split(messages)
        )
        self._add_usage(usage, response)
        _check_stop(response)
        text = "".join(b.text for b in response.content if b.type == "text")
        return Message(role="assistant", content=text)

    def complete_structured(
        self, messages: list[Message], schema: type[S], *, usage: Usage | None = None
    ) -> S:
        """Answer ``messages`` with an instance of the Pydantic model ``schema``.

        The call's tokens and cost are added to ``usage``, if given.
        """
        if self._provider == "openai":
            reply = self._ask_openai(messages, usage, text=schema_format(schema))
            text = reply_text(reply)
            if not text:
                raise LLMError("OpenAI's reply had no text")
            return schema.model_validate_json(text)
        from anthropic import transform_schema

        # Not messages.parse(): it validates the reply before returning it, so a cut-off reply
        # would raise without its usage being read.
        response = self._client.messages.create(
            model=self.model,
            max_tokens=self.max_tokens,
            output_config={"format": {"type": "json_schema", "schema": transform_schema(schema)}},
            **_split(messages),
        )
        self._add_usage(usage, response)
        _check_stop(response)
        text = next((b.text for b in response.content if b.type == "text"), None)
        if text is None:
            raise ClaudeError("Claude's reply had no text")
        return schema.model_validate_json(text)

    def search(
        self,
        messages: list[Message],
        *,
        max_searches: int,
        allowed_domains: list[str] | None = None,
        blocked_domains: list[str] | None = None,
        usage: Usage | None = None,
    ) -> SearchResult:
        """Answer ``messages`` by searching the web, with the sources of the answer.

        At most ``max_searches`` searches are run. ``allowed_domains`` or ``blocked_domains``
        (not both) limit the sites. Failed searches are returned in ``errors``, not raised.
        The call's tokens, searches and cost are added to ``usage``, if given.
        """
        if max_searches < 1:
            raise ValueError("max_searches must be at least 1")
        if allowed_domains and blocked_domains:
            raise ValueError("Set allowed_domains or blocked_domains, not both")

        def record(response: Any, searches: int) -> None:
            self._add_usage(usage, response, searches)
            (check_reply if self._provider == "openai" else _check_stop)(response)

        if self._provider == "openai":
            return search_openai(
                self._client,
                build_request(self._api_model, self.max_tokens, messages),
                max_searches=max_searches,
                allowed_domains=allowed_domains,
                blocked_domains=blocked_domains,
                record=record,
            )
        return search_claude(
            self._client,
            {"model": self.model, "max_tokens": self.max_tokens, **_split(messages)},
            max_searches=max_searches,
            allowed_domains=allowed_domains,
            blocked_domains=blocked_domains,
            record=record,
        )

    def _ask_openai(self, messages: list[Message], usage: Usage | None, **options: Any) -> Any:
        request = build_request(self._api_model, self.max_tokens, messages)
        response = self._client.responses.create(**request, **options)
        self._add_usage(usage, response)
        check_reply(response)
        return response

    def _add_usage(self, usage: Usage | None, response: Any, searches: int = 0) -> None:
        """Add one request's tokens, searches and cost to ``usage``. Priced per request, since
        some models cost more per token for long prompts."""
        if usage is None:
            return
        from genai_prices import Usage as PricedTokens
        from genai_prices import calc_price

        if response.usage is None:  # a failed OpenAI request has none
            return
        cache: dict[str, int] = {}
        if self._provider == "openai":  # input_tokens includes these, at their own rates
            details = response.usage.input_tokens_details
            cache = {
                "cache_read_tokens": details.cached_tokens,
                "cache_write_tokens": details.cache_write_tokens,
            }
        tokens = PricedTokens(
            input_tokens=response.usage.input_tokens,
            output_tokens=response.usage.output_tokens,
            **cache,
        )
        usage.input_tokens += response.usage.input_tokens
        usage.output_tokens += response.usage.output_tokens
        usage.searches += searches
        usage.cost_usd += searches * SEARCH_FEE_USD
        try:
            price = calc_price(tokens, self._api_model, provider_id=self._provider)
        except LookupError:
            _logger.warning("No price for model %r; its token cost is counted as 0", self.model)
            return
        usage.cost_usd += float(price.total_price)


def _choose_provider(model: str) -> tuple[str, str]:
    """The provider of ``model``, and the name its API knows the model by."""
    prefix, colon, name = model.partition(":")
    if not colon:
        return "anthropic", model
    if prefix != "openai":
        raise ValueError(
            f"Unknown provider prefix in model {model!r}: use 'openai:<model>', "
            "or a Claude model name with no prefix"
        )
    if not name:
        raise ValueError(f"Add a model name after the prefix in {model!r}")
    return "openai", name


def _start_price_updates() -> None:
    """Download current prices in the background. Until then, or if it fails, the prices that
    came with the package are used."""
    global _price_updates
    from genai_prices import UpdatePrices

    with _price_updates_lock:
        if _price_updates is None:
            _price_updates = UpdatePrices()
            _price_updates.start()


def _split(messages: list[Message]) -> dict[str, Any]:
    """Anthropic takes system text as a separate argument, not as a message."""
    system = "\n\n".join(m.content for m in messages if m.role == "system")
    chat = [{"role": m.role, "content": m.content} for m in messages if m.role != "system"]
    kwargs: dict[str, Any] = {"messages": chat}
    if system:
        kwargs["system"] = system
    return kwargs


def _check_stop(response: Any) -> None:
    if response.stop_reason == "refusal":
        raise ClaudeError("Claude declined the request (stop_reason=refusal)")
    if response.stop_reason == "max_tokens":
        raise ClaudeError(
            "Claude's reply was cut off at max_tokens; raise max_tokens or chunk less"
        )
