// Shared fetch helper. Paths are relative to /api, which Vite proxies to the FastAPI app.

export class ApiError extends Error {
  constructor(
    readonly status: number,
    message: string,
  ) {
    super(message)
  }
}

export async function apiGet<T>(path: string, params?: Record<string, string | number | undefined>): Promise<T> {
  const query = new URLSearchParams()
  for (const [key, value] of Object.entries(params ?? {})) {
    if (value !== undefined && value !== "") query.set(key, String(value))
  }
  const url = `/api${path}${query.size ? `?${query}` : ""}`
  return readJson<T>(await fetch(url))
}

export async function apiPost<T>(path: string): Promise<T> {
  return readJson<T>(await fetch(`/api${path}`, { method: "POST" }))
}

async function readJson<T>(response: Response): Promise<T> {
  if (!response.ok) {
    const body = await response.json().catch(() => null)
    throw new ApiError(response.status, body?.detail ?? `${response.status} ${response.statusText}`)
  }
  return response.json() as Promise<T>
}
