---
requires_integration_tests: true  # talks to an API, website or database
---

# database

## Description

Store and read Pydantic rows in a SQL database through one small interface. SQLite today;
Postgres later by changing only the URL. Rules are in [SPEC.md](SPEC.md).

## Use cases

- Save the rows a workflow produces (companies, papers, events) in a table keyed on a natural ID, so a
  rerun updates rows instead of duplicating them.
- Read those rows back in later nodes or in reports.
- Start on a local SQLite file and move to Postgres by changing only `DATABASE_URL`.

<!-- interface:start (generated: standards/conformance-tests/client_interface.py) -->

## Class

```python
Database(url=None)
```

### Parameters

| Name | Type | Default | Description |
| --- | --- | --- | --- |
| `url` | text | optional | The database's address, such as `sqlite:///data/app.db`. Left out, the `DATABASE_URL` env var is used. |

### Methods

| Method | What it does | Takes | Returns |
| --- | --- | --- | --- |
| `ensure_table` | Create table `name` from `model` if missing; `key` field(s) are the primary key. | `name`, `model`, `key` | nothing |
| `upsert` | Insert new rows and update existing ones by key, in one transaction. | `name`, `rows` | `UpsertResult` |
| `read` | Return rows of `name` as `model` instances, optionally filtered by equality. | `name`, `model`, `where` (optional) | list of `model` |
| `close` | Release database connections. | nothing | nothing |

<!-- interface:end -->

## Example

```python
from pydantic import BaseModel, Field

from clients.database import Database


class Company(BaseModel):
    domain: str
    name: str
    status: str = "new"
    sources: list[str] = Field(default_factory=list)


db = Database("sqlite:///data/companies.db")  # later: Database() with DATABASE_URL set
db.ensure_table("companies", Company, key="domain")

db.upsert("companies", [Company(domain="acme.com", name="Acme", sources=["vc"])])
# UpsertResult(inserted=1, updated=0)
db.upsert("companies", [Company(domain="acme.com", name="Acme", sources=["vc"])])
# UpsertResult(inserted=0, updated=0)

new = db.read("companies", Company, where={"status": "new"})
```

## Integration tests

- **Saves rows to Postgres:** adds and updates rows in a real Postgres database. Passes when they
  read back unchanged, and saving them again changes nothing.
- **Never saves half a batch:** saves a batch with one bad row. Passes when none of the batch is
  saved.

**Planned:**

- **Handles parallel saves:** several threads share one client and save different rows to the same
  Postgres table at once. Passes when every row is saved once, with no errors.

## Limitations

- For Postgres, the URL must name the driver: `postgresql+psycopg://...`.
- A table can't be changed once it exists. If the model's fields or key change, `ensure_table` raises
  an error.
- `read` filters only on exact values, and not on fields stored as JSON (lists, dicts, nested models).
- Rows can't be deleted.
