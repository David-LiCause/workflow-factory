---
requires_integration_tests: true  # talks to an API, website or database
---

# llm

## Description

Claude, OpenAI, Gemini and other models, all through [OpenRouter](https://openrouter.ai) with one API
key: plain text replies, structured replies validated against a Pydantic model, and answers from a
web search with their sources. The key's spending limit caps the cost of every call. Components that
need a model take it as a keyword-only `llm: LLM` parameter.

## Use cases

- Extract structured rows from text (`text_to_structured_data`).
- Classify, summarize or answer questions inside a workflow node.
- Answer a question from the web and say where the answer came from.
- Switch models or providers per workflow run through the `Context` model setting.

<!-- interface:start (generated: standards/conformance-tests/client_interface.py) -->

## Class

```python
LLM(model="anthropic/claude-haiku-5.5", *, api_key=None, max_tokens=16000, client=None)
```

### Parameters

| Name | Type | Default | Description |
| --- | --- | --- | --- |
| `model` | text | `anthropic/claude-haiku-5.5` | The model to use, by its name on openrouter.ai/models. |
| `api_key` | text | optional | The OpenRouter API key. Left out, `OPENROUTER_API_KEY` is used. |
| `max_tokens` | number | `16000` | The longest reply allowed, in tokens. |
| `client` | any object | optional | A ready-made OpenAI SDK client, for tests. |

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


llm = LLM("anthropic/claude-haiku-5.5")
llm.complete([Message(role="user", content="Capital of France? One word.")]).content
# 'Paris'
llm.complete_structured([Message(role="user", content="Capital of Japan?")], Capital)
# Capital(country='Japan', capital='Tokyo')
```

## Integration tests

- **Replies as text and structured data:** asks Claude, OpenAI and Gemini models simple questions.
  Passes when each answers correctly in both forms.
- **Searches the web:** asks each one a question that needs a search. Passes when the answer is
  right and has sources.
- **Counts usage:** checks the usage of every call above. Passes when each reports its tokens and cost.

## Limitations

- If OpenRouter is down, every call fails. There is no fallback, because it would bypass the limit.
- The spending limit can be passed slightly: calls that are already running are charged when they
  finish.
- A reply that is refused or cut off raises an error, and is still charged.
- Web search uses a beta feature of OpenRouter, so it may change. Only Claude quotes its sources;
  other models only link them, and only if the prompt asks for links.
- Web pages are untrusted and can mislead the model. Keep secrets and private data out of searches.
