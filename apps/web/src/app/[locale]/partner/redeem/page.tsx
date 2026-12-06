import type { Metadata } from 'next'
import { getTranslations } from 'next-intl/server'

import {
  Container,
  Section,
} from '@/components/layout'
import { PartnerRedeemContent } from '@/components/partner/partner-redeem-content'
import { Breadcrumbs } from '@/components/ui/breadcrumbs'
import {
  isLocale,
  type Locale,
} from '@/i18n/routing'

type Props = {
  params: Promise<{
    locale: string
  }>
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { locale } = await params

  if (!isLocale(locale)) {
    return {}
  }

  const t = await getTranslations({
    locale,
    namespace: 'partner.redeemMeta',
  })

  const siteUrl = process.env.NEXT_PUBLIC_SITE_URL ?? 'http://localhost:3000'
  const ogImage = new URL('/images/og/redeem.webp', siteUrl).toString()
  const canonical = `/${locale}/partner/redeem`

  return {
    metadataBase: new URL(siteUrl),
    title: t('title'),
    description: t('description'),
    alternates: {
      canonical,
      languages: {
        ru: '/ru/partner/redeem',
        en: '/en/partner/redeem',
        ka: '/ka/partner/redeem',
      },
    },
    openGraph: {
      type: 'website',
      locale,
      title: t('title'),
      description: t('description'),
      url: canonical,
      images: [ogImage],
    },
    twitter: {
      card: 'summary_large_image',
      title: t('title'),
      description: t('description'),
      images: [ogImage],
    },
  }
}

export default async function PartnerRedeemPage({ params }: Props) {
  const { locale } = await params

  if (!isLocale(locale)) {
    return null
  }

  const t = await getTranslations({
    locale,
    namespace: 'partner.redeemPage',
  })
  const tBreadcrumbs = await getTranslations({
    locale,
    namespace: 'breadcrumbs',
  })

  return (
    <Container padded>
      <Section title={t('title')} description={t('description')}>
        <Breadcrumbs
          items={[
            {
              label: tBreadcrumbs('home'),
              href: `/${locale}`,
            },
            {
              label: t('title'),
            },
          ]}
        />
        <PartnerRedeemContent locale={locale as Locale} />
      </Section>
    </Container>
  )
}
