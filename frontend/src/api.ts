export interface Readiness {
  status: 'ok' | 'unavailable'
  checks: Record<string, 'ok' | 'down'>
}

/** Calls the backend's readiness check. A 503 still carries a body worth showing. */
export async function fetchReadiness(apiBaseUrl: string, signal?: AbortSignal): Promise<Readiness> {
  const response = await fetch(`${apiBaseUrl}/health/ready`, { signal })
  if (response.ok || response.status === 503) {
    return (await response.json()) as Readiness
  }
  throw new Error(`Unexpected response: ${response.status}`)
}
