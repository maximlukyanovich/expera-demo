import { cn } from '@/lib/utils'

type Props = {
  steps: string[]
  className?: string
}

/**
 * Нумерованные шаги работы с платформой.
 *
 * Список — `<ol>`, поэтому порядок доступен скринридеру и без кружков с
 * цифрами: они здесь оформление, а не единственный носитель смысла.
 */
export function PartnersSteps({
  steps, className
}: Props) {
  return (
    <ol className={cn('flex flex-col gap-3', className)}>
      {steps.map((step, index) => (
        <li
          key={step}
          className="flex items-center gap-3 rounded-md border border-border bg-card p-4 shadow-(--elevation-1)"
        >
          <span
            className="flex size-7 shrink-0 items-center justify-center rounded-full bg-primary text-xs font-semibold text-primary-foreground"
            aria-hidden="true"
          >
            {index + 1}
          </span>
          <span className="text-sm">{step}</span>
        </li>
      ))}
    </ol>
  )
}
