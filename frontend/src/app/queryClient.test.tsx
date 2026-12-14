import { describe, expect, it } from 'vitest'
import { Problem } from '../domain/problems'
import { SESSION_KEY } from '../hooks/useSession'
import { createQueryClient } from './queryClient'

describe('the query client', () => {
  it('signs the person out when any request finds the session has ended', async () => {
    const client = createQueryClient({ retry: false })
    client.setQueryData(SESSION_KEY, { name: 'Alex', candidate: 'Sam Rivera' })
    await client
      .fetchQuery({
        queryKey: ['anything'],
        queryFn: () => Promise.reject(new Problem('not-logged-in', 'ended')),
      })
      .catch(() => undefined)
    expect(client.getQueryData(SESSION_KEY)).toBeNull()
  })

  it('keeps the session for other problems', async () => {
    const client = createQueryClient({ retry: false })
    client.setQueryData(SESSION_KEY, { name: 'Alex', candidate: 'Sam Rivera' })
    await client
      .fetchQuery({ queryKey: ['x'], queryFn: () => Promise.reject(new Problem('unavailable', 'down')) })
      .catch(() => undefined)
    expect(client.getQueryData(SESSION_KEY)).toEqual({ name: 'Alex', candidate: 'Sam Rivera' })
  })
})
