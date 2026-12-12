import { Navigate, type RouteObject } from 'react-router'
import { AppShell } from '../ui/layout/AppShell'
import { RequireSession } from '../ui/layout/RequireSession'
import { ChatRoute } from '../ui/screens/ChatScreen'
import { LoginScreen } from '../ui/screens/LoginScreen'
import { SettingsScreen } from '../ui/screens/SettingsScreen'
import { StatusScreen } from '../ui/screens/StatusScreen'

export const routes: RouteObject[] = [
  { path: 'login', element: <LoginScreen /> },
  { path: 'status', element: <StatusScreen /> },
  {
    element: (
      <RequireSession>
        <AppShell />
      </RequireSession>
    ),
    children: [
      // A new chat is the start screen.
      { index: true, element: <ChatRoute /> },
      { path: 'chat/:chatId', element: <ChatRoute /> },
      { path: 'settings', element: <SettingsScreen /> },
    ],
  },
  { path: '*', element: <Navigate to="/" replace /> },
]
