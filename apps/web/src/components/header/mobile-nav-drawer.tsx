'use client'

import {
  Menu,
  X
} from 'lucide-react'
import { useTranslations } from 'next-intl'

import { Button } from '@/components/ui/button'
import {
  Drawer,
  DrawerClose,
  DrawerContent,
  DrawerDescription,
  DrawerHeader,
  DrawerTitle,
  DrawerTrigger,
} from '@/components/ui/drawer'
import { ScrollArea } from '@/components/ui/scroll-area'
import {
  Accordion,
  AccordionContent,
  AccordionItem,
  AccordionTrigger
} from '@/components/ui/accordion'
import { LocaleSwitcher } from '@/components/locale-switcher'
import { NavLink } from '@/components/navigation/nav-link'
import { ThemeToggle } from '@/components/theme-toggle'
import { cn } from '@/lib/utils'
import { usePathname } from '@/i18n/navigation'

import {
  HEADER_NAV_ITEMS,
  isNavItemActive
} from './nav-config'

export function MobileNavDrawer() {
  const tNav = useTranslations('nav')
  const tHeader = useTranslations('header')
  const tFooter = useTranslations('footer')
  const pathname = usePathname()

  return (
    <Drawer direction="right">
      <DrawerTrigger asChild>
        <Button
          variant="outline"
          size="icon"
          className="md:hidden"
          aria-label={tHeader('openMenu')}
        >
          <Menu className="h-4 w-4" />
        </Button>
      </DrawerTrigger>

      <DrawerContent className="inset-y-0 right-0 h-full w-[84vw] max-w-sm rounded-l-lg border-l border-border bg-surface-muted">
        <div className="flex h-full flex-col">
          <DrawerHeader className="border-b border-border/60 px-4 py-4">
            <DrawerTitle>{tHeader('menu')}</DrawerTitle>
            <DrawerDescription>{tHeader('menu')}</DrawerDescription>
            <DrawerClose asChild>
              <Button
                autoFocus
                variant="ghost"
                size="icon-sm"
                aria-label={tHeader('closeMenu')}
              >
                <X className="h-4 w-4" />
              </Button>
            </DrawerClose>
          </DrawerHeader>

          <ScrollArea className="flex-1">
            <div className="flex min-h-full flex-col px-4 py-4">
              <nav className="flex flex-col gap-1">
                <DrawerClose asChild>
                  <NavLink
                    href="/"
                    ariaCurrent={pathname === '/' ? 'page' : undefined}
                    title={tNav('home')}
                    className={cn(
                      'w-full rounded-sm px-3 py-2 text-left text-sm font-medium transition-colors',
                      pathname === '/'
                        ? 'bg-accent text-foreground'
                        : 'text-muted-foreground hover:bg-accent hover:text-foreground'
                    )}
                  >
                    {tNav('home')}
                  </NavLink>
                </DrawerClose>
                {HEADER_NAV_ITEMS.map((item) => {
                  const isActive = isNavItemActive(pathname, item.href)

                  return (
                    <DrawerClose key={item.key} asChild>
                      <NavLink
                        href={item.href}
                        ariaCurrent={isActive ? 'page' : undefined}
                        title={tNav(item.labelKey)}
                        className={cn(
                          'w-full rounded-sm px-3 py-2 text-left text-sm font-medium transition-colors',
                          isActive
                            ? 'bg-accent text-foreground'
                            : 'text-muted-foreground hover:bg-accent hover:text-foreground'
                        )}
                      >
                        {tNav(item.labelKey)}
                      </NavLink>
                    </DrawerClose>
                  )
                })}

                <Accordion
                  type="single"
                  collapsible
                  className="mt-2 rounded-md border border-border/60 px-3"
                >
                  <AccordionItem value="more" className="border-b-0">
                    <AccordionTrigger className="py-3 text-sm font-medium">
                      {tHeader('more')}
                    </AccordionTrigger>
                    <AccordionContent className="pb-3 pt-0">
                      <div className="flex flex-col gap-1">
                        <DrawerClose asChild>
                          <NavLink
                            href="/about"
                            title={tFooter('about')}
                            className="w-full rounded-sm px-2 py-2 text-left text-sm text-muted-foreground transition-colors hover:bg-accent hover:text-foreground"
                          >
                            {tFooter('about')}
                          </NavLink>
                        </DrawerClose>
                        <DrawerClose asChild>
                          <NavLink
                            href="/terms"
                            title={tFooter('terms')}
                            className="w-full rounded-sm px-2 py-2 text-left text-sm text-muted-foreground transition-colors hover:bg-accent hover:text-foreground"
                          >
                            {tFooter('terms')}
                          </NavLink>
                        </DrawerClose>
                        <DrawerClose asChild>
                          <NavLink
                            href="/offer"
                            title={tFooter('offer')}
                            className="w-full rounded-sm px-2 py-2 text-left text-sm text-muted-foreground transition-colors hover:bg-accent hover:text-foreground"
                          >
                            {tFooter('offer')}
                          </NavLink>
                        </DrawerClose>
                        <DrawerClose asChild>
                          <NavLink
                            href="/suggestions"
                            title={tFooter('suggestions')}
                            className="w-full rounded-sm px-2 py-2 text-left text-sm text-muted-foreground transition-colors hover:bg-accent hover:text-foreground"
                          >
                            {tFooter('suggestions')}
                          </NavLink>
                        </DrawerClose>
                        <DrawerClose asChild>
                          <NavLink
                            href="/privacy"
                            title={tFooter('privacy')}
                            className="w-full rounded-sm px-2 py-2 text-left text-sm text-muted-foreground transition-colors hover:bg-accent hover:text-foreground"
                          >
                            {tFooter('privacy')}
                          </NavLink>
                        </DrawerClose>
                        <DrawerClose asChild>
                          <NavLink
                            href="/refund"
                            title={tFooter('refund')}
                            className="w-full rounded-sm px-2 py-2 text-left text-sm text-muted-foreground transition-colors hover:bg-accent hover:text-foreground"
                          >
                            {tFooter('refund')}
                          </NavLink>
                        </DrawerClose>
                        <DrawerClose asChild>
                          <NavLink
                            href="/delivery"
                            title={tFooter('delivery')}
                            className="w-full rounded-sm px-2 py-2 text-left text-sm text-muted-foreground transition-colors hover:bg-accent hover:text-foreground"
                          >
                            {tFooter('delivery')}
                          </NavLink>
                        </DrawerClose>
                      </div>
                    </AccordionContent>
                  </AccordionItem>
                </Accordion>
              </nav>

              <div className="mt-6 border-t border-border/60 pt-4">
                <div className="flex items-center justify-between gap-3">
                  <span className="text-sm text-muted-foreground">
                    {tHeader('language')}
                  </span>
                  <LocaleSwitcher />
                </div>
                <div className="mt-3 flex items-center justify-between gap-3">
                  <span className="text-sm text-muted-foreground">
                    {tHeader('theme')}
                  </span>
                  <ThemeToggle />
                </div>
              </div>
            </div>
          </ScrollArea>
        </div>
      </DrawerContent>
    </Drawer>
  )
}
