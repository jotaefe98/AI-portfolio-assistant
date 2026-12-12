import { describe, expect, it } from 'vitest'
import { tokenFromFragment } from './session'

describe('tokenFromFragment', () => {
  it('reads the token from a login link', () => {
    expect(tokenFromFragment('#token=abc_123-XYZ')).toBe('abc_123-XYZ')
  })

  it.each(['', '#', '#token=', '#other=1'])('finds none in %j', (fragment) => {
    expect(tokenFromFragment(fragment)).toBeNull()
  })
})
