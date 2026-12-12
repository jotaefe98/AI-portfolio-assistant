/** Reads a time token such as `--border-light-interval: 5s` in milliseconds. */
export function timeToken(name: string, fallbackMs: number): number {
  const value = getComputedStyle(document.documentElement).getPropertyValue(name).trim()
  const match = /^([\d.]+)(ms|s)$/.exec(value)
  if (!match) return fallbackMs
  const amount = Number(match[1]) * (match[2] === 's' ? 1000 : 1)
  return amount > 0 ? amount : fallbackMs
}
