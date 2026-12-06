import * as React from 'react'
import type { VariantProps } from 'class-variance-authority'

import { cn } from '@/lib/utils'
import { toggleVariants } from '@/components/ui/toggles/toggle'

type Display = 'icon' | 'label' | 'both'

type Option<Value extends string> = {
  value: Value
  label?: React.ReactNode
  icon?: React.ReactNode
  ariaLabel?: string
}

export type CycleToggleProps<Value extends string> = Omit<
  React.ComponentPropsWithoutRef<'button'>,
  'value' | 'onChange' | 'children'
> & {
  value: Value
  options: ReadonlyArray<Option<Value>>
  onValueChange: (value: Value) => void

  className?: string
  variant?: VariantProps<typeof toggleVariants>['variant']
  size?: VariantProps<typeof toggleVariants>['size']
  display?: Display
}

function CycleToggleInner<Value extends string>(
  {
    value,
    options,
    onValueChange,
    className,
    variant,
    size,
    display = 'icon',
    type,
    onClick,
    ...buttonProps
  }: CycleToggleProps<Value>,
  ref: React.ForwardedRef<HTMLButtonElement>
) {
  const currentIndex = Math.max(
    0,
    options.findIndex((o) => o.value === value)
  )

  const current = options[currentIndex]

  const nextValue = () => {
    if (options.length === 0) {
      return
    }

    const nextIndex = (currentIndex + 1) % options.length
    onValueChange(options[nextIndex]!.value)
  }

  const ariaLabel =
    current?.ariaLabel ??
    (typeof current?.label === 'string' ? current.label : undefined) ??
    'Toggle'

  const showIcon = display === 'icon' || display === 'both'
  const showLabel = display === 'label' || display === 'both'

  return (
    <button
      ref={ref}
      type={type ?? 'button'}
      aria-label={display === 'icon' ? ariaLabel : undefined}
      className={cn(toggleVariants({
        variant,
        size
      }), className)}
      onClick={(event) => {
        nextValue()
        onClick?.(event)
      }}
      {...buttonProps}
    >
      {showIcon ? <span className="inline-flex">{current?.icon}</span> : null}
      {showLabel ? <span>{current?.label}</span> : null}
    </button>
  )
}

export const CycleToggle = React.forwardRef(CycleToggleInner) as <
  Value extends string
>(
  props: CycleToggleProps<Value> & React.RefAttributes<HTMLButtonElement>
) => React.ReactElement
