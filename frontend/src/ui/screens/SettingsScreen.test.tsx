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

  it('shows usage against the limits, right after the account', async () => {
    renderRoutes(routes, '/settings')
    const usage = await screen.findByRole('region', { name: 'Usage and limits' })
    expect(await within(usage).findByRole('meter', { name: 'Questions today' })).toHaveAttribute(
      'aria-valuetext',
      '12 of 60',
    )
    expect(within(usage).getByText('$0.0042 of $0.50')).toBeInTheDocument()
    const headings = within(screen.getByRole('main'))
      .getAllByRole('heading', { level: 2 })
      .map((h) => h.textContent)
    expect(headings.slice(0, 2)).toEqual(['Account', 'Usage and limits'])
  })
})
