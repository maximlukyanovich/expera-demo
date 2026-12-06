import type { Metadata } from 'next'
import { getTranslations } from 'next-intl/server'
import { notFound } from 'next/navigation'

import { CertificatePrintContent } from '@/components/certificates/certificate-print-content'
import { ApiError } from '@/lib/api/api-error'
import {
  getCertificate,
} from '@/lib/api/gifts-api'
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
    namespace: 'certificate.print',
  })

  const siteUrl = process.env.NEXT_PUBLIC_SITE_URL ?? 'http://localhost:3000'
  const canonical = `/${locale}/certificates/${publicId}`

  return {
    metadataBase: new URL(siteUrl),
    title: t('metaTitle'),
    description: t('metaDescription'),
    alternates: {
      canonical,
      languages: {
        ru: `/ru/certificates/${publicId}`,
        en: `/en/certificates/${publicId}`,
        ka: `/ka/certificates/${publicId}`,
      },
    },
    robots: {
      index: false,
      follow: false,
    },
  }
}

export default async function CertificatePrintPage({
  params,
}: Props) {
  const {
    locale,
    publicId,
  } = await params

  if (!isLocale(locale)) {
    return null
  }

  const certificate = await getCertificate(publicId).catch((error: unknown) => {
    if (error instanceof ApiError && error.status === 404) {
      notFound()
    }

    throw error
  })

  return (
    <CertificatePrintContent
      publicId={publicId}
      locale={locale}
      initialData={certificate}
    />
  )
}
