# storage: working notes

Details for using and changing this client. Start with [`README.md`](README.md).

## Dependencies

- **Install:** `uv sync --extra storage`
- **Packages:** `fsspec`
- **Env vars and services:** none for local paths. Cloud backends (`s3fs`, `gcsfs`) and their
  credentials are yours to add; integration tests come with cloud backend support.

## Using it in LangGraph

Built once on the workflow's `Context` from its settings, then used by any node through
`runtime.context`. Never put the client in graph state.

```python
from functools import cached_property

from langgraph.runtime import Runtime
from pydantic import BaseModel, Field

from clients.storage import Storage


class Context(BaseModel):
    storage_root: str = Field("data", description="Local path or bucket URL for run files")

    @cached_property
    def storage(self) -> Storage:
        return Storage(self.storage_root)


def load_latest_report(state: State, runtime: Runtime[Context]) -> dict:
    storage = runtime.context.storage
    path = storage.latest("research/incumbents_*.md")
    return {"report_path": path, "report": storage.read_text(path) if path else ""}
```

## Notes

Paths are relative to the root. Anything that escapes it (`..`, absolute paths) raises
`PathEscapesRootError`.

## Reference

<!-- interface:start (generated: standards/conformance-tests/client_interface.py) -->

```python
class Storage:
    def __init__(self, root: str | PathLike[str]) -> None: ...
    def read_bytes(self, path: str) -> bytes: ...
    def read_text(self, path: str) -> str: ...
    def write_bytes(self, path: str, data: bytes) -> None: ...
    def write_text(self, path: str, text: str) -> None: ...
    def exists(self, path: str) -> bool: ...
    def list(self, pattern: str = "**/*") -> list[str]: ...
    def latest(self, pattern: str) -> str | None: ...
```

Read, write and list files relative to a root path or URL.

| Method | Description |
| --- | --- |
| `read_bytes()` | Read a file's bytes. Raises FileNotFoundError if it is missing. |
| `read_text()` | Read a UTF-8 text file. Raises FileNotFoundError if it is missing. |
| `write_bytes()` | Write bytes, creating parent folders and overwriting any existing file. |
| `write_text()` | Write UTF-8 text, creating parent folders and overwriting any existing file. |
| `exists()` | Check whether a file exists. False for a folder. |
| `list()` | List the files matching a glob pattern, sorted, as paths relative to the root. |
| `latest()` | Find the file with the newest date (YYYY-MM-DD) in its name. None if no file matches. |

| Error | Raised when |
| --- | --- |
| `PathEscapesRootError` | A path or pattern resolves outside the storage root. |

<!-- interface:end -->
