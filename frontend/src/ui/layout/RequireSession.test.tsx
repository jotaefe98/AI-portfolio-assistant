import { screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { createFakeAuth } from '../../adapters/fake/authFake'
import { routes } from '../../app/routes'
import { fakePorts, renderRoutes } from '../../test/render'

describe('while the session is being checked', () => {
  it("shows the app's own frame loading, not the login page", async () => {
    const auth = createFakeAuth({ signedIn: true })
    // The check never answers, like a slow network on reload.
    auth.me = () => new Promise(() => {})
    renderRoutes(routes, '/', fakePorts({ auth }))
    expect(await screen.findByRole('status', { name: 'Loading' })).toBeInTheDocument()
    expect(document.querySelector('[aria-busy="true"]')).toBeInTheDocument()
    expect(screen.queryByText(/open the personal link/i)).not.toBeInTheDocument()
    expect(screen.queryByText(/portfolio assistant/i)).not.toBeInTheDocument()
  })
})
