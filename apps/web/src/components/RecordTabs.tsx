// The tabs of a workflow's, component's or client's page: README (the default), Graph, Evals, Cost
// metrics, Integration tests and Unit tests. Only those that apply to it are shown.
// The tab is in the URL (?tab=evals), so links to any of them can be shared. A link to a tab that
// isn't shown opens the README.

import { useSearchParams } from "react-router"

import { CostView } from "@/components/CostView"
import { CoverageView } from "@/components/CoverageView"
import { EvalsView } from "@/components/EvalsView"
import { IntegrationView } from "@/components/IntegrationView"
import { Markdown } from "@/components/Markdown"
import { MermaidGraph } from "@/components/MermaidGraph"
import { Quiet, Tabs, type Kind } from "@/components/ui"
import { applies, readmeBody, readmeGraph } from "@/lib/readme"

export function RecordTabs({
  kind,
  name,
  path,
  readme,
  graph: loadedGraph = "",
}: {
  kind: Kind
  name: string // folder name
  path: string // the page's own path
  readme: string
  graph?: string // Mermaid source; without it, the README's graph is used
}) {
  const [searchParams] = useSearchParams()
  const graph = kind === "workflow" ? loadedGraph || readmeGraph(readme) : ""
  const tabs = [
    { key: "readme", label: "README", shown: true },
    { key: "graph", label: "Graph", shown: !!graph },
    { key: "evals", label: "Evals", shown: applies(readme, "Evals") },
    { key: "cost", label: "Cost metrics", shown: applies(readme, "Cost metrics") },
    { key: "integration", label: "Integration tests", shown: applies(readme, "Integration tests") },
    { key: "coverage", label: "Unit tests", shown: true }, // everything has unit tests
  ] as const
  const shown = tabs.filter((t) => t.shown)
  const tab = shown.find((t) => t.key === searchParams.get("tab"))?.key ?? "readme"
  const body = readmeBody(readme)

  return (
    <>
      <Tabs
        className="mt-8"
        label={`${name} pages`}
        tabs={shown.map(({ key, label }) => ({
          key,
          label,
          to: key === "readme" ? path : `${path}?tab=${key}`,
          current: tab === key,
        }))}
      />
      {tab === "readme" ? (
        <div className="pt-6">{body ? <Markdown>{body}</Markdown> : <Quiet>There is no README.</Quiet>}</div>
      ) : tab === "graph" ? (
        <div className="mt-6 rounded-card border border-rule bg-panel p-4 sm:p-6">
          <MermaidGraph source={graph} />
        </div>
      ) : tab === "evals" ? (
        <EvalsView key={name} kind={kind} name={name} readme={readme} />
      ) : tab === "cost" ? (
        <CostView key={name} kind={kind} name={name} readme={readme} />
      ) : tab === "coverage" ? (
        <CoverageView kind={kind} name={name} />
      ) : (
        <IntegrationView key={name} kind={kind} name={name} readme={readme} />
      )}
    </>
  )
}
