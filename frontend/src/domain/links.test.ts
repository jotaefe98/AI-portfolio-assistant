import { describe, expect, it } from 'vitest'

import { splitLinks } from './links'

describe('splitLinks', () => {
  it('finds links and leaves the punctuation that ends the sentence as text', () => {
    expect(splitLinks('Try it at https://app.example.test/. Or (https://b.example.test)!')).toEqual([
      { kind: 'text', text: 'Try it at ' },
      { kind: 'link', href: 'https://app.example.test/' },
      { kind: 'text', text: '. Or (' },
      { kind: 'link', href: 'https://b.example.test' },
      { kind: 'text', text: ')!' },
    ])
  })

  it('returns plain text unchanged and ignores non-web schemes', () => {
    expect(splitLinks('No links, not even javascript:alert(1).')).toEqual([
      { kind: 'text', text: 'No links, not even javascript:alert(1).' },
    ])
  })
})
