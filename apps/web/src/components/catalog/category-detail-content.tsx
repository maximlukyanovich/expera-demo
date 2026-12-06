'use client'

import Link from 'next/link'
import { useTranslations } from 'next-intl'

import {
  EventCard, EventCardSkeleton
} from '@/components/events'
import { NoData } from '@/components/no-data'
import {
  useCategories, useCategory, useExperiences
} from '@/lib/api/use-catalog'
import { shouldShowSkeleton } from '@/lib/api/hydration'
import { pickI18nString } from '@/lib/i18n/pick-i18n'
import { experienceTitleWithCity } from '@/lib/experience/title-with-city'
import type {
  CategoryDetailResponse,
  CategoryListResponse,
  ExperienceListResponse,
} from '@/lib/api/gifts-api'

type Props = {
  slug: string
  locale: string
  initialCategories?: CategoryListResponse
  initialCategory?: CategoryDetailResponse
  initialExperiences?: ExperienceListResponse
}

export function CategoryDetailContent({
  slug,
  locale,
  initialCategories,
  initialCategory,
  initialExperiences,
}: Props) {
  const t = useTranslations('catalog')

  const suggestionsHref = `/${locale}/suggestions`
  const categoriesQuery = useCategories({
    initialData: initialCategories,
  })

  // Получаем категорию, но используем initialData для гидрации
  const categoryQuery = useCategory(slug, {
    initialData: initialCategory,
  })

  const experiencesQuery = useExperiences(
    { categories: [slug] },
    {
      initialData: initialExperiences,
    }
  )

  const categories = categoriesQuery.data?.results ?? []
  const items = experiencesQuery.data?.results ?? []

  const categoryData = categoryQuery.data ?? initialCategory
  const categoryTitle = categoryData
    ? pickI18nString(categoryData.title_i18n, locale, categoryData.title)
    : slug
  const categoryDescription = categoryData?.description
    ? pickI18nString(categoryData.description_i18n, locale, categoryData.description)
    : undefined

  const showCategoriesSkeleton = shouldShowSkeleton(
    categoriesQuery.isLoading,
    categoriesQuery.data
  )
  const showExperiencesSkeleton = shouldShowSkeleton(
    experiencesQuery.isLoading,
    experiencesQuery.data
  )

  return (
    <>
      <h1 className="mb-4 text-3xl font-bold tracking-tight sm:text-4xl">
        {categoryTitle}
      </h1>
      {categoryDescription ? (
        <p className="mb-8 text-lg text-muted-foreground md:text-xl">
          {categoryDescription}
        </p>
      ) : null}

      {showCategoriesSkeleton ? (
        <div className="mb-6 flex flex-wrap gap-2">
          {Array.from({ length: 5 }).map((_, i) => (
            <div
              key={i}
              className="h-8 w-24 animate-pulse rounded-md bg-muted"
            />
          ))}
        </div>
      ) : categories.length > 0 ? (
        <div className="mb-6 flex flex-wrap gap-2">
          <Link
            href={`/${locale}/catalog`}
            className="inline-flex cursor-pointer items-center rounded-md border border-border bg-background px-3 py-1.5 text-sm text-foreground shadow-(--elevation-1) transition-all hover:shadow-(--elevation-2)"
            title={t('categoriesAll')}
          >
            {t('categoriesAll')}
          </Link>

          {categories.map((c) => {
            const label = pickI18nString(c.title_i18n, locale, c.title)
            const isActive = c.slug === slug

            return (
              <Link
                key={c.slug}
                href={`/${locale}/catalog/categories/${c.slug}`}
                className={
                  isActive
                    ? 'inline-flex cursor-pointer items-center rounded-md bg-brand px-3 py-1.5 text-sm font-semibold text-brand-foreground shadow-(--elevation-1) transition-all hover:shadow-(--elevation-2)'
                    : 'inline-flex cursor-pointer items-center rounded-md border border-border bg-background px-3 py-1.5 text-sm text-foreground shadow-(--elevation-1) transition-all hover:shadow-(--elevation-2)'
                }
                title={label}
              >
                {label}
              </Link>
            )
          })}
        </div>
      ) : null}

      {showExperiencesSkeleton ? (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {Array.from({ length: 3 }).map((_, i) => (
            <EventCardSkeleton key={i} />
          ))}
        </div>
      ) : items.length === 0 ? (
        <NoData
          title={t('emptyTitle')}
          description={t('emptyDescription')}
          actionLabel={t('emptyAction')}
          actionHref={`/${locale}`}
          secondaryActionLabel={t('suggestCta')}
          secondaryActionHref={suggestionsHref}
          secondaryActionClassName="bg-brand text-brand-foreground hover:bg-brand/90"
        />
      ) : (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {items.map((item) => {

            const title = experienceTitleWithCity(
              pickI18nString(item.title_i18n, locale, item.title),
              item.city_locative_i18n,
              locale
            )

            return (
              <Link
                key={item.id}
                href={`/${locale}/catalog/${item.slug}`}
                className="block cursor-pointer"
                title={title}
              >
                <EventCard
                  data={item}
                  locale={locale}
                />
              </Link>
            )
          })}
        </div>
      )}
    </>
  )
}
