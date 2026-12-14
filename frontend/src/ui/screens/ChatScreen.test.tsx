import { cleanup, fireEvent, screen, waitFor, within } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'
import { FAKE_ANSWER, createFakeAssistant } from '../../adapters/fake/assistantFake'
import { routes } from '../../app/routes'
import { SUGGESTED_QUESTIONS, type Chat } from '../../domain/conversation'
import { Problem } from '../../domain/problems'
import { fakePorts, renderRoutes } from '../../test/render'

async function typeAndSend(text: string) {
  const box = await screen.findByLabelText('Your question')
  fireEvent.change(box, { target: { value: text } })
  fireEvent.keyDown(box, { key: 'Enter' })
}

const PAST_CHAT: Chat = {
  id: 'past-1',
  title: 'Earlier question',
  messages: [
    { role: 'user', text: 'Earlier question' },
    {
      role: 'assistant',
      text: 'That is not in my documents.',
      answered: false,
      confidence: 'low',
      sources: [],
    },
  ],
}

// The source panel sits beside the chat only on wide screens (a drawer elsewhere).
function wideScreen() {
  vi.stubGlobal('matchMedia', () => ({ matches: true, addEventListener() {}, removeEventListener() {} }))
}

describe('chatting', () => {
  it('starts on a new chat: asks a suggested question and shows the cited answer', async () => {
    const assistant = createFakeAssistant()
    const { router } = renderRoutes(routes, '/', fakePorts({ assistant }))
    fireEvent.click(await screen.findByRole('button', { name: SUGGESTED_QUESTIONS[0] }))

    expect(await screen.findByText(FAKE_ANSWER.text)).toBeInTheDocument()
    expect(router.state.location.pathname).toBe('/chat/chat-1')
    expect(assistant.asked).toEqual([{ question: SUGGESTED_QUESTIONS[0], chatId: undefined }])
  })

  it('opens a source in a panel: its section, with the quote highlighted in it', async () => {
    wideScreen()
    renderRoutes(routes, '/')
    await typeAndSend('How fast is it?')
    fireEvent.click(await screen.findByRole('button', { name: 'Source 1: Results' }))
    // A wide screen: a panel beside the chat, not a dialog over it.
    const panel = await screen.findByRole('complementary', { name: 'Source' })
    expect(await within(panel).findByRole('heading', { name: 'Results' })).toBeInTheDocument()
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
    expect(within(panel).getByText('Route planner')).toBeInTheDocument()
    expect(within(panel).getByText('Project')).toBeInTheDocument()
    expect(within(panel).getByText('cut p95 latency to 180 ms').tagName).toBe('MARK')
    expect(within(panel).queryByText('projects/route-planner.md')).not.toBeInTheDocument()
    fireEvent.click(within(panel).getByRole('button', { name: 'Close source' }))
    await waitFor(() => expect(within(panel).queryByRole('heading')).not.toBeInTheDocument())
  })

  it('opens a source as a drawer on phones', async () => {
    vi.stubGlobal('matchMedia', () => ({ matches: false, addEventListener() {}, removeEventListener() {} }))
    renderRoutes(routes, '/')
    await typeAndSend('How fast is it?')
    fireEvent.click(await screen.findByRole('button', { name: 'Source 1: Results' }))
    const drawer = await screen.findByRole('dialog', { name: 'Source' })
    expect(within(drawer).getByRole('heading', { name: 'Results' })).toBeInTheDocument()
  })

  it('shows a section cited twice once, and links the other sections of the same document', async () => {
    wideScreen()
    const source = (chunkId: string, section: string) => ({
      chunkId,
      documentTitle: 'Ardessa',
      source: 'ardessa.md',
      quote: 'shipped it',
      kind: 'career',
      section: `Ardessa > ${section}`,
      context: 'He shipped it to production.',
    })
    const answer = {
      ...FAKE_ANSWER,
      sources: [source('a', 'Infrastructure'), source('a', 'Infrastructure'), source('b', 'AI features')],
    }
    renderRoutes(routes, '/', fakePorts({ assistant: createFakeAssistant({ answer }) }))
    await typeAndSend('What did he ship?')
    expect(await screen.findAllByRole('button', { name: /^Source \d/ })).toHaveLength(2)
    fireEvent.click(screen.getByRole('button', { name: 'Source 1: Infrastructure' }))
    const panel = await screen.findByRole('complementary', { name: 'Source' })
    const also = await within(panel).findByRole('navigation', { name: 'Also from this document' })
    fireEvent.click(within(also).getByRole('button', { name: /AI features/ }))
    expect(await within(panel).findByRole('heading', { name: 'AI features' })).toBeInTheDocument()
  })

  it('shows just the quote for answers saved before sections were kept', async () => {
    wideScreen()
    const old = { ...FAKE_ANSWER.sources[0], kind: '', section: '', context: '' }
    renderRoutes(routes, '/', fakePorts({ assistant: createFakeAssistant({ answer: { ...FAKE_ANSWER, sources: [old] } }) }))
    await typeAndSend('How fast is it?')
    fireEvent.click(await screen.findByRole('button', { name: 'Source 1: Route planner' }))
    const panel = await screen.findByRole('complementary', { name: 'Source' })
    expect(await within(panel).findByText('cut p95 latency to 180 ms')).toBeInTheDocument()
  })

  it('continues the same chat with a follow-up', async () => {
    const assistant = createFakeAssistant()
    renderRoutes(routes, '/chat', fakePorts({ assistant }))
    await typeAndSend('First?')
    await screen.findByText(FAKE_ANSWER.text)
    await typeAndSend('And then?')
    expect(await screen.findByText('And then?')).toBeInTheDocument()
    await screen.findAllByText(FAKE_ANSWER.text)
    expect(assistant.asked.map((a) => a.chatId)).toEqual([undefined, 'chat-1'])
  })

  it('keeps a question that failed to send, and sends it again on retry', async () => {
    const assistant = createFakeAssistant()
    assistant.failNext(new Problem('unavailable', 'Jotabot is not reachable right now.'))
    renderRoutes(routes, '/chat', fakePorts({ assistant }))
    await typeAndSend('Will this work?')
    expect(await screen.findByText('Jotabot is not reachable right now.')).toBeInTheDocument()
    expect(screen.getByText('Not sent')).toBeInTheDocument()

    fireEvent.click(screen.getByRole('button', { name: 'Try again' }))
    expect(await screen.findByText(FAKE_ANSWER.text)).toBeInTheDocument()
    expect(screen.queryByText('Not sent')).not.toBeInTheDocument()
  })

  it("shows a limit's own message, and sends the question again once the limit has passed", async () => {
    const assistant = createFakeAssistant()
    assistant.failNext(new Problem('limit-reached', 'Wait a minute and try again.'))
    renderRoutes(routes, '/chat', fakePorts({ assistant }))
    await typeAndSend('One more?')
    expect(await screen.findByText('Wait a minute and try again.')).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: 'Try again' }))
    expect(await screen.findByText(FAKE_ANSWER.text)).toBeInTheDocument()
    expect(screen.queryByText('Not sent')).not.toBeInTheDocument()
  })

  it('reopens a past chat from the menu, showing an unanswered reply as such', async () => {
    const assistant = createFakeAssistant({ chats: [PAST_CHAT] })
    renderRoutes(routes, '/', fakePorts({ assistant }))
    fireEvent.click(await screen.findByRole('button', { name: 'Open menu' }))
    const menu = await screen.findByRole('dialog')
    fireEvent.click(await within(menu).findByRole('link', { name: 'Earlier question' }))
    expect(await screen.findByText('That is not in my documents.')).toBeInTheDocument()
    expect(screen.getByText('Not in the documents')).toBeInTheDocument()
  })

  it('deletes a chat from its "…" menu, and leaves it if it was open', async () => {
    const assistant = createFakeAssistant({ chats: [PAST_CHAT] })
    renderRoutes(routes, '/chat/past-1', fakePorts({ assistant }))
    expect(await screen.findByText('That is not in my documents.')).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: 'Open menu' }))
    const menu = await screen.findByRole('dialog')
    fireEvent.keyDown(within(menu).getByRole('button', { name: 'Options for Earlier question' }), { key: 'Enter' })
    const options = await screen.findByRole('menu')
    expect(within(options).getAllByRole('menuitem').map((item) => item.textContent)).toEqual(['Delete'])
    fireEvent.click(within(options).getByRole('menuitem', { name: 'Delete' }))
    const confirm = await screen.findByRole('alertdialog', { name: 'Delete chat?' })
    fireEvent.click(within(confirm).getByRole('button', { name: 'Delete' }))
    expect(await screen.findByText('What would you like to know?')).toBeInTheDocument()
    expect(await assistant.chats()).toEqual([])
    expect(screen.queryByRole('link', { name: 'Earlier question' })).not.toBeInTheDocument()
  })
  it('keeps the chat when deleting is cancelled', async () => {
    const assistant = createFakeAssistant({ chats: [PAST_CHAT] })
    renderRoutes(routes, '/chat/past-1', fakePorts({ assistant }))
    expect(await screen.findByText('That is not in my documents.')).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: 'Open menu' }))
    const menu = await screen.findByRole('dialog')
    fireEvent.keyDown(within(menu).getByRole('button', { name: 'Options for Earlier question' }), { key: 'Enter' })
    fireEvent.click(within(await screen.findByRole('menu')).getByRole('menuitem', { name: 'Delete' }))
    const confirm = await screen.findByRole('alertdialog', { name: 'Delete chat?' })
    fireEvent.click(within(confirm).getByRole('button', { name: 'Cancel' }))
    await waitFor(() => expect(screen.queryByRole('alertdialog')).not.toBeInTheDocument())
    expect(await assistant.chats()).toHaveLength(1)
    expect(screen.getByText('That is not in my documents.')).toBeInTheDocument()
  })


  it('opens a chat "…" menu with a finger only on a tap, not when the touch scrolls', async () => {
    const assistant = createFakeAssistant({ chats: [PAST_CHAT] })
    renderRoutes(routes, '/chat/past-1', fakePorts({ assistant }))
    fireEvent.click(await screen.findByRole('button', { name: 'Open menu' }))
    const menu = await screen.findByRole('dialog')
    const button = await within(menu).findByRole('button', { name: 'Options for Earlier question' })
    // A finger lands and scrolls away: no click follows, so no menu.
    fireEvent.pointerDown(button, { pointerType: 'touch', button: 0 })
    expect(screen.queryByRole('menu')).not.toBeInTheDocument()
    // A tap: the finger lands and lifts, and the click opens it.
    fireEvent.pointerDown(button, { pointerType: 'touch', button: 0 })
    fireEvent.click(button)
    expect(await screen.findByRole('menu')).toBeInTheDocument()
  })

  it('opens a new chat from the Jotabot name in the menu', async () => {
    const assistant = createFakeAssistant({ chats: [PAST_CHAT] })
    renderRoutes(routes, '/chat/past-1', fakePorts({ assistant }))
    expect(await screen.findByText('That is not in my documents.')).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: 'Open menu' }))
    const menu = await screen.findByRole('dialog')
    fireEvent.click(within(menu).getByRole('button', { name: 'Jotabot: new chat' }))
    expect(await screen.findByText('What would you like to know?')).toBeInTheDocument()
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
  })

  it('keeps a question being typed when New chat or the name is chosen on a new chat', async () => {
    renderRoutes(routes, '/')
    const box = await screen.findByLabelText('Your question')
    fireEvent.change(box, { target: { value: 'Half-written question' } })
    for (const name of ['New chat', 'Jotabot: new chat']) {
      fireEvent.click(screen.getByRole('button', { name: 'Open menu' }))
      fireEvent.click(within(await screen.findByRole('dialog')).getByRole('button', { name }))
      expect(await screen.findByLabelText('Your question')).toHaveValue('Half-written question')
    }
  })

  it('shows usage in a ring beside the send button, and each limit on click', async () => {
    renderRoutes(routes, '/')
    const ring = await screen.findByRole('button', { name: 'Usage limits: 20% used' })
    fireEvent.click(ring)
    const popup = await screen.findByRole('dialog')
    expect(within(popup).getByRole('meter', { name: 'Questions today' })).toHaveAttribute('aria-valuenow', '20')
    expect(within(popup).getByRole('meter', { name: 'Per minute' })).toHaveAttribute('aria-valuenow', '20')
    expect(within(popup).getByText('1/5')).toBeInTheDocument()
    expect(within(popup).queryByRole('meter', { name: 'Cost today' })).not.toBeInTheDocument()
    expect(within(popup).getAllByText(/Resets in (\d+ h|\d+ min|less than)/)).toHaveLength(1)
    fireEvent.click(within(popup).getByRole('link', { name: 'See all →' }))
    expect(await screen.findByRole('region', { name: 'Usage and limits' })).toBeInTheDocument()
  })

  it("says so when a chat is not the person's", async () => {
    renderRoutes(routes, '/chat/someone-elses')
    expect(await screen.findByText('This conversation could not be found')).toBeInTheDocument()
  })

  it('starts over with New chat from the menu', async () => {
    renderRoutes(routes, '/')
    await typeAndSend('First?')
    await screen.findByText(FAKE_ANSWER.text)
    fireEvent.click(screen.getByRole('button', { name: 'Open menu' }))
    const menu = await screen.findByRole('dialog')
    fireEvent.click(within(menu).getByRole('button', { name: 'New chat' }))
    expect(await screen.findByText('What would you like to know?')).toBeInTheDocument()
    expect(screen.queryByText(FAKE_ANSWER.text)).not.toBeInTheDocument()
  })
})

describe('the synthwave background', () => {
  it('is off by default, turns on with the palm button and is remembered in this browser', async () => {
    localStorage.clear()
    // jsdom draws nothing on a canvas; the scene simply does not start.
    vi.spyOn(HTMLCanvasElement.prototype, 'getContext').mockReturnValue(null)
    renderRoutes(routes, '/')
    const toggle = await screen.findByRole('button', { name: 'Synthwave background' })
    expect(toggle).toHaveAttribute('aria-pressed', 'false')
    expect(screen.queryByTestId('synthwave-backdrop')).not.toBeInTheDocument()

    fireEvent.click(toggle)
    expect(toggle).toHaveAttribute('aria-pressed', 'true')
    expect(screen.getByTestId('synthwave-backdrop')).toBeInTheDocument()
    expect(localStorage.getItem('jotabot.synthwave')).toBe('on')

    cleanup()
    renderRoutes(routes, '/')
    const again = await screen.findByRole('button', { name: 'Synthwave background' })
    expect(again).toHaveAttribute('aria-pressed', 'true')
    fireEvent.click(again)
    expect(screen.queryByTestId('synthwave-backdrop')).not.toBeInTheDocument()
    expect(localStorage.getItem('jotabot.synthwave')).toBe('off')
    vi.restoreAllMocks()
  })
})

describe('once an answer arrives', () => {
  it('shows the question once and stops thinking, even while the usage ring is still loading', async () => {
    const assistant = createFakeAssistant()
    let usageCalls = 0
    const usage = assistant.usage.bind(assistant)
    // The first load answers; the refresh after the question never does, like a slow network.
    assistant.usage = (signal) => (usageCalls++ === 0 ? usage(signal) : new Promise(() => {}))
    renderRoutes(routes, '/', fakePorts({ assistant }))
    await typeAndSend('What did he build?')
    expect(await screen.findByText(FAKE_ANSWER.text)).toBeInTheDocument()
    await waitFor(() => expect(usageCalls).toBeGreaterThan(1))
    const log = screen.getByRole('log', { name: 'Conversation' })
    expect(within(log).getAllByText('What did he build?')).toHaveLength(1)
    expect(screen.queryByRole('status', { name: 'Jotabot is thinking' })).not.toBeInTheDocument()
  })
})
