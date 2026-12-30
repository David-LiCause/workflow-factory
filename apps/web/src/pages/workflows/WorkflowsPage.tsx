// Workflows: WorkflowIndex is the main page's grid of cards, one per workflow; /workflows/<id> is
// that workflow's page, with Docs (the default), Unit tests, Integration tests, Evals and Cost metrics tabs.
// The tab is in the URL (?tab=evals), so links to any of them can be shared.

import { useParams, useSearchParams } from "react-router";

import type { CheckTab } from "@/api/checks";
import {
  useWorkflow,
  useWorkflows,
  type WorkflowDetail,
} from "@/api/workflows";
import { CheckView } from "@/components/CheckView";
import { CoverageView } from "@/components/CoverageView";
import { Markdown } from "@/components/Markdown";
import {
  Breadcrumbs,
  Card,
  CardGrid,
  ErrorText,
  PageHead,
  Quiet,
  Tabs,
} from "@/components/ui";
import { IndexSection } from "@/pages/home/IndexSection";

type Tab = "docs" | "coverage" | CheckTab;

const TABS: { key: Tab; label: string }[] = [
  { key: "docs", label: "Docs" },
  { key: "coverage", label: "Unit tests" },
  { key: "integration", label: "Integration tests" },
  { key: "evals", label: "Evals" },
  { key: "cost", label: "Cost metrics" },
];

/** The README without its title and Description section, which the top of the page already shows.
 *  Headings inside code fences don't count. */
function docsBody(readme: string): string {
  let inFence = false;
  let inDescription = false;
  return readme
    .split("\n")
    .filter((line) => {
      if (/^\s*(```|~~~)/.test(line)) inFence = !inFence;
      else if (!inFence && /^# /.test(line)) return false;
      else if (!inFence && /^## /.test(line))
        inDescription = /^## Description\s*$/.test(line);
      return !inDescription;
    })
    .join("\n")
    .trim();
}

export default function WorkflowsPage() {
  const { workflowId = "" } = useParams();
  const [searchParams] = useSearchParams();
  const param = searchParams.get("tab");
  const tab = TABS.find((t) => t.key === param)?.key ?? "docs";
  return <WorkflowPage workflowId={workflowId} tab={tab} />;
}

export function WorkflowIndex() {
  const workflows = useWorkflows();
  const count = workflows.data?.length;
  return (
    <IndexSection
      id="workflows"
      title="Workflows"
      className="mt-12"
      count={
        count === undefined
          ? undefined
          : `${count} workflow${count === 1 ? "" : "s"}`
      }
      description="LangGraph workflows built from the shared components and clients. Click into one to see its docs, tests, evals and cost metrics."
    >
      {workflows.isPending && <Quiet>Loading workflows…</Quiet>}
      {workflows.error && <ErrorText>{workflows.error.message}</ErrorText>}
      {workflows.data && (
        <CardGrid label="Workflows">
          {workflows.data.map((w) => (
            <Card
              key={w.id}
              kind="workflow"
              to={`/workflows/${w.id}`}
              name={w.name}
              description={w.description}
            />
          ))}
        </CardGrid>
      )}
    </IndexSection>
  );
}

function WorkflowPage({ workflowId, tab }: { workflowId: string; tab: Tab }) {
  const workflow = useWorkflow(workflowId);
  return (
    <>
      {workflow.error && <ErrorText>{workflow.error.message}</ErrorText>}
      {workflow.isPending && <Quiet>Loading the workflow…</Quiet>}
      {workflow.data && (
        <WorkflowView
          workflowId={workflowId}
          workflow={workflow.data}
          tab={tab}
        />
      )}
    </>
  );
}

function WorkflowView({
  workflowId,
  workflow,
  tab,
}: {
  workflowId: string;
  workflow: WorkflowDetail;
  tab: Tab;
}) {
  const base = `/workflows/${workflowId}`;
  return (
    <>
      <Breadcrumbs
        trail={[
          { label: "Workflows", to: "/workflows" },
          { label: workflow.name },
        ]}
      />
      <PageHead title={workflow.name} />
      <p className="mt-4 max-w-[65ch] text-detail text-quiet">
        {workflow.description}
      </p>

      <Tabs
        className="mt-8"
        label="Workflow"
        tabs={TABS.map(({ key, label }) => ({
          key,
          label,
          to: key === "docs" ? base : `${base}?tab=${key}`,
          current: tab === key,
        }))}
      />

      {tab === "docs" && (
        <div className="pt-6">
          {workflow.readme ? (
            <Markdown>{docsBody(workflow.readme)}</Markdown>
          ) : (
            <Quiet>This workflow has no README.</Quiet>
          )}
        </div>
      )}

      {tab === "coverage" && (
        <CoverageView kind="workflow" name={workflow.project} />
      )}

      {tab !== "docs" && tab !== "coverage" && (
        <CheckView key={tab} kind="workflow" name={workflow.project} tab={tab} />
      )}
    </>
  );
}
