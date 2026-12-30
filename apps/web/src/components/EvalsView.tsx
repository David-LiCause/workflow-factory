// The Evals tab, the same for every workflow and component: what the evals test, a Run evals button,
// then the README's table of metrics and targets with the latest result on main beside each target.

import { RiCheckLine, RiCloseLine } from "@remixicon/react"

import { useCheck, type CheckRun, type MetricResult } from "@/api/checks"
import type { CoverageKind } from "@/api/coverage"
import { inlineMarkdown } from "@/components/Markdown"
import { costWarning, useRunControls } from "@/components/RunControls"
import { ErrorText, Notice, Quiet, WarnText } from "@/components/ui"
import { dollars, seconds } from "@/lib/format"
import { sectionIntro } from "@/lib/readme"
import { cx } from "@/lib/utils"

export function EvalsView({ kind, name, readme }: { kind: CoverageKind; name: string; readme: string }) {
  const report = useCheck(kind, name, "evals")
  const latest = report.data?.latest
  const run = useRunControls({
    kind,
    name,
    tab: "evals",
    label: "Run evals",
    busyLabel: "Running evals…",
    confirm: costWarning(latest?.cost_usd),
    canRun: report.data?.can_run ?? false,
    loading: report.isFetching,
    resultsFrom: latest?.run_at,
    prominent: true,
  })
  if (report.isPending) return <div className="pt-6"><Quiet>Loading…</Quiet></div>
  if (report.error) return <div className="pt-6"><ErrorText>{report.error.message}</ErrorText></div>

  const { metrics, disabled, all_disabled: allDisabled } = report.data
  if (allDisabled && disabled)
    return (
      <div className="max-w-xl pt-6">
        <Notice title="Evals: disabled for now">{disabled.charAt(0).toUpperCase() + disabled.slice(1)}</Notice>
      </div>
    )
  const intro = sectionIntro(readme, "Evals")

  return (
    <section aria-labelledby="evals-title" className="max-w-5xl pt-6">
      <div className="mb-4 flex flex-wrap items-start justify-between gap-x-10 gap-y-4">
        <div className="max-w-[68ch] flex-[1_1_24rem] text-detail text-pretty">
          <h2 id="evals-title" className="text-section font-medium">What the evals test</h2>
          <p className="mt-1">Evals run this {kind} on examples with known answers and score what it gets right.</p>
          {intro && <p className="mt-2">{inlineMarkdown(intro)}</p>}
        </div>
        {run.button && <div className="max-sm:w-full max-sm:[&>button]:w-full">{run.button}</div>}
      </div>
      {run.panel}
      {run.busy && latest && <p className="mt-1 text-detail text-quiet">The results below are from the previous run.</p>}
      {!!latest?.crashed_cases && (
        <WarnText>{latest.crashed_cases} of {latest.cases} cases crashed, and are left out of these numbers.</WarnText>
      )}
      {disabled && <p className="py-3 text-detail text-quiet"><strong className="font-medium text-ink">Disabled for now:</strong> {disabled}</p>}
      {metrics.length > 0 && <ResultsTable metrics={metrics} neverRun={!latest} />}
      <p className="mt-4 text-detail text-quiet">{latest ? lastRun(latest) : "No results yet."}</p>
    </section>
  )
}

/** On phones each row stacks: the name and result side by side, then what it measures and the target.
 *  The roles keep it a table for screen readers there. */
function ResultsTable({ metrics, neverRun }: { metrics: MetricResult[]; neverRun: boolean }) {
  const cell = "sm:border-b sm:border-rule sm:py-4 sm:pr-6 sm:align-top sm:last:pr-0"
  return (
    <table role="table" aria-label="Eval results" className="mt-3 w-full border-collapse text-left text-detail tabular-nums max-sm:block">
      <thead role="rowgroup" className="max-sm:sr-only">
        <tr role="row">
          {["Metric", "What it measures", "Target", "Result"].map((h) => (
            <th key={h} role="columnheader" scope="col" className="border-b border-rule py-2.5 pr-6 font-medium text-quiet last:pr-0">{h}</th>
          ))}
        </tr>
      </thead>
      <tbody role="rowgroup" className="max-sm:block">
        {metrics.map((m) => (
          <tr key={m.name} role="row" className="max-sm:grid max-sm:grid-cols-[minmax(0,1fr)_auto] max-sm:gap-x-4 max-sm:gap-y-1 max-sm:border-b max-sm:border-rule max-sm:py-4">
            <th role="rowheader" scope="row" className={cx(cell, "font-medium sm:w-[21%]")}>{metricName(m.name)}</th>
            <td role="cell" className={cx(cell, "max-sm:col-start-1")}>{inlineMarkdown(m.measures)}</td>
            <td role="cell" className={cx(cell, "max-sm:col-start-1 sm:w-[12%]")}>
              <span className="sm:hidden">Target: </span>
              {hasTarget(m) ? m.target_text : "Not set"}
            </td>
            <td role="cell" className={cx(cell, "max-sm:col-start-2 max-sm:row-span-3 max-sm:row-start-1 max-sm:text-right sm:w-[19%]")}>
              <span className="block text-[20px]/6 font-medium">{shown(m)}</span>
              <Outcome metric={m} neverRun={neverRun} />
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}

function Outcome({ metric, neverRun }: { metric: MetricResult; neverRun: boolean }) {
  const line = "mt-0.5 inline-flex items-center gap-1 whitespace-nowrap"
  if (metric.value === null) return <span className={cx(line, "text-quiet")}>{neverRun ? "Not run yet" : "Not measured"}</span>
  if (!hasTarget(metric)) return <span className={cx(line, "text-quiet")}>No target yet</span>
  const Icon = metric.missed ? RiCloseLine : RiCheckLine
  return (
    <span className={cx(line, "font-medium", metric.missed ? "text-fail" : "text-pass")}>
      <Icon className="size-4 shrink-0" aria-hidden />
      {metric.missed ? "Missed target" : "Met target"}
    </span>
  )
}

/** A README target without a number, such as "TBD", isn't one yet. */
function hasTarget({ target_text }: MetricResult): boolean {
  return /\d/.test(target_text)
}

/** The README's metric name in words: `HealthAICorrect` is "Health AI correct", `duration_s` is "Time". */
function metricName(name: string): string {
  if (name === "duration_s") return "Time"
  return name
    .replace(/([a-z])([A-Z])/g, "$1 $2")
    .replace(/([A-Z])([A-Z][a-z])/g, "$1 $2")
    .split(/[ _]/)
    .map((word, i) => (i > 0 && !/^[A-Z]{2,}$/.test(word) ? word.toLowerCase() : word))
    .join(" ")
}

function shown({ name, value }: MetricResult): string {
  if (value === null) return "–"
  if (name.startsWith("cost_usd")) return dollars(value)
  if (name.startsWith("duration_s")) return seconds(value)
  return `${Number((100 * value).toFixed(1))}%`
}

function lastRun(run: CheckRun): string {
  const date = new Date(run.run_at).toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" })
  const facts = [
    run.duration_seconds !== null && `took ${seconds(run.duration_seconds)}`,
    run.cost_usd !== null && `cost ${dollars(run.cost_usd)}`,
  ].filter(Boolean).join(" and ")
  return `Last run ${date} on ${run.branch}.${facts && ` ${facts.charAt(0).toUpperCase()}${facts.slice(1)}.`}`
}
