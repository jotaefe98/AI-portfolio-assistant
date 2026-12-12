import { screen, within } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { createFakeHealth } from '../../adapters/fake/healthFake'
import { fakePorts, renderWithPorts } from '../../test/render'
import { StatusScreen } from './StatusScreen'

async function stateOf(name: string) {
  const list = screen.getByRole('list', { name: 'System status' })
  return (await within(list).findByText(name)).parentElement?.getAttribute('data-state')
}

describe('StatusScreen', () => {
  it('shows the backend and each dependency as ok', async () => {
    renderWithPorts(<StatusScreen />)
    expect(await stateOf('database')).toBe('ok')
    expect(await stateOf('backend')).toBe('ok')
  })

  it('shows a dependency that is down', async () => {
    const health = createFakeHealth({ ready: false, checks: { database: 'down' } })
    renderWithPorts(<StatusScreen />, fakePorts({ health }))
    expect(await stateOf('database')).toBe('down')
  })

  it('shows the backend as unreachable when it cannot be reached', async () => {
    renderWithPorts(<StatusScreen />, fakePorts({ health: createFakeHealth(new Error('offline')) }))
    expect(await screen.findByText('unreachable')).toBeInTheDocument()
  })
})
