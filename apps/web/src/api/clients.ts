// Clients tab hooks. The contracts are the shared ones in catalog.ts.

import { useQuery } from "@tanstack/react-query"

import type { CatalogDetail, CatalogSummary } from "@/api/catalog"
import { apiGet } from "@/lib/api"

export function useClients() {
  return useQuery({
    queryKey: ["clients"],
    queryFn: () => apiGet<CatalogSummary[]>("/clients"),
  })
}

export function useClient(name: string | undefined) {
  return useQuery({
    queryKey: ["clients", name],
    queryFn: () => apiGet<CatalogDetail>(`/clients/${name}`),
    enabled: !!name,
  })
}
