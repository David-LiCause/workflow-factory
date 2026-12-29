// Components tab hooks. The catalog contracts are in catalog.ts.

import { useQuery } from "@tanstack/react-query"

import type { CatalogDetail, CatalogSummary } from "@/api/catalog"
import { apiGet } from "@/lib/api"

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
