// How a run on GitHub Actions is going: running, refused, or finished without saving results.

import { RiLoader4Line } from "@remixicon/react"

import type { TestRun } from "@/api/coverage"
import { ErrorText, WarnText } from "@/components/ui"

export function RunStatus({
  run,
  running,
  starting,
  error,
  loading,
  resultsFrom,
}: {
  run?: TestRun | null
  running: boolean
  starting: boolean
  error: Error | null
  loading: boolean // the results are being reloaded
  resultsFrom?: string // when the results on the page were made
}) {
  const busy = starting || running
  // The job saves its results before it completes, so a completed run newer than them saved none.
  const savedNothing =
    run?.status === "completed" && !loading && (!resultsFrom || new Date(run.started_at) > new Date(resultsFrom))
  const runLink = run && <a href={run.url} target="_blank" rel="noreferrer" className="text-ink underline decoration-rule-strong hover:decoration-ink">View on GitHub</a>
  return (
    <>
      <div role="status">
        {busy && (
          <p className="flex items-center gap-2 text-detail text-quiet">
            <RiLoader4Line className="size-4 shrink-0 animate-spin text-ink" aria-hidden />
            <span>
              {running ? "Running on GitHub Actions. This page updates when it finishes." : "Starting on GitHub Actions…"}
            </span>
            {running && runLink}
          </p>
        )}
      </div>
      {!busy && error && <ErrorText>{error.message}</ErrorText>}
      {!busy && savedNothing && <WarnText>The last run finished without saving results. {runLink}</WarnText>}
    </>
  )
}
