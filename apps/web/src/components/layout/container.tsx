import type { ReactNode } from 'react'

import { cn } from '@/lib/utils'

const CONTAINER_SIZES = {
  sm: 'max-w-3xl',
  md: 'max-w-5xl',
  lg: 'max-w-6xl'
} as const

type Props = {
  children: ReactNode
  className?: string
  size?: keyof typeof CONTAINER_SIZES
  /** Добавляет стандартный вертикальный отступ страницы (py-10 md:py-14). */
  padded?: boolean
}

export function Container({
  children, className, size = 'md', padded = false
}: Props) {
  return (
    <div
      className={cn(
        'mx-auto w-full px-4',
        CONTAINER_SIZES[size],
        padded && 'py-10 md:py-14',
        className
      )}
    >
      {children}
    </div>
  )
}
