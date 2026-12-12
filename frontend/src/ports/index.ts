import type { AssistantPort } from './assistant'
import type { AuthPort } from './auth'
import type { HealthPort } from './health'

/** Everything the app needs from the outside world. The app layer provides it. */
export interface Ports {
  assistant: AssistantPort
  auth: AuthPort
  health: HealthPort
}

export type { AssistantPort, AuthPort, HealthPort }
