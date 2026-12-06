import type { Metadata } from 'next'
import { getTranslations } from 'next-intl/server'

import {
  Container,
  Section,
} from '@/components/layout'
import { PartnerActivationContent } from '@/components/partner/partner-activation-content'
import { Breadcrumbs } from '@/components/ui/breadcrumbs'
import {
  isLocale,
  type Locale,
} from '@/i18n/routing'

type Props = {
  params: Promise<{
    locale: string
    id: string
  }>
  searchParams: Promise<{
    token?: string
  }>
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const {
    locale, id
  } = await params

  if (!isLocale(locale)) {
    return {}
  }

  const t = await getTranslations({
    locale,
    namespace: 'partner.activationMeta',
  })

  const siteUrl = process.env.NEXT_PUBLIC_SITE_URL ?? 'http://localhost:3000'
  const ogImage = new URL('/images/og/activation.png', siteUrl).toString()
  const canonical = `/${locale}/partner/activation/${id}`

  return {
    metadataBase: new URL(siteUrl),
    title: t('title'),
    description: t('description'),
    alternates: {
      canonical,
      languages: {
        ru: `/ru/partner/activation/${id}`,
        en: `/en/partner/activation/${id}`,
        ka: `/ka/partner/activation/${id}`,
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

export default async function PartnerActivationPage({
  params,
  searchParams,
}: Props) {
  const {
    locale, id
  } = await params
  const { token } = await searchParams

  if (!isLocale(locale)) {
    return null
  }

  const t = await getTranslations({
    locale,
    namespace: 'partner.activationPage',
  })
  const tRedeem = await getTranslations({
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
              label: tRedeem('title'),
              href: `/${locale}/partner/redeem`,
            },
            {
              label: t('title'),
            },
          ]}
        />
        <PartnerActivationContent
          locale={locale as Locale}
          activationId={id}
          token={token ?? ''}
        />
      </Section>
    </Container>
  )
}
