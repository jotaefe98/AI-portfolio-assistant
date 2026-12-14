import { describe, expect, it, vi } from 'vitest'
import { createAuthHttp } from './authHttp'
import { createHttpClient } from './client'

const json = (status: number, body: unknown) => new Response(JSON.stringify(body), { status })

describe('the auth adapter', () => {
  it('reads whose portfolio it is and the contact link, without a login', async () => {
    const fetchFn = vi.fn(async () => json(200, { candidate: 'Sam Rivera', contact_url: 'https://example.test/sam' }))
    const auth = createAuthHttp(createHttpClient('http://api.test', fetchFn))
    await expect(auth.welcome()).resolves.toEqual({ candidate: 'Sam Rivera', contactUrl: 'https://example.test/sam' })
    expect(fetchFn).toHaveBeenCalledWith('http://api.test/api/welcome', expect.objectContaining({ method: 'GET' }))
  })

  it('posts the token and returns who signed in', async () => {
    const fetchFn = vi.fn(async () => json(200, { name: 'Alex', candidate: 'Sam Rivera' }))
    const auth = createAuthHttp(createHttpClient('http://api.test', fetchFn))
    await expect(auth.logIn('t0ken')).resolves.toEqual({ name: 'Alex', candidate: 'Sam Rivera' })
    expect(fetchFn).toHaveBeenCalledWith(
      'http://api.test/api/login',
      expect.objectContaining({ method: 'POST', body: '{"token":"t0ken"}' }),
    )
  })

  it('reports a bad link as not logged in', async () => {
    const auth = createAuthHttp(createHttpClient('http://api.test', async () => json(401, {})))
    await expect(auth.logIn('used')).rejects.toMatchObject({ kind: 'not-logged-in' })
  })

  it('logs out with an empty 204', async () => {
    const fetchFn = vi.fn(async () => new Response(null, { status: 204 }))
    const auth = createAuthHttp(createHttpClient('http://api.test', fetchFn))
    await expect(auth.logOut()).resolves.toBeUndefined()
  })
})
