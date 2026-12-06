import * as React from 'react'

import { cn } from '@/lib/utils'

type Props = Omit<React.ButtonHTMLAttributes<HTMLButtonElement>, 'type'> & {
  selected?: boolean
  size?: 'sm' | 'md'
}

const SIZES = {
  sm: 'px-2.5 py-1 text-xs',
  md: 'px-3 py-2 text-sm',
} as const

type AppearanceOptions = {
  selected?: boolean
  size?: 'sm' | 'md'
  disabled?: boolean
  /** Значение показываем как факт: выбирать не из чего, но и недоступным оно не является. */
  readOnly?: boolean
  className?: string
}

/**
 * Оформление чипа выбора — общий источник для кнопки и для статичного значения.
 *
 * Держим в одном месте, потому что «выбрано, и менять нечего» — это не `disabled`:
 * тот гасит контраст и читается как «недоступно». Отличие только в отсутствии
 * курсора и ховера.
 */
export function optionPickerAppearance({
  selected = false,
  size = 'md',
  disabled = false,
  readOnly = false,
  className,
}: AppearanceOptions): string {
  return cn(
    'inline-flex items-center rounded-sm border transition-all duration-200 ease-out',
    SIZES[size],
    selected
      ? 'border-brand bg-brand/10 text-foreground font-semibold'
      : 'border-border bg-background dark:bg-input/30 text-muted-foreground',
    disabled && 'cursor-not-allowed opacity-50',
    !disabled && !readOnly && 'cursor-pointer hover:shadow-(--elevation-1)',
    className
  )
}

// Радио-подобная кнопка выбора варианта: обрамление, активное/неактивное
// состояние, disabled. Раскладку (inline-flex / justify-between и прочее)
// выбирает вызывающий код через className.
export const OptionPickerButton = React.forwardRef<HTMLButtonElement, Props>(
  function OptionPickerButton({
    selected = false,
    size = 'md',
    disabled,
    className,
    children,
    ...props
  }, ref) {
    return (
      <button
        ref={ref}
        type="button"
        disabled={disabled}
        aria-pressed={selected}
        className={optionPickerAppearance({
          selected,
          size,
          disabled,
          className,
        })}
        {...props}
      >
        {children}
      </button>
    )
  }
)
