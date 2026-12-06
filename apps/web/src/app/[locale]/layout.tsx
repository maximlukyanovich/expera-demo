import type {
  CSSProperties,
  ReactNode,
} from 'react'
import type { Metadata } from 'next'
import { NextIntlClientProvider } from 'next-intl'
import {
  getMessages,
  getTranslations,
  setRequestLocale
} from 'next-intl/server'
import { notFound } from 'next/navigation'

import { AppHeader } from '@/components/app-header'
import { AppFooter } from '@/components/app-footer'
import { ReactQueryProvider } from '@/components/providers/react-query-provider'
import { NavigationProvider } from '@/components/providers/navigation-provider'
import { NavigationProgress } from '@/components/navigation/navigation-progress'
import { SelectionBannerWrapper } from '@/components/header/selection-banner-wrapper'
import { SelectionModeProvider } from '@/components/selection-mode/selection-mode-context'
import { SonnerToaster } from '@/components/ui/sonner-toaster'
import { SupportFab } from '@/components/support/support-fab'
import { GtmAnalytics } from '@/components/analytics/gtm-analytics'
import { DemoBanner } from '@/components/banners/demo-banner'
import { DemoLayer } from '@/components/demo/demo-layer'
import { CookieBanner } from '@/components/banners/cookie-banner'
import {
  isLocale, locales
} from '@/i18n/routing'

type Props = {
  children: ReactNode
  params: Promise<{
    locale: string
  }>
}

export function generateStaticParams() {
  return locales.map((locale) => ({ locale }))
}

export async function generateMetadata({ params }: Pick<Props, 'params'>): Promise<Metadata> {
  const { locale } = await params

  if (!isLocale(locale)) {
    return {}
  }

  const t = await getTranslations({
    locale,
    namespace: 'meta'
  })
  const title = t('title')
  const description = t('description')

  const siteUrl = process.env.NEXT_PUBLIC_SITE_URL ?? 'http://localhost:3000'
  const allowIndexing = process.env.NEXT_PUBLIC_ALLOW_INDEXING === 'true'
  const googleSiteVerification = process.env.NEXT_PUBLIC_GOOGLE_SITE_VERIFICATION
  const yandexVerification = process.env.NEXT_PUBLIC_YANDEX_VERIFICATION
  const ogImage = new URL('/images/og/default.webp', siteUrl).toString()

  const verificationMeta: Record<string, string> = {}
  if (googleSiteVerification) {
    verificationMeta['google-site-verification'] = googleSiteVerification
  }
  if (yandexVerification) {
    verificationMeta['yandex-verification'] = yandexVerification
  }

  return {
    metadataBase: new URL(siteUrl),
    title: {
      default: title,
      template: `%s · ${title}`
    },
    description,
    alternates: {
      canonical: `/${locale}`,
      languages: {
        ru: '/ru',
        en: '/en',
        ka: '/ka'
      }
    },
    openGraph: {
      type: 'website',
      locale,
      title,
      description,
      images: [ogImage]
    },
    twitter: {
      card: 'summary_large_image',
      title,
      description,
      images: [ogImage]
    },
    robots: allowIndexing
      ? undefined
      : {
        index: false,
        follow: false,
      },
    other: {
      'apple-mobile-web-app-title': 'Expera',
      ...verificationMeta,
    }
  }
}

export default async function LocaleLayout({
  children, params
}: Props) {
  const { locale } = await params

  if (!isLocale(locale)) {
    notFound()
  }

  setRequestLocale(locale)

  const messages = await getMessages()
  const enableAnalytics = process.env.NEXT_PUBLIC_ENABLE_ANALYTICS === 'true'
  const gtmId = process.env.NEXT_PUBLIC_GTM_ID

  return (
    <>
      {/* Preconnect к критичным доменам — ускоряет LCP */}
      <link rel="preconnect" href="https://res.cloudinary.com" />
      {/* DNS-prefetch для аналитики и карт — не блокируют рендер */}
      <link rel="dns-prefetch" href="https://www.googletagmanager.com" />
      <link rel="dns-prefetch" href="https://maps.googleapis.com" />
      <NextIntlClientProvider messages={messages}>
        <ReactQueryProvider>
          <NavigationProvider>
            <NavigationProgress />
            <SelectionModeProvider>
              <div
                className="flex min-h-screen flex-col"
                style={{ '--app-header-height': '64px' } as CSSProperties}
              >
                <DemoBanner />
                <AppHeader />
                <SelectionBannerWrapper />
                <main className="relative z-10 flex-1 pb-16 sm:pb-20">
                  {children}
                </main>
                <AppFooter />
                {/* Плавающая кнопка поддержки: fixed, поднимается над футером при прокрутке */}
                <SupportFab />
                <DemoLayer />
              </div>
            </SelectionModeProvider>
          </NavigationProvider>
          <SonnerToaster />
          <CookieBanner />
          {/* Analytics (GTM): строго под флагом, отдельно от индексации */}
          {enableAnalytics && gtmId ? <GtmAnalytics gtmId={gtmId} /> : null}
        </ReactQueryProvider>
      </NextIntlClientProvider>
    </>
  )
}
