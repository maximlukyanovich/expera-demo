import {
  ArrowDown, ArrowRight
} from 'lucide-react'

import { cn } from '@/lib/utils'

type Props = {
  steps: string[]
  className?: string
}

/**
 * Цепочка «в чём идея»: на узких экранах — вертикально со стрелками вниз,
 * от `sm` — в строку со стрелками вправо. Стрелки декоративные, порядок
 * читается из самого текста.
 */
export function PartnersIdeaFlow({
  steps, className
}: Props) {
  return (
    <ol className={cn('flex flex-col gap-2 sm:flex-row sm:items-stretch', className)}>
      {steps.map((step, index) => (
        <li
          key={step}
          className="flex flex-col items-center gap-2 sm:flex-1 sm:flex-row sm:items-stretch"
        >
          <div className="flex w-full flex-1 items-center justify-center rounded-md border border-border bg-card px-4 py-3 text-center text-sm font-medium shadow-(--elevation-1)">
            {step}
          </div>

          {index < steps.length - 1 ? (
            <>
              <ArrowDown
                className="size-4 shrink-0 text-muted-foreground sm:hidden"
                aria-hidden="true"
              />
              <ArrowRight
                className="hidden size-4 shrink-0 self-center text-muted-foreground sm:block"
                aria-hidden="true"
              />
            </>
          ) : null}
        </li>
      ))}
    </ol>
  )
}
