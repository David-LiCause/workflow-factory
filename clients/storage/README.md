---
requires_integration_tests: false  # talks to an API, website or database
---

# storage

## Description

Read, write and list files through one interface, rooted at a local path now and an `s3://` or
`gs://` URL later. Switching is a config change. Rules are in [SPEC.md](SPEC.md).

## Use cases

- Keep a run's raw inputs, such as fetched pages and API responses, so a run can be replayed or
  debugged.
- Write outputs such as Markdown reports and digests, and list or load the latest one.
- Start in a local folder and move to S3 or GCS by changing only the root URL.

<!-- interface:start (generated: standards/conformance-tests/client_interface.py) -->

## Class

```python
Storage(root)
```

### Parameters

| Name | Type | Default | Description |
| --- | --- | --- | --- |
| `root` | text or path | required | The folder files are kept in: a local path, or later a URL such as `s3://bucket/folder`. |

### Methods

| Method | What it does | Takes | Returns |
| --- | --- | --- | --- |
| `read_bytes` | Read a file's bytes. Raises FileNotFoundError if it is missing. | `path` | bytes |
| `read_text` | Read a UTF-8 text file. Raises FileNotFoundError if it is missing. | `path` | text |
| `write_bytes` | Write bytes, creating parent folders and overwriting any existing file. | `path`, `data` | nothing |
| `write_text` | Write UTF-8 text, creating parent folders and overwriting any existing file. | `path`, `text` | nothing |
| `exists` | Check whether a file exists. False for a folder. | `path` | true/false |
| `list` | List the files matching a glob pattern, sorted, as paths relative to the root. | `pattern` (optional) | list of text |
| `latest` | Find the file with the newest date (YYYY-MM-DD) in its name. None if no file matches. | `pattern` | text or none |

<!-- interface:end -->

## Example

```python
from clients.storage import Storage

store = Storage("data")  # later: Storage("s3://my-bucket/health-tech")
store.write_text("snapshots/vc/a16z_2026-11-20.md", "# a16z portfolio\n...")

store.list("snapshots/vc/*.md")  # ["snapshots/vc/a16z_2026-11-20.md"]
path = store.latest("research/incumbents_*.md")
report = store.read_text(path) if path else ""
```

## Integration tests

**Not applicable:** it uses only the local disk, which the unit tests cover.

**Planned**, once a workflow stores its files in the cloud:

- **Works with a real bucket:** writes, lists and reads back a text file and a binary file in a test
  S3 or Google Cloud Storage bucket. Passes when both come back unchanged.

## Limitations

- Only local folders are supported today. S3 and Google Cloud Storage need a package and credentials
  you add yourself, and aren't tested yet.
- Writing replaces an existing file without a warning.
- `latest` goes by the date in the file's name, not when it was saved, and skips files with no date.
- Files can't be deleted.
