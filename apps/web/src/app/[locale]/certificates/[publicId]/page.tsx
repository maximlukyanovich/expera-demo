import type { Metadata } from 'next'
import { getTranslations } from 'next-intl/server'
import { notFound } from 'next/navigation'

import {
  Container,
  Section
} from '@/components/layout'
import { ApiError } from '@/lib/api/api-error'
import { getCertificate } from '@/lib/api/gifts-api'
import { isLocale } from '@/i18n/routing'
import { CertificateDetailContent } from '@/components/certificates/certificate-detail-content'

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
    namespace: 'certificate'
  })

  const siteUrl = process.env.NEXT_PUBLIC_SITE_URL ?? 'http://localhost:3000'
  const ogImage = new URL('/images/og/certificate.webp', siteUrl).toString()
  const canonical = `/${locale}/certificates/${publicId}`

  return {
    metadataBase: new URL(siteUrl),
    title: t('title'),
    description: t('activateDescription'),
    alternates: {
      canonical,
      languages: {
        ru: `/ru/certificates/${publicId}`,
        en: `/en/certificates/${publicId}`,
        ka: `/ka/certificates/${publicId}`,
      },
    },
    openGraph: {
      type: 'website',
      locale,
      title: t('title'),
      description: t('activateDescription'),
      url: canonical,
      images: [ogImage],
    },
    twitter: {
      card: 'summary_large_image',
      title: t('title'),
      description: t('activateDescription'),
      images: [ogImage],
    },
  }
}

export default async function CertificatePage({
  params,
}: Props) {
  const {
    locale,
    publicId,
  } = await params

  if (!isLocale(locale)) {
    return null
  }

  const t = await getTranslations({
    locale,
    namespace: 'certificate'
  })

  const certificate = await getCertificate(publicId).catch((error: unknown) => {
    if (error instanceof ApiError && error.status === 404) {
      notFound()
    }
    throw error
  })

  return (
    <Container padded>
      <Section title={t('title')}>
        <CertificateDetailContent
          publicId={publicId}
          locale={locale}
          initialData={certificate}
        />
      </Section>
    </Container>
  )
}
