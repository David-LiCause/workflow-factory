"""The LLM client. The requests to OpenRouter and its replies are in ``openrouter.py``."""

from __future__ import annotations

import logging
from typing import Any, Literal, TypeVar

from pydantic import BaseModel, Field

from clients.llm import openrouter
from clients.llm.types import LLMError, SearchResult

S = TypeVar("S", bound=BaseModel)

DEFAULT_MODEL = "anthropic/claude-haiku-5.5"

_logger = logging.getLogger(__name__)


class Message(BaseModel):
    """One message in a conversation with the model."""

    role: Literal["system", "user", "assistant"] = Field(description="Who the message is from.")
    content: str = Field("", description="The message text.")


class Usage(BaseModel):
    """Tokens and cost, added up over the calls it is passed to."""

    input_tokens: int = Field(0, ge=0, description="Input tokens.")
    output_tokens: int = Field(0, ge=0, description="Output tokens, including thinking.")
    searches: int = Field(0, ge=0, description="Web searches that ran and were billed.")
    cost_usd: float = Field(0.0, ge=0, description="What OpenRouter charged, in USD.")


class LLM:
    """Claude, OpenAI, Gemini and other models, all through OpenRouter.

    One API key and one spending limit cover every model. The key is ``api_key``, or
    ``OPENROUTER_API_KEY`` from the environment or ``.env``. When the limit is reached, calls
    raise ``BudgetExceededError``. Retries and timeouts are the OpenAI SDK's defaults.
    """

    def __init__(
        self,
        model: str = DEFAULT_MODEL,
        *,
        api_key: str | None = None,
        max_tokens: int = 16000,
        client: Any = None,
    ) -> None:
        """Connect to OpenRouter.

        Args:
            model: The model to use, by its name on openrouter.ai/models.
            api_key: The OpenRouter API key. Left out, `OPENROUTER_API_KEY` is used.
            max_tokens: The longest reply allowed, in tokens.
            client: A ready-made OpenAI SDK client, for tests.
        """
        provider, _, name = model.partition("/")
        if not provider or not name:
            raise ValueError(
                f"{model!r} isn't an OpenRouter model name. Use one from "
                f"https://openrouter.ai/models, such as {DEFAULT_MODEL!r}"
            )
        self.model = model
        self.max_tokens = max_tokens
        if client is None:
            try:
                from dotenv import find_dotenv, load_dotenv
            except ImportError as exc:  # pragma: no cover
                raise ImportError(
                    "LLM needs more packages. Install them: uv sync --extra llm"
                ) from exc
            load_dotenv(find_dotenv(usecwd=True))
            client = openrouter.connect(api_key)
        self._client = client

    def complete(self, messages: list[Message], *, usage: Usage | None = None) -> Message:
        """Answer ``messages`` with a text reply from the assistant.

        The call's tokens and cost are added to ``usage``, if given.
        """
        reply = self._ask(messages, usage)
        return Message(role="assistant", content=openrouter.reply_text(reply))

    def complete_structured(
        self, messages: list[Message], schema: type[S], *, usage: Usage | None = None
    ) -> S:
        """Answer ``messages`` with an instance of the Pydantic model ``schema``.

        The call's tokens and cost are added to ``usage``, if given.
        """
        reply = self._ask(messages, usage, text=openrouter.schema_format(schema))
        text = openrouter.reply_text(reply)
        if not text:
            raise LLMError("The reply had no text")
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
        (not both) limit the sites. Failed searches are returned in ``errors``, not raised. The
        call's tokens, searches and cost are added to ``usage``, if given.
        """
        if max_searches < 1:
            raise ValueError("max_searches must be at least 1")
        if allowed_domains and blocked_domains:
            raise ValueError("Set allowed_domains or blocked_domains, not both")
        tools = openrouter.web_tools(self.model, max_searches, allowed_domains, blocked_domains)
        return openrouter.read_search(self._ask(messages, usage, tools=tools))

    def _ask(self, messages: list[Message], usage: Usage | None, **options: Any) -> Any:
        """One call. Its usage is recorded even if the reply can't be used: it's still charged."""
        request = openrouter.build_request(self.model, self.max_tokens, messages)
        response = openrouter.send(self._client, {**request, **options})
        if usage is not None and response.usage is not None:
            usage.input_tokens += response.usage.input_tokens
            usage.output_tokens += response.usage.output_tokens
            usage.searches += openrouter.count_searches(response)
            cost = getattr(response.usage, "cost", None)
            if cost is None:
                _logger.warning("No cost reported for %r; it is counted as 0", self.model)
            usage.cost_usd += cost or 0.0
        openrouter.check_reply(response)
        return response
