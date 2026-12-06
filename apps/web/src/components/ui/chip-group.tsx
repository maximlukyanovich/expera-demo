'use client'

import * as React from 'react'

import {
  OptionPickerButton, optionPickerAppearance
} from '@/components/ui/option-picker-button'
import { cn } from '@/lib/utils'

export type ChipGroupItem = {
  value: string
  label: string
  /** Цена или надбавка справа от подписи. У базового значения пусто. */
  annotation?: string | null
  disabled?: boolean
  /** Читаемый ключ для testid, когда value — непригодный для чтения id. */
  testValue?: string
}

type Props = {
  label: string
  items: ChipGroupItem[]
  value: string | null
  onChange: (value: string) => void
  /**
   * Значение единственное: показываем его как факт, без выбора.
   *
   * Не `disabled` у элементов: тот читается как «недоступно» и гасит контраст,
   * а здесь значение как раз действующее — просто менять его не на что.
   */
  readOnly?: boolean
  size?: 'sm' | 'md'
  testId?: string
  className?: string
}

const ARROWS_NEXT = new Set([
  'ArrowRight',
  'ArrowDown'
])
const ARROWS_PREV = new Set([
  'ArrowLeft',
  'ArrowUp'
])

// Группа чипов-переключателей: заголовок, подсказка и запертое состояние.
// Собрана поверх OptionPickerButton, чтобы вид чипа оставался в одном месте.
export function ChipGroup({
  label,
  items,
  value,
  onChange,
  readOnly = false,
  size = 'md',
  testId,
  className,
}: Props) {
  const refs = React.useRef<(HTMLButtonElement | null)[]>([])

  const focusEnabled = (from: number, step: number) => {
    const total = items.length
    for (let offset = 1; offset <= total; offset += 1) {
      const index = (from + step * offset + total * offset) % total
      if (!items[index]?.disabled) {
        refs.current[index]?.focus()
        onChange(items[index].value)
        return
      }
    }
  }

  const handleKeyDown = (event: React.KeyboardEvent<HTMLButtonElement>, index: number) => {
    if (ARROWS_NEXT.has(event.key)) {
      event.preventDefault()
      focusEnabled(index, 1)
      return
    }
    if (ARROWS_PREV.has(event.key)) {
      event.preventDefault()
      focusEnabled(index, -1)
    }
  }

  // Индекс, который держит tabIndex=0: выбранный, иначе первый доступный.
  const activeIndex = Math.max(
    0,
    items.findIndex((item) => item.value === value)
  )

  return (
    <div className={cn('flex flex-col gap-2', className)} data-testid={testId}>
      <span className="text-sm text-foreground">{label}</span>

      <div
        role={readOnly ? undefined : 'radiogroup'}
        aria-label={readOnly ? undefined : label}
        className="flex flex-wrap gap-2"
      >
        {readOnly ? items.map((item) => (
          // Ни роли переключателя, ни обхода стрелками: выбирать не из чего,
          // и объявлять это радиогруппой значило бы обещать выбор, которого нет.
          <span
            key={item.value}
            className={optionPickerAppearance({
              selected: item.value === value,
              size,
              readOnly: true,
              className: 'items-baseline gap-2',
            })}
            data-testid={testId ? `${testId}-${item.testValue ?? item.value}` : undefined}
          >
            <span>{item.label}</span>
            {item.annotation ? (
              <span className="text-xs font-normal text-muted-foreground">
                {item.annotation}
              </span>
            ) : null}
          </span>
        )) : items.map((item, index) => (
          <OptionPickerButton
            key={item.value}
            ref={(node) => {
              refs.current[index] = node
            }}
            role="radio"
            aria-checked={item.value === value}
            tabIndex={index === activeIndex ? 0 : -1}
            selected={item.value === value}
            disabled={item.disabled}
            size={size}
            onKeyDown={(event) => handleKeyDown(event, index)}
            onClick={() => onChange(item.value)}
            data-testid={testId ? `${testId}-${item.testValue ?? item.value}` : undefined}
            className="items-baseline gap-2"
          >
            <span>{item.label}</span>
            {item.annotation ? (
              <span className="text-xs font-normal text-muted-foreground">
                {item.annotation}
              </span>
            ) : null}
          </OptionPickerButton>
        ))}
      </div>
    </div>
  )
}
