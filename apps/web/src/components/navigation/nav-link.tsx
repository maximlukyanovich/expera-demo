'use client'

import type {
  AnchorHTMLAttributes,
  MouseEvent,
  ReactNode,
} from 'react'

import { useNavigationProgress } from '@/components/providers/navigation-provider'
import { useRouter } from '@/i18n/navigation'

type Props = {
  href: string
  children: ReactNode
  className?: string
  ariaLabel?: string
  ariaCurrent?: 'page'
  title?: string
} & Omit<AnchorHTMLAttributes<HTMLAnchorElement>, 'href' | 'children'>

export function NavLink({
  href,
  children,
  className,
  ariaLabel,
  ariaCurrent,
  title,
  onClick,
  ...anchorProps
}: Props) {
  const router = useRouter()
  const { startNavigation } = useNavigationProgress()

  const handleClick = (event: MouseEvent<HTMLAnchorElement>) => {
    onClick?.(event)

    if (event.defaultPrevented) {
      return
    }

    // Ctrl/Meta/Shift — отдать браузеру для открытия в новой вкладке
    if (event.ctrlKey || event.metaKey || event.shiftKey) {
      return
    }

    event.preventDefault()
    startNavigation(() => {
      router.push(href, { scroll: false })
    })
  }

  return (
    <a
      href={href}
      className={className}
      aria-label={ariaLabel}
      aria-current={ariaCurrent}
      title={title}
      onClick={handleClick}
      {...anchorProps}
    >
      {children}
    </a>
  )
}
