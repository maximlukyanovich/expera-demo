import { ArrowRight } from 'lucide-react'

import { cn } from '@/lib/utils'

type Props = {
  title: string
  certificate: string
  steps: string[]
  footnote: string
  className?: string
}

/**
 * Числовой пример: что партнёр получает с сертификата и сколько удерживает
 * платформа. Конкретная ставка комиссии здесь не заявляется — об этом сноска.
 */
export function PartnersExampleCard({
  title,
  certificate,
  steps,
  footnote,
  className
}: Props) {
  return (
    <div
      className={cn(
        'flex h-full flex-col rounded-lg border border-border bg-card p-5 shadow-(--elevation-1)',
        className
      )}
    >
      <p className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">
        {title}
      </p>
      <p className="mt-3 text-sm font-semibold">{certificate}</p>

      <ol className="mt-3 flex flex-col gap-2">
        {steps.map((step) => (
          <li key={step} className="flex items-start gap-2 text-sm">
            <ArrowRight
              className="mt-0.5 size-4 shrink-0 text-muted-foreground"
              aria-hidden="true"
            />
            <span>{step}</span>
          </li>
        ))}
      </ol>

      <p className="mt-auto pt-4 text-xs text-muted-foreground">{footnote}</p>
    </div>
  )
}
