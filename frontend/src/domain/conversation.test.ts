import { describe, expect, it } from 'vitest'
import { canSend, timeAgo, titleFor } from './conversation'

const NOW = new Date('2026-12-12T12:00:00Z')
const before = (seconds: number) => new Date(NOW.getTime() - seconds * 1000)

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

  it.each([
    [10, 'just now'],
    [5 * 60, '5 minutes ago'],
    [3 * 3600, '3 hours ago'],
    [26 * 3600, 'yesterday'],
    [15 * 86400, '2 weeks ago'],
  ])('%i seconds ago reads as %j', (seconds, text) => {
    expect(timeAgo(before(seconds), NOW)).toBe(text)
  })
})
