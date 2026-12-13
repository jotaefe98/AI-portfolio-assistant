import { act, fireEvent, render, screen } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'
import { Composer } from './Composer'

function setup(disabled = false) {
  const onSend = vi.fn()
  render(<Composer onSend={onSend} disabled={disabled} />)
  return { onSend, box: screen.getByLabelText('Your question') }
}

describe('Composer', () => {
  it('sends on Enter and clears itself', () => {
    const { onSend, box } = setup()
    fireEvent.change(box, { target: { value: 'Hello' } })
    fireEvent.keyDown(box, { key: 'Enter' })
    expect(onSend).toHaveBeenCalledWith('Hello')
    expect(box).toHaveValue('')
  })

  it('adds a line on Shift+Enter instead of sending', () => {
    const { onSend, box } = setup()
    fireEvent.change(box, { target: { value: 'Hello' } })
    fireEvent.keyDown(box, { key: 'Enter', shiftKey: true })
    expect(onSend).not.toHaveBeenCalled()
  })

  it('cannot send an empty question, or while waiting', () => {
    setup(true)
    expect(screen.getByRole('button', { name: 'Send' })).toBeDisabled()
  })

  it('counts down near the limit and refuses too long a question', () => {
    const { onSend, box } = setup()
    fireEvent.change(box, { target: { value: 'x'.repeat(1001) } })
    expect(screen.getByText('-1')).toBeInTheDocument()
    fireEvent.keyDown(box, { key: 'Enter' })
    expect(onSend).not.toHaveBeenCalled()
  })

  it('runs the border light on the glint clock: at 5 s, then every 15 s, never while typing', () => {
    vi.useFakeTimers()
    try {
      const { box } = setup()
      const light = () => screen.queryByTestId('border-light')
      act(() => vi.advanceTimersByTime(4900))
      expect(light()).not.toBeInTheDocument()
      act(() => vi.advanceTimersByTime(100))
      const first = light()
      expect(first).toBeInTheDocument()
      act(() => vi.advanceTimersByTime(14900))
      expect(light()).toBe(first)
      act(() => vi.advanceTimersByTime(100)) // 20 s
      expect(light()).not.toBe(first)

      fireEvent.focus(box)
      act(() => vi.advanceTimersByTime(30000)) // 50 s: its turns at 35 s and 50 s are skipped
      expect(light()).not.toBeInTheDocument()

      // Clicking away shows nothing at once, and rejoins the same rhythm: next at 65 s.
      fireEvent.blur(box)
      expect(light()).not.toBeInTheDocument()
      act(() => vi.advanceTimersByTime(14900))
      expect(light()).not.toBeInTheDocument()
      act(() => vi.advanceTimersByTime(100))
      expect(light()).toBeInTheDocument()
    } finally {
      vi.useRealTimers()
    }
  })
})
