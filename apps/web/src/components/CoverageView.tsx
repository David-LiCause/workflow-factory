// The Unit tests tab of a client, component or workflow: its latest unit test results on main,
// and a button that runs its tests on GitHub Actions. A workflow's results include the components and
// clients it uses, listed below the totals. The results stay up while a run is going.

import { Link } from "react-router"

import { useCoverage, useTestRun, type CoverageKind, type CoveragePart } from "@/api/coverage"
import { RunButton } from "@/components/RunControls"
import { RunStatus } from "@/components/RunStatus"
import { passedOfTotal, ResultsHead, ResultTable, RunSource, testsPassed } from "@/components/TestResults"
import { ErrorText, Quiet, Status, Tag } from "@/components/ui"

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
      <ResultsHead
        title="Unit tests"
        button={canRun && (
          <RunButton prominent busy={busy} label="Run unit tests" busyLabel="Running unit tests…" onClick={() => testRun.start()} />
        )}
        note={!busy && "Calls no paid services."}
      />
      <RunStatus {...testRun} loading={coverage.isFetching} resultsFrom={latest?.run_at} />
      <ResultTable
        label="Unit test results"
        rows={[
          { label: "Code coverage", value: latest && `${latest.percent.toFixed(1)}%` },
          { label: "Lines covered", value: latest && linesCovered(latest) },
          testsPassed(latest),
        ]}
      />
      {latest ? <RunSource run={latest} /> : <Quiet>Results are saved on each merge to main.</Quiet>}
      {latest && latest.parts.length > 0 && <Parts parts={latest.parts} />}
    </div>
  )
}

function linesCovered({ lines_covered: covered, lines_total: total }: { lines_covered: number; lines_total: number }) {
  return `${covered.toLocaleString()} of ${total.toLocaleString()}`
}

/** What a workflow's totals add up: its own tests, then those of each component and client. */
function Parts({ parts }: { parts: CoveragePart[] }) {
  const cell = "border-b border-rule py-2.5 pr-6 align-top last:pr-0"
  return (
    <>
      <h3 id="parts" className="mt-7 text-detail font-medium">What the totals include</h3>
      <p id="parts-note" className="mt-1 text-detail text-quiet">
        This workflow, and the clients and components it uses.
      </p>
      <div className="mt-1 overflow-x-auto">
        <table aria-labelledby="parts" aria-describedby="parts-note" className="w-full min-w-[640px] border-collapse text-left text-detail tabular-nums">
          <thead>
            <tr>
              {["Name", "Type", "Code coverage", "Lines covered", "Tests passed"].map((h) => (
                <th key={h} scope="col" className={`border-b border-rule py-3 pr-6 align-bottom text-detail font-medium text-quiet last:pr-0 ${h === "Name" || h === "Type" ? "" : "text-right"}`}>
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
                    <Link to={`/${p.kind}s/${p.name}?tab=coverage`} className="text-ink underline decoration-rule-strong hover:decoration-ink">{p.name}</Link>
                  )}
                </td>
                <td className={cell}><Tag kind={p.kind} /></td>
                <td className={`${cell} text-right`}>{p.percent.toFixed(1)}%</td>
                <td className={`${cell} text-right`}>{linesCovered(p)}</td>
                <td className={`${cell} text-right`}>
                  {passedOfTotal(p)}
                  {!!p.tests_failed && <span className="block"><Status status="fail">{p.tests_failed} failed</Status></span>}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  )
}
