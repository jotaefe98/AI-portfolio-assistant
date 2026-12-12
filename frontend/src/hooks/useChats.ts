import { useQuery } from '@tanstack/react-query'
import type { ChatSummary } from '../domain/conversation'
import { usePorts } from './portsContext'

export const CHATS_KEY = ['chats'] as const

export type ChatsView =
  | { status: 'loading' }
  | { status: 'ready'; chats: ChatSummary[] }
  | { status: 'error'; retry: () => void }

/** The person's past chats, most recently active first. */
export function useChats(): ChatsView {
  const { assistant } = usePorts()
  const query = useQuery({ queryKey: CHATS_KEY, queryFn: ({ signal }) => assistant.chats(signal) })
  if (query.isPending) return { status: 'loading' }
  if (query.isError) return { status: 'error', retry: () => void query.refetch() }
  return { status: 'ready', chats: query.data }
}
