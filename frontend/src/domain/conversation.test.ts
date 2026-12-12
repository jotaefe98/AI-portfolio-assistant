import { describe, expect, it } from 'vitest'
import { canSend, titleFor } from './conversation'

describe('conversation rules', () => {
  it.each([
    ['', false],
    ['   ', false],
    ['Hi', true],
    ['x'.repeat(1000), true],
    ['x'.repeat(1001), false],
  ])('can send %j: %s', (text, expected) => {
    expect(canSend(text)).toBe(expected)
  })

  it('titles a chat by its question, shortened at a word', () => {
    expect(titleFor('  How fast\nis it? ')).toBe('How fast is it?')
    const long = titleFor('word '.repeat(40))
    expect(long.length).toBeLessThanOrEqual(80)
    expect(long.endsWith('word…')).toBe(true)
  })

})
