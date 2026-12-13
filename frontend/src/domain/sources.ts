import type { Source } from './conversation'

/** A source as the reader sees it: numbered, once per section an answer cites. */
export interface NumberedSource {
  source: Source
  number: number
}

/** An answer's sources without repeats (the same section cited twice shows once). */
export function uniqueSources(sources: Source[]): NumberedSource[] {
  const seen = new Set<string>()
  const unique: NumberedSource[] = []
  for (const source of sources) {
    if (seen.has(source.chunkId)) continue
    seen.add(source.chunkId)
    unique.push({ source, number: unique.length + 1 })
  }
  return unique
}

const KINDS: Record<string, string> = {
  career: 'Career',
  project: 'Project',
  job_ad: 'Job ad',
  company: 'Company',
}

/** The document's kind in words; empty when unknown. */
export function kindLabel(kind: string): string {
  return KINDS[kind] ?? ''
}

/** The section's own heading (the last part of its path), or else the document's title. */
export function sourceLabel(source: Source): string {
  return source.section.split(' > ').at(-1)?.trim() || source.documentTitle
}

/** A section's text for reading: Markdown emphasis and code marks removed. */
export function readable(text: string): string {
  return text.replace(/(\*\*|__|`)/g, '')
}

/**
 * The section's text split around the quote, so the quote can be highlighted. Matching
 * ignores case, spacing and emphasis marks (the quote was checked against the plain
 * text). Null when the quote is not found.
 */
export function aroundQuote(
  context: string,
  quote: string,
): { before: string; match: string; after: string } | null {
  const text = readable(context)
  const words = readable(quote)
    .trim()
    .replace(/^[“"']+|[”"'.]+$/g, '')
    .split(/\s+/)
    .filter(Boolean)
  if (words.length === 0) return null
  const escaped = words.map((word) => word.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'))
  const found = new RegExp(escaped.join('\\s+'), 'i').exec(text)
  if (!found) return null
  return {
    before: text.slice(0, found.index),
    match: found[0],
    after: text.slice(found.index + found[0].length),
  }
}
