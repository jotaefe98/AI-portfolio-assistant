import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { titleFor, type Chat, type Message } from '../domain/conversation'
import { asProblem, type Problem } from '../domain/problems'
import { CHATS_KEY } from './useChats'
import { USAGE_KEY } from './useUsage'
import { usePorts } from './portsContext'

export const chatKey = (id: string) => ['chat', id] as const

/** A message as shown: a question can still be on its way, or have failed to send. */
export type MessageView = Message & {
  delivery?: 'sending' | 'failed'
  /** The answer that just arrived on this screen (written out as if streamed). */
  fresh?: boolean
}

export interface ConversationView {
  status: 'new' | 'loading' | 'ready' | 'not-found' | 'error'
  title: string | null
  messages: MessageView[]
  /** True while a question waits for its answer. */
  thinking: boolean
  /** Why the last question failed, if it did. */
  problem: Problem | null
  ask: (question: string) => void
  /** Sends the failed question again. */
  retry: () => void
  /** Loads the chat again after a loading error. */
  reload: () => void
}

/**
 * One conversation: an existing chat (by id) or a new one. The question shows at once;
 * the first answer of a new chat gives it an id, reported through `onChatStarted`.
 */
export function useConversation(
  chatId: string | undefined,
  { onChatStarted }: { onChatStarted?: (id: string) => void } = {},
): ConversationView {
  const { assistant } = usePorts()
  const queryClient = useQueryClient()
  const [startedId, setStartedId] = useState<string | null>(null)
  const [failed, setFailed] = useState<{ question: string; problem: Problem } | null>(null)
  // The text of the answer that arrived while this screen was open, to write it out.
  const [freshAnswer, setFreshAnswer] = useState<string | null>(null)
  const id = chatId ?? startedId ?? undefined

  const chat = useQuery({
    queryKey: chatKey(id ?? 'new'),
    queryFn: ({ signal }) => assistant.chat(id!, signal),
    enabled: id !== undefined,
    retry: false,
  })

  const asking = useMutation({
    mutationFn: (question: string) => assistant.ask(question, id),
    onMutate: () => setFailed(null),
    onSuccess: (asked, question) => {
      setFreshAnswer(asked.answer.text)
      queryClient.setQueryData<Chat>(chatKey(asked.chatId), (old) => ({
        id: asked.chatId,
        title: old?.title ?? titleFor(question),
        messages: [...(old?.messages ?? []), { role: 'user', text: question }, asked.answer],
      }))
      void queryClient.invalidateQueries({ queryKey: CHATS_KEY })
      if (id === undefined) {
        setStartedId(asked.chatId)
        onChatStarted?.(asked.chatId)
      }
    },
    onError: (error, question) => setFailed({ question, problem: asProblem(error) }),
    // Every question counts against the limits, answered or not: the usage ring follows.
    // Not awaited: the question is done once answered, not once the ring has refreshed
    // (awaiting it showed the question again under its answer while the ring loaded).
    onSettled: () => {
      void queryClient.invalidateQueries({ queryKey: USAGE_KEY })
    },
  })

  const messages: MessageView[] = [...(chat.data?.messages ?? [])]
  const last = messages.at(-1)
  if (last?.role === 'assistant' && last.text === freshAnswer) {
    messages[messages.length - 1] = { ...last, fresh: true }
  }
  if (asking.isPending && asking.variables) {
    messages.push({ role: 'user', text: asking.variables, delivery: 'sending' })
  } else if (failed) {
    messages.push({ role: 'user', text: failed.question, delivery: 'failed' })
  }

  let status: ConversationView['status'] = 'ready'
  if (id === undefined) status = 'new'
  else if (chat.isPending) status = 'loading'
  else if (chat.isError) status = asProblem(chat.error).kind === 'not-found' ? 'not-found' : 'error'

  return {
    status,
    title: chat.data?.title ?? null,
    messages,
    thinking: asking.isPending,
    problem: failed?.problem ?? null,
    ask: (question) => {
      if (!asking.isPending) asking.mutate(question.trim())
    },
    retry: () => {
      if (failed && !asking.isPending) asking.mutate(failed.question)
    },
    reload: () => void chat.refetch(),
  }
}
