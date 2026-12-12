/** A person's own usage today against their limits. Daily counts reset at UTC midnight. */
export interface Usage {
  questionsLastMinute: number
  questionsPerMinute: number
  questionsToday: number
  questionsPerDay: number
  spendTodayUsd: number
  dailySpendLimitUsd: number
  resetsAt: Date
}

/** Dollars with enough decimals to show what a few cheap answers really cost. */
export function formatUsd(amount: number): string {
  if (amount === 0) return '$0'
  if (amount < 0.01) return `$${amount.toFixed(4)}`
  return `$${amount.toFixed(2)}`
}

/** How full a limit is, from 0 to 1. */
export function share(used: number, limit: number): number {
  if (limit <= 0) return 1
  return Math.min(1, Math.max(0, used / limit))
}
