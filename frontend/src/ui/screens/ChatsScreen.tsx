import { useNavigate } from 'react-router'
import { useChats } from '../../hooks/useChats'
import { Button } from '../design/Button'
import { ChatList } from '../chat/ChatList'
import { Page } from '../layout/Page'

export function ChatsScreen() {
  const navigate = useNavigate()
  const chats = useChats()
  return (
    <Page title="Chats">
      {chats.status === 'loading' && <div className="h-40 animate-pulse rounded-card bg-ink-850" />}
      {chats.status === 'error' && (
        <Button variant="secondary" onClick={chats.retry}>
          Load chats again
        </Button>
      )}
      {chats.status === 'ready' &&
        (chats.chats.length > 0 ? (
          <ChatList label="All chats" chats={chats.chats} />
        ) : (
          <div className="flex flex-col items-start gap-4">
            <p className="text-fg-muted">No conversations yet.</p>
            <Button icon="plus" onClick={() => navigate('/chat')}>
              New chat
            </Button>
          </div>
        ))}
    </Page>
  )
}
