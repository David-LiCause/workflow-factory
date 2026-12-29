---
requires_integration_tests: true  # talks to an API, website or database
requires_evals: true  # an AI model produces the output
---

# health-ai-research-digest: working notes

Details for running and changing this workflow. Start with [`README.md`](README.md).

## Run

```bash
uv run python -m health_ai_research_digest.digest   # from the workspace root
```

Needs Claude credentials (`ANTHROPIC_API_KEY` or an `ant auth login` sign-in).

To change a setting, set it in LangGraph Studio, or pass `Context(...)` to `graph.invoke`; the
command above uses the defaults.

## Reruns

The day's feed is saved under `feeds/` and extractions are cached per paper, so a rerun only pays for
new papers. To fetch the feed again, for example after changing `lookback_days` or `max_papers`,
delete the day's file in `data/storage/health-ai-research-digest/feeds/`.

## Notes

- The arXiv categories and health terms are in `digest/arxiv.py`.
- Every fetched paper is saved to `papers`, including those that aren't health AI; the digest leaves
  those out.
- Papers whose findings weren't accepted go to `review_queue`, not `papers`. So do papers whose reply
  from Claude was cut off, refused or not valid JSON twice (`kind` is `llm_error`). These aren't
  cached, so a rerun tries them again. If one then succeeds, its old `review_queue` row stays.
- API errors, such as bad credentials, stop the run. Papers already read are cached.

### Evals

Run them with `make evals name=health-ai-research-digest`. They call Claude, so they cost money.

- `evals/cases/real_papers.xml`: 30 papers as arXiv returned them on 2026-12-29, cut down to the
  fields the workflow reads.
- `evals/cases/real_papers.json`: the known answers, with the reason for each. They were written by
  reading the abstracts, not by running the workflow. `clinical_area` lists every accepted name,
  since the field is free text. Fields the abstract doesn't settle are left out.
- `"borderline": true` marks papers a careful reader could label the other way.
- All 30 papers are one case, so time and cost are for one run. Wrong answers are printed at the end.

## Reference

<!-- interface:start (generated: standards/conformance-tests/workflow_interface.py) -->

### Settings

`Context` (`context.py`): settings for a run. Fields left out use their defaults.

| Field | Type | Default | Description |
| --- | --- | --- | --- |
| `storage_root` | `str` | computed | Local path or bucket URL for feed snapshots, digests and the extraction cache. Default: $HEALTH_AI_RESEARCH_DIGEST_STORAGE_ROOT, else data/storage/health-ai-research-digest. |
| `database_url` | `str` | computed | SQLAlchemy URL for the papers and review_queue tables. Default: $HEALTH_AI_RESEARCH_DIGEST_DATABASE_URL, else sqlite:///data/db/health-ai-research-digest/papers.db. |
| `model` | `str` | `'claude-haiku-5-5'` | Claude model used for extraction |
| `run_date` | `date` | computed | Last day of the window. Default: today. |
| `lookback_days` | `int` | `7` | Days of submissions to include |
| `max_papers` | `int` | `50` | Most papers to fetch per run |

### `digest` tables

**`papers`** (`PaperRow`): A row of the ``papers`` table. Key: ``arxiv_id``.

| Field | Type | Default | Description |
| --- | --- | --- | --- |
| `is_health_ai` | `bool` | required | True only if the paper applies AI or ML to health, medicine or healthcare. |
| `one_line_summary` | `str` | required | One plain-English sentence on what the paper does and finds. |
| `task` | `str` | required | The task the method performs, e.g. diagnosis, segmentation, triage, clinical documentation, risk prediction. 'not stated' if unclear. |
| `clinical_area` | `str` | required | Clinical specialty or area, lowercase, e.g. radiology, oncology, cardiology, mental health, public health; 'general' if broad; 'none' if not health. |
| `data_modality` | `Literal['imaging', 'clinical_text', 'ehr_structured', 'genomics', 'signals', 'multimodal', 'other']` | required | Main kind of data the method uses. |
| `datasets` | `str` | required | Named datasets used, comma-separated, or 'not stated'. |
| `model_approach` | `str` | required | The kind of model, e.g. LLM, vision transformer, CNN, gradient boosting. |
| `headline_result` | `str` | required | The main quantitative result as stated, or 'not stated'. |
| `arxiv_id` | `str` | required | arXiv ID without version, e.g. "2611.01234". |
| `title` | `str` | required | Paper title. |
| `authors` | `list[str]` | `list()` | Author names, in order. |
| `published` | `date` | required | Date of the first version. |
| `categories` | `list[str]` | `list()` | arXiv categories. |
| `abstract` | `str` | required | The abstract, as submitted. |
| `url` | `str` | required | The paper's arXiv page. |
| `extraction_confidence` | `float` | required | LLM confidence in the findings, 0-1. |
| `extraction_notes` | `str` | `''` | The LLM's notes on the extraction. |
| `first_seen` | `date \| None` | `None` | Run date of the first run that found it. |

**`review_queue`** (`ReviewItem`): A paper whose findings were not accepted, with the reason. Key: ``arxiv_id``.

| Field | Type | Default | Description |
| --- | --- | --- | --- |
| `arxiv_id` | `str` | required | The paper's arXiv ID. |
| `kind` | `str` | required | validation_error, low_confidence, no_findings or llm_error. |
| `reason` | `str` | required | Why the findings were not accepted. |
| `raw` | `dict[str, Any] \| str` | required | The row as the LLM returned it, or the title. |
| `extraction_confidence` | `float \| None` | `None` | LLM confidence, 0-1. |

<!-- interface:end -->
