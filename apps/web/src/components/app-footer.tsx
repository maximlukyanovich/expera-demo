import {
  getLocale, getTranslations
} from 'next-intl/server'

import { Container } from '@/components/layout'
import { FooterLegalDetails } from '@/components/footer/legal-details'
import { NavLink } from '@/components/navigation/nav-link'
import { AppLink } from '@/components/ui/app-link'
import { isLocale } from '@/i18n/routing'
import { getOperatorInfo } from '@/lib/operator-info'

export async function AppFooter() {
  const t = await getTranslations('footer')
  const tNav = await getTranslations('nav')
  const rawLocale = await getLocale()
  const locale = isLocale(rawLocale) ? rawLocale : 'ru'
  const operator = getOperatorInfo(locale)
  const phone = process.env.NEXT_PUBLIC_CONTACT_PHONE ?? ''

  const navItems: Array<{ href: string; label: string }> = [
    {
      href: '/',
      label: t('home')
    },
    {
      href: '/catalog',
      label: tNav('catalog')
    },
    {
      href: '/about',
      label: t('about')
    },
    {
      href: '/how-it-works',
      label: t('howItWorks')
    },
    {
      href: '/faq',
      label: t('faq')
    },
    {
      href: '/partners',
      label: t('partners')
    },
    {
      href: '/contacts',
      label: t('contacts')
    },
    {
      href: '/terms',
      label: t('terms')
    },
    {
      href: '/offer',
      label: t('offer')
    },
    {
      href: '/privacy',
      label: t('privacy')
    },
    {
      href: '/refund',
      label: t('refund')
    },
    {
      href: '/delivery',
      label: t('delivery')
    },
    {
      href: '/acceptable-use',
      label: t('acceptableUse')
    },
    {
      href: '/suggestions',
      label: t('suggestions')
    },
  ]

  // Без `backdrop-blur`: за футером нет прокручиваемого контента, зато при
  // раскрытии реквизитов блюр перерисовывался на каждом кадре анимации.
  return (
    <footer className="relative z-0 mt-auto border-t border-border/60 bg-background">
      <Container className="flex flex-col gap-4 md:gap-10 py-8 md:flex-row md:items-start md:justify-between">
        <nav className="flex flex-wrap gap-x-6 gap-y-2 text-sm text-muted-foreground">
          {navItems.map((item) => (
            <NavLink
              key={item.href}
              href={item.href}
              className="cursor-pointer transition-colors hover:text-foreground"
              title={item.label}
            >
              {item.label}
            </NavLink>
          ))}
        </nav>

        <div className="flex flex-col gap-1 text-xs text-muted-foreground md:max-w-xs md:text-right shrink-0">
          <p>{t('rights')}</p>
          <FooterLegalDetails
            operatedBy={t('operatedByShort', { name: operator.name })}
            address={operator.address}
            taxIdLine={operator.taxId ? t('taxIdShort', { taxId: operator.taxId }) : ''}
          />
          <div className="flex flex-wrap gap-x-3 gap-y-1 md:justify-end">
            <AppLink href={`mailto:${operator.email}`} className="whitespace-nowrap">
              {operator.email}
            </AppLink>
            {phone ? (
              <AppLink href={`tel:${phone.replace(/\s+/g, '')}`} className="whitespace-nowrap">
                {phone}
              </AppLink>
            ) : null}
          </div>
        </div>
      </Container>
    </footer>
  )
}
