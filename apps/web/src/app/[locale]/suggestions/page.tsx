import type { Metadata } from 'next'

import { Section } from '@/components/layout'
import { getSuggestions } from '@/lib/api/gifts-api'
import { isLocale } from '@/i18n/routing'
import {
  buildLocalizedPaths,
  buildSeoMetadata,
  getStaticSeoText
} from '@/lib/seo/metadata'
import { SUGGESTIONS_LIST_PAGE_SIZE } from '@/components/suggestions/suggestions.constants'

import { SuggestionsContent } from '../../../components/suggestions/suggestions-content'

type Props = {
  params: Promise<{
    locale: string
  }>
  searchParams: Promise<{
    q?: string
    city?: string
    category?: string
    sort?: string
  }>
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { locale } = await params

  if (!isLocale(locale)) {
    return {}
  }

  const seoText = getStaticSeoText('suggestions', locale)
  const canonical = `/${locale}/suggestions`

  return buildSeoMetadata({
    locale,
    title: seoText.title,
    description: seoText.description,
    canonical,
    languagePaths: buildLocalizedPaths('/suggestions'),
    ogImagePath: '/images/og/suggestions.webp',
  })
}

export default async function SuggestionsPage({
  params, searchParams
}: Props) {
  const { locale } = await params

  if (!isLocale(locale)) {
    return null
  }

  const {
    q, city, category, sort
  } = await searchParams
  const cities = city ? city.split(',').filter(Boolean) : []
  const categories = category ? category.split(',').filter(Boolean) : []
  const sortValue = sort === 'new' ? 'new' : 'trending'

  const initialSuggestions = await getSuggestions({
    q: q?.trim() || undefined,
    cities,
    categories,
    sort: sortValue,
    page: 1,
    pageSize: SUGGESTIONS_LIST_PAGE_SIZE,
  })

  return (
    <Section padded>
      <SuggestionsContent
        locale={locale}
        initialSuggestions={initialSuggestions}
      />
    </Section>
  )
}
