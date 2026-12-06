'use client'

import type { ReactNode } from 'react'

import {
  scrollAndFocus, scrollElementIntoView
} from '@/lib/scroll'

type Props = {
  href: `#${string}`
  className?: string
  children: ReactNode
  /**
   * Ставит фокус на первый интерактивный элемент внутри цели — для ссылок,
   * ведущих на форму: после скролла можно сразу печатать, без лишнего тапа.
   */
  focusTarget?: boolean
}

export function SmoothHashLink({
  href,
  className,
  children,
  focusTarget = false,
}: Props) {
  return (
    <a
      href={href}
      className={className}
      onClick={(event) => {
        const id = href.slice(1)
        if (!id) {
          return
        }

        const el = document.getElementById(id)
        if (!el) {
          return
        }

        event.preventDefault()

        if (focusTarget) {
          scrollAndFocus(el, { block: 'start' })
        } else {
          scrollElementIntoView(el, { block: 'start' })
        }

        // Keep URL in sync without forcing navigation.
        history.pushState(null, '', href)
      }}
    >
      {children}
    </a>
  )
}
