import { act, fireEvent, screen, within } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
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

describe('chatting', () => {
  it('asks a suggested question from Home and shows the cited answer', async () => {
    const assistant = createFakeAssistant()
    const { router } = renderRoutes(routes, '/', fakePorts({ assistant }))
    fireEvent.click(await screen.findByRole('button', { name: SUGGESTED_QUESTIONS[0] }))

    expect(await screen.findByText(FAKE_ANSWER.text)).toBeInTheDocument()
    expect(router.state.location.pathname).toBe('/chat/chat-1')
    expect(assistant.asked).toEqual([{ question: SUGGESTED_QUESTIONS[0], chatId: undefined }])
  })

  it('opens a source with its exact quote', async () => {
    renderRoutes(routes, '/chat')
    await typeAndSend('How fast is it?')
    fireEvent.click(await screen.findByRole('button', { name: 'Source 1: Route planner' }))
    const panel = await screen.findByRole('dialog')
    expect(within(panel).getByText('“cut p95 latency to 180 ms”')).toBeInTheDocument()
    expect(within(panel).getByText('projects/route-planner.md')).toBeInTheDocument()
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

  it("shows a limit's own message and offers no retry", async () => {
    const assistant = createFakeAssistant()
    assistant.failNext(new Problem('limit-reached', 'Wait a minute and try again.'))
    renderRoutes(routes, '/chat', fakePorts({ assistant }))
    await typeAndSend('One more?')
    expect(await screen.findByText('Wait a minute and try again.')).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Try again' })).not.toBeInTheDocument()
  })

  it('reopens a past chat from the Chats list, showing an unanswered reply as such', async () => {
    const assistant = createFakeAssistant({ chats: [PAST_CHAT] })
    renderRoutes(routes, '/chats', fakePorts({ assistant }))
    fireEvent.click(await screen.findByRole('link', { name: /Earlier question/ }))
    expect(await screen.findByText('That is not in my documents.')).toBeInTheDocument()
    expect(screen.getByText('Not in the documents')).toBeInTheDocument()
  })

  it("says so when a chat is not the person's", async () => {
    renderRoutes(routes, '/chat/someone-elses')
    expect(await screen.findByText('This conversation could not be found')).toBeInTheDocument()
  })

  it('starts over with New chat from inside a chat', async () => {
    const { router } = renderRoutes(routes, '/chat')
    await typeAndSend('First?')
    await screen.findByText(FAKE_ANSWER.text)
    await act(() => router.navigate('/chat'))
    expect(await screen.findByText('What would you like to know?')).toBeInTheDocument()
    expect(screen.queryByText(FAKE_ANSWER.text)).not.toBeInTheDocument()
  })

  it('lists recent chats on Home', async () => {
    const assistant = createFakeAssistant({ chats: [PAST_CHAT] })
    renderRoutes(routes, '/', fakePorts({ assistant }))
    const list = await screen.findByRole('list', { name: 'Recent chats' })
    expect(within(list).getByText('Earlier question')).toBeInTheDocument()
  })
})
