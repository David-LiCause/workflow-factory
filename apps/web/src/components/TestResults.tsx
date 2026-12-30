// What the Integration tests and Unit tests tabs share: a plain table with one result per row, tests
// passed as one figure, and where the results come from.

import type { ReactNode } from "react"

import { Quiet, Status } from "@/components/ui"

/** The tab's title and explanation, with its run button and a note about the run at the right. */
export function ResultsHead({ title, intro, button, note }: { title: string; intro?: string; button: ReactNode; note: ReactNode }) {
  return (
    <div className="flex flex-wrap items-start justify-between gap-x-8 gap-y-4 pt-6 pb-4">
      <div className="max-w-[60ch] flex-[1_1_20rem]">
        <h2 className="text-section font-medium">{title}</h2>
        {intro && <p className="mt-1 text-detail text-quiet">{intro}</p>}
      </div>
      {button && (
        <div className="max-w-65">
          {button}
          {note && <p className="mt-1.5 text-detail text-quiet">{note}</p>}
        </div>
      )}
    </div>
  )
}

export interface ResultRow {
  label: string
  value: ReactNode // null before the first run
  detail?: ReactNode // under the value, such as "3 failed"
}

/** One row per result: its name, then the result in large figures. */
export function ResultTable({ label, rows }: { label: string; rows: ResultRow[] }) {
  return (
    <table aria-label={label} className="mt-2 w-full max-w-xl border-collapse text-left text-detail tabular-nums">
      <tbody>
        {rows.map((row) => (
          <tr key={row.label} className="align-baseline">
            <th scope="row" className="border-b border-rule py-3 pr-3 font-medium sm:pr-6">{row.label}</th>
            <td className="border-b border-rule py-3 text-right">
              {row.value === null ? <span className="text-quiet">Not run yet</span> : (
                <span className="block text-xl/6 font-medium">{row.value}</span>
              )}
              {row.detail && <span className="mt-0.5 block">{row.detail}</span>}
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}

interface Counts {
  tests_passed: number | null
  tests_failed: number | null
}

/** "16 of 19"; "Not counted" for runs saved before tests were counted. */
export function passedOfTotal({ tests_passed: passed, tests_failed: failed }: Counts): string {
  if (passed === null || failed === null) return "Not counted"
  return `${passed.toLocaleString()} of ${(passed + failed).toLocaleString()}`
}

export function testsPassed(run: Counts | null): ResultRow {
  const label = "Tests passed"
  if (!run) return { label, value: null }
  const { tests_passed: passed, tests_failed: failed } = run
  return {
    label,
    value: passedOfTotal(run),
    detail: failed ? <Status status="fail">{failed.toLocaleString()} failed</Status>
      : passed && failed === 0 ? <Status status="pass">All passed</Status>
      : undefined,
  }
}

/** Under the table: which tests failed, on GitHub, then the run's branch and date. */
export function RunSource({ run }: { run: Counts & { branch: string; run_at: string; actions_url: string | null } }) {
  const date = new Date(run.run_at).toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" })
  return (
    <>
      {!!run.tests_failed && run.actions_url && (
        <p className="mt-4 text-detail">
          <a href={run.actions_url} target="_blank" rel="noreferrer" className="text-ink underline decoration-rule-strong hover:decoration-ink">
            See which failed on GitHub
          </a>
        </p>
      )}
      <Quiet>Last run on {run.branch}, {date}.</Quiet>
    </>
  )
}
