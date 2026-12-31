// The Integration tests tab: what the tests are, how many passed on main and what running them cost,
// then what they check, from the README. Runs can cost money, so the button asks first.

import { useCheck, type CheckRun } from "@/api/checks"
import type { CoverageKind } from "@/api/coverage"
import { inlineMarkdown } from "@/components/Markdown"
import { costWarning, useRunControls } from "@/components/RunControls"
import { ResultsHead, ResultTable, RunSource, testsPassed } from "@/components/TestResults"
import { ErrorText, Notice, Quiet } from "@/components/ui"
import { dollars } from "@/lib/format"
import { isFree, readmeIntegrationTests } from "@/lib/readme"

export function IntegrationView({ kind, name, readme }: { kind: CoverageKind; name: string; readme: string }) {
  const report = useCheck(kind, name, "integration")
  const latest = report.data?.latest ?? null
  const cost = latest?.cost_usd ?? null
  const run = useRunControls({
    kind,
    name,
    tab: "integration",
    label: "Run integration tests",
    busyLabel: "Running integration tests…",
    confirm: latest && cost === null ? "This calls real services. The last run reported no cost." : costWarning(cost),
    canRun: report.data?.can_run ?? false,
    loading: report.isFetching,
    resultsFrom: latest?.run_at,
    prominent: true,
  })
  if (report.isPending) return <div className="pt-6"><Quiet>Loading integration tests…</Quiet></div>
  if (report.error) return <div className="pt-6"><ErrorText>{report.error.message}</ErrorText></div>

  const { disabled, all_disabled: allDisabled } = report.data
  const { intro, checks } = readmeIntegrationTests(readme)
  const reason = disabled && disabled.charAt(0).toUpperCase() + disabled.slice(1)

  return (
    <div className="max-w-5xl">
      <ResultsHead
        title="Integration tests"
        intro={`Integration tests check that this ${kind} works with the real services it uses.`}
        button={run.button}
        note={!run.busy && costNote(latest)}
      />
      {run.panel}
      {allDisabled ? (
        <div className="max-w-xl"><Notice title="Disabled for now">{reason}</Notice></div>
      ) : (
        <>
          {disabled && <p className="text-detail text-quiet"><strong className="font-medium text-ink">Disabled for now:</strong> {disabled}</p>}
          <ResultTable
            label="Integration test results"
            rows={[
              testsPassed(latest),
              {
                label: "Cost of running these tests",
                value: !latest ? null : cost !== null ? dollars(cost) : isFree(readme) ? "Free" : "None reported",
              },
            ]}
          />
          {latest && <RunSource run={latest} />}
        </>
      )}
      {checks.length > 0 && (
        <>
          <h3 className="mt-7 text-detail font-medium">What these tests check</h3>
          {intro && <p className="mt-1 max-w-[72ch] text-detail text-quiet">{inlineMarkdown(intro)}</p>}
          <ul className="mt-2 max-w-[72ch] list-disc space-y-2 pl-5 text-detail">
            {checks.map((check) => (
              <li key={check.name || check.text}>
                {check.name && <strong className="font-medium">{check.name}:</strong>}{" "}
                <span className="text-quiet">{inlineMarkdown(check.text)}</span>
              </li>
            ))}
          </ul>
        </>
      )}
    </div>
  )
}

/** What a run costs, under the button. */
function costNote(latest: CheckRun | null): string {
  if (!latest) return "Calls real services, which can cost money."
  if (latest.cost_usd === null) return "Calls real services. The last run reported no cost."
  return `Calls real services. The last run cost ${dollars(latest.cost_usd)}.`
}
