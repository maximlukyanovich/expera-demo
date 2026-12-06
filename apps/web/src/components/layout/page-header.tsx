import type { ReactNode } from 'react'

import { cn } from '@/lib/utils'

type Props = {
  title: ReactNode
  description?: ReactNode
  actions?: ReactNode
  className?: string
}

export function PageHeader({
  title, description, actions, className
}: Props) {
  return (
    <div className={cn('flex items-start justify-between gap-4', className)}>
      <div className="space-y-2">
        <h1 className="text-3xl font-semibold leading-10 tracking-tight text-foreground">
          {title}
        </h1>
        {description ? (
          <p className="text-lg leading-8 text-muted-foreground">{description}</p>
        ) : null}
      </div>

      {actions ? <div className="shrink-0">{actions}</div> : null}
    </div>
  )
}
