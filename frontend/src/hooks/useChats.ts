import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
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

/** Deletes a chat. It leaves the list at once; the list is then checked with the API. */
export function useDeleteChat(): (id: string) => Promise<void> {
  const { assistant } = usePorts()
  const queryClient = useQueryClient()
  const mutation = useMutation({
    mutationFn: (id: string) => assistant.deleteChat(id),
    onSuccess: (_, id) => {
      queryClient.setQueryData<ChatSummary[]>(CHATS_KEY, (chats) => chats?.filter((c) => c.id !== id))
      queryClient.removeQueries({ queryKey: ['chat', id] })
    },
    onSettled: () => queryClient.invalidateQueries({ queryKey: CHATS_KEY }),
  })
  return async (id) => {
    await mutation.mutateAsync(id)
  }
}
