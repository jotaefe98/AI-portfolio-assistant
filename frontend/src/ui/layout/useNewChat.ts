import { useLocation, useNavigate } from 'react-router'

/**
 * Goes to a new chat. On the new-chat page already, it does nothing, so a question being
 * typed is kept.
 */
export function useNewChat(): () => void {
  const navigate = useNavigate()
  const location = useLocation()
  return () => {
    if (location.pathname !== '/') navigate('/')
  }
}
