import * as React from 'react'

import { cn } from '@/lib/utils'

type Props = React.ComponentProps<'div'>

export function Skeleton({
  className,
  ...props
}: Props) {
  return (
    <div
      data-slot="skeleton"
      className={cn('animate-pulse rounded-md bg-muted', className)}
      {...props}
    />
  )
}
