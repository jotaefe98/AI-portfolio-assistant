import { z } from 'zod'
import type { AuthPort } from '../../ports/auth'
import type { HttpClient } from './client'

const meSchema = z.object({ name: z.string(), company: z.string(), candidate: z.string() })

export function createAuthHttp(client: HttpClient, { devLogin = false } = {}): AuthPort {
  const auth: AuthPort = {
    logIn: (token) => client.request('POST', '/api/login', { body: { token }, schema: meSchema }),
    me: (signal) => client.request('GET', '/api/me', { schema: meSchema, signal }),
    async logOut() {
      await client.request('POST', '/api/logout')
    },
  }
  if (devLogin) auth.devLogIn = () => client.request('POST', '/api/dev-login', { schema: meSchema })
  return auth
}
