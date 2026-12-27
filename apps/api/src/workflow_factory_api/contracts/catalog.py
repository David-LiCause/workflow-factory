"""Contracts shared by the Components and Clients tabs.

Mirrored in `apps/web/src/api/catalog.ts`.
"""

from pydantic import BaseModel


class CatalogSummary(BaseModel):
    name: str  # package folder, e.g. "web_scraper"
    summary: str  # one line
    extra: str | None  # optional extra it needs, e.g. "scraper"


class Signature(BaseModel):
    name: str  # e.g. "Storage.write"
    signature: str  # e.g. "(self, path: str, data: bytes) -> None"
    doc: str


class CatalogDetail(CatalogSummary):
    readme: str  # Markdown
    spec: str  # Markdown; "" if it has no SPEC.md
    signatures: list[Signature]
