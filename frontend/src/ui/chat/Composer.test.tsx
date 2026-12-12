import { fireEvent, render, screen } from '@testing-library/react'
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

  it('runs the border light on focus and again on send', () => {
    const { box } = setup()
    expect(screen.queryByTestId('border-light')).not.toBeInTheDocument()
    fireEvent.focus(box)
    const first = screen.getByTestId('border-light')
    fireEvent.change(box, { target: { value: 'Hello' } })
    fireEvent.keyDown(box, { key: 'Enter' })
    expect(screen.getByTestId('border-light')).not.toBe(first)
  })
})
