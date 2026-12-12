import type { Me } from '../domain/session'

export interface AuthPort {
  /** Swaps a login link's token for a session. Fails as 'not-logged-in' for any bad link. */
  logIn(token: string): Promise<Me>
  /** Who is signed in. Fails as 'not-logged-in' when nobody is. */
  me(signal?: AbortSignal): Promise<Me>
  logOut(): Promise<void>
  /** Local development only: signs in without a link. Absent everywhere else. */
  devLogIn?: () => Promise<Me>
}
