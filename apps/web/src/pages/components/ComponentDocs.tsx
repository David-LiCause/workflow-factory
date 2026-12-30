// Docs tab: what the component is for, what it takes and returns, a worked example, how it is tested
// and measured, and its limitations, each read from a section of the component's README.

import { Fragment, type ReactNode } from "react"

import type { CatalogDetail } from "@/api/catalog"
import { Markdown } from "@/components/Markdown"
import { Quiet, Section } from "@/components/ui"

/** The README split at its `## ` headings (outside code fences): the intro, then each section's body. */
export function readmeSections(readme: string): { intro: string; sections: Record<string, string> } {
  const sections: Record<string, string> = {}
  let current: string | null = null
  let fenced = false
  const intro: string[] = []
  const body: Record<string, string[]> = {}
  for (const line of readme.split("\n")) {
    if (line.startsWith("```")) fenced = !fenced
    if (!fenced && line.startsWith("## ")) {
      current = line.slice(3).trim()
      body[current] = []
      continue
    }
    if (!fenced && line.startsWith("# ")) continue
    if (current) body[current].push(line)
    else intro.push(line)
  }
  for (const [k, v] of Object.entries(body)) sections[k] = v.join("\n").trim()
  return { intro: intro.join("\n").trim(), sections }
}

/** The README's opening paragraph, without its pointer to SPEC.md: the component's description. */
export function readmeDescription(readme: string): string {
  return readmeSections(readme)
    .intro.replace(/\s+/g, " ")
    .replace(/\s*Rules are in \[SPEC\.md\]\(SPEC\.md\)\.?/, "")
    .trim()
}

const SECTIONS = [
  { id: "use-cases", title: "Use cases" },
  { id: "inputs", title: "Inputs" },
  { id: "outputs", title: "Outputs" },
  { id: "example", title: "Code example", heading: "Example" },
  { id: "integration-tests", title: "Integration tests" },
  { id: "evals", title: "Evals" },
  { id: "cost-metrics", title: "Cost metrics" },
  { id: "limitations", title: "Limitations" },
]

export function ComponentDocs({ component }: { component: CatalogDetail }) {
  return <ReadmeDocs readme={component.readme} parts={SECTIONS} />
}

/** The README sections in `parts`, in that order. `heading` is the README's, if not the title. */
export function ReadmeDocs({ readme, parts }: { readme: string; parts: { id: string; title: string; heading?: string }[] }) {
  const { sections } = readmeSections(readme)
  return parts.map(({ id, title, heading = title }) => (
    <Section key={id} id={id} title={title}>
      <div className="pt-4">
        {sections[heading] ? <Markdown>{sections[heading]}</Markdown> : <Quiet>The README has no “{heading}” section.</Quiet>}
      </div>
    </Section>
  ))
}

/** Short descriptions hold a little Markdown: `code` in monospace, and [links](https://…). Without
 *  `links`, a link shows as its text, for places that are links themselves, such as cards. */
export function inlineMarkdown(text: string, { links = false } = {}): ReactNode {
  return text.split(/(`[^`]+`|\[[^\]]+\]\([^)\s]+\))/).map((part, i) => {
    if (i % 2 === 0) return <Fragment key={i}>{part}</Fragment>
    if (part.startsWith("`"))
      return (
        <code key={i} className="rounded-sm bg-surface px-1 font-mono text-[0.85em]">
          {part.slice(1, -1)}
        </code>
      )
    const [label, href] = part.slice(1, -1).split("](")
    // Relative links point at files in the repo, which the app doesn't serve.
    return links && /^https?:\/\//.test(href) ? (
      <a key={i} href={href} target="_blank" rel="noreferrer" className="text-ink underline decoration-rule-strong hover:decoration-ink">
        {label}
      </a>
    ) : (
      <Fragment key={i}>{label}</Fragment>
    )
  })
}
