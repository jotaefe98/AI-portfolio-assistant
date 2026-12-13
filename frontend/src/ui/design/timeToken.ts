/** Reads a time token such as `--glint-beat: 5s` in milliseconds. */
export function timeToken(name: string, fallbackMs: number): number {
  const value = getComputedStyle(document.documentElement).getPropertyValue(name).trim()
  const match = /^([\d.]+)(ms|s)$/.exec(value)
  if (!match) return fallbackMs
  const amount = Number(match[1]) * (match[2] === 's' ? 1000 : 1)
  return amount > 0 ? amount : fallbackMs
}

/** Reads a whole-number token such as `--border-light-every-beats: 3`. */
export function numberToken(name: string, fallback: number): number {
  const value = Number(getComputedStyle(document.documentElement).getPropertyValue(name).trim())
  return Number.isInteger(value) && value > 0 ? value : fallback
}
