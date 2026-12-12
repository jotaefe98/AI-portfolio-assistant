/** A piece of answer text: plain text, or a web link to render as one. */
export type TextPart = { kind: 'text'; text: string } | { kind: 'link'; href: string }

const URL = /https?:\/\/[^\s<>"]+/g
// Punctuation that ends a sentence right after a link, not part of it.
const TRAILING = /[.,;:!?)\]}'"»”’]+$/

/** Splits text into plain parts and http(s) links, keeping every character in order. */
export function splitLinks(text: string): TextPart[] {
  const parts: TextPart[] = []
  let last = 0
  for (const match of text.matchAll(URL)) {
    const href = match[0].replace(TRAILING, '')
    const start = match.index
    if (start > last) parts.push({ kind: 'text', text: text.slice(last, start) })
    parts.push({ kind: 'link', href })
    last = start + href.length
  }
  if (last < text.length) parts.push({ kind: 'text', text: text.slice(last) })
  return parts
}
