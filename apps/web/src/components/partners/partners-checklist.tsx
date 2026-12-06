import { Check } from 'lucide-react'

import { cn } from '@/lib/utils'

type Props = {
  title?: string
  description?: string
  items: string[]
  className?: string
}

/**
 * Список условий с галочками. Используется и для «важных условий», и для
 * контроля качества — единственное, что их различает, это заголовок.
 */
export function PartnersChecklist({
  title,
  description,
  items,
  className
}: Props) {
  return (
    <div
      className={cn(
        'flex h-full flex-col rounded-lg border border-border bg-card p-5 shadow-(--elevation-1)',
        className
      )}
    >
      {title ? (
        <p className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">
          {title}
        </p>
      ) : null}

      {/* Отступ только когда сверху есть заголовок: иначе он ложится поверх
          собственного padding карточки и выглядит лишним. */}
      {description ? (
        <p className={cn('text-sm text-muted-foreground', title && 'mt-3')}>
          {description}
        </p>
      ) : null}

      <ul className={cn('flex flex-col gap-2.5', (title || description) && 'mt-3')}>
        {items.map((item) => (
          <li key={item} className="flex items-start gap-2 text-sm">
            <Check
              className="mt-0.5 size-4 shrink-0 text-brand"
              aria-hidden="true"
            />
            <span>{item}</span>
          </li>
        ))}
      </ul>
    </div>
  )
}
