// Renders a workflow graph from its Mermaid source (graph.get_graph().draw_mermaid()).

import { useEffect, useId, useRef, useState } from "react"

// Drawn in the app's roles (DESIGN.md): white nodes with grey borders on a white card, and the
// graph's start and end in the workflow blue. Mermaid needs literal values, not CSS variables.
const themeVariables = {
  background: "#ffffff",
  primaryColor: "#ffffff",
  primaryTextColor: "#171717",
  primaryBorderColor: "#d4d4d4",
  lineColor: "#8a8a8a",
  fontFamily: '"Inter", system-ui, sans-serif',
  fontSize: "14px",
}
const themeCSS = `
  .node rect, .node polygon { stroke-width: 1px; }
  .node rect { rx: 8px; ry: 8px; }
  [id*="__start__"] :is(rect, path), [id*="__end__"] :is(rect, path) { fill: #eaf1fd !important; stroke: #cfdff7 !important; }
  [id*="__start__"] .nodeLabel, [id*="__end__"] .nodeLabel { color: #163f6b !important; }
  .nodeLabel { font-weight: 500; }
`

const MIN_SCALE = 0.8 // 14px labels stay above 11px

export function MermaidGraph({ source }: { source: string }) {
  const id = `mermaid-${useId().replace(/[^a-zA-Z0-9]/g, "")}`
  const [svg, setSvg] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)
  const frame = useRef<HTMLDivElement>(null)

  // A wide graph shrinks to fit only while its labels stay readable; past that it scrolls, from
  // its middle, where the start node is.
  useEffect(() => {
    const el = frame.current
    const drawing = el?.querySelector("svg")
    if (!el || !drawing) return
    drawing.style.minWidth = `${drawing.viewBox.baseVal.width * MIN_SCALE}px`
    el.scrollLeft = (el.scrollWidth - el.clientWidth) / 2
  }, [svg])

  useEffect(() => {
    let cancelled = false
    ;(async () => {
      try {
        // Loaded on demand: mermaid is large and only this view needs it.
        const mermaid = (await import("mermaid")).default
        mermaid.initialize({
          startOnLoad: false,
          securityLevel: "strict",
          theme: "base",
          themeVariables,
          themeCSS,
        })
        // LangGraph adds its own node colours (classDef lines); drop them so the theme applies.
        const result = await mermaid.render(id, source.replace(/^\s*classDef .*$/gm, ""))
        if (!cancelled) {
          setSvg(result.svg)
          setError(null)
        }
      } catch (e) {
        if (!cancelled) setError(e instanceof Error ? e.message : String(e))
      }
    })()
    return () => {
      cancelled = true
    }
  }, [id, source])

  if (error) return <p role="alert" className="text-detail text-fail">Couldn't draw the graph: {error}</p>
  if (!svg) return <p className="text-detail text-quiet">Drawing the graph…</p>
  return (
    <div
      ref={frame}
      role="group"
      aria-label="Workflow graph"
      tabIndex={0}
      className="overflow-x-auto rounded-control [&_svg]:mx-auto [&_svg]:block [&_svg]:h-auto"
      // Mermaid output, rendered with securityLevel "strict" from the API's own graph source.
      dangerouslySetInnerHTML={{ __html: svg }}
    />
  )
}
