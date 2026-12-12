import type { Readiness } from '../domain/health'

export interface HealthPort {
  /** Resolves with the backend's view of its dependencies, even when some are down. */
  readiness(signal?: AbortSignal): Promise<Readiness>
}
