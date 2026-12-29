// Test coverage hook. Mirrors apps/api/src/workflow_factory_api/contracts/coverage.py.

import { useQuery } from "@tanstack/react-query"

import { apiGet } from "@/lib/api"

export type CoverageKind = "client" | "component" | "workflow"

export interface CoverageRun {
  percent: number
  lines_covered: number
  lines_total: number
  branch: string
  commit_sha: string
  run_at: string // ISO datetime
}

export interface CoverageReport {
  kind: CoverageKind
  name: string // folder name
  latest: CoverageRun | null // null until a run has been saved
}

export function useCoverage(kind: CoverageKind, name: string) {
  return useQuery({
    queryKey: ["coverage", kind, name],
    queryFn: () => apiGet<CoverageReport>(`/coverage/${kind}/${name}`),
  })
}
