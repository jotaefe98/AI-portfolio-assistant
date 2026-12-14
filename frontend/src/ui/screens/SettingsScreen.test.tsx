import { screen, within } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { routes } from '../../app/routes'
import { renderRoutes } from '../../test/render'

describe('Settings', () => {
  it('shows the account, about Jotabot, and what is stored', async () => {
    renderRoutes(routes, '/settings')
    const account = await screen.findByRole('region', { name: 'Account' })
    expect(await within(account).findByText('Alex')).toBeInTheDocument()
    expect(within(account).queryByText('Company')).not.toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'View the repository on GitHub' })).toHaveAttribute(
      'href',
      'https://github.com/jotaefe98/AI-portfolio-assistant',
    )
    const about = screen.getByRole('region', { name: 'About Jotabot' })
    expect(within(about).getByText(/prepared with information about Sam Rivera, so it can answer/)).toBeInTheDocument()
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
    expect(within(usage).getByText(/start again at 00:00 UTC, in (\d+ h|\d+ min|less than)/)).toBeInTheDocument()
    const headings = within(screen.getByRole('main'))
      .getAllByRole('heading', { level: 2 })
      .map((h) => h.textContent)
    expect(headings.slice(0, 2)).toEqual(['Account', 'Usage and limits'])
  })
})
