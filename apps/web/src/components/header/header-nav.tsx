'use client'

import { useTranslations } from 'next-intl'

import { NavLink } from '@/components/navigation/nav-link'
import { cn } from '@/lib/utils'
import { usePathname } from '@/i18n/navigation'

import {
  HEADER_NAV_ITEMS,
  isNavItemActive,
} from './nav-config'

type Props = {
  className?: string
}

export function HeaderNav({ className }: Props) {
  const t = useTranslations('nav')
  const pathname = usePathname()

  return (
    <nav className={cn('flex items-center gap-4', className)}>
      {HEADER_NAV_ITEMS.map((item) => {
        const isActive = isNavItemActive(pathname, item.href)

        return (
          <NavLink
            key={item.key}
            href={item.href}
            ariaCurrent={isActive ? 'page' : undefined}
            title={t(item.labelKey)}
            className={cn(
              'cursor-pointer text-sm font-medium transition-colors',
              isActive
                ? 'text-foreground'
                : 'text-muted-foreground hover:text-foreground'
            )}
          >
            {t(item.labelKey)}
          </NavLink>
        )
      })}
    </nav>
  )
}
