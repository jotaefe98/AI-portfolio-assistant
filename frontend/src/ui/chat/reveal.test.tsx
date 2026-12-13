import { act, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import type { Answer } from '../../domain/conversation'
import { AnswerBubble } from './Bubbles'
import { revealDuration } from './useReveal'

const answer: Answer = {
  role: 'assistant',
  text: 'He led the rebuild of the payments API and cut its latency in half.',
  answered: true,
  confidence: 'high',
  sources: [],
}

describe('a new answer', () => {
  beforeEach(() => {
    vi.useFakeTimers({ toFake: ['requestAnimationFrame', 'cancelAnimationFrame', 'performance'] })
    vi.stubGlobal('matchMedia', () => ({ matches: false }))
  })
  afterEach(() => {
    vi.useRealTimers()
    vi.unstubAllGlobals()
  })

  it('is written out quickly, while screen readers get it whole at once', () => {
    render(<AnswerBubble answer={answer} reveal onOpenSource={() => {}} />)
    expect(screen.getByText(answer.text)).toHaveClass('sr-only')
    act(() => vi.advanceTimersByTime(revealDuration(answer.text.length) / 2))
    const written = document.querySelector('[aria-hidden="true"]')?.textContent ?? ''
    expect(written.length).toBeGreaterThan(0)
    expect(written.length).toBeLessThan(answer.text.length)

    act(() => vi.advanceTimersByTime(revealDuration(answer.text.length)))
    expect(screen.getByText(answer.text)).not.toHaveClass('sr-only')
  })

  it('shows at once when it is not new', () => {
    render(<AnswerBubble answer={answer} onOpenSource={() => {}} />)
    expect(screen.getByText(answer.text)).not.toHaveClass('sr-only')
  })

  it('never takes long, even when the answer is long', () => {
    expect(revealDuration(10)).toBe(400)
    expect(revealDuration(5000)).toBe(1800)
  })
})
