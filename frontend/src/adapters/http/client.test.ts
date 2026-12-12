import { describe, expect, it, vi } from 'vitest'
import { z } from 'zod'
import { Problem } from '../../domain/problems'
import { createHttpClient } from './client'

const json = (status: number, body: unknown) =>
  new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } })

function clientAnswering(response: Response | Error) {
  const fetchFn = vi.fn(async () => {
    if (response instanceof Error) throw response
    return response
  })
  return { client: createHttpClient('http://api.test', fetchFn), fetchFn }
}

async function problemOf(promise: Promise<unknown>): Promise<Problem> {
  const error = await promise.then(() => undefined, (e: unknown) => e)
  expect(error).toBeInstanceOf(Problem)
  return error as Problem
}

describe('the HTTP client', () => {
  it('sends the cookie and JSON, and returns the checked body', async () => {
    const { client, fetchFn } = clientAnswering(json(200, { name: 'Alex' }))
    const body = await client.request('POST', '/api/thing', {
      body: { a: 1 },
      schema: z.object({ name: z.string() }),
    })
    expect(body).toEqual({ name: 'Alex' })
    expect(fetchFn).toHaveBeenCalledWith(
      'http://api.test/api/thing',
      expect.objectContaining({
        method: 'POST',
        credentials: 'include',
        body: '{"a":1}',
        headers: { 'Content-Type': 'application/json' },
      }),
    )
  })

  it.each([
    [401, 'not-logged-in'],
    [404, 'not-found'],
    [422, 'invalid'],
    [503, 'unavailable'],
    [500, 'unexpected'],
  ] as const)('turns %i into a %s problem', async (status, kind) => {
    const { client } = clientAnswering(json(status, { detail: 'internal detail' }))
    const problem = await problemOf(client.request('GET', '/x'))
    expect(problem.kind).toBe(kind)
    expect(problem.message).not.toContain('internal detail')
  })

  it("shows a limit's own message, written for the person", async () => {
    const { client } = clientAnswering(json(429, { detail: 'Wait a minute and try again.' }))
    const problem = await problemOf(client.request('POST', '/api/ask'))
    expect(problem).toMatchObject({ kind: 'limit-reached', message: 'Wait a minute and try again.' })
  })

  it('treats a network failure as unavailable', async () => {
    const { client } = clientAnswering(new TypeError('Failed to fetch'))
    expect((await problemOf(client.request('GET', '/x'))).kind).toBe('unavailable')
  })

  it('rejects a response that breaks the contract', async () => {
    const { client } = clientAnswering(json(200, { name: 42 }))
    const problem = await problemOf(client.request('GET', '/x', { schema: z.object({ name: z.string() }) }))
    expect(problem.kind).toBe('unexpected')
  })

  it('accepts listed statuses as answers', async () => {
    const { client } = clientAnswering(json(503, { status: 'down' }))
    const body = await client.request('GET', '/x', { schema: z.object({ status: z.string() }), accept: [200, 503] })
    expect(body).toEqual({ status: 'down' })
  })
})
