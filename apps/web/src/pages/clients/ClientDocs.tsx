// A client's docs: what it is for, its class (parameters and methods), a worked example, its
// integration tests and its limitations, each read from a section of the client's README.

import type { CatalogDetail } from "@/api/catalog"
import { ReadmeDocs } from "@/pages/components/ComponentDocs"

const SECTIONS = [
  { id: "use-cases", title: "Use cases" },
  { id: "class", title: "Class" },
  { id: "example", title: "Code example", heading: "Example" },
  { id: "integration-tests", title: "Integration tests" },
  { id: "limitations", title: "Limitations" },
]

export function ClientDocs({ client }: { client: CatalogDetail }) {
  return <ReadmeDocs readme={client.readme} parts={SECTIONS} />
}
