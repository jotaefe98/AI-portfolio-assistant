import { useQuery } from '@tanstack/react-query'
import type { CheckState } from '../domain/health'
import { usePorts } from './portsContext'

export type BackendState = 'checking' | 'ok' | 'unreachable'

export interface ReadinessView {
  backend: BackendState
  checks: Array<{ name: string; state: CheckState }>
}

/** The backend's health, ready to show: no fetching or parsing left for the component. */
export function useReadiness(): ReadinessView {
  const { health } = usePorts()
  const query = useQuery({
    queryKey: ['readiness'],
    queryFn: ({ signal }) => health.readiness(signal),
    retry: false,
  })
  if (query.isPending) return { backend: 'checking', checks: [] }
  if (query.isError) return { backend: 'unreachable', checks: [] }
  return {
    backend: 'ok',
    checks: Object.entries(query.data.checks).map(([name, state]) => ({ name, state })),
  }
}
