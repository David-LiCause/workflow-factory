// Components: ComponentIndex is the main page's grid of cards, one per component; /components/<name> is that
// component's page, with Docs (the default), Unit tests, Integration tests, Evals and Cost metrics tabs.
// The tab is in the URL (?tab=evals), so links to any of them can be shared.

import { useParams, useSearchParams } from "react-router"

import type { CheckTab } from "@/api/checks"
import { useComponent, useComponents } from "@/api/components"
import { CheckView } from "@/components/CheckView"
import { CoverageView } from "@/components/CoverageView"
import {
  Breadcrumbs,
  Card,
  CardGrid,
  ErrorText,
  PageHead,
  Quiet,
  Tabs,
} from "@/components/ui"
import { IndexSection } from "@/pages/home/IndexSection"

import { ComponentDocs, inlineMarkdown, readmeDescription } from "./ComponentDocs"

type Tab = "docs" | "coverage" | CheckTab

const TABS: { key: Tab; label: string }[] = [
  { key: "docs", label: "Docs" },
  { key: "coverage", label: "Unit tests" },
  { key: "integration", label: "Integration tests" },
  { key: "evals", label: "Evals" },
  { key: "cost", label: "Cost metrics" },
]

export default function ComponentsPage() {
  const { componentName = "" } = useParams()
  const [searchParams] = useSearchParams()
  const tab = TABS.find((t) => t.key === searchParams.get("tab"))?.key ?? "docs"
  return <ComponentView name={componentName} tab={tab} />
}

export function ComponentIndex() {
  const components = useComponents()
  const count = components.data?.length
  return (
    <IndexSection
      id="components"
      title="Workflow components"
      count={count === undefined ? undefined : `${count} component${count === 1 ? "" : "s"}`}
      description="Modular, reusable Python functions, each containing the logic for a single node in a LangGraph workflow. Click into one to see its docs, tests, evals and cost metrics."
    >
      {components.isPending && <Quiet>Loading components…</Quiet>}
      {components.error && <ErrorText>{components.error.message}</ErrorText>}
      {components.data && (
        <CardGrid label="Components">
          {components.data.map((c) => (
            <Card
              key={c.name}
              kind="component"
              to={`/components/${c.name}`}
              name={c.name}
              description={inlineMarkdown(c.summary)}
            />
          ))}
        </CardGrid>
      )}
    </IndexSection>
  )
}

function ComponentView({ name, tab }: { name: string; tab: Tab }) {
  const component = useComponent(name)
  const description = component.data && (readmeDescription(component.data.readme) || component.data.summary)

  return (
    <>
      <Breadcrumbs trail={[{ label: "Workflow components", to: "/components" }, { label: name }]} />
      <PageHead title={name} />
      {component.error && <ErrorText>{component.error.message}</ErrorText>}
      {component.data && (
        <p className="mt-4 max-w-[65ch] text-detail text-quiet">{inlineMarkdown(description ?? "", { links: true })}</p>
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
      {tab === "coverage" ? (
        <CoverageView kind="component" name={name} />
      ) : tab !== "docs" ? (
        <CheckView key={tab} kind="component" name={name} tab={tab} />
      ) : component.isPending ? (
        <Quiet>Loading…</Quiet>
      ) : (
        component.data && <ComponentDocs component={component.data} />
      )}
    </>
  )
}
