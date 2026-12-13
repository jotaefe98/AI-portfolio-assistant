import { Problem, defaultMessage } from '../../domain/problems'
import type { Me, Welcome } from '../../domain/session'
import type { AuthPort } from '../../ports/auth'

export interface FakeAuth extends AuthPort {
  /** Tokens used so far, in order. */
  readonly redeemed: string[]
}

const notLoggedIn = () => new Problem('not-logged-in', defaultMessage('not-logged-in'))

/**
 * Sign-in without a backend. `validTokens` work until the test ends, on any number of
 * sign-ins (as real links do until they expire); `signedIn` starts with a session.
 */
export function createFakeAuth({
  person = { name: 'Alex', candidate: 'Sam Rivera' },
  validTokens = ['good-token'],
  signedIn = false,
  devLogin = false,
  contactUrl = 'https://example.test/sam-rivera',
}: {
  person?: Me
  validTokens?: string[]
  signedIn?: boolean
  devLogin?: boolean
  contactUrl?: string | null
} = {}): FakeAuth {
  const valid = new Set(validTokens)
  let current: Me | null = signedIn ? person : null
  const redeemed: string[] = []
  const auth: FakeAuth = {
    redeemed,
    async logIn(token) {
      redeemed.push(token)
      if (!valid.has(token)) throw notLoggedIn()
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
    async welcome(): Promise<Welcome> {
      return { candidate: person.candidate, contactUrl }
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
