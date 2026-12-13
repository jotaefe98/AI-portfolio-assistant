import { useQuery } from '@tanstack/react-query'
import type { Usage } from '../domain/usage'
import { usePorts } from './portsContext'

export const USAGE_KEY = ['usage'] as const

export type UsageView =
  | { status: 'loading' }
  | { status: 'ready'; usage: Usage; refresh: () => void }
  | { status: 'error'; retry: () => void }

/** The person's own usage today; fetched fresh each time it is shown. */
export function useUsage(): UsageView {
  const { assistant } = usePorts()
  const query = useQuery({
    queryKey: USAGE_KEY,
    queryFn: ({ signal }) => assistant.usage(signal),
    staleTime: 0,
  })
  if (query.isPending) return { status: 'loading' }
  if (query.isError) return { status: 'error', retry: () => void query.refetch() }
  return { status: 'ready', usage: query.data, refresh: () => void query.refetch() }
}
