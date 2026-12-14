import { describe, expect, it } from 'vitest'
import type { Source } from './conversation'
import { aroundQuote, kindLabel, sourceLabel, uniqueSources } from './sources'

const source = (over: Partial<Source>): Source => ({
  chunkId: 'c',
  documentTitle: 'Route planner',
  source: 'p.md',
  quote: 'q',
  kind: '',
  section: '',
  context: '',
  ...over,
})

describe('sources', () => {
  it('finds the quote in its section, ignoring case, spacing and emphasis', () => {
    const parts = aroundQuote('Cost is **deterministic**:\ntokens times a price.', 'cost is deterministic: tokens')
    expect(parts).toEqual({ before: '', match: 'Cost is deterministic:\ntokens', after: ' times a price.' })
  })

  it('reports a quote it cannot find', () => {
    expect(aroundQuote('Something else entirely.', 'cut latency')).toBeNull()
  })

  it('is labelled by its own heading, or else by its document', () => {
    expect(sourceLabel(source({ section: 'Results > Distance' }))).toBe('Distance')
    expect(sourceLabel(source({}))).toBe('Route planner')
  })

  it('numbers each section once', () => {
    const numbered = uniqueSources([source({ chunkId: 'a' }), source({ chunkId: 'a' }), source({ chunkId: 'b' })])
    expect(numbered.map((n) => [n.source.chunkId, n.number])).toEqual([['a', 1], ['b', 2]])
  })

  it('names kinds in words', () => {
    expect(kindLabel('job_ad')).toBe('Job ad')
    expect(kindLabel('unknown')).toBe('')
  })
})
