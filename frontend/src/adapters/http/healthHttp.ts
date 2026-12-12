import { z } from 'zod'
import type { HealthPort } from '../../ports/health'
import type { HttpClient } from './client'

const readinessSchema = z.object({
  status: z.enum(['ok', 'unavailable']),
  checks: z.record(z.string(), z.enum(['ok', 'down'])),
})

export function createHealthHttp(client: HttpClient): HealthPort {
  return {
    async readiness(signal) {
      // A 503 still carries the list of checks, which is what we want to show.
      const body = await client.request('GET', '/health/ready', {
        schema: readinessSchema,
        accept: [200, 503],
        signal,
      })
      return { ready: body.status === 'ok', checks: body.checks }
    },
  }
}
