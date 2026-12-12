import { screen, within } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { routes } from '../../app/routes'
import { renderRoutes } from '../../test/render'

describe('Settings', () => {
  it('shows the account, how Jotabot is built, and what is stored', async () => {
    renderRoutes(routes, '/settings')
    const account = await screen.findByRole('region', { name: 'Account' })
    expect(await within(account).findByText('Alex')).toBeInTheDocument()
    expect(within(account).getByText('Example Co')).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Read the code and the design decisions' })).toHaveAttribute(
      'href',
      'https://github.com/jotaefe98/AI-portfolio-assistant',
    )
    expect(screen.getByRole('region', { name: 'What is stored, and why' })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Log out' })).toBeInTheDocument()
  })
})
