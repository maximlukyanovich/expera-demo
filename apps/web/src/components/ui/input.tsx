import * as React from 'react'

import { cn } from '@/lib/utils'

export type InputProps = React.InputHTMLAttributes<HTMLInputElement>

// Нативные контролы (date/time/datetime-local/month/week) состоят из нескольких
// внутренних сегментов — при `display: flex` они съезжают к левому краю,
// а calendar-picker-icon оказывается у плейсхолдера вместо конца поля.
// Для таких типов возвращаемся к дефолтному inline-block рендерингу.
const NATIVE_MULTIPART_INPUT_TYPES = new Set([
  'date',
  'time',
  'datetime-local',
  'month',
  'week',
])

const Input = React.forwardRef<HTMLInputElement, InputProps>(
  ({
    className, type, ...props
  }, ref) => {
    const layoutClass = type && NATIVE_MULTIPART_INPUT_TYPES.has(type) ? 'block' : 'flex'

    return (
      <input
        type={type}
        className={cn(
          `${layoutClass} h-10 w-full rounded-md border border-border bg-background dark:bg-input/30 px-3 py-2 text-sm`,
          'text-foreground shadow-(--elevation-1) ring-offset-background transition-all',
          'placeholder:text-muted-foreground/60',
          'focus:outline-none focus:ring-2 focus:ring-ring focus:ring-offset-0',
          'disabled:cursor-not-allowed disabled:opacity-50',
          'aria-[invalid=true]:border-destructive aria-[invalid=true]:focus:ring-destructive',
          className
        )}
        ref={ref}
        {...props}
      />
    )
  }
)
Input.displayName = 'Input'

export { Input }
