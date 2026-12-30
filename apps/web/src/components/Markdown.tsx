// Renders Markdown (READMEs, SPECs, digests) in the app's style, with GitHub-flavored tables.
// Mermaid code blocks are drawn as graphs. Styled per element, so no typography plugin is needed.
// `CollapsibleMarkdown` shows the first part of a long document, cut between blocks, never through a
// line. `inlineMarkdown` is for one-line descriptions.

import { Fragment, useState, type ReactNode } from "react"
import ReactMarkdown, { type Components } from "react-markdown"
import remarkGfm from "remark-gfm"

import { MermaidGraph } from "@/components/MermaidGraph"
import { TextButton } from "@/components/ui"

type MdNode = { type: string; value?: string; children?: MdNode[] }

/** Drops HTML comments (such as the README generator's markers), which would show as text. */
function remarkDropComments() {
  const drop = (node: MdNode) => {
    node.children = node.children?.filter((c) => !(c.type === "html" && /^\s*<!--[\s\S]*-->\s*$/.test(c.value ?? "")))
    node.children?.forEach(drop)
  }
  return drop
}

const components: Components = {
  h1: ({ node: _, ...props }) => (
    <h1 className="mt-8 mb-2 text-section font-medium first:mt-0" {...props} />
  ),
  h2: ({ node: _, ...props }) => (
    <h2 className="mt-12 mb-3 text-section font-medium first:mt-0" {...props} />
  ),
  h3: ({ node: _, ...props }) => <h3 className="mt-6 mb-1.5 text-name font-medium first:mt-0" {...props} />,
  strong: ({ node: _, ...props }) => <strong className="font-medium" {...props} />,
  h4: ({ node: _, ...props }) => <h4 className="mt-4 mb-1 font-medium first:mt-0" {...props} />,
  p: ({ node: _, ...props }) => <p className="my-2.5 max-w-[70ch]" {...props} />,
  ul: ({ node: _, ...props }) => <ul className="my-2.5 max-w-[70ch] list-disc space-y-1 pl-5" {...props} />,
  ol: ({ node: _, ...props }) => <ol className="my-2.5 max-w-[70ch] list-decimal space-y-1 pl-5" {...props} />,
  // Relative links point at files in the repo, which the app doesn't serve: show them as text.
  a: ({ node: _, href, ...props }) =>
    href && /^https?:\/\//.test(href) ? (
      <a href={href} target="_blank" rel="noreferrer" className="text-ink underline decoration-rule-strong hover:decoration-ink" {...props} />
    ) : (
      <span className="font-medium" {...props} />
    ),
  code: ({ node: _, ...props }) => (
    <code className="rounded-sm bg-surface px-1 py-px font-mono text-[0.85em] [overflow-wrap:anywhere]" {...props} />
  ),
  pre: ({ node, ...props }) => {
    const code = node?.children[0]
    if (code?.type === "element" && String(code.properties.className).includes("language-mermaid")) {
      const source = code.children.map((c) => (c.type === "text" ? c.value : "")).join("")
      return (
        <div className="my-4 rounded-card border border-rule bg-panel p-4 sm:p-6">
          <MermaidGraph source={source} />
        </div>
      )
    }
    return (
      <pre
        className="my-4 overflow-x-auto rounded-card bg-surface p-4 font-mono text-[13px]/5 [&>code]:bg-transparent [&>code]:p-0 [&>code]:text-[13px] [&>code]:[overflow-wrap:normal]"
        {...props}
      />
    )
  },
  blockquote: ({ node: _, ...props }) => (
    <blockquote className="my-4 max-w-[70ch] border-y border-rule py-2 text-quiet" {...props} />
  ),
  table: ({ node: _, ...props }) => (
    <div className="my-4 overflow-x-auto">
      <table
        className="w-full min-w-[640px] border-collapse text-left text-detail [&_code]:whitespace-nowrap [&_code]:[overflow-wrap:normal]"
        {...props}
      />
    </div>
  ),
  th: ({ node: _, ...props }) => (
    <th
      className="border-b border-rule py-2.5 pr-5 align-bottom text-detail font-medium text-quiet"
      {...props}
    />
  ),
  td: ({ node: _, ...props }) => <td className="border-b border-rule py-2 pr-5 align-top" {...props} />,
  hr: ({ node: _, ...props }) => <hr className="my-6 border-rule" {...props} />,
}

export function Markdown({ children }: { children: string }) {
  return (
    <div className="min-w-0 text-detail text-ink">
      <ReactMarkdown remarkPlugins={[remarkGfm, remarkDropComments]} components={components}>
        {children}
      </ReactMarkdown>
    </div>
  )
}

/** The first part of a long Markdown document, cut at a heading or blank line outside code. */
function preview(markdown: string, limit: number): { text: string; cut: boolean } {
  const lines = markdown.split("\n")
  let inFence = false
  let chars = 0
  for (let i = 0; i < lines.length; i++) {
    const line = lines[i]
    if (/^\s*(```|~~~)/.test(line)) inFence = !inFence
    if (!inFence && chars >= limit && (line.trim() === "" || /^#{1,6}\s/.test(line))) {
      const rest = lines.slice(i).join("\n").trim()
      if (rest) return { text: lines.slice(0, i).join("\n"), cut: true }
    }
    chars += line.length + 1
  }
  return { text: markdown, cut: false }
}

export function CollapsibleMarkdown({
  children,
  limit = 1400,
  more,
}: {
  children: string
  limit?: number
  more: string // e.g. "Show the whole README"
}) {
  const [expanded, setExpanded] = useState(false)
  const { text, cut } = preview(children, limit)
  return (
    <>
      <Markdown>{expanded || !cut ? children : text}</Markdown>
      {cut && (
        <TextButton className="mt-3" aria-expanded={expanded} onClick={() => setExpanded((e) => !e)}>
          {expanded ? "Show less" : more}
        </TextButton>
      )}
    </>
  )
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
      <Fragment key={i}>{inlineMarkdown(label)}</Fragment>
    )
  })
}
