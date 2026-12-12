import { useSession } from '../../hooks/useSession'
import { Card } from '../design/Card'
import { Wordmark } from '../design/Wordmark'

export function HomeScreen() {
  const session = useSession()
  const me = session.status === 'signed-in' ? session.me : null
  return (
    <div className="mx-auto w-full max-w-3xl px-5 pt-safe md:px-8 md:pt-10">
      <header className="mt-4 mb-6 md:hidden">
        <Wordmark />
      </header>
      <Card tone="gradient" className="p-6">
        <p className="text-sm text-white/80">{me ? `Hi ${me.name}, from ${me.company}` : 'Welcome'}</p>
        <h1 className="mt-1 text-2xl font-semibold tracking-tight">Ask Jotabot about the candidate</h1>
        <p className="mt-2 text-sm text-white/85">
          Every answer comes from the candidate&apos;s own documents, with its sources.
        </p>
      </Card>
    </div>
  )
}
