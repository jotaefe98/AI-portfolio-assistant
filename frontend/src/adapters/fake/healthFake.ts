import type { Readiness } from '../../domain/health'
import type { HealthPort } from '../../ports/health'

/** A backend that answers with the given readiness, or fails with the given error. */
export function createFakeHealth(
  answer: Readiness | Error = { ready: true, checks: { database: 'ok' } },
): HealthPort {
  return {
    async readiness() {
      if (answer instanceof Error) throw answer
      return answer
    },
  }
}
