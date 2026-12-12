import type { AuthPort } from './auth'
import type { HealthPort } from './health'

/** Everything the app needs from the outside world. The app layer provides it. */
export interface Ports {
  auth: AuthPort
  health: HealthPort
}

export type { AuthPort, HealthPort }
