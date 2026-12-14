import { z } from 'zod'
import type { Answer, Message, Source } from '../../domain/conversation'
import type { AssistantPort } from '../../ports/assistant'
import type { HttpClient } from './client'

const citation = z.object({
  chunk_id: z.string(),
  document_title: z.string(),
  source: z.string(),
  quote: z.string(),
  // Absent from older servers' answers.
  kind: z.string().default(''),
  section: z.string().default(''),
  context: z.string().default(''),
})
const confidence = z.enum(['low', 'medium', 'high'])

const askResponse = z.object({
  session_id: z.string(),
  answered: z.boolean(),
  answer: z.string(),
  confidence,
  citations: z.array(citation),
})

const chatSummary = z.object({ id: z.string(), title: z.string(), updated_at: z.string() })

const message = z.object({
  role: z.enum(['user', 'assistant']),
  text: z.string(),
  answered: z.boolean().nullable().optional(),
  confidence: confidence.nullable().optional(),
  citations: z.array(citation).default([]),
})

const usageResponse = z.object({
  questions_last_minute: z.number(),
  questions_per_minute: z.number(),
  questions_today: z.number(),
  questions_per_day: z.number(),
  spend_today_usd: z.number(),
  daily_spend_limit_usd: z.number(),
  resets_at: z.string(),
})

const chatResponse = z.object({ id: z.string(), title: z.string(), messages: z.array(message) })

function toSource(c: z.infer<typeof citation>): Source {
  return {
    chunkId: c.chunk_id,
    documentTitle: c.document_title,
    source: c.source,
    quote: c.quote,
    kind: c.kind,
    section: c.section,
    context: c.context,
  }
}

function toMessage(m: z.infer<typeof message>): Message {
  if (m.role === 'user') return { role: 'user', text: m.text }
  const answer: Answer = {
    role: 'assistant',
    text: m.text,
    answered: m.answered ?? true,
    confidence: m.confidence ?? 'medium',
    sources: m.citations.map(toSource),
  }
  return answer
}

export function createAssistantHttp(client: HttpClient): AssistantPort {
  return {
    async ask(question, chatId) {
      const body = await client.request('POST', '/api/ask', {
        body: chatId ? { question, session_id: chatId } : { question },
        schema: askResponse,
      })
      return {
        chatId: body.session_id,
        answer: {
          role: 'assistant',
          text: body.answer,
          answered: body.answered,
          confidence: body.confidence,
          sources: body.citations.map(toSource),
        },
      }
    },
    async chats(signal) {
      const body = await client.request('GET', '/api/chats', { schema: z.array(chatSummary), signal })
      return body.map((c) => ({ id: c.id, title: c.title, updatedAt: new Date(c.updated_at) }))
    },
    async chat(id, signal) {
      const body = await client.request('GET', `/api/chats/${encodeURIComponent(id)}`, {
        schema: chatResponse,
        signal,
      })
      return { id: body.id, title: body.title, messages: body.messages.map(toMessage) }
    },
    async deleteChat(id) {
      await client.request('DELETE', `/api/chats/${encodeURIComponent(id)}`)
    },
    async usage(signal) {
      const body = await client.request('GET', '/api/usage', { schema: usageResponse, signal })
      return {
        questionsLastMinute: body.questions_last_minute,
        questionsPerMinute: body.questions_per_minute,
        questionsToday: body.questions_today,
        questionsPerDay: body.questions_per_day,
        spendTodayUsd: body.spend_today_usd,
        dailySpendLimitUsd: body.daily_spend_limit_usd,
        resetsAt: new Date(body.resets_at),
      }
    },
  }
}
