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
  {
    title: "Consistent architecture",
    text: "Every workflow is built the same way, from reusable components and clients.",
  },
  {
    title: "Clear review boundaries",
    text: "There is a clear separation between the parts of the codebase that require human review and the parts that don't.",
  },
  {
    title: "Narrow scope for human review",
    text: "Human review is narrowly scoped to the minimum amount of information required to maintain the codebase.",
  },
  {
    title: "Strict conformance tests",
    text: "Conformance tests are applied through CI/CD checks to ensure that code changes adhere to the intended project structure and avoid drift.",
  },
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

      <h2 className="mt-16 text-section font-medium">Core principles</h2>
      <p className="mt-1 max-w-[65ch] text-detail text-quiet">
        This repo includes an opinionated pattern for creating a software factory, based on the
        following principles.
      </p>
      <dl className="mt-5 grid gap-x-8 gap-y-6 border-t border-rule pt-5 sm:grid-cols-2">
        {principles.map((principle) => (
          <div key={principle.title}>
            <dt className="text-name font-medium">{principle.title}</dt>
            <dd className="mt-1 max-w-[65ch] text-detail text-quiet">{principle.text}</dd>
          </div>
        ))}
      </dl>

      <h2 className="mt-16 text-section font-medium">How it works</h2>
      <p className="mt-1 max-w-[65ch] text-detail text-quiet">
        The process I follow, using Claude Skills, Claude Scheduled Tasks, GitHub issue templates and
        GitHub Actions.
      </p>
      <ol className="mt-5 grid gap-x-8 gap-y-10 border-t border-rule pt-5 xl:grid-cols-3">
        {steps.map((step) => (
          <li key={step.title}>
            <h3 className="text-name font-medium">{step.title}</h3>
            <p className="mt-1 max-w-[65ch] text-detail text-quiet">{inlineMarkdown(step.text)}</p>
            <ul className="mt-4 max-w-[65ch] space-y-3">
              {step.parts.map((part) => (
                <li key={part.name} className="text-detail">
                  <span className="block font-medium">{part.name}</span>
                  <span className="text-quiet">{inlineMarkdown(part.text)}</span>
                </li>
              ))}
            </ul>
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
