// Reads a workflow's, component's or client's README: what its page shows, and which tabs apply to it.

interface ReadmeSection {
  heading: string // without its `## `; "" for what comes before the first one
  body: string
}

/** The README split at its `## ` headings, without its `# ` title. Lines in code fences aren't headings. */
function sections(readme: string): ReadmeSection[] {
  const result: { heading: string; lines: string[] }[] = [{ heading: "", lines: [] }]
  let fenced = false
  for (const line of readme.split("\n")) {
    if (/^\s*(```|~~~)/.test(line)) fenced = !fenced
    else if (!fenced && line.startsWith("# ")) continue
    else if (!fenced && line.startsWith("## ")) {
      result.push({ heading: line.slice(3).trim(), lines: [] })
      continue
    }
    result[result.length - 1].lines.push(line)
  }
  return result.map(({ heading, lines }) => ({ heading, body: lines.join("\n").trim() }))
}

/** The Description section on one line, without its pointer to SPEC.md. */
export function readmeDescription(readme: string): string {
  const body = sections(readme).find((s) => s.heading === "Description")?.body ?? ""
  return body
    .replace(/\s+/g, " ")
    .replace(/\s*Rules are in \[SPEC\.md\]\(SPEC\.md\)\.?/, "")
    .trim()
}

const MERMAID = /^```mermaid\n([\s\S]*?)^```[^\S\n]*$/m

/** The README without what the page shows elsewhere: its title and Description, at the top of the
 *  page, and its graph, in the Graph tab. */
export function readmeBody(readme: string): string {
  return sections(readme)
    .filter((s) => s.heading !== "Description")
    .map((s) => (s.heading ? `## ${s.heading}\n\n${s.body}` : s.body))
    .join("\n\n")
    .replace(MERMAID, "")
    .trim()
}

/** The Mermaid source of the README's graph, or "" if it has none. */
export function readmeGraph(readme: string): string {
  return MERMAID.exec(readme)?.[1] ?? ""
}

/** Whether the README has this section and doesn't mark it `**Not applicable:**`, as the standards
 *  ask for. A check that is disabled, or hasn't run yet, still applies. */
export function applies(readme: string, heading: string): boolean {
  const section = sections(readme).find((s) => s.heading === heading)
  return !!section && !section.body.startsWith("**Not applicable:**")
}

/** The first two sentences of a section's opening paragraph, as Markdown on one line, or "" if it
 *  opens with something else, such as its table. */
export function sectionIntro(readme: string, heading: string): string {
  const body = sections(readme).find((s) => s.heading === heading)?.body ?? ""
  const paragraph = body.split(/\n\s*\n/).find((p) => !p.startsWith("**Disabled for now:**")) ?? ""
  if (/^\s*([|#>]|[-*] |```|~~~)/.test(paragraph)) return ""
  return paragraph.replace(/\s+/g, " ").trim().split(/(?<=[.!?]) (?=[A-Z])/).slice(0, 2).join(" ")
}

export interface IntegrationTests {
  intro: string // what comes before the list, if anything
  checks: { name: string; text: string }[] // "Works on the live web", "fetches a real page…"
}

/** What the Integration tests section says the tests check: its `- **Name:** what it does.` list. */
export function readmeIntegrationTests(readme: string): IntegrationTests {
  const body = sections(readme).find((s) => s.heading === "Integration tests")?.body ?? ""
  const intro: string[] = []
  const checks: IntegrationTests["checks"] = []
  // Paragraphs and lists are split by blank lines, and a list item's next lines are indented.
  for (const block of body.split(/\n\s*\n/)) {
    const items = block.split(/^- /m).map((item) => item.replace(/\s+/g, " ").trim()).filter(Boolean)
    if (block.startsWith("- ")) {
      for (const item of items) {
        const [, name, text] = /^\*\*(.+?):\*\* (.+)$/.exec(item) ?? [null, "", item]
        checks.push({ name, text })
      }
    } else if (!checks.length && !block.startsWith("**")) intro.push(items.join(" ")) // not a "Disabled for now" note
  }
  return { intro: intro.join(" "), checks }
}

/** Whether the README says that using this is free: its Cost metrics don't apply for that reason. */
export function isFree(readme: string): boolean {
  const body = sections(readme).find((s) => s.heading === "Cost metrics")?.body ?? ""
  return body.startsWith("**Not applicable:**") && /\bfree\b/i.test(body)
}
