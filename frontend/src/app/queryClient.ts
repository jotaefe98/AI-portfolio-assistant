import { MutationCache, QueryCache, QueryClient } from '@tanstack/react-query'
import { Problem } from '../domain/problems'
import { SESSION_KEY } from '../hooks/useSession'

/**
 * The cache for server state. If any request finds the session has ended (it expired, or
 * the company's access was archived), everyone is treated as signed out, which sends the
 * person to the login page.
 */
export function createQueryClient(options: { retry?: boolean } = {}): QueryClient {
  const queryClient: QueryClient = new QueryClient({
    queryCache: new QueryCache({ onError: (error) => endSessionIfExpired(error) }),
    mutationCache: new MutationCache({ onError: (error) => endSessionIfExpired(error) }),
    defaultOptions: {
      queries: { staleTime: 30_000, ...(options.retry === false && { retry: false }) },
      mutations: { retry: false },
    },
  })

  function endSessionIfExpired(error: unknown) {
    const signedIn = queryClient.getQueryData(SESSION_KEY)
    if (error instanceof Problem && error.kind === 'not-logged-in' && signedIn) {
      queryClient.setQueryData(SESSION_KEY, null)
    }
  }

  return queryClient
}
