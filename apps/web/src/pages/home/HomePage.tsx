// The main page, at /: the overview, then the workflows, components and clients. Each part is an
// anchor (/#workflows), which the sidebar links to. One record's page has its own route.

import type { CSSProperties } from "react"

import { useClients } from "@/api/clients"
import { useComponents } from "@/api/components"
import { useWorkflows } from "@/api/workflows"
import { ClientIndex } from "@/pages/clients/ClientsPage"
import { inlineMarkdown } from "@/pages/components/ComponentDocs"
import { ComponentIndex } from "@/pages/components/ComponentsPage"
import { WorkflowIndex } from "@/pages/workflows/WorkflowsPage"

import { FactoryGraphic } from "./FactoryGraphic"
import { anchor } from "./IndexSection"
import { ReviewScope } from "./ReviewScope"
import { useAnchorScroll } from "./useAnchorScroll"

export default function HomePage() {
  // The lists load after the page opens and push the sections down, so the scroll waits for them.
  const lists = [useWorkflows(), useComponents(), useClients()]
  useAnchorScroll(lists.every((list) => !list.isPending))
  return (
    <>
      <Overview />
      <WorkflowIndex />
      <ComponentIndex />
      <ClientIndex />
    </>
  )
}

// A short version of the process in the root README: keep the two consistent.
const steps = [
  {
    title: "1. Human: define scope",
    text: "Run the `create-prd-and-tdd` skill, which interviews the user and saves the scope as GitHub issues.",
    parts: ["Create product requirements document", "Create technical design document", "Create scoped tickets"],
  },
  {
    title: "2. AI: complete scoped work",
    text: "A Claude Scheduled Task runs the `build-next-issue` skill, which completes one ticket.",
    parts: ["Pick the task", "Run the matching skill", "Open pull request"],
  },
  {
    title: "3. Human: review and merge",
    text: "Review the pull request, within the narrow scope above.",
    parts: ["Review the narrow human scope", "If required, approve changes to standards or protected files", "Merge"],
  },
]

function Overview() {
  return (
    <section id="overview" tabIndex={-1} aria-labelledby="page-title" className={anchor}>
      <h1 id="page-title" className="text-headline font-medium sm:text-hero">
        Workflow Factory
      </h1>
      <p className="mt-4 max-w-[65ch] text-name text-quiet">
        A personal software factory for building LangGraph workflows. Reusable components and clients
        are built into workflows, following the software factory pattern.
      </p>

      {/* The graphics and steps share one left edge, indented from the headings. The drawing has blank
          space at its left, 7% of its width (4.9% of the page column), so its box starts further out. */}
      <div className="lg:ml-[calc(2.5rem-4.9%)] lg:w-[70%] lg:min-w-[36rem]">
        <FactoryGraphic />
      </div>

      <h2 className="mt-16 text-section font-medium">Development process</h2>
      <p className="mt-1 max-w-[65ch] text-detail text-quiet">
        Workflows share a consistent architecture, and human review is narrowed to the scope shown
        below, while AI builds and maintains the code. Strict conformance tests keep it that way over
        time.
      </p>
      <ReviewScope />

      <h2 className="mt-16 text-section font-medium">How it works</h2>
      <p className="mt-1 max-w-[65ch] text-detail text-quiet">
        The process uses Claude Skills, Claude Scheduled Tasks, GitHub issue templates and GitHub
        Actions.
      </p>
      {/* A line down the left fills as the reader scrolls, and each step arrives as it gets there. */}
      <div className="relative mt-8 max-w-[35rem] sm:ml-8 lg:ml-10">
        <div aria-hidden className="absolute top-2 bottom-0 left-1 w-px bg-rule">
          <div className="scroll-line size-full bg-ink" />
        </div>
        <ol className="space-y-12">
          {steps.map((step) => (
            <li key={step.title} className="scroll-step relative pl-8">
              <span aria-hidden className="absolute top-2 left-0 size-[9px] rounded-full border border-rule-strong bg-ground" />
              <span aria-hidden className="scroll-dot absolute top-2 left-0 size-[9px] rounded-full bg-ink" />
              <div className="scroll-step-part">
                <h3 className="text-name font-medium">{step.title}</h3>
                <p className="mt-1 max-w-[65ch] text-detail text-quiet">{inlineMarkdown(step.text)}</p>
              </div>
              <ul className="mt-3 space-y-1.5 text-detail">
                {step.parts.map((part, i) => (
                  <li key={part} className="scroll-step-item flex gap-2.5" style={{ "--i": i + 1 } as CSSProperties}>
                    <span aria-hidden className="mt-[7px] size-1.5 shrink-0 rounded-full bg-ink" />
                    {part}
                  </li>
                ))}
              </ul>
            </li>
          ))}
        </ol>
      </div>
    </section>
  )
}
