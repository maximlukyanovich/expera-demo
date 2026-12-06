import type {
  ReactNode, Ref
} from 'react'

import { cn } from '@/lib/utils'

type InfoNoticeVariant = 'info' | 'warning' | 'neutral' | 'destructive'

type Props = {
  children: ReactNode
  icon?: ReactNode
  variant?: InfoNoticeVariant
  className?: string
  id?: string
  /** `alert` — чтобы скринридер объявил появившуюся ошибку. */
  role?: string
  /** `-1` делает плашку целью программного фокуса (скролл к ошибке). */
  tabIndex?: number
  ref?: Ref<HTMLDivElement>
}

const variantClassName: Record<InfoNoticeVariant, string> = {
  info: 'border-brand/25 bg-brand/5 text-foreground',
  warning: 'border-amber-300 bg-amber-50 text-amber-800 dark:border-amber-700 dark:bg-amber-950/30 dark:text-amber-300',
  neutral: 'border-border bg-muted/30 text-muted-foreground',
  destructive: 'border-destructive/40 bg-destructive/10 text-destructive',
}

export function InfoNotice({
  children,
  icon,
  variant = 'info',
  className,
  id,
  role,
  tabIndex,
  ref,
}: Props) {
  return (
    <div
      ref={ref}
      id={id}
      role={role}
      tabIndex={tabIndex}
      className={cn(
        'flex items-start gap-2 rounded-md border px-3 py-2 text-sm',
        // scroll-mt — на случай скролла к плашке под липкой шапкой.
        'scroll-mt-[calc(var(--app-header-height)+1rem)]',
        variantClassName[variant],
        className
      )}
    >
      {icon ? <span className="mt-0.5 shrink-0">{icon}</span> : null}
      <span>{children}</span>
    </div>
  )
}
