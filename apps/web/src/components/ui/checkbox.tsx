'use client'

import * as React from 'react'
import * as CheckboxPrimitive from '@radix-ui/react-checkbox'
import { Check } from 'lucide-react'

import { cn } from '@/lib/utils'

type CheckboxProps = Omit<
  React.ComponentPropsWithoutRef<typeof CheckboxPrimitive.Root>,
  'onCheckedChange' | 'onChange'
> & {
  label?: React.ReactNode
  /** Вызывается при изменении состояния чекбокса */
  onChange?: (checked: boolean) => void
  labelClassName?: string
}

const Checkbox = React.forwardRef<
  React.ElementRef<typeof CheckboxPrimitive.Root>,
  CheckboxProps
>(({
  label,
  checked,
  onChange,
  className,
  labelClassName,
  disabled,
  id,
  ...props
}, ref) => {
  const generatedId = React.useId()
  const checkboxId = id ?? generatedId

  return (
    <div className={cn('flex items-center gap-2', labelClassName)}>
      <CheckboxPrimitive.Root
        ref={ref}
        id={checkboxId}
        checked={checked}
        onCheckedChange={(value) => onChange?.(value === true)}
        disabled={disabled}
        className={cn(
          'peer h-4 w-4 shrink-0 rounded-sm border border-primary shadow',
          'ring-offset-background transition-colors',
          'focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2',
          'disabled:cursor-not-allowed disabled:opacity-50',
          'data-[state=checked]:bg-primary data-[state=checked]:text-primary-foreground',
          className
        )}
        {...props}
      >
        <CheckboxPrimitive.Indicator className="flex items-center justify-center text-current">
          <Check className="h-3.5 w-3.5" strokeWidth={3} />
        </CheckboxPrimitive.Indicator>
      </CheckboxPrimitive.Root>

      {label && (
        <label
          htmlFor={checkboxId}
          className={cn(
            // leading-snug, а не leading-none: у однострочных подписей разницы нет
            // (обёртка центрирует по флексу), а многострочные с line-height = размеру
            // шрифта слипаются в сплошной блок.
            'text-sm leading-snug text-muted-foreground select-none',
            'peer-disabled:cursor-not-allowed peer-disabled:opacity-50',
            disabled ? 'cursor-not-allowed opacity-50' : 'cursor-pointer'
          )}
        >
          {label}
        </label>
      )}
    </div>
  )
})
Checkbox.displayName = 'Checkbox'

export { Checkbox }
