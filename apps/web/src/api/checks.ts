// Integration tests, evals and cost hooks. Mirrors
// apps/api/src/workflow_factory_api/contracts/checks.py.

import { useQuery } from "@tanstack/react-query"

import type { CoverageKind } from "@/api/coverage"
import { apiGet } from "@/lib/api"

export type CheckTab = "integration" | "evals" | "cost"

export interface CheckRun {
  status: "passed" | "failed"
  tests_passed: number | null // integration tests only
  tests_failed: number | null
  cases: number | null // evals only
  crashed_cases: number | null
  errors: number | null // full workflow runs only: problems it recorded but got past
  duration_seconds: number | null
  cost_usd: number | null // of the whole run; null if it reported none
  branch: string
  commit_sha: string
  actions_url: string | null // the run on GitHub Actions; null if it ran elsewhere
  run_at: string // ISO datetime
}

export interface MetricResult {
  name: string
  measures: string
  target_text: string // as written in the README, e.g. "90%" or "TBD"
  value: number | null // null if the latest run didn't measure it; scores are 0 to 1
  missed: boolean
}

export interface CheckReport {
  check: "integration_tests" | "evals" | "workflow_run" // what the tab's button runs
  not_applicable: string | null // the README's reason, if this doesn't apply
  disabled: string | null // what the README says is disabled for now, and why
  all_disabled: boolean // nothing on this tab runs
  metrics: MetricResult[]
  latest: CheckRun | null
  can_run: boolean
}

export function useCheck(kind: CoverageKind, name: string, tab: CheckTab) {
  return useQuery({
    queryKey: ["checks", kind, name, tab],
    queryFn: () => apiGet<CheckReport>(`/checks/${kind}/${name}/${tab}`),
  })
}
