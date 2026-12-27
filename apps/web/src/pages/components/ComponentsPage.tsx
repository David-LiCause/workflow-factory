// Components tab: /components is a grid of cards, one per component; /components/<name> is that
// component's page, with Docs (the default), Evals, Cost metrics and Test coverage tabs. The tab is
// in the URL (?tab=evals, ?tab=cost, ?tab=coverage), so links to any of them can be shared.

import { useParams, useSearchParams } from "react-router"

import { useComponent, useComponents } from "@/api/components"
import {
  Breadcrumbs,
  Card,
  CardGrid,
  ErrorText,
  Notice,
  PageHead,
  Quiet,
  Tabs,
} from "@/components/ui"

import { ComponentEvalsView } from "./ComponentEvalsView"
import { ComponentDocs, inlineCode, readmeDescription } from "./ComponentDocs"

type Tab = "docs" | "evals" | "cost" | "coverage"

const TABS: { key: Tab; label: string }[] = [
  { key: "docs", label: "Docs" },
  { key: "evals", label: "Evals" },
  { key: "cost", label: "Cost metrics" },
  { key: "coverage", label: "Test coverage" },
]

// Tabs with no data behind them yet.
const PLACEHOLDERS = {
  cost: {
    title: "Cost metrics aren't built yet",
    missing: "What this component's calls cost will show here.",
  },
  coverage: {
    title: "Test coverage isn't built yet",
    missing: "How much of this component's code its tests cover will show here.",
  },
}

export default function ComponentsPage() {
  const { componentName } = useParams()
  const [searchParams] = useSearchParams()
  const tab = TABS.find((t) => t.key === searchParams.get("tab"))?.key ?? "docs"
  return componentName ? <ComponentView name={componentName} tab={tab} /> : <ComponentIndex />
}

function ComponentIndex() {
  const components = useComponents()
  const count = components.data?.length
  return (
    <>
      <PageHead title="Components" count={count !== undefined && `${count} component${count === 1 ? "" : "s"}`} />
      <p className="mt-4 max-w-[65ch] text-sm/6 text-quiet">
        Modular, reusable Python functions, each containing the logic for a single node in a LangGraph
        workflow. Click into one to see its docs and evals.
      </p>
      {components.isPending && <Quiet>Loading components…</Quiet>}
      {components.error && <ErrorText>{components.error.message}</ErrorText>}
      {components.data && (
        <CardGrid label="Components">
          {components.data.map((c) => (
            <Card
              key={c.name}
              to={`/components/${c.name}`}
              name={<span className="font-mono text-[18px] font-semibold tracking-normal">{c.name}</span>}
              description={inlineCode(c.summary)}
            />
          ))}
        </CardGrid>
      )}
    </>
  )
}

function ComponentView({ name, tab }: { name: string; tab: Tab }) {
  const component = useComponent(name)
  const description = component.data && (readmeDescription(component.data.readme) || component.data.summary)

  return (
    <>
      <Breadcrumbs trail={[{ label: "Components", to: "/components" }, { label: name }]} />
      <PageHead title={name} />
      {component.error && <ErrorText>{component.error.message}</ErrorText>}
      {component.data && (
        <p className="mt-4 max-w-[65ch] text-sm/6 text-quiet">{inlineCode(description ?? "")}</p>
      )}
      <Tabs
        className="mt-8"
        label="Component"
        tabs={TABS.map(({ key, label }) => ({
          key,
          label,
          to: key === "docs" ? `/components/${name}` : `/components/${name}?tab=${key}`,
          current: tab === key,
        }))}
      />
      {tab === "evals" ? (
        <ComponentEvalsView name={name} />
      ) : tab === "cost" || tab === "coverage" ? (
        <div className="max-w-xl pt-6">
          <Notice title={PLACEHOLDERS[tab].title}>{PLACEHOLDERS[tab].missing}</Notice>
        </div>
      ) : component.isPending ? (
        <Quiet>Loading…</Quiet>
      ) : (
        component.data && <ComponentDocs component={component.data} />
      )}
    </>
  )
}
