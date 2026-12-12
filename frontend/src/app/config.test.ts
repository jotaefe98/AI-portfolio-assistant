import { describe, expect, it } from 'vitest'
import { loadConfig } from './config'

describe('loadConfig', () => {
  it('returns the API base URL without a trailing slash', () => {
    expect(loadConfig({ apiBaseUrl: 'http://api.test/' })).toEqual({
      apiBaseUrl: 'http://api.test',
      devLogin: false,
    })
  })

  it('turns dev login on only when asked', () => {
    expect(loadConfig({ apiBaseUrl: 'http://api.test', devLogin: 'true' }).devLogin).toBe(true)
    expect(loadConfig({ apiBaseUrl: 'http://api.test', devLogin: 'false' }).devLogin).toBe(false)
    expect(loadConfig({ apiBaseUrl: 'http://api.test', devLogin: '${DEV_LOGIN}' }).devLogin).toBe(false)
  })

  it('fails fast when the config is missing', () => {
    expect(() => loadConfig({})).toThrow(/apiBaseUrl/)
    expect(() => loadConfig({ apiBaseUrl: '  ' })).toThrow(/apiBaseUrl/)
  })
})
