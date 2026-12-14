import { z } from 'zod'
import type { AuthPort } from '../../ports/auth'
import type { HttpClient } from './client'

const meSchema = z.object({ name: z.string(), candidate: z.string() })
const welcomeSchema = z.object({ candidate: z.string(), contact_url: z.string().nullable() })

export function createAuthHttp(client: HttpClient, { devLogin = false } = {}): AuthPort {
  const auth: AuthPort = {
    logIn: (token) => client.request('POST', '/api/login', { body: { token }, schema: meSchema }),
    me: (signal) => client.request('GET', '/api/me', { schema: meSchema, signal }),
    async logOut() {
      await client.request('POST', '/api/logout')
    },
    async welcome(signal) {
      const body = await client.request('GET', '/api/welcome', { schema: welcomeSchema, signal })
      return { candidate: body.candidate, contactUrl: body.contact_url }
    },
  }
  if (devLogin) auth.devLogIn = () => client.request('POST', '/api/dev-login', { schema: meSchema })
  return auth
}
