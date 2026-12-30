// The run button of a check tab. Runs can cost money, so the button asks first, then follows the run
// on GitHub Actions. The tab places the two parts: `button`, and `panel` (the question, then how the
// run is going).

import { RiPlayFill } from "@remixicon/react"
import { useState, type ReactNode } from "react"

import type { CheckTab } from "@/api/checks"
import { useTestRun, type CoverageKind } from "@/api/coverage"
import { RunStatus } from "@/components/RunStatus"
import { Button } from "@/components/ui"
import { dollars } from "@/lib/format"

const PROMINENT = "min-h-11 px-5 text-name"

/** A run button alone, for runs that don't ask first. */
export function RunButton({
  label,
  busyLabel = label,
  busy,
  prominent = false,
  autoFocus,
  onClick,
}: {
  label: string // e.g. "Run evals"
  busyLabel?: string // while it runs, e.g. "Running evals…"
  busy: boolean
  prominent?: boolean // large and black, for the tab's main action
  autoFocus?: boolean
  onClick: () => void
}) {
  return (
    <Button variant={prominent ? "primary" : "secondary"} className={prominent ? PROMINENT : undefined} disabled={busy} autoFocus={autoFocus} onClick={onClick}>
      {prominent && !busy && <RiPlayFill className="mr-2 -ml-1 size-4 shrink-0" aria-hidden />}
      {busy ? busyLabel : label}
    </Button>
  )
}

export function useRunControls({
  kind,
  name,
  tab,
  label,
  busyLabel = label,
  confirm,
  canRun,
  loading,
  resultsFrom,
  prominent = false,
}: {
  kind: CoverageKind
  name: string // folder name
  tab: CheckTab // which check the button runs
  label: string // e.g. "Run evals"
  busyLabel?: string // the button while it runs, e.g. "Running evals…"
  confirm: ReactNode // what the reader is asked to confirm; see `costWarning`
  canRun: boolean
  loading: boolean // the results are being reloaded
  resultsFrom?: string // when the results on the page were made
  prominent?: boolean // a large black button, for the tab's main action
}): { button: ReactNode; panel: ReactNode; busy: boolean } {
  const checkRun = useTestRun(`/checks/${kind}/${name}/${tab}`, ["checks", kind, name], canRun)
  const [asking, setAsking] = useState(false)
  const [cancelled, setCancelled] = useState(false)
  const busy = checkRun.starting || checkRun.running

  return {
    busy,
    button: canRun && !asking && (
      // After Cancel, focus comes back here.
      <RunButton prominent={prominent} busy={busy} label={label} busyLabel={busyLabel} autoFocus={cancelled} onClick={() => setAsking(true)} />
    ),
    panel: (
      <>
        {asking && (
          <div role="group" aria-label="Confirm the run" className="mb-4 flex flex-wrap items-center gap-3 rounded-card border border-rule bg-surface p-4">
            <p className="mr-auto text-detail">{confirm}</p>
            <Button variant="secondary" className={prominent ? "min-h-11" : undefined} onClick={() => { setAsking(false); setCancelled(true) }}>Cancel</Button>
            <Button autoFocus className={prominent ? PROMINENT : undefined} onClick={() => { setAsking(false); setCancelled(false); checkRun.start() }}>{label}</Button>
          </div>
        )}
        <RunStatus {...checkRun} loading={loading} resultsFrom={resultsFrom} />
      </>
    ),
  }
}

/** The usual question before a run. */
export function costWarning(lastCost: number | null | undefined): string {
  return `This calls real services, which can cost money. ${lastCost != null ? `The last run cost ${dollars(lastCost)}.` : "No cost has been recorded yet."}`
}
