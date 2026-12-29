// The Test coverage tab of a client, component or workflow: its latest saved unit test run.

import { useCoverage, type CoverageKind } from "@/api/coverage"
import { ErrorText, FactLine, Notice, Quiet, Strip } from "@/components/ui"

export function CoverageView({ kind, name }: { kind: CoverageKind; name: string }) {
  const coverage = useCoverage(kind, name)
  if (coverage.isPending) return <div className="pt-6"><Quiet>Loading test coverage…</Quiet></div>
  if (coverage.error) return <div className="pt-6"><ErrorText>{coverage.error.message}</ErrorText></div>

  const run = coverage.data.latest
  if (!run)
    return (
      <div className="max-w-xl pt-6">
        <Notice title="No test coverage yet">
          It shows here after the next merge to main, or after you run make coverage if the app reads local data.
        </Notice>
      </div>
    )
  return (
    <div className="max-w-xl pt-6">
      <Strip
        label="Test coverage"
        cells={[
          { key: "percent", label: "Coverage", value: `${run.percent.toFixed(1)}%`, detail: "of lines run by the unit tests" },
          { key: "lines", label: "Lines covered", value: run.lines_covered.toLocaleString(), detail: `of ${run.lines_total.toLocaleString()}` },
        ]}
      />
      <FactLine facts={[run.branch, run.commit_sha.slice(0, 7), new Date(run.run_at).toLocaleString()]} />
    </div>
  )
}
