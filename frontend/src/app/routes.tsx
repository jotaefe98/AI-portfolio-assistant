import type { RouteObject } from 'react-router'
import { AppLayout } from '../ui/layout/AppLayout'
import { ChatScreen } from '../ui/screens/ChatScreen'
import { ChatsScreen } from '../ui/screens/ChatsScreen'
import { HomeScreen } from '../ui/screens/HomeScreen'
import { SettingsScreen } from '../ui/screens/SettingsScreen'
import { StatusScreen } from '../ui/screens/StatusScreen'

export const routes: RouteObject[] = [
  {
    element: <AppLayout />,
    children: [
      { index: true, element: <HomeScreen /> },
      { path: 'chat/:chatId?', element: <ChatScreen /> },
      { path: 'chats', element: <ChatsScreen /> },
      { path: 'settings', element: <SettingsScreen /> },
    ],
  },
  { path: 'status', element: <StatusScreen /> },
]
