// Workflows tab: /workflows is a grid of cards, one per workflow; /workflows/<id> is that
// workflow's page, with Docs (the default), Evals, Cost metrics and Test coverage tabs. The tab is
// in the URL (?tab=evals, ?tab=cost, ?tab=coverage), so links to any of them can be shared.

import { useParams, useSearchParams } from "react-router";

import {
  useWorkflow,
  useWorkflows,
  type WorkflowDetail,
} from "@/api/workflows";
import { Markdown } from "@/components/Markdown";
import {
  Breadcrumbs,
  Callout,
  Card,
  CardGrid,
  ErrorText,
  Notice,
  PageHead,
  Quiet,
  Tabs,
} from "@/components/ui";

type Tab = "docs" | "evals" | "cost" | "coverage";

const TABS: { key: Tab; label: string }[] = [
  { key: "docs", label: "Docs" },
  { key: "evals", label: "Evals" },
  { key: "cost", label: "Cost metrics" },
  { key: "coverage", label: "Test coverage" },
];

// Tabs with no data behind them yet.
const PLACEHOLDERS: Record<
  Exclude<Tab, "docs">,
  { title: string; missing: string }
> = {
  evals: {
    title: "Evals aren't built yet",
    missing: "This workflow's eval results will show here.",
  },
  cost: {
    title: "Cost metrics aren't built yet",
    missing: "What this workflow's runs cost will show here.",
  },
  coverage: {
    title: "Test coverage isn't built yet",
    missing: "How much of this workflow's code its tests cover will show here.",
  },
};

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
  const { workflowId } = useParams();
  const [searchParams] = useSearchParams();
  const param = searchParams.get("tab");
  const tab = TABS.find((t) => t.key === param)?.key ?? "docs";
  return workflowId ? (
    <WorkflowPage workflowId={workflowId} tab={tab} />
  ) : (
    <WorkflowIndex />
  );
}

function WorkflowIndex() {
  const workflows = useWorkflows();
  const count = workflows.data?.length;
  return (
    <>
      <PageHead
        title="Workflows"
        count={
          count !== undefined && `${count} workflow${count === 1 ? "" : "s"}`
        }
      />
      <p className="mt-4 max-w-[65ch] text-sm/6 text-quiet">
        Each one is a LangGraph graph under{" "}
        <code className="font-mono text-[0.9em]">workflows/</code>. Open one for
        its docs, evals, cost metrics and test coverage.
      </p>
      {workflows.isPending && <Quiet>Loading workflows…</Quiet>}
      {workflows.error && <ErrorText>{workflows.error.message}</ErrorText>}
      {workflows.data && (
        <CardGrid label="Workflows">
          {workflows.data.map((w) => (
            <Card
              key={w.id}
              to={`/workflows/${w.id}`}
              name={w.name}
              description={w.description}
            />
          ))}
        </CardGrid>
      )}
      <div className="mt-10 max-w-md">
        <Callout title="Runs aren't recorded yet">
          Run a workflow from the command line or LangGraph Studio (
          <code className="font-mono text-[13px]">make studio</code>). Its
          results show up here.
        </Callout>
      </div>
    </>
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
      <p className="mt-4 max-w-[65ch] text-sm/6 text-quiet">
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

      {tab !== "docs" && (
        <div className="max-w-xl pt-6">
          <Notice title={PLACEHOLDERS[tab].title}>
            {PLACEHOLDERS[tab].missing}
          </Notice>
        </div>
      )}
    </>
  );
}
