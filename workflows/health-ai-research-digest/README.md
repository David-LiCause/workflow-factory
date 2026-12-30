# health-ai-research-digest

## Description

A weekly digest of new health AI research. The **digest** workflow fetches the week's arXiv
papers in AI/ML categories whose abstracts mention health terms, has Claude turn each abstract into
structured findings in `papers`, and writes `digests/digest_<run_date>.md`, grouped by clinical
area.

## Workflow steps

<!-- graph:start (generated: standards/conformance-tests/workflow_interface.py) -->

```mermaid
---
config:
  flowchart:
    curve: linear
---
graph TD;
	__start__([<p>__start__</p>]):::first
	fetch_papers(fetch_papers)
	extract(extract)
	export(export)
	__end__([<p>__end__</p>]):::last
	__start__ --> fetch_papers;
	extract --> export;
	fetch_papers -.-> __end__;
	fetch_papers -.-> extract;
	export --> __end__;
	classDef default fill:#f2f0ff,line-height:1.2
	classDef first fill-opacity:0
	classDef last fill:#bfb6fc
```

<!-- graph:end -->

| Node | What it does | Components | Clients | Custom logic |
| --- | --- | --- | --- | --- |
| `fetch_papers` | Fetches the week's matching papers from arXiv; ends the run if there are none | – | [`storage`](../../clients/storage/README.md) | All of it: the arXiv query, request and feed parser |
| `extract` | Turns each abstract into structured findings, or sends it to review; tries a failed reply once more | [`text_to_structured_data`](../../components/text_to_structured_data/README.md) | [`llm`](../../clients/llm/README.md) | – |
| `export` | Saves the papers and the rows that need review, and writes the digest | – | [`database`](../../clients/database/README.md), [`storage`](../../clients/storage/README.md) | Digest layout, grouped by clinical area; keeps a paper's first-seen date |

## Workflow params

| Param | Default | What it changes |
| --- | --- | --- |
| `lookback_days` | `7` | Days of submissions to include |
| `max_papers` | `50` | Most papers to fetch per run |
| `model` | `anthropic/claude-haiku-5.5` | Claude model that reads the abstracts |

## Workflow output

**File:** the digest, `digests/digest_<run_date>.md` in the workflow's storage folder. It links each
health AI paper with a one-line summary, grouped by clinical area.

## Integration tests

- **Fetches papers:** searches arXiv for the last week's papers. Passes when each paper returned has
  an ID, title and abstract.
- **Runs from start to finish:** runs the whole workflow on 2 real papers, to keep the cost low.
  Passes when a digest is written with no errors.

## Evals

One run on 30 real arXiv papers with known answers: 17 that are clearly health AI, 8 that clearly
aren't, and 5 borderline ones. Details are scored only where the abstract settles them.

| Metric | What it measures | Target |
| --- | --- | --- |
| `EveryPaperHasARow` | Share of papers processed, not set aside for manual review | 95% |
| `HealthAICorrect` | Share of papers classified correctly as health AI or not | 90% |
| `FieldsCorrect` | Share of details, such as the clinical area, that are right | 90% |
| `duration_s` | Time per run, in seconds | TBD |

## Cost metrics

A paid AI model reads each paper's abstract. Measured on one full run with the default settings,
which cover up to 50 papers.

| Metric | What it measures | Target |
| --- | --- | --- |
| `cost_usd` | Cost per workflow run with the default settings, in USD (up to 50 papers) | TBD |

## Limitations

- One arXiv request per run, capped at `max_papers`: a busy week can be cut off.
- The query matches health terms in abstracts, so it misses papers that use none of them and
  catches some that only mention one; `is_health_ai` sorts these out.
- If Claude's reply for a paper is cut off or refused twice, that paper goes to manual review and is
  left out of the digest. The run's reported cost leaves out failed replies.
- Findings come from the abstract only; `not stated` means the abstract doesn't say.
