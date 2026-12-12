import { createAssistantHttp } from '../adapters/http/assistantHttp'
import { createAuthHttp } from '../adapters/http/authHttp'
import { createHealthHttp } from '../adapters/http/healthHttp'
import { createHttpClient } from '../adapters/http/client'
import type { Ports } from '../ports'

/** The real adapters, talking to the API at the configured address. */
export function buildHttpPorts(apiBaseUrl: string, { devLogin = false } = {}): Ports {
  const client = createHttpClient(apiBaseUrl)
  return {
    assistant: createAssistantHttp(client),
    auth: createAuthHttp(client, { devLogin }),
    health: createHealthHttp(client),
  }
}
