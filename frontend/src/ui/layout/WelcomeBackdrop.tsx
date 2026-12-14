/**
 * Behind the login card: soft lights in the brand's colours drifting slowly over a faint
 * grid. Purely decorative; with reduced motion the lights stay still.
 */
export function WelcomeBackdrop() {
  return (
    <div aria-hidden className="pointer-events-none fixed inset-0 overflow-hidden bg-ink-950">
      <div className="animate-aurora-a absolute -top-[30vmax] -left-[20vmax] size-[80vmax] rounded-full bg-[radial-gradient(circle,rgb(139_92_246/0.42),transparent_60%)] blur-3xl" />
      <div className="animate-aurora-b absolute -right-[25vmax] -bottom-[35vmax] size-[85vmax] rounded-full bg-[radial-gradient(circle,rgb(79_124_255/0.34),transparent_60%)] blur-3xl" />
      <div className="animate-aurora-c absolute top-[20%] left-[30%] size-[50vmax] rounded-full bg-[radial-gradient(circle,rgb(99_102_241/0.22),transparent_60%)] blur-3xl" />
      <div className="bg-fine-grid absolute inset-0" />
      <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_center,transparent_40%,rgb(5_6_20/0.7)_100%)]" />
    </div>
  )
}
