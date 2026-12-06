import * as React from 'react'

import { cn } from '@/lib/utils'

type DivProps = React.ComponentProps<'div'>

type HeadingProps = React.ComponentProps<'h3'>

type ParagraphProps = React.ComponentProps<'p'>

const Card = React.forwardRef<HTMLDivElement, DivProps>(function Card(
  {
    className, ...props
  },
  ref
) {
  return (
    <div
      ref={ref}
      data-slot="card"
      className={cn(
        'rounded-xl border bg-card text-card-foreground shadow-sm',
        className
      )}
      {...props}
    />
  )
})

const CardHeader = React.forwardRef<HTMLDivElement, DivProps>(function CardHeader(
  {
    className, ...props
  },
  ref
) {
  return (
    <div
      ref={ref}
      data-slot="card-header"
      className={cn('flex flex-col gap-1.5 px-6 pt-6 pb-4', className)}
      {...props}
    />
  )
})

const CardTitle = React.forwardRef<HTMLHeadingElement, HeadingProps>(
  function CardTitle({
    className, ...props
  }, ref) {
    return (
      <h3
        ref={ref}
        data-slot="card-title"
        className={cn('text-lg font-semibold leading-none tracking-tight', className)}
        {...props}
      />
    )
  }
)

const CardDescription = React.forwardRef<HTMLParagraphElement, ParagraphProps>(
  function CardDescription({
    className, ...props
  }, ref) {
    return (
      <p
        ref={ref}
        data-slot="card-description"
        className={cn('text-sm text-muted-foreground', className)}
        {...props}
      />
    )
  }
)

const CardContent = React.forwardRef<HTMLDivElement, DivProps>(function CardContent(
  {
    className, ...props
  },
  ref
) {
  return (
    <div
      ref={ref}
      data-slot="card-content"
      className={cn('p-6 pt-0', className)}
      {...props}
    />
  )
})

const CardFooter = React.forwardRef<HTMLDivElement, DivProps>(function CardFooter(
  {
    className, ...props
  },
  ref
) {
  return (
    <div
      ref={ref}
      data-slot="card-footer"
      className={cn('flex items-center p-6 pt-0', className)}
      {...props}
    />
  )
})

export {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle
}
