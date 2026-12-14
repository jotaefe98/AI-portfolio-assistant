/** Three dots that bounce in turn, like someone typing, while Jotabot works. */
export function ThinkingDots({ label = 'Jotabot is thinking' }: { label?: string }) {
  return (
    <span role="status" aria-label={label} className="inline-flex h-5 items-center gap-1.5">
      {[0, 160, 320].map((delay) => (
        <span
          key={delay}
          className="animate-typing-dot size-2 rounded-full bg-fg-muted"
          style={{ animationDelay: `${delay}ms` }}
        />
      ))}
    </span>
  )
}
