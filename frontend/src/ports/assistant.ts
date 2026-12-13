import type { Asked, Chat, ChatSummary } from '../domain/conversation'
import type { Usage } from '../domain/usage'

export interface AssistantPort {
  /** Asks a question; without a chat id it starts a new chat. */
  ask(question: string, chatId?: string): Promise<Asked>
  /** The person's chats, most recently active first. */
  chats(signal?: AbortSignal): Promise<ChatSummary[]>
  /** One chat with every message. Fails as 'not-found' if it is not theirs. */
  chat(id: string, signal?: AbortSignal): Promise<Chat>
  /** Deletes one of the person's chats. Fails as 'not-found' if it is not theirs. */
  deleteChat(id: string): Promise<void>
  /** The person's own questions and spend today, against their limits. */
  usage(signal?: AbortSignal): Promise<Usage>
}
