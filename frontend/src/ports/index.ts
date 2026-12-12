import type { HealthPort } from './health'

/** Everything the app needs from the outside world. The app layer provides it. */
export interface Ports {
  health: HealthPort
}

export type { HealthPort }
