// The Test coverage tab of a client, component or workflow: its latest unit test results on main,
// and a button that runs its tests on GitHub Actions. The results stay up while a run is going.

import { RiLoader4Line } from "@remixicon/react"

import { useCoverage, useTestRun, type CoverageKind, type CoverageRun } from "@/api/coverage"
import { Button } from "@/components/tremor/Button"
import { ErrorText, FactLine, Quiet, Section, Strip, WarnText } from "@/components/ui"

export function CoverageView({ kind, name }: { kind: CoverageKind; name: string }) {
  const coverage = useCoverage(kind, name)
  const canRun = coverage.data?.can_run ?? false
  const { run, running, starting, start, error } = useTestRun(kind, name, canRun)
  if (coverage.isPending) return <div className="pt-6"><Quiet>Loading test coverage…</Quiet></div>
  if (coverage.error) return <div className="pt-6"><ErrorText>{coverage.error.message}</ErrorText></div>

  const { latest } = coverage.data
  const busy = starting || running
  // The job saves its results before it completes, so a completed run newer than them saved none.
  const savedNothing =
    run?.status === "completed" && !coverage.isFetching && (!latest || new Date(run.started_at) > new Date(latest.run_at))
  const runLink = run && <a href={run.url} target="_blank" rel="noreferrer" className="text-link hover:underline">View on GitHub</a>

  return (
    <div className="max-w-5xl">
      <Section
        id="results"
        title="Latest on main"
        ruled={false}
        aside={canRun && <Button variant="secondary" disabled={busy} onClick={() => start()}>Run tests</Button>}
      >
        <div role="status">
          {busy && (
            <p className="flex items-center gap-2 text-detail text-quiet">
              <RiLoader4Line className="size-4 shrink-0 animate-spin text-link" aria-hidden />
              <span>
                {running ? "Tests are running on GitHub Actions. This page updates when they finish." : "Starting the tests on GitHub Actions…"}
              </span>
              {running && runLink}
            </p>
          )}
        </div>
        {!busy && error && <ErrorText>{error.message}</ErrorText>}
        {!busy && savedNothing && <WarnText>The last run finished without saving results. {runLink}</WarnText>}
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
    </>
  )
}
