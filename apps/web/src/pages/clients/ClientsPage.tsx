// Clients: ClientIndex is the main page's grid of cards, one per client; /clients/<name> is that
// client's page: its description, then its tabs (see RecordTabs).

import { useParams } from "react-router"

import { useClient, useClients } from "@/api/clients"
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

export default function ClientsPage() {
  const { clientName = "" } = useParams()
  return <ClientView name={clientName} />
}

export function ClientIndex() {
  const clients = useClients()
  const count = clients.data?.length
  return (
    <IndexSection
      id="clients"
      title="Workflow clients"
      last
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
              description={inlineMarkdown(c.summary)}
            />
          ))}
        </CardGrid>
      )}
    </IndexSection>
  )
}

function ClientView({ name }: { name: string }) {
  const client = useClient(name)

  return (
    <>
      <Breadcrumbs trail={[{ label: "Workflow clients", to: "/clients" }, { label: name }]} />
      <PageHead title={name} />
      {client.error && <ErrorText>{client.error.message}</ErrorText>}
      {client.isPending && <Quiet>Loading…</Quiet>}
      {client.data && (
        <>
          <p className="mt-4 max-w-[65ch] text-detail text-quiet">
            {inlineMarkdown(readmeDescription(client.data.readme) || client.data.summary, { links: true })}
          </p>
          <GitHubLink path={`clients/${name}`} />
          <RecordTabs kind="client" name={name} path={`/clients/${name}`} readme={client.data.readme} />
        </>
      )}
    </>
  )
}
