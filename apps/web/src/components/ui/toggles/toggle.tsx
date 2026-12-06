import * as React from 'react'
import { Toggle as TogglePrimitive } from 'radix-ui'
import {
  cva, type VariantProps
} from 'class-variance-authority'

import { cn } from '@/lib/utils'

const toggleVariants = cva(
  'inline-flex cursor-pointer items-center justify-center gap-2 rounded-md text-sm font-medium transition-all outline-none disabled:pointer-events-none disabled:cursor-not-allowed disabled:opacity-50 focus-visible:border-ring focus-visible:ring-ring/50 focus-visible:ring-[3px] border bg-background shadow-xs hover:bg-accent hover:text-accent-foreground data-[state=on]:bg-accent data-[state=on]:text-accent-foreground dark:bg-input/30 dark:border-input dark:hover:bg-input/50',
  {
    variants: {
      variant: {
        default: '',
        outline: ''
      },
      size: {
        default: 'h-9 px-3',
        sm: 'h-8 px-2.5',
        lg: 'h-10 px-4',
        icon: 'size-9'
      }
    },
    defaultVariants: {
      variant: 'outline',
      size: 'default'
    }
  }
)

type ToggleProps = React.ComponentPropsWithoutRef<typeof TogglePrimitive.Root> &
  VariantProps<typeof toggleVariants>

const Toggle = React.forwardRef<
  React.ElementRef<typeof TogglePrimitive.Root>,
  ToggleProps
>(function Toggle({
  className, variant, size, ...props
}, ref) {
  return (
    <TogglePrimitive.Root
      ref={ref}
      data-slot="toggle"
      className={cn(toggleVariants({
        variant,
        size,
        className
      }))}
      {...props}
    />
  )
})

export {
  Toggle, toggleVariants
}
