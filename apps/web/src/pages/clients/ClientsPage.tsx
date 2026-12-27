// Clients tab: /clients is a grid of cards, one per client; /clients/<name> is that
// client's page, with Docs (the default) and Test coverage tabs (?tab=coverage). Clients have no
// evals or cost metrics: those belong to the components that use them.

import { useParams, useSearchParams } from "react-router"

import { useClient, useClients } from "@/api/clients"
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
import { inlineCode, readmeDescription } from "@/pages/components/ComponentDocs"

import { ClientDocs } from "./ClientDocs"

type Tab = "docs" | "coverage"

export default function ClientsPage() {
  const { clientName } = useParams()
  const [searchParams] = useSearchParams()
  const tab: Tab = searchParams.get("tab") === "coverage" ? "coverage" : "docs"
  return clientName ? <ClientView name={clientName} tab={tab} /> : <ClientIndex />
}

function ClientIndex() {
  const clients = useClients()
  const count = clients.data?.length
  return (
    <>
      <PageHead title="Clients" count={count !== undefined && `${count} client${count === 1 ? "" : "s"}`} />
      <p className="mt-4 max-w-[65ch] text-sm/6 text-quiet">
        Modular, reusable Python classes that connect workflows to outside systems, such as LLMs or
        databases. Click into one to see its docs and test coverage.
      </p>
      {clients.isPending && <Quiet>Loading clients…</Quiet>}
      {clients.error && <ErrorText>{clients.error.message}</ErrorText>}
      {clients.data && (
        <CardGrid label="Clients">
          {clients.data.map((c) => (
            <Card
              key={c.name}
              to={`/clients/${c.name}`}
              name={<span className="font-mono text-[18px] font-semibold tracking-normal">{c.name}</span>}
              description={inlineCode(c.summary)}
            />
          ))}
        </CardGrid>
      )}
    </>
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
        <p className="mt-4 max-w-[65ch] text-sm/6 text-quiet">
          {inlineCode(readmeDescription(client.data.readme) || client.data.summary)}
        </p>
      )}
      <Tabs
        className="mt-8"
        label="Client"
        tabs={[
          { key: "docs", label: "Docs", to: `/clients/${name}`, current: tab === "docs" },
          {
            key: "coverage",
            label: "Test coverage",
            to: `/clients/${name}?tab=coverage`,
            current: tab === "coverage",
          },
        ]}
      />
      {tab === "coverage" ? (
        <div className="max-w-xl pt-6">
          <Notice title="Test coverage isn't built yet">
            How much of this client's code its tests cover will show here.
          </Notice>
        </div>
      ) : client.isPending ? (
        <Quiet>Loading…</Quiet>
      ) : (
        client.data && <ClientDocs client={client.data} />
      )}
    </>
  )
}
