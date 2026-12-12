import { useLogOut } from '../../hooks/useSession'
import { Button } from '../design/Button'
import { Page } from '../layout/Page'

export function SettingsScreen() {
  const { logOut, pending } = useLogOut()
  return (
    <Page title="Settings">
      <Button variant="secondary" icon="logout" onClick={logOut} disabled={pending}>
        Log out
      </Button>
    </Page>
  )
}
