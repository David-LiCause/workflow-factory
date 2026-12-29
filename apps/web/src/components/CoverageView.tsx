// The Unit tests tab of a client, component or workflow: its latest unit test results on main,
// and a button that runs its tests on GitHub Actions. A workflow's results include the components and
// clients it uses, listed below the totals. The results stay up while a run is going.

import { Link } from "react-router"

import { useCoverage, useTestRun, type CoverageKind, type CoveragePart, type CoverageRun } from "@/api/coverage"
import { Button } from "@/components/tremor/Button"
import { RunStatus } from "@/components/RunStatus"
import { ErrorText, FactLine, Quiet, Section, Strip } from "@/components/ui"

export function CoverageView({ kind, name }: { kind: CoverageKind; name: string }) {
  const coverage = useCoverage(kind, name)
  const canRun = coverage.data?.can_run ?? false
  const testRun = useTestRun(`/coverage/${kind}/${name}`, ["coverage", kind, name], canRun)
  if (coverage.isPending) return <div className="pt-6"><Quiet>Loading unit tests…</Quiet></div>
  if (coverage.error) return <div className="pt-6"><ErrorText>{coverage.error.message}</ErrorText></div>

  const { latest } = coverage.data
  const busy = testRun.starting || testRun.running

  return (
    <div className="max-w-5xl">
      <Section
        id="results"
        title="Latest on main"
        ruled={false}
        aside={canRun && <Button variant="secondary" disabled={busy} onClick={() => testRun.start()}>Run tests</Button>}
      >
        <RunStatus {...testRun} loading={coverage.isFetching} resultsFrom={latest?.run_at} />
        {latest ? <Results run={latest} /> : <Quiet>No results yet. They're saved on each merge to main.</Quiet>}
      </Section>
    </div>
  )
}

function Results({ run }: { run: CoverageRun }) {
  const { tests_passed: passed, tests_failed: failed } = run
  const counted = passed !== null && failed !== null
  return (
    <>
      <Strip
        label="Unit test results"
        cells={[
          { key: "percent", label: "Coverage", value: `${run.percent.toFixed(1)}%`, detail: "of its code lines ran" },
          { key: "lines", label: "Lines covered", value: run.lines_covered.toLocaleString(), detail: `of ${run.lines_total.toLocaleString()}` },
          { key: "tests", label: "Tests run", value: counted ? passed + failed : "–", detail: counted ? undefined : "not counted in this run" },
          { key: "passed", label: "Passed", value: passed ?? "–" },
          { key: "failed", label: "Failed", value: failed ? <span className="text-danger">{failed}</span> : (failed ?? "–") },
        ]}
      />
      <FactLine facts={[run.branch, run.commit_sha.slice(0, 7), new Date(run.run_at).toLocaleString()]} />
      {run.parts.length > 0 && <Parts parts={run.parts} />}
    </>
  )
}

/** What a workflow's totals add up: its own tests, then those of each component and client. */
function Parts({ parts }: { parts: CoveragePart[] }) {
  const cell = "border-b border-rule py-2.5 pr-6"
  return (
    <div className="mt-8 overflow-x-auto">
      <table className="w-full border-collapse text-left text-detail tabular-nums">
        <caption className="pb-2 text-left text-sm text-quiet">
          The totals include this workflow and the components and clients it uses.
        </caption>
        <thead>
          <tr>
            {["Name", "Type", "Coverage", "Lines covered", "Passed", "Failed"].map((h) => (
              <th key={h} scope="col" className="border-b border-rule py-3 pr-6 align-bottom text-sm font-semibold text-ink">
                {h}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {parts.map((p) => (
            <tr key={`${p.kind}/${p.name}`}>
              <td className={`${cell} font-mono`}>
                {p.kind === "workflow" ? p.name : (
                  <Link to={`/${p.kind}s/${p.name}?tab=coverage`} className="text-link hover:underline">{p.name}</Link>
                )}
              </td>
              <td className={`${cell} text-quiet`}>{p.kind}</td>
              <td className={cell}>{p.percent.toFixed(1)}%</td>
              <td className={cell}>{p.lines_covered.toLocaleString()} of {p.lines_total.toLocaleString()}</td>
              <td className={cell}>{p.tests_passed ?? "–"}</td>
              <td className={cell}>{p.tests_failed ? <span className="font-semibold text-danger">{p.tests_failed}</span> : (p.tests_failed ?? "–")}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
