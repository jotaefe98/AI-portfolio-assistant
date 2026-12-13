import { describe, expect, it } from 'vitest'

import { asPercent, formatUsd, mostUsed, nextUtcMidnight, share, timeUntil, type Usage } from './usage'

const USAGE: Usage = {
  questionsLastMinute: 1,
  questionsPerMinute: 5,
  questionsToday: 12,
  questionsPerDay: 60,
  spendTodayUsd: 0.0042,
  dailySpendLimitUsd: 0.5,
  resetsAt: new Date('2026-12-14T00:00:00Z'),
}

describe('usage', () => {
  it('shows small costs with enough decimals to be meaningful', () => {
    expect(formatUsd(0)).toBe('$0')
    expect(formatUsd(0.0042)).toBe('$0.0042')
    expect(formatUsd(0.5)).toBe('$0.50')
  })

  it('says how long is left until a reset, rounded down', () => {
    const now = new Date('2026-12-13T18:47:30Z')
    expect(timeUntil(new Date('2026-12-14T00:00:00Z'), now)).toBe('5 h 12 min')
    expect(timeUntil(new Date('2026-12-13T19:47:30Z'), now)).toBe('1 h')
    expect(timeUntil(new Date('2026-12-13T19:00:00Z'), now)).toBe('12 min')
    expect(timeUntil(new Date('2026-12-13T18:48:00Z'), now)).toBe('less than a minute')
    expect(timeUntil(new Date('2026-12-13T18:00:00Z'), now)).toBe('less than a minute')
  })

  it('finds the next 00:00 UTC', () => {
    expect(nextUtcMidnight(new Date('2026-12-31T23:59:00Z'))).toEqual(new Date('2027-01-01T00:00:00Z'))
    expect(nextUtcMidnight(new Date('2026-12-13T00:00:00Z'))).toEqual(new Date('2026-12-14T00:00:00Z'))
  })

  it('rings the fullest limit, as a whole percentage', () => {
    // 12 of 60 today, 1 of 5 this minute, $0.0042 of $0.50: today and this minute are 20%.
    expect(asPercent(mostUsed(USAGE))).toBe('20%')
    expect(mostUsed({ ...USAGE, spendTodayUsd: 0.5 })).toBe(1)
    expect(asPercent(0.237)).toBe('24%')
  })

  it('keeps the share of a limit between 0 and 1', () => {
    expect(share(15, 60)).toBe(0.25)
    expect(share(70, 60)).toBe(1)
    expect(share(1, 0)).toBe(1)
  })
})
