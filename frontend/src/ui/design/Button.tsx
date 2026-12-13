import type { ButtonHTMLAttributes, ReactNode } from 'react'
import { cx } from './cx'
import { Icon, type IconName } from './Icon'

type Variant = 'primary' | 'secondary' | 'ghost' | 'danger'

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: Variant
  icon?: IconName
  children?: ReactNode
}

const VARIANTS: Record<Variant, string> = {
  primary: 'bg-action text-white hover:bg-action-strong shadow-lg shadow-action/25',
  secondary: 'bg-ink-800 text-fg hover:bg-ink-700 ring-1 ring-line',
  ghost: 'text-fg-muted hover:text-fg hover:bg-ink-800',
  danger: 'bg-danger/10 text-danger hover:bg-danger/20 ring-1 ring-danger/40',
}

/** A pill button. With only an icon, give it an aria-label. */
export function Button({
  variant = 'primary',
  icon,
  children,
  className,
  type = 'button',
  ...props
}: ButtonProps) {
  return (
    <button
      type={type}
      className={cx(
        'inline-flex items-center justify-center gap-2 rounded-full text-sm font-medium',
        'transition-colors duration-150 disabled:pointer-events-none disabled:opacity-40',
        children ? 'h-11 px-5' : 'size-11',
        VARIANTS[variant],
        className,
      )}
      {...props}
    >
      {icon && <Icon name={icon} />}
      {children}
    </button>
  )
}
