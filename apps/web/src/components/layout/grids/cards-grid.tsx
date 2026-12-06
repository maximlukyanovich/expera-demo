import type { ReactNode } from 'react'

import { cn } from '@/lib/utils'

type Columns = 1 | 2 | 3 | 4

type Props = {
  children: ReactNode
  className?: string
  columns?: Columns
}

const COLUMNS_CLASS: Record<Columns, string> = {
  1: 'grid-cols-1',
  2: 'grid-cols-1 sm:grid-cols-2',
  3: 'grid-cols-1 sm:grid-cols-2 lg:grid-cols-3',
  4: 'grid-cols-1 sm:grid-cols-2 lg:grid-cols-4'
}

export function CardsGrid({
  children, className, columns = 3
}: Props) {
  return (
    <div className={cn('grid gap-4', COLUMNS_CLASS[columns], className)}>
      {children}
    </div>
  )
}
