// Clients: ClientIndex is the main page's grid of cards, one per client; /clients/<name> is that
// client's page, with Docs (the default), Unit tests (?tab=coverage) and Integration tests
// (?tab=integration) tabs. Clients have no
// evals or cost metrics: those belong to the components that use them.

import { useParams, useSearchParams } from "react-router"

import { useClient, useClients } from "@/api/clients"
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
import { inlineCode, readmeDescription } from "@/pages/components/ComponentDocs"

import { ClientDocs } from "./ClientDocs"

type Tab = "docs" | "coverage" | "integration"

const TABS: { key: Tab; label: string }[] = [
  { key: "docs", label: "Docs" },
  { key: "coverage", label: "Unit tests" },
  { key: "integration", label: "Integration tests" },
]

export default function ClientsPage() {
  const { clientName = "" } = useParams()
  const [searchParams] = useSearchParams()
  const tab = TABS.find((t) => t.key === searchParams.get("tab"))?.key ?? "docs"
  return <ClientView name={clientName} tab={tab} />
}

export function ClientIndex() {
  const clients = useClients()
  const count = clients.data?.length
  return (
    <IndexSection
      id="clients"
      title="Clients"
      // Tall enough that the last section can scroll to the top of the window.
      className="mt-24 min-h-[calc(100svh-6.5rem)]"
      count={count === undefined ? undefined : `${count} client${count === 1 ? "" : "s"}`}
      description="Modular, reusable Python classes that connect workflows to outside systems, such as LLMs or databases. Click into one to see its docs and tests."
    >
      {clients.isPending && <Quiet>Loading clients…</Quiet>}
      {clients.error && <ErrorText>{clients.error.message}</ErrorText>}
      {clients.data && (
        <CardGrid label="Clients">
          {clients.data.map((c) => (
            <Card
              key={c.name}
              kind="client"
              to={`/clients/${c.name}`}
              name={c.name}
              description={inlineCode(c.summary)}
            />
          ))}
        </CardGrid>
      )}
    </IndexSection>
  )
}

function ClientView({ name, tab }: { name: string; tab: Tab }) {
  const client = useClient(name)

  return (
    <>
      <Breadcrumbs trail={[{ label: "Clients", to: "/clients" }, { label: name }]} />
      <PageHead title={name} />
      {client.error && <ErrorText>{client.error.message}</ErrorText>}
      {client.data && (
        <p className="mt-4 max-w-[65ch] text-detail text-quiet">
          {inlineCode(readmeDescription(client.data.readme) || client.data.summary)}
        </p>
      )}
      <Tabs
        className="mt-8"
        label="Client"
        tabs={TABS.map(({ key, label }) => ({
          key,
          label,
          to: key === "docs" ? `/clients/${name}` : `/clients/${name}?tab=${key}`,
          current: tab === key,
        }))}
      />
      {tab === "coverage" ? (
        <CoverageView kind="client" name={name} />
      ) : tab === "integration" ? (
        <CheckView kind="client" name={name} tab={tab} />
      ) : client.isPending ? (
        <Quiet>Loading…</Quiet>
      ) : (
        client.data && <ClientDocs client={client.data} />
      )}
    </>
  )
}
