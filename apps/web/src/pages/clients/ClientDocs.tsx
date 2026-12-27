// A client's docs: what it is for, its class (parameters and methods), a worked example and its
// limitations, each read from a section of the client's README.

import type { CatalogDetail } from "@/api/catalog"
import { Markdown } from "@/components/Markdown"
import { Quiet, Section } from "@/components/ui"
import { readmeSections } from "@/pages/components/ComponentDocs"

const SECTIONS = [
  { id: "use-cases", title: "Use cases", heading: "Use cases" },
  { id: "class", title: "Class", heading: "Class" },
  { id: "example", title: "Code example", heading: "Example" },
  { id: "limitations", title: "Limitations", heading: "Limitations" },
]

export function ClientDocs({ client }: { client: CatalogDetail }) {
  const { sections } = readmeSections(client.readme)
  return SECTIONS.map(({ id, title, heading }) => {
    const body = sections[heading]
    return (
      <Section key={id} id={id} title={title}>
        <div className="pt-4">
          {body ? <Markdown>{body}</Markdown> : <Quiet>The README has no “{heading}” section.</Quiet>}
        </div>
      </Section>
    )
  })
}
