import { z } from 'zod'
import type { AuthPort } from '../../ports/auth'
import type { HttpClient } from './client'

const meSchema = z.object({ name: z.string(), company: z.string() })

export function createAuthHttp(client: HttpClient): AuthPort {
  return {
    logIn: (token) => client.request('POST', '/api/login', { body: { token }, schema: meSchema }),
    me: (signal) => client.request('GET', '/api/me', { schema: meSchema, signal }),
    async logOut() {
      await client.request('POST', '/api/logout')
    },
  }
}
