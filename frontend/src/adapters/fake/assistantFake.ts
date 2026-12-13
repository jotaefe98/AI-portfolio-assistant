import { titleFor, type Answer, type Chat, type ChatSummary } from '../../domain/conversation'
import { Problem, defaultMessage } from '../../domain/problems'
import { nextUtcMidnight, type Usage } from '../../domain/usage'
import type { AssistantPort } from '../../ports/assistant'

export interface FakeAssistant extends AssistantPort {
  /** Questions asked so far, in order. */
  readonly asked: Array<{ question: string; chatId?: string }>
  /** Makes the next question fail with this problem. */
  failNext(problem: Problem): void
}

export const FAKE_ANSWER: Answer = {
  role: 'assistant',
  text: 'Sam cut p95 latency to 180 ms by caching the routing graph.',
  answered: true,
  confidence: 'high',
  sources: [
    {
      chunkId: 'chunk-1',
      documentTitle: 'Route planner',
      source: 'projects/route-planner.md',
      quote: 'cut p95 latency to 180 ms',
      kind: 'project',
      section: 'Results',
      context: 'Caching the routing graph cut p95 latency to 180 ms, down from 900 ms.',
    },
  ],
}

export const FAKE_USAGE: Usage = {
  questionsLastMinute: 1,
  questionsPerMinute: 5,
  questionsToday: 12,
  questionsPerDay: 60,
  spendTodayUsd: 0.0042,
  dailySpendLimitUsd: 0.5,
  resetsAt: nextUtcMidnight(new Date()),
}

/** An assistant without a backend: answers every question the same way, keeps chats. */
export function createFakeAssistant({
  answer = FAKE_ANSWER,
  chats = [],
  usage = FAKE_USAGE,
}: { answer?: Answer; chats?: Chat[]; usage?: Usage } = {}): FakeAssistant {
  const stored = new Map(chats.map((chat) => [chat.id, { ...chat, updatedAt: new Date() }]))
  const asked: FakeAssistant['asked'] = []
  let nextProblem: Problem | null = null
  let counter = 0
  return {
    asked,
    failNext(problem) {
      nextProblem = problem
    },
    async ask(question, chatId) {
      asked.push({ question, chatId })
      if (nextProblem) {
        const problem = nextProblem
        nextProblem = null
        throw problem
      }
      const id = chatId ?? `chat-${++counter}`
      const chat = stored.get(id) ?? { id, title: titleFor(question), messages: [], updatedAt: new Date() }
      chat.messages = [...chat.messages, { role: 'user', text: question }, answer]
      chat.updatedAt = new Date()
      stored.set(id, chat)
      return { chatId: id, answer }
    },
    async chats(): Promise<ChatSummary[]> {
      return [...stored.values()]
        .sort((a, b) => b.updatedAt.getTime() - a.updatedAt.getTime())
        .map(({ id, title, updatedAt }) => ({ id, title, updatedAt }))
    },
    async chat(id) {
      const chat = stored.get(id)
      if (!chat) throw new Problem('not-found', defaultMessage('not-found'))
      return { id: chat.id, title: chat.title, messages: chat.messages }
    },
    async deleteChat(id) {
      if (!stored.delete(id)) throw new Problem('not-found', defaultMessage('not-found'))
    },
    async usage() {
      return usage
    },
  }
}
