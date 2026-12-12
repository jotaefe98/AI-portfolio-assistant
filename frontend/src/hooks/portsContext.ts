import { createContext, useContext } from 'react'
import type { Ports } from '../ports'

/** Filled in by the app layer: real HTTP adapters in the browser, fakes in tests. */
export const PortsContext = createContext<Ports | null>(null)

export function usePorts(): Ports {
  const ports = useContext(PortsContext)
  if (!ports) throw new Error('usePorts must be used inside the PortsContext provider')
  return ports
}
