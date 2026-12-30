// The Cost metrics tab: what 1, 10 and 100 of something cost, from the latest results on main, next
// to the README's target. Only the cost of 1 is measured; the others multiply it. The cost of the
// whole test run is a different number, so it appears only beside the run button.

import type { ReactNode } from "react"

import { useCheck, type CheckReport, type CheckRun, type MetricResult } from "@/api/checks"
import type { CoverageKind } from "@/api/coverage"
import { inlineMarkdown } from "@/components/Markdown"
import { useRunControls } from "@/components/RunControls"
import { ErrorText, Notice, Quiet, Status, WarnText } from "@/components/ui"
import { dollars, seconds } from "@/lib/format"
import { sectionIntro } from "@/lib/readme"
import { cx } from "@/lib/utils"

const VOLUMES = [1, 10, 100]

const BUTTONS: Record<CheckReport["check"], [label: string, busy: string]> = {
  integration_tests: ["Run tests", "Running tests…"],
  evals: ["Run evals", "Running evals…"],
  workflow_run: ["Run workflow", "Running workflow…"],
}
const SOURCES: Record<CheckReport["check"], string> = {
  integration_tests: "the integration tests",
  evals: "the evals",
  workflow_run: "a full run",
}

export function CostView({ kind, name, readme }: { kind: CoverageKind; name: string; readme: string }) {
  const report = useCheck(kind, name, "cost")
  const { data } = report
  const [label, busyLabel] = data ? BUTTONS[data.check] : ["", ""]
  const what = data ? whatRuns(data) : ""
  const last = data?.latest ? lastRun(data.latest) : ""
  const canRun = data?.can_run ?? false
  const run = useRunControls({
    kind,
    name,
    tab: "cost",
    label,
    busyLabel,
    confirm: `This ${what}, which can cost money. ${last || "No cost has been recorded yet."}`,
    canRun,
    loading: report.isFetching,
    resultsFrom: data?.latest?.run_at,
    prominent: true,
  })
  if (report.isPending) return <div className="pt-6"><Quiet>Loading…</Quiet></div>
  if (report.error) return <div className="pt-6"><ErrorText>{report.error.message}</ErrorText></div>

  const { check, latest, metrics, disabled, all_disabled: allDisabled } = report.data
  if (allDisabled && disabled)
    return (
      <div className="max-w-xl pt-6">
        <Notice title="Cost metrics: disabled for now">{capitalized(disabled)}</Notice>
      </div>
    )
  const intro = sectionIntro(readme, "Cost metrics")
  const measured = metrics.some((m) => m.value !== null)

  return (
    <section aria-labelledby="cost-title" className="max-w-5xl pt-6">
      <div className="mb-6 flex flex-wrap items-start justify-between gap-x-8 gap-y-4">
        <div className="max-w-[60ch] flex-[1_1_20rem]">
          <h2 id="cost-title" className="text-section font-medium">What it costs</h2>
          {intro && <p className="mt-1 text-detail text-quiet">{inlineMarkdown(intro)}</p>}
        </div>
        {(run.button || (!canRun && last)) && (
          <div className="max-w-65">
            {run.button}
            {/* While it runs, the line below says so instead. */}
            {!run.busy && (
              <p className="mt-1.5 text-detail text-quiet">
                {canRun ? `${capitalized(what)}${last ? `. ${last}` : ", which can cost money."}` : last}
              </p>
            )}
          </div>
        )}
      </div>
      {run.panel}
      {metrics.length > 0 && <VolumeTable metrics={metrics} />}
      {latest && <Warnings run={latest} />}
      {disabled && <p className="mt-4 text-detail text-quiet"><strong className="font-medium text-ink">Disabled for now:</strong> {disabled}</p>}
      <p className="mt-3 text-detail text-quiet">
        {measured && latest
          ? `The cost of 1 was measured on ${day(latest.run_at)} from ${SOURCES[check]} on ${latest.branch}. Estimates multiply it by 10 and 100.`
          : "Not measured yet."}
      </p>
    </section>
  )
}

function Warnings({ run }: { run: CheckRun }) {
  const tests = (run.tests_passed ?? 0) + (run.tests_failed ?? 0)
  return (
    <>
      {!!run.tests_failed && (
        <WarnText>{run.tests_failed} of the {tests} tests failed in this run, so these costs may be off.</WarnText>
      )}
      {!!run.crashed_cases && (
        <WarnText>{run.crashed_cases} of {run.cases} cases crashed, and are left out of these costs.</WarnText>
      )}
      {!!run.errors && (
        <WarnText>This run finished with {run.errors} error{run.errors === 1 ? "" : "s"}, so a normal run may cost more.</WarnText>
      )}
    </>
  )
}

// On phones each row becomes a small list, with the column's name beside each value. The roles keep
// it a table for screen readers there.
const rowClass = "max-sm:block max-sm:border-b max-sm:border-rule max-sm:py-3"
const cellClass =
  "py-3.5 pr-6 align-top font-normal last:pr-0 sm:border-b sm:border-rule max-sm:grid max-sm:grid-cols-[8.5rem_1fr] max-sm:gap-2 max-sm:py-1 max-sm:pr-0"

function VolumeTable({ metrics }: { metrics: MetricResult[] }) {
  const head = "border-b border-rule py-2.5 pr-6 align-bottom font-medium text-quiet last:pr-0"
  return (
    <table role="table" aria-labelledby="cost-title" className="w-full border-collapse text-left text-detail tabular-nums max-sm:block">
      <thead role="rowgroup" className="max-sm:sr-only">
        <tr role="row">
          <th role="columnheader" scope="col" className={head}>Cost of</th>
          {VOLUMES.map((n) => <th role="columnheader" key={n} scope="col" className={cx(head, "text-right")}>{volumeLabel(n)}</th>)}
          <th role="columnheader" scope="col" className={cx(head, "text-right")}>Target for 1</th>
        </tr>
      </thead>
      <tbody role="rowgroup" className="max-sm:block">
        {metrics.map((m) => (
          <tr role="row" key={m.name} className={rowClass}>
            <th role="rowheader" scope="row" className={cellClass}>
              <PhoneLabel>Cost of</PhoneLabel>
              <span className="font-medium">{units(m)}</span>
            </th>
            {VOLUMES.map((n) => (
              <td role="cell" key={n} className={cx(cellClass, "sm:text-right")}>
                <PhoneLabel>{volumeLabel(n)}</PhoneLabel>
                {m.value === null
                  ? <span className="text-quiet"><span aria-hidden>–</span><span className="sr-only">Not measured yet</span></span>
                  : <span className={n === 1 ? "text-[20px]/6 font-medium" : undefined}>{m.value === 0 ? "Free" : dollars(m.value * n)}</span>}
              </td>
            ))}
            <td role="cell" className={cx(cellClass, "sm:text-right")}>
              <PhoneLabel>Target for 1</PhoneLabel>
              <Target metric={m} />
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}

function PhoneLabel({ children }: { children: ReactNode }) {
  return <span aria-hidden className="text-quiet sm:hidden">{children}</span>
}

function Target({ metric: { target_text: text, value, missed } }: { metric: MetricResult }) {
  if (!/^\$?\d/.test(text)) return <span className="text-quiet">{/^none/i.test(text) ? "No target" : "No target yet"}</span>
  return (
    <span className="flex flex-col gap-0.5 sm:items-end">
      Up to {text.startsWith("$") ? text : `$${text}`}
      {value !== null && <Status status={missed ? "fail" : "pass"}>{missed ? "Target missed" : "Target met"}</Status>}
    </span>
  )
}

function volumeLabel(n: number): string {
  return n === 1 ? "1" : `${n} (estimate)`
}

/** What a cost is for, from the README's "Cost per question, in USD": "question". */
function unit({ measures }: MetricResult): string | undefined {
  return /\bper ([a-z][a-z -]*?)(?= with\b|[,.(]|$)/i.exec(measures)?.[1].trim()
}

function units(metric: MetricResult): string {
  const one = unit(metric)
  return one ? `${capitalized(one)}s` : metric.measures
}

/** What the button starts, such as "runs all 10 questions". */
function whatRuns({ check, latest, metrics }: CheckReport): string {
  if (check === "workflow_run") return "runs the whole workflow once"
  if (check === "integration_tests") return "runs the integration tests"
  const one = metrics[0] && unit(metrics[0])
  return latest?.cases && one ? `runs all ${latest.cases} ${one}s` : "runs the evals"
}

/** The last run as a whole, not the cost of one question or page. */
function lastRun({ cost_usd: cost, duration_seconds: time }: CheckRun): string {
  const facts = [cost !== null && `cost ${dollars(cost)}`, time !== null && `took ${seconds(time)}`].filter(Boolean)
  return facts.length ? `The last run ${facts.join(" and ")}.` : ""
}

function day(date: string): string {
  return new Date(date).toLocaleDateString("en-US", { dateStyle: "medium" })
}

function capitalized(text: string): string {
  return text.charAt(0).toUpperCase() + text.slice(1)
}
