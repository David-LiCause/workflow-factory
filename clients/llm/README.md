---
requires_integration_tests: true  # talks to an API, website or database
---

# llm

## Description

Claude (through the Anthropic Messages API), OpenAI models (through the Responses API) or Gemini
models (through the Gemini Developer API): plain text replies, structured replies validated against a Pydantic model, and answers from a web search
with their sources. Components that need a model take it as a keyword-only `llm: LLM` parameter.

## Use cases

- Extract structured rows from text (`text_to_structured_data`).
- Classify, summarize or answer questions inside a workflow node.
- Answer a question from the web and say where the answer came from.
- Switch models or providers per workflow run through the `Context` model setting.

<!-- interface:start (generated: standards/conformance-tests/client_interface.py) -->

## Class

```python
LLM(model="claude-haiku-5-5", *, api_key=None, max_tokens=16000, client=None)
```

### Parameters

| Name | Type | Default | Description |
| --- | --- | --- | --- |
| `model` | text | `claude-haiku-5-5` | The model to use. Add `openai:` or `gemini:` in front for those providers; no prefix means Claude. |
| `api_key` | text | optional | The provider's API key. Left out, its env var or sign-in is used. |
| `max_tokens` | number | `16000` | The longest reply allowed, in tokens. |
| `client` | any object | optional | A ready-made provider client, for tests. |

### Methods

| Method | What it does | Takes | Returns |
| --- | --- | --- | --- |
| `complete` | Answer `messages` with a text reply from the assistant. | `messages`, `usage` (optional) | `Message` |
| `complete_structured` | Answer `messages` with an instance of the Pydantic model `schema`. | `messages`, `schema`, `usage` (optional) | `schema` |
| `search` | Answer `messages` by searching the web, with the sources of the answer. | `messages`, `max_searches`, `allowed_domains` (optional), `blocked_domains` (optional), `usage` (optional) | `SearchResult` |

<!-- interface:end -->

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

## Integration tests

- **Replies as text and structured data:** asks Claude, OpenAI and Gemini simple questions. Passes
  when each answers correctly in both forms.
- **Searches the web:** asks each one a question that needs a search. Passes when the answer is
  right and has sources.
- **Counts usage:** passes when every call reports its tokens and cost.

**Disabled for now:** the OpenAI and Gemini tests, because their keys aren't set up. Only Claude is
tested.

## Limitations

- Costs are estimates, not a bill. A model with no known price is counted as $0, with a warning.
- A reply that is refused or cut off raises an error, and can still be billed.
- If a provider fails, it doesn't fall back to another one.
- Web search differs by provider. Gemini can't filter sites or enforce the search limit, and its search
  cost can be underestimated. OpenAI and Gemini don't return the text they quote.
- Web pages are untrusted and can mislead the model. Keep secrets and private data out of searches.
