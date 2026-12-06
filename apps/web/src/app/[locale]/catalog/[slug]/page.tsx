import type { Metadata } from 'next'
import { Suspense } from 'react'
import { notFound } from 'next/navigation'
import { getTranslations } from 'next-intl/server'

import {
  Container,
  Section
} from '@/components/layout'
import { JsonLd } from '@/components/seo/json-ld'
import { ExperienceDetailContent } from '@/components/catalog/experience-detail-content'
import { ExperienceDetailSkeleton } from '@/components/catalog/experience-detail-skeleton'
import { ApiError } from '@/lib/api/api-error'
import { getExperience } from '@/lib/api/gifts-api'
import { pickI18nString } from '@/lib/i18n/pick-i18n'
import {
  buildExperienceSeoText,
  buildLocalizedPaths,
  buildSeoMetadata
} from '@/lib/seo/metadata'
import { isLocale } from '@/i18n/routing'
import { SITE_NAME } from '@/lib/constants'

// Страница кэшируется на Vercel CDN при первом заходе и регенерируется раз в час
export const revalidate = 3600

export async function generateMetadata({
  params,
}: Props): Promise<Metadata> {
  const {
    locale,
    slug,
  } = await params
  if (!isLocale(locale)) {
    return {}
  }

  const item = await getExperience(slug).catch((error: unknown) => {
    if (error instanceof ApiError && error.status === 404) {
      notFound()
    }
    throw error
  })

  const title = pickI18nString(item.title_i18n, locale, item.title)
  const canonical = `/${locale}/catalog/${slug}`
  const seoText = buildExperienceSeoText({
    locale,
    experienceName: title,
    cityLocativeI18n: item.city_locative_i18n,
    options: item.options,
  })

  return buildSeoMetadata({
    locale,
    title: seoText.title,
    description: seoText.description,
    canonical,
    languagePaths: buildLocalizedPaths(`/catalog/${slug}`),
    ogImagePath: item.cover_image_url || '/images/og/default.webp',
  })
}

type Props = {
  params: Promise<{
    locale: string
    slug: string
  }>
}

export default async function ExperiencePage({
  params,
}: Props) {
  const {
    locale,
    slug,
  } = await params

  if (!isLocale(locale)) {
    return null
  }

  const item = await getExperience(slug).catch((error: unknown) => {
    if (error instanceof ApiError && error.status === 404) {
      notFound()
    }
    throw error
  })

  const title = pickI18nString(item.title_i18n, locale, item.title)
  const shortDescription = item.short_description
    ? pickI18nString(item.short_description_i18n, locale, item.short_description)
    : undefined

  const siteUrl = process.env.NEXT_PUBLIC_SITE_URL ?? 'http://localhost:3000'
  const url = `${siteUrl}/${locale}/catalog/${slug}`

  const tBreadcrumbs = await getTranslations({
    locale,
    namespace: 'breadcrumbs'
  })

  const productJsonLd = {
    '@context': 'https://schema.org',
    '@type': 'Product',
    name: title,
    description: shortDescription,
    // Гарантируем абсолютный URL: Cloudinary уже абсолютный, но fallback на siteUrl для relative путей
    image: item.cover_image_url
      ? [new URL(item.cover_image_url, siteUrl).toString()]
      : undefined,
    brand: {
      '@type': 'Brand',
      name: SITE_NAME,
    },
    offers: {
      '@type': 'Offer',
      priceCurrency: 'GEL',
      price: item.price_gel,
      url,
      availability: 'https://schema.org/InStock',
    },
  }

  const breadcrumbJsonLd = {
    '@context': 'https://schema.org',
    '@type': 'BreadcrumbList',
    itemListElement: [
      {
        '@type': 'ListItem',
        position: 1,
        name: tBreadcrumbs('home'),
        item: `${siteUrl}/${locale}`,
      },
      {
        '@type': 'ListItem',
        position: 2,
        name: tBreadcrumbs('catalog'),
        item: `${siteUrl}/${locale}/catalog`,
      },
      {
        '@type': 'ListItem',
        position: 3,
        name: title,
        item: url,
      },
    ],
  }

  return (
    <>
      <JsonLd id="experience-product" data={productJsonLd} />
      <JsonLd id="experience-breadcrumb" data={breadcrumbJsonLd} />
      <Container padded>
        <Section>
          <Suspense fallback={<ExperienceDetailSkeleton />}>
            <ExperienceDetailContent
              slug={slug}
              locale={locale}
              initialData={item}
            />
          </Suspense>
        </Section>
      </Container>
    </>
  )
}
