import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Problem } from '../domain/problems'
import type { Me } from '../domain/session'
import { usePorts } from './portsContext'

/** The query that holds who is signed in. `null` means nobody. */
export const SESSION_KEY = ['session'] as const

export type SessionView =
  | { status: 'checking' }
  | { status: 'signed-in'; me: Me }
  | { status: 'signed-out' }
  | { status: 'unavailable'; retry: () => void }

export function useSession(): SessionView {
  const { auth } = usePorts()
  const query = useQuery({
    queryKey: SESSION_KEY,
    queryFn: async ({ signal }): Promise<Me | null> => {
      try {
        return await auth.me(signal)
      } catch (error) {
        // Not being signed in is an answer, not a failure.
        if (error instanceof Problem && error.kind === 'not-logged-in') return null
        throw error
      }
    },
    retry: false,
    staleTime: Infinity,
  })
  if (query.isPending) return { status: 'checking' }
  if (query.isError) return { status: 'unavailable', retry: () => void query.refetch() }
  return query.data ? { status: 'signed-in', me: query.data } : { status: 'signed-out' }
}

/** Ends the session on the server, then forgets everything cached for this person. */
export function useLogOut() {
  const { auth } = usePorts()
  const queryClient = useQueryClient()
  const mutation = useMutation({
    mutationFn: () => auth.logOut(),
    onSettled: () => {
      // Signed out first (the screens react to it), then drop this person's cached data.
      queryClient.setQueryData(SESSION_KEY, null)
      queryClient.removeQueries({ predicate: (query) => query.queryKey[0] !== SESSION_KEY[0] })
    },
  })
  return { logOut: () => mutation.mutate(), pending: mutation.isPending }
}
