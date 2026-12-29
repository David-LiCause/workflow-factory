// Test coverage hooks. Mirrors apps/api/src/workflow_factory_api/contracts/coverage.py.

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"
import { useEffect, useRef } from "react"

import { apiGet, apiPost } from "@/lib/api"

export type CoverageKind = "client" | "component" | "workflow"

export interface CoverageResults {
  percent: number
  lines_covered: number
  lines_total: number
  tests_passed: number | null // null for runs saved before tests were counted
  tests_failed: number | null
}

/** The workflow itself, or a client or component it uses. */
export interface CoveragePart extends CoverageResults {
  kind: CoverageKind
  name: string
}

export interface CoverageRun extends CoverageResults {
  parts: CoveragePart[] // workflows only: what the results add up, the workflow first
  branch: string
  commit_sha: string
  run_at: string // ISO datetime
}

export interface CoverageReport {
  kind: CoverageKind
  name: string // folder name
  latest: CoverageRun | null // null until a run has been saved
  can_run: boolean
}

/** A run of the unit test job on GitHub Actions. */
export interface TestRun {
  id: number
  status: "running" | "completed" // "running" includes waiting to start
  url: string
  started_at: string // ISO datetime
}

const POLL_MS = 4000

export function useCoverage(kind: CoverageKind, name: string) {
  return useQuery({
    queryKey: ["coverage", kind, name],
    queryFn: () => apiGet<CoverageReport>(`/coverage/${kind}/${name}`),
  })
}

/** Starts the unit tests on GitHub Actions and follows the run, then reloads the results. */
export function useTestRun(kind: CoverageKind, name: string, enabled: boolean) {
  const queryClient = useQueryClient()
  const runKey = ["test-run", kind, name]
  const run = useQuery({
    queryKey: runKey,
    queryFn: () => apiGet<TestRun | null>(`/coverage/${kind}/${name}/runs/latest`),
    enabled,
    refetchInterval: (query) => (query.state.data?.status === "running" ? POLL_MS : false),
  })
  const start = useMutation({
    mutationFn: () => apiPost<TestRun>(`/coverage/${kind}/${name}/runs`),
    onSuccess: (started) => queryClient.setQueryData(runKey, started),
  })

  const running = run.data?.status === "running"
  const wasRunning = useRef(false)
  useEffect(() => {
    if (wasRunning.current && !running) queryClient.invalidateQueries({ queryKey: ["coverage", kind, name] })
    wasRunning.current = running
  }, [running, queryClient, kind, name])

  return { run: run.data, running, starting: start.isPending, start: start.mutate, error: start.error ?? run.error }
}
