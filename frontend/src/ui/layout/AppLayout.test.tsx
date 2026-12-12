import { fireEvent, screen, within } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { routes } from '../../app/routes'
import { renderRoutes } from '../../test/render'

describe('AppLayout', () => {
  it('offers New chat, Home, Chats and Settings', async () => {
    renderRoutes(routes, '/')
    const nav = await screen.findByRole('navigation', { name: 'Main' })
    expect(await within(nav).findByRole('button', { name: 'New chat' })).toBeInTheDocument()
    for (const name of ['Home', 'Chats', 'Settings']) {
      expect(within(nav).getByRole('link', { name })).toBeInTheDocument()
    }
  })

  it('marks the current section', async () => {
    renderRoutes(routes, '/chats')
    const nav = await screen.findByRole('navigation', { name: 'Main' })
    expect(within(nav).getByRole('link', { name: 'Chats' })).toHaveAttribute('aria-current', 'page')
  })

  it('starts a new chat', async () => {
    const { router } = renderRoutes(routes, '/')
    fireEvent.click(await screen.findByRole('button', { name: 'New chat' }))
    expect(router.state.location.pathname).toBe('/chat')
  })
})
