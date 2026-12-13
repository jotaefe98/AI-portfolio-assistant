import { act, fireEvent, screen, waitFor } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { createFakeAuth } from '../../adapters/fake/authFake'
import { Problem } from '../../domain/problems'
import { routes } from '../../app/routes'
import { fakePorts, renderRoutes } from '../../test/render'

describe('logging in', () => {
  it('signs in with the link, greets the person and removes the token from the address', async () => {
    const auth = createFakeAuth({ validTokens: ['good-token'] })
    const { router } = renderRoutes(routes, '/login#token=good-token', fakePorts({ auth }))
    expect(await screen.findByText('Hi Alex, from Example Co')).toBeInTheDocument()
    expect(router.state.location.pathname).toBe('/')
    expect(router.state.location.hash).toBe('')
    expect(auth.redeemed).toEqual(['good-token'])
  })

  it('signs in with a link opened while the login page is already showing', async () => {
    const auth = createFakeAuth({ validTokens: ['good-token'] })
    const { router } = renderRoutes(routes, '/login', fakePorts({ auth }))
    expect(await screen.findByText('Jotabot is invitation-only')).toBeInTheDocument()
    await act(() => router.navigate('/login#token=good-token'))
    expect(await screen.findByText('Hi Alex, from Example Co')).toBeInTheDocument()
    expect(auth.redeemed).toEqual(['good-token'])
  })

  it('explains an expired link', async () => {
    const auth = createFakeAuth({ validTokens: [] })
    const { router } = renderRoutes(routes, '/login#token=used-token', fakePorts({ auth }))
    expect(await screen.findByText('This link no longer works')).toBeInTheDocument()
    expect(router.state.location.hash).toBe('')
  })

  it('says it is invitation-only to someone without a link', async () => {
    renderRoutes(routes, '/login', fakePorts({ auth: createFakeAuth() }))
    expect(await screen.findByText('Jotabot is invitation-only')).toBeInTheDocument()
  })

  it('offers a retry when the API cannot be reached', async () => {
    const auth = createFakeAuth({ validTokens: ['good-token'] })
    let fail = true
    const flaky = {
      ...auth,
      logIn: async (token: string) => {
        if (fail) {
          fail = false
          throw new Problem('unavailable', 'down')
        }
        return auth.logIn(token)
      },
    }
    renderRoutes(routes, '/login#token=good-token', fakePorts({ auth: flaky }))
    fireEvent.click(await screen.findByRole('button', { name: 'Try again' }))
    expect(await screen.findByText('Hi Alex, from Example Co')).toBeInTheDocument()
  })
})

describe('the session', () => {
  it('sends someone who is not signed in to the login page', async () => {
    const { router } = renderRoutes(routes, '/settings', fakePorts({ auth: createFakeAuth() }))
    expect(await screen.findByText('Jotabot is invitation-only')).toBeInTheDocument()
    expect(router.state.location.pathname).toBe('/login')
  })

  it('sends a signed-in person away from the login page', async () => {
    const { router } = renderRoutes(routes, '/login')
    expect(await screen.findByText(/Hi Alex/)).toBeInTheDocument()
    expect(router.state.location.pathname).toBe('/')
  })

  it('logs out from Settings', async () => {
    const { router } = renderRoutes(routes, '/settings')
    fireEvent.click(await screen.findByRole('button', { name: 'Log out' }))
    expect(await screen.findByText('Jotabot is invitation-only')).toBeInTheDocument()
    expect(router.state.location.pathname).toBe('/login')
  })

  it('signs in by itself in local dev mode, with no link', async () => {
    const auth = createFakeAuth({ devLogin: true })
    const { router } = renderRoutes(routes, '/', fakePorts({ auth }))
    expect(await screen.findByText('Hi Alex, from Example Co')).toBeInTheDocument()
    expect(router.state.location.pathname).toBe('/')
    expect(auth.redeemed).toEqual(['dev-login'])
  })

  it('goes straight to the chat when an expired link is opened on a signed-in device', async () => {
    const auth = createFakeAuth({ signedIn: true, validTokens: [] })
    const { router } = renderRoutes(routes, '/login#token=old-token', fakePorts({ auth }))
    await waitFor(() => expect(router.state.location.pathname).toBe('/'))
    expect(screen.queryByText('This link no longer works')).not.toBeInTheDocument()
  })
})
