import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useEffect, useRef } from 'react'
import { Problem } from '../domain/problems'
import { SESSION_KEY } from './useSession'
import { usePorts } from './portsContext'

export type LoginStatus = 'no-link' | 'signing-in' | 'signed-in' | 'invalid-link' | 'unavailable'

/**
 * Signs in with a login link's token, once per token. A link works only once, so the
 * request must not repeat even when React runs effects twice in development.
 */
export function useLogin(token: string | null): { status: LoginStatus; retry: () => void } {
  const { auth } = usePorts()
  const queryClient = useQueryClient()
  const startedFor = useRef<string | null>(null)
  const mutation = useMutation({
    mutationFn: (linkToken: string) => auth.logIn(linkToken),
    onSuccess: (me) => queryClient.setQueryData(SESSION_KEY, me),
  })
  const { mutate } = mutation

  useEffect(() => {
    if (token && startedFor.current !== token) {
      startedFor.current = token
      mutate(token)
    }
  }, [token, mutate])

  const retry = () => {
    if (token) mutate(token)
  }
  if (!token) return { status: 'no-link', retry }
  if (mutation.isSuccess) return { status: 'signed-in', retry }
  if (mutation.isError) {
    const kind = mutation.error instanceof Problem ? mutation.error.kind : 'unexpected'
    return { status: kind === 'not-logged-in' ? 'invalid-link' : 'unavailable', retry }
  }
  return { status: 'signing-in', retry }
}
