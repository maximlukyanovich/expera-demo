'use client'

import type { ReactNode } from 'react'
import {
  useCallback,
  useState,
} from 'react'
import { Info } from 'lucide-react'

import {
  Popover,
  PopoverAnchor,
  PopoverContent,
} from '@/components/ui/popover'
import { scrollElementIntoView } from '@/lib/scroll'
import { cn } from '@/lib/utils'

type Props = {
  className?: string
} & (
  | {
    content: ReactNode
    ariaLabel: string
  }
  | {
    content?: undefined
    anchorHref: string
    ariaLabel: string
  }
  | {
    content?: undefined
    anchorHref?: undefined
    ariaLabel?: undefined
  }
)

export function InfoTooltip({
  className,
  ...rest
}: Props) {
  const [
    open,
    setOpen
  ] = useState(false)

  const content = 'content' in rest ? rest.content : undefined
  const ariaLabel = 'ariaLabel' in rest ? rest.ariaLabel : undefined
  const anchorHref = 'anchorHref' in rest ? rest.anchorHref : undefined
  const isAnchorOnly = !content && Boolean(anchorHref)
  const isTooltip = Boolean(content)

  const canHover = useCallback(() => {
    if (typeof window === 'undefined') {
      return false
    }

    return window.matchMedia?.('(hover: hover) and (pointer: fine)')?.matches ?? false
  }, [])

  const scrollToAnchor = useCallback((href: string) => {
    if (typeof window === 'undefined') {
      return
    }

    if (!href.startsWith('#')) {
      return
    }

    const id = href.slice(1)
    const target = window.document.getElementById(id)
    if (!target) {
      return
    }

    try {
      window.history.pushState(null, '', href)
    } catch {
      // ignore
    }

    // Выравниваем по верху цели, а не по центру: у высоких блоков центрирование
    // уводит заголовок выше вьюпорта («перекрут»). Отступ под липкую шапку задаёт
    // сама цель через `scroll-margin-top` (--app-header-height).
    scrollElementIntoView(target, { block: 'start' })
  }, [])

  const handleAnchorClick = useCallback((event: React.MouseEvent<HTMLAnchorElement>) => {
    if (!anchorHref) {
      return
    }

    event.preventDefault()
    scrollToAnchor(anchorHref)
  }, [
    anchorHref,
    scrollToAnchor,
  ])

  const handleClick = useCallback((event: React.MouseEvent<HTMLButtonElement>) => {
    if (canHover()) {
      return
    }

    event.preventDefault()
    setOpen((prev) => !prev)
  }, [canHover,])

  const handleMouseEnter = useCallback(() => {
    if (!canHover()) {
      return
    }

    setOpen(true)
  }, [canHover,])

  const handleMouseLeave = useCallback(() => {
    if (!canHover()) {
      return
    }

    setOpen(false)
  }, [canHover,])

  const handleKeyDown = useCallback((event: React.KeyboardEvent<HTMLButtonElement>) => {
    if (event.key === 'Enter' || event.key === ' ') {
      event.preventDefault()
      setOpen((prev) => !prev)
    }
  }, [])

  const handleFocus = useCallback(() => {
    setOpen(true)
  }, [])

  const handleBlur = useCallback(() => {
    setOpen(false)
  }, [])

  if (isAnchorOnly) {
    return (
      <a
        href={anchorHref}
        aria-label={ariaLabel}
        className={cn(
          'inline-flex items-center justify-center rounded-sm text-muted-foreground',
          'hover:text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring',
          className
        )}
        onClick={handleAnchorClick}
      >
        <Info className="size-3.5" aria-hidden="true" />
      </a>
    )
  }

  if (!isTooltip) {
    return (
      <span
        className={cn(
          'inline-flex items-center justify-center text-muted-foreground',
          className
        )}
      >
        <Info className="size-3.5" aria-hidden="true" />
      </span>
    )
  }

  return (
    <Popover open={open} onOpenChange={setOpen}>
      <PopoverAnchor asChild>
        <button
          type="button"
          aria-label={ariaLabel}
          aria-expanded={open}
          className={cn(
            'inline-flex items-center justify-center rounded-sm text-muted-foreground',
            'hover:text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring',
            className
          )}
          onClick={handleClick}
          onKeyDown={handleKeyDown}
          onMouseEnter={handleMouseEnter}
          onMouseLeave={handleMouseLeave}
          onFocus={handleFocus}
          onBlur={handleBlur}
        >
          <Info className="size-3.5" aria-hidden="true" />
        </button>
      </PopoverAnchor>
      <PopoverContent
        side="top"
        className="w-auto max-w-[280px] px-3 py-1.5 text-xs"
        sideOffset={6}
      >
        {content}
      </PopoverContent>
    </Popover>
  )
}
