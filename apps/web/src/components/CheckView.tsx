// The Integration tests, Evals and Cost metrics tabs: the latest results on main, next to the
// README's targets, and a button that runs the check on GitHub Actions. Runs can cost money, so the
// button asks first.

import { useState } from "react"

import { useCheck, type CheckReport, type CheckRun, type CheckTab, type MetricResult } from "@/api/checks"
import { useTestRun, type CoverageKind } from "@/api/coverage"
import { RunStatus } from "@/components/RunStatus"
import { Button, ErrorText, FactLine, Notice, Quiet, Section, Status, Strip, WarnText } from "@/components/ui"

const TITLES: Record<CheckTab, string> = {
  integration: "Integration tests",
  evals: "Evals",
  cost: "Cost metrics",
}
const BUTTONS: Record<CheckReport["check"], string> = {
  integration_tests: "Run tests",
  evals: "Run evals",
  workflow_run: "Run workflow",
}
const SOURCES: Record<CheckReport["check"], string> = {
  integration_tests: "From the latest integration tests.",
  evals: "From the latest evals.",
  workflow_run: "From the latest full run with the default settings.",
}

export function CheckView({ kind, name, tab }: { kind: CoverageKind; name: string; tab: CheckTab }) {
  const report = useCheck(kind, name, tab)
  const canRun = report.data?.can_run ?? false
  const checkRun = useTestRun(`/checks/${kind}/${name}/${tab}`, ["checks", kind, name], canRun)
  const [asking, setAsking] = useState(false)
  if (report.isPending) return <div className="pt-6"><Quiet>Loading…</Quiet></div>
  if (report.error) return <div className="pt-6"><ErrorText>{report.error.message}</ErrorText></div>

  const { check, latest, metrics, disabled, all_disabled: allDisabled } = report.data
  const reason = report.data.not_applicable ?? (allDisabled ? disabled : null)
  if (reason)
    return (
      <div className="max-w-xl pt-6">
        <Notice title={`${TITLES[tab]}: ${allDisabled ? "disabled for now" : "not applicable"}`}>{reason.charAt(0).toUpperCase() + reason.slice(1)}</Notice>
      </div>
    )
  const busy = checkRun.starting || checkRun.running

  return (
    <div className="max-w-5xl">
      <Section
        id="results"
        title="Latest on main"
        ruled={false}
        aside={canRun && !asking && <Button variant="secondary" disabled={busy} onClick={() => setAsking(true)}>{BUTTONS[check]}</Button>}
      >
        {asking && (
          <div role="group" aria-label="Confirm the run" className="mb-4 flex flex-wrap items-center gap-3 rounded-card border border-rule bg-surface p-4">
            <p className="mr-auto text-detail">
              This calls real services, which can cost money.{" "}
              {latest?.cost_usd != null ? `The last run cost ${dollars(latest.cost_usd)}.` : "No cost has been recorded yet."}
            </p>
            <Button variant="secondary" onClick={() => setAsking(false)}>Cancel</Button>
            <Button autoFocus onClick={() => { setAsking(false); checkRun.start() }}>{BUTTONS[check]}</Button>
          </div>
        )}
        <RunStatus {...checkRun} loading={report.isFetching} resultsFrom={latest?.run_at} />
        {latest ? <RunSummary run={latest} tab={tab} kind={kind} /> : <Quiet>No results yet.</Quiet>}
        {disabled && <p className="mt-4 text-detail text-quiet"><strong className="font-medium text-ink">Disabled for now:</strong> {disabled}</p>}
        {metrics.length > 0 && <MetricsTable metrics={metrics} />}
        {tab === "cost" && latest && <p className="mt-3 text-detail text-quiet">{SOURCES[check]}</p>}
        {latest && <FactLine facts={[latest.branch, latest.commit_sha.slice(0, 7), new Date(latest.run_at).toLocaleString()]} />}
      </Section>
    </div>
  )
}

function RunSummary({ run, tab, kind }: { run: CheckRun; tab: CheckTab; kind: CoverageKind }) {
  const cost = { key: "cost", label: "Run cost", value: run.cost_usd === null ? "–" : dollars(run.cost_usd), detail: run.cost_usd === null ? "not reported" : undefined }
  const time = { key: "time", label: "Run time", value: run.duration_seconds === null ? "–" : seconds(run.duration_seconds) }
  return (
    <>
      {!!run.crashed_cases && (
        <WarnText>{run.crashed_cases} of {run.cases} cases crashed, and are left out of these numbers.</WarnText>
      )}
      {!!run.errors && (
        <WarnText>The run finished with {run.errors} error{run.errors === 1 ? "" : "s"}, so a normal run may cost more.</WarnText>
      )}
      {tab === "integration" ? (
        <Strip
          label="Integration test results"
          kind={kind}
          cells={[
            { key: "tests", label: "Tests run", value: (run.tests_passed ?? 0) + (run.tests_failed ?? 0) },
            { key: "passed", label: "Passed", value: run.tests_passed ? <Status status="pass" tinted>{run.tests_passed}</Status> : (run.tests_passed ?? "–") },
            { key: "failed", label: "Failed", value: run.tests_failed ? <Status status="fail" tinted>{run.tests_failed}</Status> : (run.tests_failed ?? "–") },
            time,
            cost,
          ]}
        />
      ) : (
        <Strip kind={kind} label="Latest run" cells={[...(run.cases === null ? [] : [{ key: "cases", label: "Cases", value: run.cases }]), time, cost]} />
      )}
    </>
  )
}

function MetricsTable({ metrics }: { metrics: MetricResult[] }) {
  const cell = "border-b border-rule py-2.5 pr-6 align-top last:pr-0"
  return (
    <div className="mt-8 overflow-x-auto">
      <table className="w-full min-w-[640px] border-collapse text-left text-detail tabular-nums">
        <thead>
          <tr>
            {["Metric", "What it measures", "Result", "Target"].map((h) => (
              <th key={h} scope="col" className={`border-b border-rule py-3 pr-6 align-bottom text-detail font-medium text-quiet last:pr-0 ${h === "Result" || h === "Target" ? "text-right" : ""}`}>{h}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {metrics.map((m) => (
            <tr key={m.name}>
              <td className={`${cell} font-mono`}>{m.name}</td>
              <td className={`${cell} text-quiet`}>{m.measures}</td>
              <td className={`${cell} text-right whitespace-nowrap`}>
                {m.value === null ? <span className="text-quiet">Not measured</span>
                  : m.missed ? <Status status="fail">{shown(m)} (missed)</Status>
                  : shown(m)}
              </td>
              <td className={`${cell} text-right`}>{m.target_text}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

function shown({ name, value }: MetricResult): string {
  if (value === null) return "–"
  if (name.startsWith("cost_usd")) return dollars(value)
  if (name.startsWith("duration_s")) return seconds(value)
  return `${Number((100 * value).toFixed(1))}%`
}

/** Small costs need more than cents: $0.0042. */
function dollars(value: number): string {
  return `$${value.toFixed(value !== 0 && value < 1 ? 4 : 2)}`
}

function seconds(value: number): string {
  return value < 60 ? `${value.toFixed(1)}\u00a0s` : `${Math.floor(value / 60)}\u00a0min ${Math.round(value % 60)}\u00a0s`
}
