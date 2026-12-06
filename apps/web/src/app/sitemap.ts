import type { MetadataRoute } from 'next'

import {
  getCategories,
  getExperiences,
  type ExperienceListItem,
} from '@/lib/api/gifts-api'
import { locales } from '@/i18n/routing'

const STATIC_PATHS = [
  '',
  '/catalog',
  '/suggestions',
  '/about',
  '/contacts',
  '/how-it-works',
  '/faq',
  '/partners',
  '/privacy',
  '/terms',
  '/offer',
]

async function getAllExperiences() {
  const pageSize = 100
  const all: ExperienceListItem[] = []

  let page = 1
  while (true) {
    const response = await getExperiences({
      page,
      pageSize,
    })

    if (Array.isArray(response)) {
      all.push(...(response as ExperienceListItem[]))
      break
    }

    const results = response?.results ?? []
    all.push(...results)

    const totalCount = typeof response?.count === 'number'
      ? response.count
      : null

    const hasNext = Boolean(response?.next)
    if (!hasNext) {
      break
    }

    if (totalCount !== null && all.length >= totalCount) {
      break
    }

    page += 1
  }

  return all
}

export default async function sitemap(): Promise<MetadataRoute.Sitemap> {
  const siteUrl = process.env.NEXT_PUBLIC_SITE_URL ?? 'http://localhost:3000'
  const allowIndexing = process.env.NEXT_PUBLIC_ALLOW_INDEXING === 'true'
  const exposeSitemap =
    allowIndexing ||
    process.env.EXPOSE_SITEMAP === 'true' ||
    process.env.NODE_ENV !== 'production'

  if (!exposeSitemap) {
    return []
  }

  const [
    categoriesResponse,
    experiences
  ] = await Promise.all([
    getCategories(),
    getAllExperiences(),
  ])

  const categories = Array.isArray(categoriesResponse)
    ? categoriesResponse
    : categoriesResponse.results ?? []

  const staticUrls = locales.flatMap((locale) => (
    STATIC_PATHS.map((path) => ({
      url: `${siteUrl}/${locale}${path}`,
      lastModified: new Date(),
    }))
  ))

  const categoryUrls = locales.flatMap((locale) => (
    categories.map((category) => ({
      url: `${siteUrl}/${locale}/catalog/categories/${category.slug}`,
      lastModified: new Date(),
    }))
  ))

  const experienceUrls = locales.flatMap((locale) => (
    experiences.map((experience) => ({
      url: `${siteUrl}/${locale}/catalog/${experience.slug}`,
      lastModified: new Date(),
    }))
  ))

  return [
    ...staticUrls,
    ...categoryUrls,
    ...experienceUrls,
  ]
}
