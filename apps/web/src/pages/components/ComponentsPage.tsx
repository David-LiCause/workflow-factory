// Components: ComponentIndex is the main page's grid of cards, one per component; /components/<name> is that
// component's page: its description, then its tabs (see RecordTabs).

import { useParams } from "react-router"

import { useComponent, useComponents } from "@/api/components"
import { GitHubLink } from "@/components/GitHubLink"
import { inlineMarkdown } from "@/components/Markdown"
import { RecordTabs } from "@/components/RecordTabs"
import {
  Breadcrumbs,
  Card,
  CardGrid,
  ErrorText,
  PageHead,
  Quiet,
} from "@/components/ui"
import { readmeDescription } from "@/lib/readme"
import { IndexSection } from "@/pages/home/IndexSection"

export default function ComponentsPage() {
  const { componentName = "" } = useParams()
  return <ComponentView name={componentName} />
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

function ComponentView({ name }: { name: string }) {
  const component = useComponent(name)

  return (
    <>
      <Breadcrumbs trail={[{ label: "Workflow components", to: "/components" }, { label: name }]} />
      <PageHead title={name} />
      {component.error && <ErrorText>{component.error.message}</ErrorText>}
      {component.isPending && <Quiet>Loading…</Quiet>}
      {component.data && (
        <>
          <p className="mt-4 max-w-[65ch] text-detail text-quiet">
            {inlineMarkdown(readmeDescription(component.data.readme) || component.data.summary, { links: true })}
          </p>
          <GitHubLink path={`components/${name}`} />
          <RecordTabs kind="component" name={name} path={`/components/${name}`} readme={component.data.readme} />
        </>
      )}
    </>
  )
}
