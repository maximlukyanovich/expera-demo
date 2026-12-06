import type { ReactNode } from 'react'

import { cn } from '@/lib/utils'

type Props = {
  title: ReactNode
  description?: ReactNode
  className?: string
}

/**
 * Заголовок секции лендинга: крупный `h2` с необязательным описанием.
 *
 * Отдельно от `Section title=` намеренно: тот рендерит мелкий `text-lg` и на
 * него завязаны служебные страницы (ошибки, партнёрский redeem, сертификаты) —
 * менять его нельзя.
 */
export function SectionHeading({
  title, description, className
}: Props) {
  return (
    <div className={cn('max-w-2xl', className)}>
      <h2 className="text-2xl font-semibold tracking-tight md:text-3xl">
        {title}
      </h2>
      {description ? (
        <p className="mt-2 text-sm text-muted-foreground">{description}</p>
      ) : null}
    </div>
  )
}
