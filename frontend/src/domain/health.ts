/** Whether the backend and each of its dependencies are reachable. */
export type CheckState = 'ok' | 'down'

export interface Readiness {
  ready: boolean
  checks: Record<string, CheckState>
}
