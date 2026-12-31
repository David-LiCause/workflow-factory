// Workflows: WorkflowIndex is the main page's grid of cards, one per workflow; /workflows/<id> is
// that workflow's page: its description, then its tabs (see RecordTabs).

import { useParams } from "react-router";

import {
  useWorkflow,
  useWorkflows,
  type WorkflowDetail,
} from "@/api/workflows";
import { GitHubLink } from "@/components/GitHubLink";
import { RecordTabs } from "@/components/RecordTabs";
import {
  Breadcrumbs,
  Card,
  CardGrid,
  ErrorText,
  PageHead,
  Quiet,
} from "@/components/ui";
import { IndexSection } from "@/pages/home/IndexSection";

export default function WorkflowsPage() {
  const { workflowId = "" } = useParams();
  return <WorkflowPage workflowId={workflowId} />;
}

export function WorkflowIndex() {
  const workflows = useWorkflows();
  const count = workflows.data?.length;
  return (
    <IndexSection
      id="workflows"
      title="Workflows"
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

function WorkflowPage({ workflowId }: { workflowId: string }) {
  const workflow = useWorkflow(workflowId);
  return (
    <>
      {workflow.error && <ErrorText>{workflow.error.message}</ErrorText>}
      {workflow.isPending && <Quiet>Loading the workflow…</Quiet>}
      {workflow.data && (
        <WorkflowView workflowId={workflowId} workflow={workflow.data} />
      )}
    </>
  );
}

function WorkflowView({
  workflowId,
  workflow,
}: {
  workflowId: string;
  workflow: WorkflowDetail;
}) {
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

      <GitHubLink path={`workflows/${workflow.project}`} />
      <RecordTabs
        kind="workflow"
        name={workflow.project}
        path={`/workflows/${workflowId}`}
        readme={workflow.readme}
        graph={workflow.graph_mermaid}
      />
    </>
  );
}
