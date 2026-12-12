import { afterEach, describe, expect, it } from 'vitest'
import { timeToken } from './timeToken'

afterEach(() => document.documentElement.style.removeProperty('--test-time'))

describe('timeToken', () => {
  it.each([
    ['5s', 5000],
    ['750ms', 750],
    ['1.5s', 1500],
  ])('reads %s as %i ms', (value, ms) => {
    document.documentElement.style.setProperty('--test-time', value)
    expect(timeToken('--test-time', 1)).toBe(ms)
  })

  it('falls back when the token is missing or not a time', () => {
    expect(timeToken('--test-time', 4000)).toBe(4000)
    document.documentElement.style.setProperty('--test-time', 'soon')
    expect(timeToken('--test-time', 4000)).toBe(4000)
  })
})
