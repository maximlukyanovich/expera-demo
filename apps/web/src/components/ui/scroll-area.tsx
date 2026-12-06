'use client'

import * as React from 'react'
import * as ScrollAreaPrimitive from '@radix-ui/react-scroll-area'

import { cn } from '@/lib/utils'

type ScrollBarProps = React.ComponentPropsWithoutRef<typeof ScrollAreaPrimitive.Scrollbar>

const ScrollBar = React.forwardRef<
  React.ElementRef<typeof ScrollAreaPrimitive.Scrollbar>,
  ScrollBarProps
>((
  {
    className,
    orientation = 'vertical',
    ...props
  },
  ref
) => (
  <ScrollAreaPrimitive.Scrollbar
    ref={ref}
    orientation={orientation}
    className={cn(
      'flex touch-none select-none p-1 transition-colors',
      'cursor-pointer rounded-full bg-transparent hover:bg-border',
      'data-[orientation=vertical]:w-2',
      'data-[orientation=horizontal]:h-2 data-[orientation=horizontal]:flex-col',
      className,
    )}
    {...props}
  >
    <ScrollAreaPrimitive.Thumb
      className={cn(
        'relative flex-1 rounded-full',
        'min-h-3 min-w-3',
        'bg-muted-foreground opacity-70 hover:opacity-90 active:opacity-100 dark:opacity-85',
        'cursor-grab active:cursor-grabbing',
      )}
    />
  </ScrollAreaPrimitive.Scrollbar>
))
ScrollBar.displayName = 'ScrollBar'

function isScrollBarElement(node: React.ReactNode): node is React.ReactElement<ScrollBarProps> {
  if (!React.isValidElement(node)) {
    return false
  }
  return node.type === ScrollBar
}

const ScrollArea = React.forwardRef<
  React.ElementRef<typeof ScrollAreaPrimitive.Root>,
  React.ComponentPropsWithoutRef<typeof ScrollAreaPrimitive.Root>
>(({
  className,
  children,
  ...props
}, ref) => (
  <ScrollAreaPrimitive.Root
    ref={ref}
    className={cn('relative overflow-hidden', className)}
    {...props}
  >
    {(() => {
      const childNodes = React.Children.toArray(children)
      const scrollBars = childNodes.filter(isScrollBarElement)
      const viewportChildren = childNodes.filter((node) => !isScrollBarElement(node))

      const hasVertical = scrollBars.some(
        (bar) => (bar.props.orientation ?? 'vertical') === 'vertical'
      )

      return (
        <>
          <ScrollAreaPrimitive.Viewport className="h-full w-full rounded-[inherit]">
            {viewportChildren}
          </ScrollAreaPrimitive.Viewport>
          {scrollBars}
          {!hasVertical ? <ScrollBar orientation="vertical" /> : null}
          <ScrollAreaPrimitive.Corner />
        </>
      )
    })()}
  </ScrollAreaPrimitive.Root>
))
ScrollArea.displayName = ScrollAreaPrimitive.Root.displayName

export {
  ScrollArea,
  ScrollBar,
}
