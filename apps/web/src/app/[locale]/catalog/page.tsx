import type { Metadata } from 'next'
import { notFound } from 'next/navigation'
import { getTranslations } from 'next-intl/server'

import {
  Container,
  Section
} from '@/components/layout'
import { JsonLd } from '@/components/seo/json-ld'
import { Breadcrumbs } from '@/components/ui/breadcrumbs'
import { CatalogContent } from '@/components/catalog/catalog-content'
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
  buildSeoMetadata,
  getStaticSeoText
} from '@/lib/seo/metadata'
import { isLocale } from '@/i18n/routing'
import { getCityLocativeBySlug } from '@/lib/seo/city-locative'

type Props = {
  params: Promise<{
    locale: string
  }>
  searchParams: Promise<{
    selectFor?: string
    category?: string
    categories?: string
    tags?: string
    search?: string
    price_min?: string
    price_max?: string
    city?: string
    languages?: string
    person_count?: string
    availability?: string
    seasons?: string
    ordering?: string
    page?: string
  }>
}

export async function generateMetadata({
  params,
  searchParams,
}: Props): Promise<Metadata> {
  const { locale } = await params
  const {
    category,
    categories,
    tags,
    search,
    price_min,
    price_max,
    city,
    languages,
    person_count,
    availability,
    seasons,
    ordering,
    page,
  } = await searchParams

  if (!isLocale(locale)) {
    return {}
  }

  const allowIndexing = process.env.NEXT_PUBLIC_ALLOW_INDEXING === 'true'
  const catalogSeo = getStaticSeoText('catalog', locale)

  const categoriesList = categories ? categories.split(',').filter(Boolean) : []
  const tagsList = tags ? tags.split(',').filter(Boolean) : []
  const hasExplicitPageQuery = typeof page === 'string' && page.trim().length > 0
  const pageNumber = Number(page)
  const currentPage = Number.isFinite(pageNumber) && pageNumber > 1
    ? Math.floor(pageNumber)
    : 1
  const hasFilterQuery =
    Boolean(search) ||
    Boolean(price_min) ||
    Boolean(price_max) ||
    Boolean(city) ||
    Boolean(languages) ||
    Boolean(person_count) ||
    Boolean(availability) ||
    Boolean(seasons) ||
    Boolean(ordering) ||
    tagsList.length > 0 ||
    categoriesList.length > 1 ||
    currentPage > 1 ||
    hasExplicitPageQuery
  const categorySlug = category ?? (categoriesList.length === 1 ? categoriesList[0] : undefined)

  // Если указана категория — используем SEO шаблон категории
  if (categorySlug) {
    try {
      const categoryData = await getCategory(categorySlug)
      const categoryTitle = pickI18nString(categoryData.title_i18n, locale, categoryData.title)
      const citySlug = city?.split(',').map((value) => value.trim()).filter(Boolean)[0]
      const canonical = `/${locale}/catalog/categories/${categorySlug}`
      const seoText = buildCategorySeoText({
        locale,
        categoryName: categoryTitle,
        categorySlug,
        cityLocativeI18n: await getCityLocativeBySlug(citySlug),
      })

      return buildSeoMetadata({
        locale,
        title: seoText.title,
        description: seoText.description,
        canonical,
        languagePaths: buildLocalizedPaths(`/catalog/categories/${categorySlug}`),
        ogImagePath: categoryData.image_url || '/images/og/catalog.webp',
        robots: !allowIndexing
          ? {
            index: false,
            follow: false,
          }
          : hasFilterQuery
            ? {
              index: false,
              follow: true,
            }
            : undefined,
      })
    } catch (error) {
      if (error instanceof ApiError && error.status === 404) {
        notFound()
      }
    }
  }

  // Общая страница каталога
  const canonical = `/${locale}/catalog`

  return buildSeoMetadata({
    locale,
    title: catalogSeo.title,
    description: catalogSeo.description,
    canonical,
    languagePaths: buildLocalizedPaths('/catalog'),
    ogImagePath: '/images/og/catalog.webp',
    robots: !allowIndexing
      ? {
        index: false,
        follow: false,
      }
      : hasFilterQuery
        ? {
          index: false,
          follow: true,
        }
        : undefined,
  })
}

export default async function CatalogPage({
  params,
  searchParams,
}: Props) {
  const { locale } = await params
  if (!isLocale(locale)) {
    return null
  }

  const {
    selectFor,
    category,
    categories: categoriesParam,
    tags,
    search,
    price_min,
    price_max,
    city,
    languages,
    person_count,
    availability,
    seasons,
    ordering,
    page,
  } = await searchParams

  const categoriesList = categoriesParam
    ? categoriesParam.split(',').filter(Boolean)
    : []
  const citiesList = city
    ? city.split(',').filter(Boolean)
    : []
  const languagesList = languages
    ? languages.split(',').filter(Boolean)
    : []
  const personCountsList = person_count
    ? person_count.split(',').filter(Boolean)
    : []
  const tagsList = tags
    ? tags.split(',').filter(Boolean)
    : []
  const seasonsList = seasons
    ? seasons.split(',').filter(Boolean)
    : []
  const pageNumber = Number(page)
  const currentPage = Number.isFinite(pageNumber) && pageNumber > 1
    ? Math.floor(pageNumber)
    : 1

  // Фетчим данные на сервере для SSR
  const categories = await getCategories()

  // Получаем данные категории если указана
  let categoryData = null
  if (category) {
    try {
      categoryData = await getCategory(category)
    } catch (error) {
      if (error instanceof ApiError && error.status === 404) {
        notFound()
      }
      throw error
    }
  }

  const baseFilters = {
    categories: categoriesList.length > 0
      ? categoriesList
      : category
        ? [category]
        : undefined,
    tags: tagsList.length > 0 ? tagsList : undefined,
    search: search || undefined,
    priceMin: price_min || undefined,
    priceMax: price_max || undefined,
    cities: citiesList,
    languages: languagesList,
    personCounts: personCountsList,
    availability: availability || undefined,
    seasons: seasonsList,
    ordering: ordering || undefined,
  }

  const items = currentPage === 1
    ? await getExperiences(baseFilters)
    : await (async () => {
      const responses = []

      for (let pageIndex = 1; pageIndex <= currentPage; pageIndex += 1) {
        try {
          const response = await getExperiences({
            ...baseFilters,
            page: pageIndex,
          })
          responses.push(response)
        } catch (error) {
          if (error instanceof ApiError && (error.status === 404 || error.status === 400)) {
            break
          }
          throw error
        }
      }

      if (responses.length === 0) {
        return getExperiences(baseFilters)
      }

      const mergedResults = responses.flatMap((response) => response.results ?? [])
      const total = responses[0]?.count ?? mergedResults.length
      const last = responses[responses.length - 1]

      return {
        ...responses[0],
        count: total,
        next: last?.next ?? null,
        previous: responses.length > 1 ? responses[responses.length - 2]?.previous ?? null : null,
        results: mergedResults,
      }
    })()

  // Генерируем JSON-LD для страницы категории
  const tBreadcrumbs = await getTranslations('breadcrumbs')
  const catalogHref = selectFor
    ? {
      pathname: `/${locale}/catalog`,
      query: { selectFor }
    }
    : `/${locale}/catalog`
  const breadcrumbs = [
    {
      label: tBreadcrumbs('home'),
      href: `/${locale}`
    },
    {
      label: tBreadcrumbs('catalog'),
      href: catalogHref
    },
  ]

  const siteUrl = process.env.NEXT_PUBLIC_SITE_URL ?? 'http://localhost:3000'
  let jsonLdData = null

  if (categoryData) {
    const categoryTitle = pickI18nString(categoryData.title_i18n, locale, categoryData.title)
    const categoryDescription = categoryData.description
      ? pickI18nString(categoryData.description_i18n, locale, categoryData.description)
      : undefined
    const listItems = Array.isArray(items)
      ? items
      : items.results ?? []

    jsonLdData = {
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
  }

  return (
    <>
      {jsonLdData && <JsonLd id="category-itemlist-jsonld" data={jsonLdData} />}
      <Container padded>
        <Section>
          <Breadcrumbs items={breadcrumbs} />
          <CatalogContent
            locale={locale}
            selectFor={selectFor}
            category={category}
            initialCategories={categories}
            initialCategory={categoryData}
            initialExperiences={items}
          />
        </Section>
      </Container>
    </>
  )
}
