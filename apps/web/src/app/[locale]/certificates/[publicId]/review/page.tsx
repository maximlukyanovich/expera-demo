import type { Metadata } from 'next'
import { getTranslations } from 'next-intl/server'
import { notFound } from 'next/navigation'

import {
  Container,
  Section,
} from '@/components/layout'
import { CertificateReviewContent } from '@/components/certificates/certificate-review-content'
import { ApiError } from '@/lib/api/api-error'
import { getCertificate } from '@/lib/api/gifts-api'
import { isLocale } from '@/i18n/routing'

type Props = {
  params: Promise<{
    locale: string
    publicId: string
  }>
}

export async function generateMetadata({
  params,
}: Props): Promise<Metadata> {
  const {
    locale,
    publicId,
  } = await params

  if (!isLocale(locale)) {
    return {}
  }

  const t = await getTranslations({
    locale,
    namespace: 'reviewForm',
  })

  const siteUrl = process.env.NEXT_PUBLIC_SITE_URL ?? 'http://localhost:3000'
  const ogImage = new URL('/images/og/review.webp', siteUrl).toString()
  const canonical = `/${locale}/certificates/${publicId}/review`

  return {
    metadataBase: new URL(siteUrl),
    title: t('metaTitle'),
    description: t('metaDescription'),
    alternates: {
      canonical,
      languages: {
        ru: `/ru/certificates/${publicId}/review`,
        en: `/en/certificates/${publicId}/review`,
        ka: `/ka/certificates/${publicId}/review`,
      },
    },
    openGraph: {
      type: 'website',
      locale,
      title: t('metaTitle'),
      description: t('metaDescription'),
      url: canonical,
      images: [ogImage],
    },
    twitter: {
      card: 'summary_large_image',
      title: t('metaTitle'),
      description: t('metaDescription'),
      images: [ogImage],
    },
  }
}

export default async function CertificateReviewPage({
  params,
}: Props) {
  const {
    locale,
    publicId,
  } = await params

  if (!isLocale(locale)) {
    return null
  }

  await getCertificate(publicId).catch((error: unknown) => {
    if (error instanceof ApiError && error.status === 404) {
      notFound()
    }
    throw error
  })

  return (
    <Container padded>
      <Section>
        <CertificateReviewContent
          locale={locale}
          publicId={publicId}
        />
      </Section>
    </Container>
  )
}
