import { fireEvent, screen, within } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { routes } from '../../app/routes'
import { renderRoutes } from '../../test/render'

describe('AppLayout', () => {
  it('offers New chat, Home, Chats and Settings', () => {
    renderRoutes(routes, '/')
    const nav = screen.getByRole('navigation', { name: 'Main' })
    expect(within(nav).getByRole('button', { name: 'New chat' })).toBeInTheDocument()
    for (const name of ['Home', 'Chats', 'Settings']) {
      expect(within(nav).getByRole('link', { name })).toBeInTheDocument()
    }
  })

  it('marks the current section', () => {
    renderRoutes(routes, '/chats')
    const nav = screen.getByRole('navigation', { name: 'Main' })
    expect(within(nav).getByRole('link', { name: 'Chats' })).toHaveAttribute('aria-current', 'page')
  })

  it('starts a new chat', () => {
    const { router } = renderRoutes(routes, '/')
    fireEvent.click(screen.getByRole('button', { name: 'New chat' }))
    expect(router.state.location.pathname).toBe('/chat')
  })
})
