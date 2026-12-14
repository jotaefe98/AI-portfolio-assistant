import { describe, expect, it, vi } from 'vitest'
import { createAssistantHttp } from './assistantHttp'
import { createHttpClient } from './client'

const json = (body: unknown) => new Response(JSON.stringify(body), { status: 200 })
const CITATION = { chunk_id: 'c1', document_title: 'Career', source: 'career.md', quote: '180 ms' }

describe('the assistant adapter', () => {
  it('asks in an existing chat and maps the answer', async () => {
    const fetchFn = vi.fn(async () =>
      json({ session_id: 's1', answered: true, answer: 'Fast.', confidence: 'high', citations: [CITATION] }),
    )
    const assistant = createAssistantHttp(createHttpClient('http://api.test', fetchFn))
    const asked = await assistant.ask('How fast?', 's1')
    expect(asked).toEqual({
      chatId: 's1',
      answer: {
        role: 'assistant',
        text: 'Fast.',
        answered: true,
        confidence: 'high',
        sources: [
          { chunkId: 'c1', documentTitle: 'Career', source: 'career.md', quote: '180 ms', kind: '', section: '', context: '' },
        ],
      },
    })
    expect(fetchFn).toHaveBeenCalledWith(
      'http://api.test/api/ask',
      expect.objectContaining({ body: '{"question":"How fast?","session_id":"s1"}' }),
    )
  })

  it('deletes a chat with DELETE, and a missing one is not found', async () => {
    const fetchFn = vi.fn(async () => new Response(null, { status: 204 }))
    const assistant = createAssistantHttp(createHttpClient('http://api.test', fetchFn))
    await expect(assistant.deleteChat('s 1')).resolves.toBeUndefined()
    expect(fetchFn).toHaveBeenCalledWith('http://api.test/api/chats/s%201', expect.objectContaining({ method: 'DELETE' }))

    const missing = createAssistantHttp(
      createHttpClient('http://api.test', async () => new Response('{"detail":"x"}', { status: 404 })),
    )
    await expect(missing.deleteChat('s2')).rejects.toMatchObject({ kind: 'not-found' })
  })

  it('reads the chat list with real dates', async () => {
    const assistant = createAssistantHttp(
      createHttpClient('http://api.test', async () =>
        json([{ id: 's1', title: 'How fast?', updated_at: '2026-12-12T10:00:00Z' }]),
      ),
    )
    const [chat] = await assistant.chats()
    expect(chat.updatedAt.toISOString()).toBe('2026-12-12T10:00:00.000Z')
  })

  it('reopens a chat with questions and cited answers', async () => {
    const assistant = createAssistantHttp(
      createHttpClient('http://api.test', async () =>
        json({
          id: 's1',
          title: 'How fast?',
          messages: [
            { role: 'user', text: 'How fast?', answered: null, confidence: null, citations: [] },
            { role: 'assistant', text: 'Fast.', answered: true, confidence: 'low', citations: [CITATION] },
          ],
        }),
      ),
    )
    const chat = await assistant.chat('s1')
    expect(chat.messages[0]).toEqual({ role: 'user', text: 'How fast?' })
    expect(chat.messages[1]).toMatchObject({ role: 'assistant', confidence: 'low', sources: [{ chunkId: 'c1' }] })
  })
})
