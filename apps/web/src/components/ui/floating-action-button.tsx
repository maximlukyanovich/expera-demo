'use client'

import type {
  ComponentProps, ReactNode
} from 'react'

import { cn } from '@/lib/utils'

type Props = Omit<ComponentProps<'button'>, 'children'> & {
  /** Иконка кнопки; подпись для скринридера — через обязательный aria-label. */
  icon: ReactNode
  'aria-label': string
}

/**
 * Круглая плавающая кнопка (поддержка, демо-меню). Позиционирование (fixed,
 * угол, подъём над футером) — забота вызывающего контейнера.
 */
export function FloatingActionButton({
  icon, className, type = 'button', ...props
}: Props) {
  return (
    <button
      type={type}
      className={cn(
        'group inline-flex size-12 cursor-pointer items-center justify-center rounded-full border border-border bg-surface-muted text-foreground shadow-lg focus:outline-none focus:ring-2 focus:ring-ring focus:ring-offset-2 [&_svg]:size-6 [&_svg]:transition-transform hover:[&_svg]:scale-110',
        className
      )}
      {...props}
    >
      {icon}
    </button>
  )
}
