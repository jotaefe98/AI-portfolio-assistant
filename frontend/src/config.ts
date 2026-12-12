export interface AppConfig {
  apiBaseUrl: string
}

declare global {
  interface Window {
    __APP_CONFIG__?: Partial<AppConfig>
  }
}

/** Reads the runtime config from /config.js. Throws early if it is missing. */
export function loadConfig(source: Partial<AppConfig> | undefined = window.__APP_CONFIG__): AppConfig {
  const apiBaseUrl = source?.apiBaseUrl?.trim()
  if (!apiBaseUrl) {
    throw new Error('Missing runtime config: apiBaseUrl (check /config.js or API_BASE_URL)')
  }
  return { apiBaseUrl: apiBaseUrl.replace(/\/+$/, '') }
}
