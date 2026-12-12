import { cleanup, fireEvent, screen, within } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { createFakeAssistant } from '../../adapters/fake/assistantFake'
import { routes } from '../../app/routes'
import type { Chat } from '../../domain/conversation'
import { fakePorts, renderRoutes } from '../../test/render'

const chat = (id: string, title: string): Chat => ({ id, title, messages: [] })

async function openMenu() {
  fireEvent.click(await screen.findByRole('button', { name: 'Open menu' }))
  return screen.findByRole('dialog')
}

describe('the menu', () => {
  it('offers New chat, every past chat, and Settings at the bottom', async () => {
    const chats = Array.from({ length: 30 }, (_, i) => chat(`c${i}`, `Question ${i}`))
    renderRoutes(routes, '/', fakePorts({ assistant: createFakeAssistant({ chats }) }))
    const menu = await openMenu()
    expect(within(menu).getByRole('button', { name: 'New chat' })).toBeInTheDocument()
    const recents = await within(menu).findByRole('list', { name: 'Recents' })
    expect(within(recents).getAllByRole('link')).toHaveLength(30)
    expect(within(menu).getByRole('link', { name: 'Settings' })).toBeInTheDocument()
    expect(within(menu).getByText('Alex')).toBeInTheDocument()
  })

  it('marks the open chat and closes after choosing another', async () => {
    const assistant = createFakeAssistant({ chats: [chat('a', 'First'), chat('b', 'Second')] })
    const { router } = renderRoutes(routes, '/chat/a', fakePorts({ assistant }))
    const menu = await openMenu()
    expect(await within(menu).findByRole('link', { name: 'First' })).toHaveAttribute('aria-current', 'page')
    fireEvent.click(within(menu).getByRole('link', { name: 'Second' }))
    expect(router.state.location.pathname).toBe('/chat/b')
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
  })

  it('opens Settings from the account row', async () => {
    const { router } = renderRoutes(routes, '/')
    const menu = await openMenu()
    fireEvent.click(within(menu).getByRole('link', { name: 'Settings' }))
    expect(router.state.location.pathname).toBe('/settings')
  })

  it('sends old addresses to a new chat', async () => {
    const { router } = renderRoutes(routes, '/chats')
    expect(await screen.findByText('What would you like to know?')).toBeInTheDocument()
    expect(router.state.location.pathname).toBe('/')
  })
})

describe('the desktop sidebar', () => {
  it('is open by default, closes, reopens, and remembers the choice', async () => {
    localStorage.clear()
    renderRoutes(routes, '/')
    const sidebar = await screen.findByRole('complementary', { name: 'Sidebar' })
    expect(sidebar).not.toHaveAttribute('inert')
    expect(within(sidebar).getByRole('button', { name: 'New chat' })).toBeInTheDocument()

    fireEvent.click(within(sidebar).getByRole('button', { name: 'Close sidebar' }))
    expect(sidebar).toHaveAttribute('inert')
    expect(localStorage.getItem('jotabot.sidebar')).toBe('closed')
    cleanup()

    renderRoutes(routes, '/')
    expect(await screen.findByRole('complementary', { name: 'Sidebar' })).toHaveAttribute('inert')
    fireEvent.click(screen.getByRole('button', { name: 'Open sidebar' }))
    expect(screen.getByRole('complementary', { name: 'Sidebar' })).not.toHaveAttribute('inert')
    expect(screen.queryByRole('button', { name: 'Open sidebar' })).not.toBeInTheDocument()
    localStorage.clear()
  })
})
