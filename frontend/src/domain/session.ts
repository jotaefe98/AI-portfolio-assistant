/** The signed-in person, as Jotabot greets them. Notes about them never reach the browser. */
export interface Me {
  name: string
  /** Whose career Jotabot presents. */
  candidate: string
}

/** What the login page shows before anyone signs in. */
export interface Welcome {
  /** Whose portfolio this is. */
  candidate: string
  /** Where to ask for access without a link (a public profile), if there is one. */
  contactUrl: string | null
}

/** "Juan" from "Juan Canales": the login page speaks of the candidate by first name. */
export function firstName(fullName: string): string {
  return fullName.trim().split(/\s+/)[0] ?? fullName
}

/** The token in a login link's fragment (`#token=…`), if there is one. */
export function tokenFromFragment(fragment: string): string | null {
  const token = new URLSearchParams(fragment.replace(/^#/, '')).get('token')?.trim()
  return token ? token : null
}
