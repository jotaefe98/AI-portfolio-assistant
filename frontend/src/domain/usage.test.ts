import { describe, expect, it } from 'vitest'

import { formatUsd, share } from './usage'

describe('usage', () => {
  it('shows small costs with enough decimals to be meaningful', () => {
    expect(formatUsd(0)).toBe('$0')
    expect(formatUsd(0.0042)).toBe('$0.0042')
    expect(formatUsd(0.5)).toBe('$0.50')
  })

  it('keeps the share of a limit between 0 and 1', () => {
    expect(share(15, 60)).toBe(0.25)
    expect(share(70, 60)).toBe(1)
    expect(share(1, 0)).toBe(1)
  })
})
