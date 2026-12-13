import { useQuery } from '@tanstack/react-query'
import type { Welcome } from '../domain/session'
import { usePorts } from './portsContext'

/** Whose portfolio this is and where to ask for access, for the login page. Until it
 *  arrives (or if it cannot), the page reads well without it. */
export function useWelcome(): Welcome | null {
  const { auth } = usePorts()
  const query = useQuery({
    queryKey: ['welcome'],
    queryFn: ({ signal }) => auth.welcome(signal),
    staleTime: Infinity,
    retry: false,
  })
  return query.data ?? null
}
