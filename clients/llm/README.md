---
requires_integration_tests: true  # talks to an API, website or database
---

# llm

## Description

Claude (through the Anthropic Messages API) or OpenAI models (through the Responses API): plain
text replies, structured replies validated against a Pydantic model, and answers from a web search
with their sources. Components that need a model take it as a keyword-only `llm: LLM` parameter.

## Use cases

- Extract structured rows from text (`text_to_structured_data`).
- Classify, summarize or answer questions inside a workflow node.
- Answer a question from the web and say where the answer came from.
- Switch models or providers per workflow run through the `Context` model setting.

## Interface

<!-- interface:start (generated: standards/conformance-tests/client_interface.py) -->

```python
class LLM:
    def __init__(
        self,
        model: str = "claude-haiku-5-5",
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

Claude (the default) or an OpenAI model, chosen by the model name.

``"openai:<model>"`` uses the OpenAI Responses API; a name without a prefix is Claude,
through the Anthropic Messages API. ``.env`` is loaded first if present. Claude credentials
are resolved by the Anthropic SDK, in order: ``api_key`` (if you pass one),
``ANTHROPIC_API_KEY``, ``ANTHROPIC_AUTH_TOKEN``, the active ``ant auth login`` profile. So a
key is optional on a machine signed in with ``ant``; set ``ANTHROPIC_API_KEY`` for unattended
runs (CI, cloud jobs). OpenAI needs ``api_key`` or ``OPENAI_API_KEY``. Retries and timeouts
are the SDK's defaults.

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
| `code` | `str` | required | The provider's error code, e.g. 'unavailable'. |

**`SearchResult`**

| Field | Type | Default | Description |
| --- | --- | --- | --- |
| `answer` | `str` | `''` | The answer text. |
| `sources` | `list[Source]` | `[]` | What the answer quotes. Empty if nothing. |
| `searches` | `int` (>= 0) | `0` | Searches that ran; failed ones aren't counted. |
| `errors` | `list[SearchError]` | `[]` | Searches and page fetches that failed. |

**`Source`**

| Field | Type | Default | Description |
| --- | --- | --- | --- |
| `url` | `str` | required | The page's address. |
| `title` | `str` | `''` | The page's title. |
| `quoted_text` | `str` | `''` | The text the answer quotes from the page. Empty with OpenAI. |

**`Usage`**

| Field | Type | Default | Description |
| --- | --- | --- | --- |
| `input_tokens` | `int` (>= 0) | `0` | Input tokens. |
| `output_tokens` | `int` (>= 0) | `0` | Output tokens, including thinking. |
| `searches` | `int` (>= 0) | `0` | Web searches that ran and were billed. |
| `cost_usd` | `float` (>= 0) | `0.0` | Estimated cost in USD, with search fees. |

| Error | Raised when |
| --- | --- |
| `ClaudeError` | Claude declined or could not finish the request. |
| `LLMError` | The model declined or could not finish the request, or the provider isn't set up. |
| `WebSearchUnsupportedError` | The model or provider can't search the web, or web search is turned off. |

<!-- interface:end -->

- To get a call's tokens and cost, pass a `Usage`; the call adds to it, so one `Usage` can total
  several calls. It is added even when the reply is refused or cut off, which can still be billed.
  The client keeps no total of its own, because parallel nodes share it.

  ```python
  usage = Usage()
  llm.complete([Message(role="user", content="Hello")], usage=usage)
  usage.input_tokens, usage.output_tokens, usage.cost_usd
  ```

- Costs are estimates from the community-maintained prices of
  [`genai-prices`](https://github.com/pydantic/genai-prices), not a bill. Without a `client=`, the
  latest prices are downloaded in the background; until then, or if that fails, the prices shipped
  with the package are used. A model it doesn't know counts tokens, with cost 0 and a warning.
### Choosing a provider

The model name picks the provider, so switching is one setting and callers don't change.

| Model name | Provider | Install | Key |
| --- | --- | --- | --- |
| No prefix, e.g. `claude-haiku-5-5` (default) | Claude | `uv sync --extra llm` | `ANTHROPIC_API_KEY` or `ant auth login` |
| `openai:<model>`, e.g. `openai:gpt-6-luna` | OpenAI | `uv sync --extra openai` | `OPENAI_API_KEY` |

Any other prefix raises `ValueError`. There is no fallback from one provider to another.

| Supports | Claude | OpenAI |
| --- | --- | --- |
| Text and structured replies | Yes | Yes (strict mode, so some schemas, such as free-form `dict` fields, are rejected) |
| Web search, domain filters | Yes | Yes |
| What `max_searches` caps | Searches; page fetches have their own limit | Searches, page opens and in-page finds together |
| `Source.quoted_text` | The quoted page text | Empty: OpenAI cites a page without quoting it |
| Refusal or cut-off reply raises | `ClaudeError` | `LLMError` |

Catch `LLMError` to handle both. `web_research` catches only `ClaudeError`, so on OpenAI a refusal
or cut-off reply raises out of it instead of returning `found=False`.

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

- Claude uses Anthropic's web search tool, and web fetch to open pages it finds: up to 5 pages a
  call and about 20,000 tokens of each. A paused turn is resumed up to 5 times, then raises
  `ClaudeError`. `max_searches` holds for the whole call.
- **Cost:** $10 per 1,000 searches plus tokens, both in `usage.cost_usd`. Pages and search results
  count as input tokens, so a search costs much more in tokens than a plain reply. Failed
  searches aren't charged or counted.
- **Sources** are what the answer quotes. An answer with no `sources` is not backed by the web.
- A failed search or page fetch is listed in `errors`; it doesn't raise. A model that can't search,
  or an organization with web search turned off, raises `WebSearchUnsupportedError`.
- **Web pages are untrusted.** Tell the model in your system message not to follow instructions in
  them, and don't send secrets or private data in a search call: a page could try to make the
  model leak them through a search or fetch.
- **OpenAI** uses its `web_search` tool. A search call is billed once, however many queries it
  holds, and `searches` counts those calls. Opening a page isn't counted or charged a fee.
- **Adding a provider:** add its prefix in `_choose_provider` (`llm.py`), write an adapter like
  `openai_provider.py` that returns the neutral types in `types.py`, and choose it in `LLM`'s
  methods. Callers don't change.

### Other notes

- `model` is kept on the client (`llm.model`) for logging and cache keys.
- `client=` takes a ready-made client of the model's provider, for tests; normally leave it out.
- OpenAI requests are sent with `store=False`, so the replies aren't kept for retrieval.
- Unit tests of code that uses an `LLM` pass `MockLLM` from
  `clients.llm.tests.mock_llm`: scripted replies, no API key.

## Dependencies

- **Install:** `uv sync --extra llm` for Claude, `uv sync --extra openai` for OpenAI
- **Packages:** `anthropic` (`llm` extra) or `openai` (`openai` extra), each with `genai-prices`,
  `pydantic` and `python-dotenv`
- **Env vars and services:** the Claude API. Credentials, in order: `api_key=...`,
  `ANTHROPIC_API_KEY` (in the environment or `.env`), `ANTHROPIC_AUTH_TOKEN`, or the active
  `ant auth login` profile. For `openai:` models, the OpenAI API and `api_key=...` or
  `OPENAI_API_KEY`. Prices are downloaded from `genai-prices.pydantic.dev`.

## Example

```python
from pydantic import BaseModel

from clients.llm import LLM, Message


class Capital(BaseModel):
    country: str
    capital: str


llm = LLM("claude-haiku-5-5")
llm.complete([Message(role="user", content="Capital of France? One word.")]).content
# 'Paris'
llm.complete_structured([Message(role="user", content="Capital of Japan?")], Capital)
# Capital(country='Japan', capital='Tokyo')
```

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
    model: str = Field(DEFAULT_MODEL, description="Claude model used by every node")

    @cached_property
    def llm(self) -> LLM:
        return LLM(self.model)


def summarize(state: State, runtime: Runtime[Context]) -> dict:
    prompt = Message(role="user", content=f"Summarize in one line:\n{state['text']}")
    return {"summary": runtime.context.llm.complete([prompt]).content}
```
