// The main page, at /: the overview, then the workflows, components and clients. Each part is an
// anchor (/#workflows), which the sidebar links to. One record's page has its own route.

import { useClients } from "@/api/clients"
import { useComponents } from "@/api/components"
import { useWorkflows } from "@/api/workflows"
import { ClientIndex } from "@/pages/clients/ClientsPage"
import { inlineMarkdown } from "@/pages/components/ComponentDocs"
import { ComponentIndex } from "@/pages/components/ComponentsPage"
import { WorkflowIndex } from "@/pages/workflows/WorkflowsPage"

import { anchor } from "./IndexSection"
import { order, ReviewScope } from "./ReviewScope"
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

// The overview's text follows the root README: change both together.
const principles = [
  { title: "Consistent architecture", text: "Every workflow is built the same way." },
  { title: "Clear review boundaries", text: "Parts that require human review are kept separate." },
  { title: "Narrow scope for human review", text: "Only the minimum required to maintain the codebase." },
  { title: "Strict conformance tests", text: "CI/CD checks keep changes to the intended structure." },
]

const steps = [
  {
    title: "1. Human: define scope",
    text: "I run the `create-prd-and-tdd` skill, which interviews me and saves the scope as GitHub issues.",
    parts: [
      { name: "Product requirements doc", text: "What to build, saved as a parent issue." },
      { name: "Technical design doc", text: "The high-level technical implementation." },
      { name: "Tickets", text: "The work split into individual tasks, using issue templates." },
    ],
  },
  {
    title: "2. AI: complete scoped work",
    text: "A Claude Scheduled Task runs the `build-next-issue` skill, which completes one ticket.",
    parts: [
      { name: "Pick the task", text: "An open pull request where I asked for changes. If there are none, the next open `[AI]` issue." },
      { name: "Run the matching skill", text: "For example, `create-component` or `revise-workflow`." },
      { name: "Open a pull request", text: "Ready for me to review." },
      { name: "Fix failing checks", text: "Linting, unit tests and conformance tests." },
    ],
  },
  {
    title: "3. Human: review and merge",
    text: "I review the pull request, within the narrow scope above.",
    parts: [
      { name: "Review", text: "Does it match the intended product changes? Then the eval metrics, cost metrics and test coverage." },
      { name: "Approve protected files", text: "Changes to standards, skills and CI/CD checks need my manual approval." },
      { name: "Merge", text: "Once the review is done." },
    ],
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

      <OverviewGraphic />

      <h2 className="mt-16 text-section font-medium">Development process</h2>
      <p className="mt-1 max-w-[65ch] text-detail text-quiet">
        This repo includes an opinionated pattern for creating a software factory, based on four
        principles.
      </p>
      <dl className="mt-5 grid gap-x-8 gap-y-4 border-t border-rule pt-5 sm:grid-cols-2 xl:grid-cols-4">
        {principles.map((principle, i) => (
          <div key={principle.title} className="scroll-settle text-detail" style={order(i)}>
            <dt className="font-medium">{principle.title}</dt>
            <dd className="mt-0.5 text-quiet">{principle.text}</dd>
          </div>
        ))}
      </dl>
      <ReviewScope />

      <h2 className="mt-16 text-section font-medium">How it works</h2>
      <p className="mt-1 max-w-[65ch] text-detail text-quiet">
        The process I follow, using Claude Skills, Claude Scheduled Tasks, GitHub issue templates and
        GitHub Actions.
      </p>
      {/* A line down the left fills as the reader scrolls, and each step arrives as it gets there. */}
      <div className="relative mt-5 border-t border-rule pt-7">
        <div aria-hidden className="absolute top-9 bottom-0 left-1 w-px bg-rule">
          <div className="scroll-line size-full bg-ink" />
        </div>
        <ol className="space-y-12">
          {steps.map((step) => (
            <li key={step.title} className="relative pl-8">
              <span aria-hidden className="absolute top-2 left-0 size-[9px] rounded-full border border-rule-strong bg-ground" />
              <span aria-hidden className="scroll-dot absolute top-2 left-0 size-[9px] rounded-full bg-ink" />
              <div className="scroll-step grid gap-x-10 gap-y-4 lg:grid-cols-[17rem_minmax(0,1fr)]">
                <div>
                  <h3 className="text-name font-medium">{step.title}</h3>
                  <p className="mt-1 max-w-[65ch] text-detail text-quiet">{inlineMarkdown(step.text)}</p>
                </div>
                <ul className="grid content-start gap-x-8 gap-y-3 sm:grid-cols-2 lg:pt-0.5">
                  {step.parts.map((part) => (
                    <li key={part.name} className="text-detail">
                      <span className="block font-medium">{part.name}</span>
                      <span className="text-quiet">{inlineMarkdown(part.text)}</span>
                    </li>
                  ))}
                </ul>
              </div>
            </li>
          ))}
        </ol>
      </div>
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
