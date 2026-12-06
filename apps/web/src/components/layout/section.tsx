import type {
  ComponentPropsWithoutRef,
  ReactNode
} from 'react'

import { cn } from '@/lib/utils'

type Props = ComponentPropsWithoutRef<'section'> & {
  title?: ReactNode
  description?: ReactNode
  actions?: ReactNode
  contentClassName?: string
  /** Добавляет стандартный вертикальный отступ страницы (py-10 md:py-14). */
  padded?: boolean
}

export function Section({
  children,
  title,
  description,
  actions,
  className,
  contentClassName,
  padded = false,
  ...sectionProps
}: Props) {
  const hasHeader = Boolean(title || description || actions)

  return (
    <section
      {...sectionProps}
      className={cn('space-y-4', padded && 'py-10 md:py-14', className)}
    >
      {hasHeader ? (
        <header className="flex items-start justify-between gap-4">
          <div className="space-y-1">
            {title ? (
              <h2 className="text-lg font-medium text-foreground">{title}</h2>
            ) : null}
            {description ? (
              <p className="text-sm text-muted-foreground">{description}</p>
            ) : null}
          </div>
          {actions ? <div className="shrink-0">{actions}</div> : null}
        </header>
      ) : null}

      <div className={cn(contentClassName)}>{children}</div>
    </section>
  )
}
