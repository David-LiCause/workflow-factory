// The main page, at /: the overview, then the library of workflows, components and clients. Each
// part is an anchor (/#workflows), which the sidebar links to. One record's page has its own route.

import type { ReactNode } from "react"

import { useClients } from "@/api/clients"
import { useComponents } from "@/api/components"
import { useWorkflows } from "@/api/workflows"
import { ClientIndex } from "@/pages/clients/ClientsPage"
import { ComponentIndex } from "@/pages/components/ComponentsPage"
import { WorkflowIndex } from "@/pages/workflows/WorkflowsPage"

import { anchor } from "./IndexSection"
import { useAnchorScroll } from "./useAnchorScroll"

export default function HomePage() {
  // The lists load after the page opens and push the sections down, so the scroll waits for them.
  const lists = [useWorkflows(), useComponents(), useClients()]
  useAnchorScroll(lists.every((list) => !list.isPending))
  return (
    <>
      <Overview />
      <section id="library" tabIndex={-1} aria-labelledby="library-title" className={`mt-24 ${anchor}`}>
        <h2 id="library-title" className="text-headline font-medium">Library</h2>
        <p className="mt-4 max-w-[65ch] text-name text-quiet">
          The workflows built so far, and the components and clients they are made from.
        </p>
        <WorkflowIndex />
        <ComponentIndex />
        <ClientIndex />
      </section>
    </>
  )
}

const steps: { title: string; text: ReactNode }[] = [
  {
    title: "Human: define scope",
    text: "An interview with an AI skill produces a product requirements doc and a technical design doc, split into GitHub issues.",
  },
  {
    title: "AI: complete scoped work",
    text: "A scheduled task picks up the next issue, builds it, opens a pull request and fixes any failing checks.",
  },
  {
    title: "Human: review and merge",
    text: "The review covers product intent, eval metrics, cost metrics and test coverage. Changes to standards, skills and CI/CD checks need manual approval.",
  },
]

function Overview() {
  return (
    <section id="overview" tabIndex={-1} aria-labelledby="page-title" className={anchor}>
      <h1 id="page-title" className="text-headline font-medium sm:text-hero">
        <span className="block text-balance">A software factory for LangGraph workflows.</span>{" "}
        <span className="block text-balance text-headline-grey">AI builds. Human review stays narrow.</span>
      </h1>
      <p className="mt-6 max-w-[65ch] text-name text-quiet">
        Every workflow is built the same way, from reusable components and clients. AI builds and
        maintains the code and tests, so people can focus on what each workflow should do and how well
        it does it.
      </p>

      <OverviewGraphic />

      <h2 className="mt-16 text-section font-medium">How it works</h2>
      <ol className="mt-4 grid gap-x-8 gap-y-6 border-t border-rule pt-5 md:grid-cols-3">
        {steps.map((step) => (
          <li key={step.title}>
            <h3 className="text-name font-medium">{step.title}</h3>
            <p className="mt-1 max-w-[65ch] text-detail text-quiet">{step.text}</p>
          </li>
        ))}
      </ol>
    </section>
  )
}

/** Where the overview graphic goes. Until it exists, its space shows in local development only. */
function OverviewGraphic() {
  if (!import.meta.env.DEV) return null
  return (
    <div className="mt-12 flex h-64 items-center justify-center rounded-card border border-dashed border-rule-strong bg-panel px-5 text-center text-detail text-quiet sm:h-96">
      Overview graphic goes here (this box only shows locally)
    </div>
  )
}
