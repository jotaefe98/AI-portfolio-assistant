export interface AppConfig {
  apiBaseUrl: string
  /** Local development only: sign in without a link (the API must offer it too). */
  devLogin: boolean
}

declare global {
  interface Window {
    __APP_CONFIG__?: { apiBaseUrl?: string; devLogin?: boolean | string }
  }
}

/** Reads the runtime config from /config.js. Throws early if it is missing. */
export function loadConfig(
  source: Partial<Omit<AppConfig, 'devLogin'>> & { devLogin?: boolean | string } = window.__APP_CONFIG__ ?? {},
): AppConfig {
  const apiBaseUrl = source?.apiBaseUrl?.trim()
  if (!apiBaseUrl) {
    throw new Error('Missing runtime config: apiBaseUrl (check /config.js or API_BASE_URL)')
  }
  return {
    apiBaseUrl: apiBaseUrl.replace(/\/+$/, ''),
    devLogin: source.devLogin === true || source.devLogin === 'true',
  }
}
