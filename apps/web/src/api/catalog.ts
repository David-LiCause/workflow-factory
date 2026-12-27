// Contracts shared by the Components and Clients tabs: mirror
// apps/api/src/workflow_factory_api/contracts/catalog.py.

export interface CatalogSummary {
  name: string // package folder, e.g. "web_scraper"
  summary: string
  extra: string | null
}

export interface Signature {
  name: string
  signature: string
  doc: string
}

export interface CatalogDetail extends CatalogSummary {
  readme: string // Markdown
  spec: string // Markdown; "" if it has no SPEC.md
  signatures: Signature[]
}
