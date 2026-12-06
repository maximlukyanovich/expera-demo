import * as React from 'react'
import { Search } from 'lucide-react'

import { cn } from '@/lib/utils'
import { Input } from '@/components/ui/input'

type SearchFieldProps = Omit<React.ComponentProps<'input'>, 'type' | 'value' | 'onChange'> & {
  label: React.ReactNode
  value: string
  onChange: (value: string) => void
  layout?: 'inline' | 'stacked'
  containerClassName?: string
  labelClassName?: string
  inputClassName?: string
}

function SearchFieldControl({
  inputId,
  value,
  onChange,
  className,
  ...props
}: {
  inputId: string
  value: string
  onChange: (value: string) => void
  className?: string
} & Omit<React.ComponentProps<'input'>, 'type' | 'value' | 'onChange'>) {
  return (
    <div className="relative w-full min-w-0">
      <Input
        id={inputId}
        type="search"
        value={value}
        onChange={(event) => onChange(event.target.value)}
        className={cn('pr-10', className)}
        {...props}
      />
      <Search
        aria-hidden="true"
        className="pointer-events-none absolute right-3 top-1/2 size-4 -translate-y-1/2 text-muted-foreground"
      />
    </div>
  )
}

export function SearchField({
  label,
  value,
  onChange,
  layout = 'stacked',
  containerClassName,
  labelClassName,
  inputClassName,
  id,
  ...props
}: SearchFieldProps) {
  const generatedId = React.useId()
  const inputId = id ?? generatedId

  if (layout === 'inline') {
    return (
      <div className={cn('flex min-w-0 items-center gap-2', containerClassName)}>
        <label htmlFor={inputId} className={cn('shrink-0 text-sm font-medium text-foreground', labelClassName)}>
          {label}
        </label>
        <SearchFieldControl
          inputId={inputId}
          value={value}
          onChange={onChange}
          className={inputClassName}
          {...props}
        />
      </div>
    )
  }

  return (
    <div className={cn('grid gap-2', containerClassName)}>
      <label htmlFor={inputId} className={cn('text-sm font-medium text-foreground', labelClassName)}>
        {label}
      </label>
      <SearchFieldControl
        inputId={inputId}
        value={value}
        onChange={onChange}
        className={inputClassName}
        {...props}
      />
    </div>
  )
}
