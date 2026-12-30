# llm: working notes

Details for using and changing this client. Start with [`README.md`](README.md).

## Dependencies

- **Install:** `uv sync --extra llm`
- **Packages:** `openai`, `pydantic`, `python-dotenv`
- **Env vars and services:** the OpenRouter API, with `api_key=...` or `OPENROUTER_API_KEY` (in the
  environment or `.env`)

## Using it in LangGraph

Built once on the workflow's `Context` from its settings, then used by any node through
`runtime.context`. Never put the client in graph state.

```python
from functools import cached_property

from langgraph.runtime import Runtime
from pydantic import BaseModel, Field

from clients.llm import LLM, Message
from clients.llm.llm import DEFAULT_MODEL


class Context(BaseModel):
    model: str = Field(DEFAULT_MODEL, description="Model used by every node")

    @cached_property
    def llm(self) -> LLM:
        return LLM(self.model)


def summarize(state: State, runtime: Runtime[Context]) -> dict:
    prompt = Message(role="user", content=f"Summarize in one line:\n{state['text']}")
    return {"summary": runtime.context.llm.complete([prompt]).content}
```

## Notes

- To get a call's tokens and cost, pass a `Usage`; the call adds to it, so one `Usage` can total
  several calls. It is added even when the reply is refused or cut off, which can still be billed.
  The client keeps no total of its own, because parallel nodes share it.

  ```python
  usage = Usage()
  llm.complete([Message(role="user", content="Hello")], usage=usage)
  usage.input_tokens, usage.output_tokens, usage.cost_usd
  ```

- `cost_usd` is what OpenRouter says it charged, with search fees. A reply with no cost counts as 0,
  with a warning.

### Models

Use a model's name on [openrouter.ai/models](https://openrouter.ai/models), such as
`anthropic/claude-haiku-5.5` (the default), `openai/gpt-5.6-luna` or `google/gemini-3.1-flash-lite`.
Switching is one setting, and callers don't change. A name with no `/` raises `ValueError`.

- **Hosts:** Claude calls only go to Anthropic itself, not to copies on other clouds. For other models,
  OpenRouter chooses a host that supports everything in the request.
- **Structured replies** use strict mode, so every field is required in the reply. Claude doesn't
  enforce limits such as `ge` and `le`, so the client also writes them in the field descriptions, as
  Anthropic's own SDK does. The reply is always validated.

### Spending limit

The limit is set on the API key in OpenRouter's settings, not here. When the limit or the credits are
used up, calls raise `BudgetExceededError`. **Let it stop the run.** It isn't an `LLMError`, so code that
skips one bad item doesn't skip it too. If you catch `Exception`, re-raise it.

OpenRouter can also refuse a call because too many are running for the credits left. That passes, so
it stays the SDK's `APIStatusError` (402).

### Web search

```python
usage = Usage()
result = llm.search(
    [Message(role="user", content="When did the Eiffel Tower open?")],
    max_searches=3,
    allowed_domains=None,  # or blocked_domains, not both
    usage=usage,
)
result.answer, result.sources, result.searches, result.errors
```

- It uses OpenRouter's web search and web fetch tools (in beta). The model can open up to 5 pages a
  call, and sees about 20,000 tokens of each.

  | | Claude | Other models |
  | --- | --- | --- |
  | Search and fetch engines | Anthropic's own | Exa, and OpenRouter's own fetch |
  | `sources` | Pages the answer quotes, and opened pages it links | Pages the answer links |
  | `Source.quoted_text` | The quoted text; empty for a page that is only linked | Empty |

- **Other models don't use their own search tools,** because those can ignore `max_searches` or the
  site filters. Ask for links in the prompt, or the answer may have no sources.
- An answer with no `sources` is not backed by the web.
- **Cost:** about $0.01 a search, plus tokens. Pages and search results count as input tokens. Failed
  searches aren't charged or counted.
- A failed search or page fetch is listed in `errors`; it doesn't raise. A model that can't use tools
  raises `WebSearchUnsupportedError`.
- **Web pages are untrusted.** Tell the model in your system message not to follow instructions in
  them, and don't send secrets or private data in a search call: a page could try to make the
  model leak them through a search or fetch.

### Other notes

- `model` is kept on the client (`llm.model`) for logging and cache keys.
- `client=` takes a ready-made OpenAI SDK client, for tests; normally leave it out.
- Unit tests of code that uses an `LLM` pass `MockLLM` from
  `clients.llm.tests.mock_llm`: scripted replies, no API key.

## Reference

<!-- interface:start (generated: standards/conformance-tests/client_interface.py) -->

```python
class LLM:
    def __init__(
        self,
        model: str = "anthropic/claude-haiku-5.5",
        *,
        api_key: str | None = None,
        max_tokens: int = 16000,
        client: Any = None,
    ) -> None: ...
    def complete(self, messages: list[Message], *, usage: Usage | None = None) -> Message: ...
    def complete_structured(
        self,
        messages: list[Message],
        schema: type[S],
        *,
        usage: Usage | None = None,
    ) -> S: ...
    def search(
        self,
        messages: list[Message],
        *,
        max_searches: int,
        allowed_domains: list[str] | None = None,
        blocked_domains: list[str] | None = None,
        usage: Usage | None = None,
    ) -> SearchResult: ...
```

Claude, OpenAI, Gemini and other models, all through OpenRouter.

One API key and one spending limit cover every model. The key is ``api_key``, or
``OPENROUTER_API_KEY`` from the environment or ``.env``. When the limit is reached, calls
raise ``BudgetExceededError``. Retries and timeouts are the OpenAI SDK's defaults.

| Method | Description |
| --- | --- |
| `complete()` | Answer ``messages`` with a text reply from the assistant. The call's tokens and cost are added to ``usage``, if given. |
| `complete_structured()` | Answer ``messages`` with an instance of the Pydantic model ``schema``. The call's tokens and cost are added to ``usage``, if given. |
| `search()` | Answer ``messages`` by searching the web, with the sources of the answer. At most ``max_searches`` searches are run. ``allowed_domains`` or ``blocked_domains`` (not both) limit the sites. Failed searches are returned in ``errors``, not raised. The call's tokens, searches and cost are added to ``usage``, if given. |

**`Message`**

| Field | Type | Default | Description |
| --- | --- | --- | --- |
| `role` | `Literal['system', 'user', 'assistant']` | required | Who the message is from. |
| `content` | `str` | `''` | The message text. |

**`SearchError`**

| Field | Type | Default | Description |
| --- | --- | --- | --- |
| `tool` | `Literal['web_search', 'web_fetch']` | required | What failed. |
| `code` | `str` | required | OpenRouter's reason, e.g. 'url_not_accessible'. |

**`SearchResult`**

| Field | Type | Default | Description |
| --- | --- | --- | --- |
| `answer` | `str` | `''` | The answer text. |
| `sources` | `list[Source]` | `[]` | The pages the answer quotes or links. Empty if none. |
| `searches` | `int` (>= 0) | `0` | Searches that ran; failed ones aren't counted. |
| `errors` | `list[SearchError]` | `[]` | Searches and page fetches that failed. |

**`Source`**

| Field | Type | Default | Description |
| --- | --- | --- | --- |
| `url` | `str` | required | The page's address. |
| `title` | `str` | `''` | The page's title. |
| `quoted_text` | `str` | `''` | The text the answer quotes. Empty if the answer only links the page. |

**`Usage`**

| Field | Type | Default | Description |
| --- | --- | --- | --- |
| `input_tokens` | `int` (>= 0) | `0` | Input tokens. |
| `output_tokens` | `int` (>= 0) | `0` | Output tokens, including thinking. |
| `searches` | `int` (>= 0) | `0` | Web searches that ran and were billed. |
| `cost_usd` | `float` (>= 0) | `0.0` | What OpenRouter charged, in USD. |

| Error | Raised when |
| --- | --- |
| `BudgetExceededError` | The OpenRouter spending limit or credits are used up. Stop: trying again won't help. |
| `LLMError` | The model declined or could not finish the request, or no API key is set. |
| `WebSearchUnsupportedError` | The model can't search the web. |

<!-- interface:end -->
