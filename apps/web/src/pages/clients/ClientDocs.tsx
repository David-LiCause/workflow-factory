// A client's docs: what it is for, its interface, a worked example and how a workflow node uses
// it, each read from a section of the client's README.

import type { CatalogDetail } from "@/api/catalog"
import { Markdown } from "@/components/Markdown"
import { Quiet, Section } from "@/components/ui"
import { readmeSections } from "@/pages/components/ComponentDocs"

const SECTIONS = [
  { id: "use-cases", title: "Use cases", heading: "Use cases" },
  { id: "interface", title: "Interface", heading: "Interface" },
  { id: "example", title: "Code example", heading: "Example" },
  { id: "langgraph", title: "Using it in LangGraph", heading: "Using it in LangGraph" },
]

export function ClientDocs({ client }: { client: CatalogDetail }) {
  const { sections } = readmeSections(client.readme)
  return SECTIONS.map(({ id, title, heading }) => {
    // The generated Interface section sits between HTML comments, which would show as text.
    const body = sections[heading]?.replace(/<!--[\s\S]*?-->/g, "").trim()
    return (
      <Section key={id} id={id} title={title}>
        <div className="pt-4">
          {body ? <Markdown>{body}</Markdown> : <Quiet>The README has no “{heading}” section.</Quiet>}
        </div>
      </Section>
    )
  })
}
