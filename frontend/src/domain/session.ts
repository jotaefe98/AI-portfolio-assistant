/** The signed-in person, as Jotabot greets them. Notes about them never reach the browser. */
export interface Me {
  name: string
  company: string
  /** Whose career Jotabot presents. */
  candidate: string
}

/** The one-time token in a login link's fragment (`#token=…`), if there is one. */
export function tokenFromFragment(fragment: string): string | null {
  const token = new URLSearchParams(fragment.replace(/^#/, '')).get('token')?.trim()
  return token ? token : null
}
