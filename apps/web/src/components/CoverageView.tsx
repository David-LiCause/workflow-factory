// The Test coverage tab of a client, component or workflow: its unit test results on main and,
// in a local app, from your last run, with a button to run its tests.

import { useCoverage, useRunTests, type CoverageKind, type CoverageRun } from "@/api/coverage"
import { Button } from "@/components/tremor/Button"
import { ErrorText, FactLine, Quiet, Section, Strip } from "@/components/ui"

export function CoverageView({ kind, name }: { kind: CoverageKind; name: string }) {
  const coverage = useCoverage(kind, name)
  const run = useRunTests(kind, name)
  if (coverage.isPending) return <div className="pt-6"><Quiet>Loading test coverage…</Quiet></div>
  if (coverage.error) return <div className="pt-6"><ErrorText>{coverage.error.message}</ErrorText></div>

  const { main, main_error, local, can_run } = coverage.data
  return (
    <div className="max-w-5xl">
      {can_run && (
        <Section
          id="last-run"
          title="Your last run"
          ruled={false}
          aside={
            <Button variant="secondary" isLoading={run.isPending} loadingText="Running tests…" onClick={() => run.mutate()}>
              Run tests
            </Button>
          }
        >
          {run.error && <ErrorText>{run.error.message}</ErrorText>}
          {local ? (
            <Results run={local} />
          ) : (
            <Quiet>Not run on this machine yet. Run tests runs only this {kind}'s own unit tests.</Quiet>
          )}
          {!!local?.tests_failed && (
            <Quiet>
              To see what failed, run <code className="font-mono">make coverage name={kind}s/{name}</code>
            </Quiet>
          )}
        </Section>
      )}
      <Section id="main" title="Latest on main" ruled={false}>
        {main ? <Results run={main} /> : <Quiet>{main_error ?? "No results yet. They're saved on each merge to main."}</Quiet>}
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
