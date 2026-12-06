import { getTranslations } from 'next-intl/server'

import { HeaderNav } from '@/components/header/header-nav'
import { MobileNavDrawer } from '@/components/header/mobile-nav-drawer'
import { LocaleSwitcher } from '@/components/locale-switcher'
import { ThemeToggle } from '@/components/theme-toggle'
import { NavLink } from '@/components/navigation/nav-link'
import { BrandLogo } from '@/components/brand/brand-logo'

export async function AppHeader() {
  const t = await getTranslations('nav')

  return (
    <header className="sticky top-0 z-50 h-(--app-header-height) border-b border-border/60 bg-background/70 backdrop-blur supports-backdrop-filter:bg-background/60">
      <div className="mx-auto flex h-full w-full max-w-6xl items-center justify-between gap-3 px-4 md:px-6">
        <div className="flex items-center gap-4">
          <NavLink
            href="/"
            className="cursor-pointer text-sm font-semibold tracking-tight transition-colors hover:text-foreground"
            ariaLabel={t('home')}
            title={t('home')}
          >
            <BrandLogo />
          </NavLink>

          <HeaderNav className="hidden md:flex" />
        </div>

        <div className="flex items-center gap-2">
          <LocaleSwitcher />
          <ThemeToggle />
          <MobileNavDrawer />
        </div>
      </div>
    </header>
  )
}
