// Clients tab: /clients is a grid of cards, one per client; /clients/<name> is that client's docs.
// Clients have no evals: those belong to the components that use them.

import { useParams } from "react-router"

import { useClient, useClients } from "@/api/clients"
import {
  Breadcrumbs,
  Callout,
  Card,
  CardGrid,
  ErrorText,
  FactLine,
  PageHead,
  Quiet,
  Tag,
} from "@/components/ui"
import { inlineCode, readmeDescription } from "@/pages/components/ComponentDocs"

import { ClientDocs } from "./ClientDocs"

export default function ClientsPage() {
  const { clientName } = useParams()
  return clientName ? <ClientView name={clientName} /> : <ClientIndex />
}

function ClientIndex() {
  const clients = useClients()
  const count = clients.data?.length
  return (
    <>
      <PageHead title="Clients" count={count !== undefined && `${count} client${count === 1 ? "" : "s"}`} />
      <p className="mt-4 max-w-[65ch] text-sm/6 text-quiet">
        Shared connections to outside systems, under <code className="font-mono text-[0.9em]">clients</code>.
        Open one for its interface and examples.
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
              foot={c.extra ? <>extra <Tag>{c.extra}</Tag></> : "no extra"}
            />
          ))}
        </CardGrid>
      )}
      <div className="mt-10 max-w-md">
        <Callout title="Adding a client">
          Use the <code className="font-mono text-[13px]">create-client</code> skill: it writes the tests, code
          and README.
        </Callout>
      </div>
    </>
  )
}

function ClientView({ name }: { name: string }) {
  const client = useClient(name)

  return (
    <>
      <Breadcrumbs trail={[{ label: "Clients", to: "/clients" }, { label: name }]} />
      <PageHead title={name} />
      {client.isPending && <Quiet>Loading…</Quiet>}
      {client.error && <ErrorText>{client.error.message}</ErrorText>}
      {client.data && (
        <>
          <FactLine
            facts={[
              `clients.${name}`,
              client.data.extra ? (
                <span>
                  extra <Tag>{client.data.extra}</Tag>
                </span>
              ) : (
                "no extra"
              ),
            ]}
          />
          <p className="mt-4 max-w-[65ch] text-sm/6 text-quiet">
            {inlineCode(readmeDescription(client.data.readme) || client.data.summary)}
          </p>
          <ClientDocs client={client.data} />
        </>
      )}
    </>
  )
}
