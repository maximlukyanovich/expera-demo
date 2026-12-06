'use client'

import Link from 'next/link'
import { Loader2 } from 'lucide-react'
import { useTranslations } from 'next-intl'

import { trackEvent } from '@/components/analytics/track-event'
import {
  EventCard,
  EventCardSkeleton,
} from '@/components/events'
import { NoData } from '@/components/no-data'
import { ExperienceListItem } from '@/components/catalog/experience-list-item'
import { personCountLabel } from '@/lib/experience/person-count'
import { ExperienceListItemSkeleton } from '@/components/catalog/experience-list-item-skeleton'
import { SuggestExperienceCta } from '@/components/catalog/suggest-experience-cta'
import { useSelectionMode } from '@/components/selection-mode/selection-mode-context'
import { Button } from '@/components/ui/button'
import { pickI18nString } from '@/lib/i18n/pick-i18n'
import { experienceTitleWithCity } from '@/lib/experience/title-with-city'
import type { PriceRange } from '@/lib/experience-variants'
import type { ExperienceListResponse } from '@/lib/api/gifts-api'

type ExperienceItem = ExperienceListResponse['results'][number]

type CatalogResultsProps = {
  items: ExperienceItem[]
  isLoading: boolean
  isMobile: boolean
  isLoadingMore: boolean
  canLoadMore: boolean
  viewMode: 'grid' | 'list'
  isSelectionMode: boolean
  currentSelectFor: string
  locale: string
  /** Активный фильтр цены — карточка покажет минимум среди подходящих комбинаций. */
  priceRange?: PriceRange
  certificateBalance: number
  hasCertificateData: boolean
  suggestionsHref: string
  onOpenConfirm: (item: ExperienceItem, optionId?: string | null) => void
  onOptionSelect: (slug: string, optionId: string) => void
  onBuyItem: (item: ExperienceItem) => void
  onLoadMore: () => void
  resolveOption: (item: ExperienceItem) => {
    option: ExperienceItem['options'][number] | undefined
    price: number
    priceText: string
    options: ExperienceItem['options']
  }
}

export function CatalogResults({
  items,
  isLoading,
  isMobile,
  isLoadingMore,
  canLoadMore,
  viewMode,
  isSelectionMode,
  currentSelectFor,
  locale,
  priceRange,
  certificateBalance,
  hasCertificateData,
  suggestionsHref,
  onOpenConfirm,
  onOptionSelect,
  onBuyItem,
  onLoadMore,
  resolveOption,
}: CatalogResultsProps) {
  const t = useTranslations('catalog')
  const tExperience = useTranslations('experience')
  const { setHoveredService } = useSelectionMode()

  const isListView = viewMode === 'list'
  const skeletonCount = isListView && isMobile ? 2 : 3

  return (
    <>
      <h2 className="sr-only">{t('resultsTitle')}</h2>
      <div className="mt-3 w-full">
        {isLoading ? (
          <div
            className={
              isListView
                ? 'flex flex-col gap-4'
                : 'grid gap-4 sm:grid-cols-2 lg:grid-cols-3'
            }
          >
            {Array.from({ length: skeletonCount }).map((_, i) => (
              isListView
                ? <ExperienceListItemSkeleton key={i} />
                : <EventCardSkeleton key={i} />
            ))}
          </div>
        ) : currentSelectFor ? (
          items.length === 0 ? (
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
            <div
              className={
                isListView
                  ? 'flex flex-col gap-4'
                  : 'grid gap-4 sm:grid-cols-2 lg:grid-cols-3'
              }
            >
              {items.map((item) => {
                const {
                  option: selectedOption,
                  price: selectedPrice,
                  options,
                } = resolveOption(item)
                const title = experienceTitleWithCity(
                  pickI18nString(item.title_i18n, locale, item.title),
                  item.city_locative_i18n,
                  locale
                )

                const handleSelectClick = (e: React.MouseEvent) => {
                  e.preventDefault()
                  e.stopPropagation()
                  onOpenConfirm(item, selectedOption?.id)
                }

                const personCountSelector = options.length > 0 ? (
                  <div className="flex flex-wrap gap-2">
                    {options.map((option) => {
                      const optionPrice = parseFloat(option.price_gel)
                      const isDisabled = !option.is_available || (
                        isSelectionMode && hasCertificateData
                          ? optionPrice > certificateBalance
                          : false
                      )
                      const isSelected = selectedOption?.id === option.id

                      return (
                        <button
                          key={option.id}
                          type="button"
                          disabled={isDisabled}
                          onClick={(e) => {
                            e.preventDefault()
                            e.stopPropagation()
                            onOptionSelect(item.slug, option.id)
                            if (isSelectionMode) {
                              setHoveredService({
                                price: optionPrice,
                                name: title,
                              })
                            }
                          }}
                          className={`inline-flex items-center rounded-sm border px-2.5 py-1 text-xs transition-all duration-200 ease-out ${
                            isSelected
                              ? 'border-brand bg-brand/10 text-foreground'
                              : 'border-border bg-background text-muted-foreground'
                          } ${
                            isDisabled
                              ? 'cursor-not-allowed opacity-50'
                              : 'cursor-pointer hover:shadow-(--elevation-1)'
                          }`}
                        >
                          {personCountLabel(
                            tExperience,
                            option.person_count,
                            option.person_count_is_upper_bound
                          )}
                        </button>
                      )
                    })}
                  </div>
                ) : null

                return (
                  <Link
                    key={item.id}
                    href={`/${locale}/catalog/${item.slug}?selectFor=${currentSelectFor}`}
                    className="block cursor-pointer"
                    title={title}
                    onMouseEnter={() => {
                      setHoveredService({
                        price: selectedPrice,
                        name: title,
                      })
                    }}
                    onMouseLeave={() => setHoveredService(undefined)}
                  >
                    {isListView ? (
                      <ExperienceListItem
                        priceRange={priceRange}
                        data={item}
                        locale={locale}
                        personCountSelector={personCountSelector}
                        onBuyClick={handleSelectClick}
                        buyButtonLabel={t('choose')}
                      />
                    ) : (
                      <EventCard
                        priceRange={priceRange}
                        data={item}
                        locale={locale}
                        onBuyClick={handleSelectClick}
                        buyButtonLabel={t('choose')}
                        alwaysShowButton
                        className="transition-all"
                      />
                    )}
                  </Link>
                )
              })}
            </div>
          )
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
          <div
            className={
              isListView
                ? 'flex flex-col gap-4'
                : 'grid gap-4 sm:grid-cols-2 lg:grid-cols-3'
            }
          >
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
                  onClick={() => {
                    trackEvent('select_item', {
                      source: 'catalog',
                      experience_slug: item.slug,
                      item_name: title,
                      item_list_name: 'catalog',
                    })
                  }}
                >
                  {isListView ? (
                    <ExperienceListItem
                      priceRange={priceRange}
                      data={item}
                      locale={locale}
                      onBuyClick={(e) => {
                        e.preventDefault()
                        e.stopPropagation()
                        onBuyItem(item)
                      }}
                      buyButtonLabel={t('buyAsGift')}
                    />
                  ) : (
                    <EventCard
                      priceRange={priceRange}
                      data={item}
                      locale={locale}
                      onBuyClick={(e) => {
                        e.preventDefault()
                        e.stopPropagation()
                        onBuyItem(item)
                      }}
                      buyButtonLabel={t('buyAsGift')}
                    />
                  )}
                </Link>
              )
            })}
          </div>
        )}
      </div>

      {!isLoading && items.length > 0 && canLoadMore ? (
        <div className="mt-8 flex flex-col items-center gap-3">
          <Button
            type="button"
            variant="outline"
            size="lg"
            onClick={onLoadMore}
            disabled={isLoadingMore}
            className="gap-2"
          >
            {isLoadingMore ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" />
                {t('loadingMore')}
              </>
            ) : t('showMore')}
          </Button>
        </div>
      ) : null}

      {!isLoading && items.length > 0 && !canLoadMore ? (
        <div className="mt-8">
          <SuggestExperienceCta locale={locale} />
        </div>
      ) : null}
    </>
  )
}
