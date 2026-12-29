// Test coverage hooks. Mirrors apps/api/src/workflow_factory_api/contracts/coverage.py.

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"

import { apiGet, apiPost } from "@/lib/api"

export type CoverageKind = "client" | "component" | "workflow"

export interface CoverageRun {
  percent: number
  lines_covered: number
  lines_total: number
  tests_passed: number | null // null for runs saved before tests were counted
  tests_failed: number | null
  branch: string
  commit_sha: string
  run_at: string // ISO datetime
}

export interface CoverageReport {
  kind: CoverageKind
  name: string // folder name
  main: CoverageRun | null
  main_error: string | null // why main's results can't be read, if they can't
  local: CoverageRun | null
  can_run: boolean // only in a local app
}

export function useCoverage(kind: CoverageKind, name: string) {
  return useQuery({
    queryKey: ["coverage", kind, name],
    queryFn: () => apiGet<CoverageReport>(`/coverage/${kind}/${name}`),
  })
}

/** Runs the unit tests of one client, component or workflow on this machine. */
export function useRunTests(kind: CoverageKind, name: string) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: () => apiPost<CoverageReport>(`/coverage/${kind}/${name}/runs`),
    onSuccess: (report) => queryClient.setQueryData(["coverage", kind, name], report),
  })
}
