/** A person's own usage today against their limits. Daily counts reset at 00:00 UTC. */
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

/** The time left until `target`, short and rounded down: "5 h 12 min", "12 min". */
export function timeUntil(target: Date, now: Date): string {
  const minutes = Math.floor((target.getTime() - now.getTime()) / 60_000)
  if (minutes < 1) return 'less than a minute'
  const hours = Math.floor(minutes / 60)
  const rest = minutes % 60
  if (hours === 0) return `${rest} min`
  return rest === 0 ? `${hours} h` : `${hours} h ${rest} min`
}

/** The next 00:00 UTC after `now`, when daily limits start again. */
export function nextUtcMidnight(now: Date): Date {
  return new Date(Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), now.getUTCDate() + 1))
}

/** How full a limit is, from 0 to 1. */
export function share(used: number, limit: number): number {
  if (limit <= 0) return 1
  return Math.min(1, Math.max(0, used / limit))
}

/** The fullest of the person's limits, from 0 to 1: what the usage ring shows. */
export function mostUsed(usage: Usage): number {
  return Math.max(
    share(usage.questionsToday, usage.questionsPerDay),
    share(usage.questionsLastMinute, usage.questionsPerMinute),
    share(usage.spendTodayUsd, usage.dailySpendLimitUsd),
  )
}

/** A share as a whole percentage, e.g. 0.237 → "24%". */
export function asPercent(part: number): string {
  return `${Math.round(part * 100)}%`
}
