import type { ReactNode } from 'react'

import { cn } from '@/lib/utils'

type Props = {
  title: ReactNode
  description: ReactNode
  className?: string
}

/**
 * Карточка «заголовок + пояснение» для лендинговых секций.
 *
 * Раньше жила как `HowStepCard` в `components/home/` — переехала под нейтральным
 * именем, когда понадобилась и на `/partners`: импортировать компонент одной
 * фичи из другой значило бы связать их между собой.
 */
export function FeatureCard({
  title,
  description,
  className
}: Props) {
  return (
    <div
      className={cn(
        'rounded-lg border border-border bg-card p-5 shadow-(--elevation-1)',
        className
      )}
    >
      <p className="text-sm font-semibold">{title}</p>
      <p className="mt-2 text-sm text-muted-foreground">{description}</p>
    </div>
  )
}
