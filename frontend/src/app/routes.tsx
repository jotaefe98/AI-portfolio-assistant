import { Navigate, type RouteObject } from 'react-router'
import { AppLayout } from '../ui/layout/AppLayout'
import { RequireSession } from '../ui/layout/RequireSession'
import { ChatScreen } from '../ui/screens/ChatScreen'
import { ChatsScreen } from '../ui/screens/ChatsScreen'
import { HomeScreen } from '../ui/screens/HomeScreen'
import { LoginScreen } from '../ui/screens/LoginScreen'
import { SettingsScreen } from '../ui/screens/SettingsScreen'
import { StatusScreen } from '../ui/screens/StatusScreen'

export const routes: RouteObject[] = [
  { path: 'login', element: <LoginScreen /> },
  { path: 'status', element: <StatusScreen /> },
  {
    element: (
      <RequireSession>
        <AppLayout />
      </RequireSession>
    ),
    children: [
      { index: true, element: <HomeScreen /> },
      { path: 'chat/:chatId?', element: <ChatScreen /> },
      { path: 'chats', element: <ChatsScreen /> },
      { path: 'settings', element: <SettingsScreen /> },
    ],
  },
  { path: '*', element: <Navigate to="/" replace /> },
]
