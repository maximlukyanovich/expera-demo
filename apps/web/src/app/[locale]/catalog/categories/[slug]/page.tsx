import type { Metadata } from 'next'
import { notFound } from 'next/navigation'

import {
  Container,
  Section
} from '@/components/layout'
import { JsonLd } from '@/components/seo/json-ld'
import { CategoryDetailContent } from '@/components/catalog/category-detail-content'
import { ApiError } from '@/lib/api/api-error'
import {
  getCategories,
  getCategory,
  getExperiences
} from '@/lib/api/gifts-api'
import { pickI18nString } from '@/lib/i18n/pick-i18n'
import { experienceTitleWithCity } from '@/lib/experience/title-with-city'
import {
  buildCategorySeoText,
  buildLocalizedPaths,
  buildSeoMetadata
} from '@/lib/seo/metadata'
import { isLocale } from '@/i18n/routing'
import { getCityLocativeBySlug } from '@/lib/seo/city-locative'

type Props = {
  params: Promise<{
    locale: string
    slug: string
  }>
  searchParams: Promise<{
    city?: string
    search?: string
    price_min?: string
    price_max?: string
    languages?: string
    person_count?: string
    availability?: string
    seasons?: string
    tags?: string
    page?: string
    ordering?: string
    [key: string]: string | undefined
  }>
}

export async function generateMetadata({
  params,
  searchParams,
}: Props): Promise<Metadata> {
  const {
    locale,
    slug,
  } = await params

  if (!isLocale(locale)) {
    return {}
  }

  const query = await searchParams

  const category = await getCategory(slug).catch((error: unknown) => {
    if (error instanceof ApiError && error.status === 404) {
      notFound()
    }
    throw error
  })

  const categoryTitle = pickI18nString(category.title_i18n, locale, category.title)
  const canonical = `/${locale}/catalog/categories/${slug}`

  const rawCity = query.city?.split(',').map((value) => value.trim()).filter(Boolean)[0]
  const hasFilters = Object.entries(query).some(([
    key,
    value
  ]) => {
    if (key === 'city') {
      return Boolean(rawCity)
    }

    return Boolean(value?.trim())
  })

  const allowIndexing = process.env.NEXT_PUBLIC_ALLOW_INDEXING === 'true'
  const seoText = buildCategorySeoText({
    locale,
    categoryName: categoryTitle,
    categorySlug: slug,
    cityLocativeI18n: await getCityLocativeBySlug(rawCity),
  })

  return buildSeoMetadata({
    locale,
    title: seoText.title,
    description: seoText.description,
    canonical,
    languagePaths: buildLocalizedPaths(`/catalog/categories/${slug}`),
    ogImagePath: category.image_url || '/images/og/catalog.webp',
    robots: !allowIndexing
      ? {
        index: false,
        follow: false,
      }
      : hasFilters
        ? {
          index: false,
          follow: true,
        }
        : undefined,
  })
}

export default async function CatalogCategoryPage({
  params,
}: Props) {
  const {
    locale,
    slug,
  } = await params

  if (!isLocale(locale)) {
    return null
  }

  const [
    categories,
    category,
    items
  ] = await Promise.all([
    getCategories(),
    getCategory(slug).catch((error: unknown) => {
      if (error instanceof ApiError && error.status === 404) {
        notFound()
      }
      throw error
    }),
    getExperiences({
      categories: [slug],
    }),
  ])

  const categoryTitle = pickI18nString(category.title_i18n, locale, category.title)
  const categoryDescription = category.description
    ? pickI18nString(category.description_i18n, locale, category.description)
    : undefined
  const siteUrl = process.env.NEXT_PUBLIC_SITE_URL ?? 'http://localhost:3000'
  const listItems = Array.isArray(items)
    ? items
    : items.results ?? []

  const jsonLdData = {
    '@context': 'https://schema.org',
    '@type': 'ItemList',
    name: categoryTitle,
    description: categoryDescription,
    itemListElement: listItems.map((item, index) => {
      const title = experienceTitleWithCity(
        pickI18nString(item.title_i18n, locale, item.title),
        item.city_locative_i18n,
        locale
      )

      return {
        '@type': 'ListItem',
        position: index + 1,
        name: title,
        url: `${siteUrl}/${locale}/catalog/${item.slug}`,
      }
    }),
  }

  return (
    <>
      <JsonLd id="category-itemlist-jsonld" data={jsonLdData} />
      <Container padded>
        <Section>
          <CategoryDetailContent
            slug={slug}
            locale={locale}
            initialCategories={categories}
            initialCategory={category}
            initialExperiences={items}
          />
        </Section>
      </Container>
    </>
  )
}
