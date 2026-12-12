import { describe, expect, it } from 'vitest'
import { loadConfig } from './config'

describe('loadConfig', () => {
  it('returns the API base URL without a trailing slash', () => {
    expect(loadConfig({ apiBaseUrl: 'http://api.test/' })).toEqual({ apiBaseUrl: 'http://api.test' })
  })

  it('fails fast when the config is missing', () => {
    expect(() => loadConfig(undefined)).toThrow(/apiBaseUrl/)
    expect(() => loadConfig({ apiBaseUrl: '  ' })).toThrow(/apiBaseUrl/)
  })
})
