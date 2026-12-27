// Components tab hooks, and evals contracts that mirror
// apps/api/src/workflow_factory_api/contracts/components.py. The catalog contracts are in catalog.ts.

import { useQuery } from "@tanstack/react-query"

import type { CatalogDetail, CatalogSummary } from "@/api/catalog"
import { apiGet } from "@/lib/api"

export interface EvalResult {
  name: string
  score: number
  passed: boolean
  run_at: string // ISO datetime
}

export interface ComponentEvals {
  component: string
  status: "not_built" | "ok"
  message: string // what's missing, when not built
  results: EvalResult[]
}

export function useComponents() {
  return useQuery({
    queryKey: ["components"],
    queryFn: () => apiGet<CatalogSummary[]>("/components"),
  })
}

export function useComponent(name: string | undefined) {
  return useQuery({
    queryKey: ["components", name],
    queryFn: () => apiGet<CatalogDetail>(`/components/${name}`),
    enabled: !!name,
  })
}

export function useComponentEvals(name: string | undefined) {
  return useQuery({
    queryKey: ["components", name, "evals"],
    queryFn: () => apiGet<ComponentEvals>(`/components/${name}/evals`),
    enabled: !!name,
  })
}
