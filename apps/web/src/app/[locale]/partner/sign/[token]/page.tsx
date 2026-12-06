import type { Metadata } from 'next'
import { getTranslations } from 'next-intl/server'

import {
  Container,
  Section,
} from '@/components/layout'
import {
  isLocale, type Locale
} from '@/i18n/routing'
import { PartnerSignContent } from '@/components/partner/sign/partner-sign-content'

type Props = {
  params: Promise<{
    locale: string
    token: string
  }>
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const {
    locale, token
  } = await params

  if (!isLocale(locale)) {
    return {}
  }

  const t = await getTranslations({
    locale,
    namespace: 'partner.signPage',
  })

  const siteUrl = process.env.NEXT_PUBLIC_SITE_URL ?? 'http://localhost:3000'
  const ogImage = new URL('/images/og/partner-sign.webp', siteUrl).toString()
  const canonical = `/${locale}/partner/sign/${token}`
  const title = t('metaTitle')
  const description = t('metaDescription')

  return {
    metadataBase: new URL(siteUrl),
    title,
    description,
    robots: {
      index: false,
      follow: false,
    },
    alternates: {
      canonical,
      languages: {
        ru: `/ru/partner/sign/${token}`,
        en: `/en/partner/sign/${token}`,
        ka: `/ka/partner/sign/${token}`,
      },
    },
    openGraph: {
      type: 'website',
      locale,
      title,
      description,
      url: canonical,
      images: [ogImage],
    },
    twitter: {
      card: 'summary_large_image',
      title,
      description,
      images: [ogImage],
    },
  }
}

export default async function PartnerSignPage({ params }: Props) {
  const {
    locale, token
  } = await params

  if (!isLocale(locale)) {
    return null
  }

  const t = await getTranslations({
    locale,
    namespace: 'partner.signPage',
  })

  return (
    <Container padded>
      <Section title={t('title')} description={t('description')}>
        <PartnerSignContent locale={locale as Locale} token={token} />
      </Section>
    </Container>
  )
}
