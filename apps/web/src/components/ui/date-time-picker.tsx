'use client'

import { useState } from 'react'
import { format } from 'date-fns'
import {
  enUS,
  ka,
  ru,
} from 'date-fns/locale'
import {
  CalendarIcon,
  ChevronDownIcon,
} from 'lucide-react'

import { Button } from '@/components/ui/button'
import { Calendar } from '@/components/ui/calendar'
import {
  Popover,
  PopoverContent,
  PopoverTrigger,
} from '@/components/ui/popover'
import { cn } from '@/lib/utils'

function resolveDateLocale(locale: string) {
  if (locale === 'en') return enUS
  if (locale === 'ka') return ka
  return ru
}

type Props = {
  value?: Date | null
  onChange: (date: Date | null) => void
  locale?: string
  placeholder?: string
  className?: string
  'aria-invalid'?: boolean
  /** Минимально допустимая дата (более ранние отключены) */
  minDate?: Date
  /** Скрыть инпут времени — показываем только выбор даты. */
  hideTime?: boolean
  /** Скрыть внутренние подписи «Дата»/«Время» — когда форма сама рисует label сверху. */
  hideLabels?: boolean
}

/**
 * DateTimePicker — Calendar с дропдаунами месяца/года + нативный input[type=time].
 * Возвращает Date при выборе даты и времени, либо null.
 */
export function DateTimePicker({
  value,
  onChange,
  locale = 'ru',
  placeholder = 'Выберите дату',
  className,
  'aria-invalid': ariaInvalid,
  minDate,
  hideTime = false,
  hideLabels = false,
}: Props) {
  const dateLocale = resolveDateLocale(locale)
  const [
    open,
    setOpen,
  ] = useState(false)

  // «ЧЧ:ММ» для нативного input[type=time]
  const timeValue = value
    ? `${String(value.getHours()).padStart(2, '0')}:${String(value.getMinutes()).padStart(2, '0')}`
    : ''

  const handleDaySelect = (day: Date | undefined) => {
    if (!day) {
      onChange(null)
      return
    }
    const next = new Date(day)
    // Если время ещё не выбрано — ставим 12:00 по умолчанию
    next.setHours(value ? value.getHours() : 12, value ? value.getMinutes() : 0, 0, 0)
    onChange(next)
    setOpen(false)
  }

  const handleTimeChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    const raw = event.target.value // «ЧЧ:ММ»
    if (!raw) {
      if (value) {
        const next = new Date(value)
        next.setHours(0, 0, 0, 0)
        onChange(next)
      }
      return
    }
    const [
      h,
      m,
    ] = raw.split(':').map(Number)
    const base = value ? new Date(value) : new Date()
    base.setHours(h, m, 0, 0)
    onChange(base)
  }

  const dateLabelStr = value
    ? format(value, 'd MMM yyyy', { locale: dateLocale })
    : undefined

  const dateLabelText = locale === 'en' ? 'Date' : locale === 'ka' ? 'თარიღი' : 'Дата'
  const timeLabelText = locale === 'en' ? 'Time' : locale === 'ka' ? 'დრო' : 'Время'

  return (
    <div className={cn('flex flex-wrap items-end gap-3', className)}>
      {/* Выбор даты */}
      <div className="flex flex-col gap-1.5 grow">
        {hideLabels ? null : (
          <label className="text-xs font-medium text-muted-foreground">
            {dateLabelText}
          </label>
        )}
        <Popover open={open} onOpenChange={setOpen}>
          <PopoverTrigger asChild>
            <Button
              variant="outline"
              className={cn(
                'h-10 justify-between font-normal',
                'aria-[invalid=true]:border-destructive aria-[invalid=true]:focus-visible:ring-destructive',
                !value && 'text-muted-foreground/60'
              )}
              aria-invalid={ariaInvalid}
            >
              <span className="flex items-center gap-1.5 truncate">
                <CalendarIcon className="size-3.5 shrink-0" />
                {dateLabelStr ?? placeholder}
              </span>
              <ChevronDownIcon className="size-3.5 shrink-0 opacity-50" />
            </Button>
          </PopoverTrigger>
          <PopoverContent className="w-auto overflow-hidden p-0" align="start">
            <Calendar
              mode="single"
              selected={value ?? undefined}
              captionLayout="dropdown"
              defaultMonth={value ?? undefined}
              onSelect={handleDaySelect}
              locale={dateLocale}
              disabled={minDate ? { before: minDate } : undefined}
            />
          </PopoverContent>
        </Popover>
      </div>

      {/* Выбор времени */}
      {hideTime ? null : (
        <div className="flex flex-col gap-1.5">
          {hideLabels ? null : (
            <label className="text-xs font-medium text-muted-foreground">
              {timeLabelText}
            </label>
          )}
          <input
            type="time"
            value={timeValue}
            onChange={handleTimeChange}
            aria-invalid={ariaInvalid}
            className="h-10 w-32 appearance-none rounded-md border border-border bg-background dark:bg-input/30 px-3 text-sm text-foreground outline-none ring-ring transition-all focus:ring-2 aria-[invalid=true]:border-destructive aria-[invalid=true]:focus:ring-destructive [&::-webkit-calendar-picker-indicator]:hidden [&::-webkit-calendar-picker-indicator]:appearance-none"
          />
        </div>
      )}
    </div>
  )
}
