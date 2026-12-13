import { act, fireEvent, render, screen } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'
import { Composer } from '../chat/Composer'
import { SynthwaveToggle } from './SynthwaveToggle'

describe('the glints', () => {
  it('flash together: the button every 5 s, the question box on every third tick, and the button keeps going while typing', () => {
    vi.useFakeTimers()
    try {
      render(
        <>
          <SynthwaveToggle on={false} onToggle={() => {}} />
          <Composer onSend={() => {}} />
        </>,
      )
      const shine = () => screen.queryByTestId('synthwave-glint')
      const light = () => screen.queryByTestId('border-light')
      act(() => vi.advanceTimersByTime(4999))
      expect(shine()).not.toBeInTheDocument()
      expect(light()).not.toBeInTheDocument()

      act(() => vi.advanceTimersByTime(1)) // 5 s: both at once
      const firstShine = shine()
      expect(firstShine).toBeInTheDocument()
      expect(light()).toBeInTheDocument()
      const firstLight = light()

      act(() => vi.advanceTimersByTime(5000)) // 10 s: the button only
      expect(shine()).not.toBe(firstShine)
      expect(light()).toBe(firstLight)

      // Typing stops the box's light but not the button's.
      fireEvent.focus(screen.getByLabelText('Your question'))
      const beforeTyping = shine()
      act(() => vi.advanceTimersByTime(5000)) // 15 s
      expect(shine()).not.toBe(beforeTyping)
      expect(light()).not.toBeInTheDocument()

      // Leaving the box: both flash together again on the shared rhythm (20 s).
      fireEvent.blur(screen.getByLabelText('Your question'))
      const beforeLeaving = shine()
      act(() => vi.advanceTimersByTime(5000))
      expect(shine()).not.toBe(beforeLeaving)
      expect(light()).toBeInTheDocument()
    } finally {
      vi.useRealTimers()
    }
  })
})
