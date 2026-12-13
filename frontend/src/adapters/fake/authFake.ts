import { Problem, defaultMessage } from '../../domain/problems'
import type { Me } from '../../domain/session'
import type { AuthPort } from '../../ports/auth'

export interface FakeAuth extends AuthPort {
  /** Tokens used so far, in order. */
  readonly redeemed: string[]
}

const notLoggedIn = () => new Problem('not-logged-in', defaultMessage('not-logged-in'))

/**
 * Sign-in without a backend. `validTokens` work once each; `signedIn` starts with a session.
 */
export function createFakeAuth({
  person = { name: 'Alex', company: 'Example Co', candidate: 'Sam Rivera' },
  validTokens = ['good-token'],
  signedIn = false,
  devLogin = false,
}: { person?: Me; validTokens?: string[]; signedIn?: boolean; devLogin?: boolean } = {}): FakeAuth {
  const unused = new Set(validTokens)
  let current: Me | null = signedIn ? person : null
  const redeemed: string[] = []
  const auth: FakeAuth = {
    redeemed,
    async logIn(token) {
      redeemed.push(token)
      if (!unused.delete(token)) throw notLoggedIn()
      current = person
      return person
    },
    async me() {
      if (!current) throw notLoggedIn()
      return current
    },
    async logOut() {
      current = null
    },
  }
  if (devLogin) {
    auth.devLogIn = async () => {
      redeemed.push('dev-login')
      current = person
      return person
    }
  }
  return auth
}
