import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useEffect, useRef } from 'react'
import { Problem } from '../domain/problems'
import { SESSION_KEY, useSession } from './useSession'
import { usePorts } from './portsContext'

export type LoginStatus = 'no-link' | 'signing-in' | 'signed-in' | 'invalid-link' | 'unavailable'

/** Stands for "sign in without a link" (local development only). */
const DEV = 'dev-login'

/**
 * Signs in with a login link's token, once per token, so the request does not repeat
 * even when React runs effects twice in development. Without a
 * link, in local dev mode, it signs in by itself once the visitor is known to be signed out.
 */
export function useLogin(token: string | null): { status: LoginStatus; retry: () => void } {
  const { auth } = usePorts()
  const session = useSession()
  const queryClient = useQueryClient()
  const startedFor = useRef<string | null>(null)
  const mutation = useMutation({
    mutationFn: (key: string) => (key === DEV && auth.devLogIn ? auth.devLogIn() : auth.logIn(key)),
    onSuccess: (me) => {
      // A link may sign in someone else on this browser: nothing cached for the person
      // before (their chats, their usage) may show for the new one.
      queryClient.removeQueries({ predicate: (query) => query.queryKey[0] !== SESSION_KEY[0] })
      queryClient.setQueryData(SESSION_KEY, me)
    },
    // A rejected link does not mean this device's session has ended.
    meta: { ownSessionUnaffected: true },
  })
  const { mutate } = mutation
  const key = token ?? (auth.devLogIn && session.status === 'signed-out' ? DEV : null)

  useEffect(() => {
    if (key && startedFor.current !== key) {
      startedFor.current = key
      mutate(key)
    }
  }, [key, mutate])

  const retry = () => {
    if (key) mutate(key)
  }
  if (!key) return { status: 'no-link', retry }
  if (mutation.isSuccess) return { status: 'signed-in', retry }
  if (mutation.isError) {
    const kind = mutation.error instanceof Problem ? mutation.error.kind : 'unexpected'
    return { status: kind === 'not-logged-in' ? 'invalid-link' : 'unavailable', retry }
  }
  return { status: 'signing-in', retry }
}
