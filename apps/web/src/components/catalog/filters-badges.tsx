'use client'

import { X } from 'lucide-react'
import { useTranslations } from 'next-intl'

import { pickI18nString } from '@/lib/i18n/pick-i18n'
import type {
  CategoryListResponse,
  TagListItem,
} from '@/lib/api/gifts-api'
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from '@/components/ui/tooltip'

type Props = {
  locale: string
  categories: Array<CategoryListResponse['results'][number]>
  tags: TagListItem[]
  selectedCategories: string[]
  selectedTags: string[]
  searchValue: string
  priceMinValue: string
  priceMaxValue: string
  selectedCities: string[]
  selectedLanguages: string[]
  selectedPersonCounts: string[]
  selectedAvailability: string
  selectedSeasons: string[]
  onToggleCategory: (slug: string) => void
  onSearchChange: (value: string) => void
  onPriceMinChange: (value: string) => void
  onPriceMaxChange: (value: string) => void
  onCityChange: (value: string) => void
  onLanguagesChange: (value: string[]) => void
  onPersonCountChange: (value: string) => void
  onTagChange: (value: string) => void
  onAvailabilityChange: (value: string) => void
  onSeasonChange: (value: string) => void
  className?: string
}

export function FiltersBadges({
  locale,
  categories,
  tags,
  selectedCategories,
  selectedTags,
  searchValue,
  priceMinValue,
  priceMaxValue,
  selectedCities,
  selectedLanguages,
  selectedPersonCounts,
  selectedAvailability,
  selectedSeasons,
  onToggleCategory,
  onSearchChange,
  onPriceMinChange,
  onPriceMaxChange,
  onCityChange,
  onLanguagesChange,
  onPersonCountChange,
  onTagChange,
  onAvailabilityChange,
  onSeasonChange,
  className = '',
}: Props) {
  const t = useTranslations('catalog')

  const hasActiveFilters =
    selectedCategories.length > 0 ||
    selectedTags.length > 0 ||
    searchValue.length > 0 ||
    priceMinValue.length > 0 ||
    priceMaxValue.length > 0 ||
    selectedCities.length > 0 ||
    selectedLanguages.length > 0 ||
    selectedPersonCounts.length > 0 ||
    selectedAvailability.length > 0 ||
    selectedSeasons.length > 0

  if (!hasActiveFilters) {
    return null
  }

  return (
    <TooltipProvider>
      <div className={`flex flex-wrap gap-2 ${className}`}>
        {searchValue ? (
          <button
            type="button"
            onClick={() => onSearchChange('')}
            className="inline-flex cursor-pointer items-center gap-2 rounded-md border border-border bg-background px-3 py-1 text-xs text-foreground shadow-(--elevation-1) transition-all hover:shadow-(--elevation-2)"
          >
            <Tooltip>
              <TooltipTrigger asChild>
                <span>{t('filtersBadgeSearch', { value: searchValue })}</span>
              </TooltipTrigger>
              <TooltipContent>{t('filtersBadgeSearch', { value: searchValue })}</TooltipContent>
            </Tooltip>
            <Tooltip>
              <TooltipTrigger asChild>
                <X className="h-3.5 w-3.5" />
              </TooltipTrigger>
              <TooltipContent side="top">{t('removeFilter')}</TooltipContent>
            </Tooltip>
          </button>
        ) : null}
        {priceMinValue || priceMaxValue ? (
          <button
            type="button"
            onClick={() => {
              onPriceMinChange('')
              onPriceMaxChange('')
            }}
            className="inline-flex cursor-pointer items-center gap-2 rounded-md border border-border bg-background px-3 py-1 text-xs text-foreground shadow-(--elevation-1) transition-all hover:shadow-(--elevation-2)"
          >
            <Tooltip>
              <TooltipTrigger asChild>
                <span>{t('filtersBadgePrice', {
                  min: priceMinValue || '—',
                  max: priceMaxValue || '—',
                })}</span>
              </TooltipTrigger>
              <TooltipContent>{t('filtersBadgePrice', {
                min: priceMinValue || '—',
                max: priceMaxValue || '—',
              })}
              </TooltipContent>
            </Tooltip>
            <Tooltip>
              <TooltipTrigger asChild>
                <X className="h-3.5 w-3.5" />
              </TooltipTrigger>
              <TooltipContent side="top">{t('removeFilter')}</TooltipContent>
            </Tooltip>
          </button>
        ) : null}
        {selectedCategories.map((slug) => {
          const label = categories.find((c) => c.slug === slug)
          const title = label
            ? pickI18nString(label.title_i18n, locale, label.title)
            : slug
          return (
            <button
              key={slug}
              type="button"
              onClick={() => onToggleCategory(slug)}
              className="inline-flex cursor-pointer items-center gap-2 rounded-md border border-border bg-background px-3 py-1 text-xs text-foreground shadow-(--elevation-1) transition-all hover:shadow-(--elevation-2)"
            >
              <Tooltip>
                <TooltipTrigger asChild>
                  <span>{title}</span>
                </TooltipTrigger>
                <TooltipContent>{t('badgeTitleCategory', { value: title })}</TooltipContent>
              </Tooltip>
              <Tooltip>
                <TooltipTrigger asChild>
                  <X className="h-3.5 w-3.5" />
                </TooltipTrigger>
                <TooltipContent side="top">{t('removeFilter')}</TooltipContent>
              </Tooltip>
            </button>
          )
        })}
        {selectedTags.map((slug) => {
          const label = tags.find((item) => item.slug === slug)
          const title = label
            ? pickI18nString(label.title_i18n, locale, label.title_ru)
            : slug

          return (
            <button
              key={slug}
              type="button"
              onClick={() => onTagChange(slug)}
              className="inline-flex cursor-pointer items-center gap-2 rounded-md border border-border bg-background px-3 py-1 text-xs text-foreground shadow-(--elevation-1) transition-all hover:shadow-(--elevation-2)"
            >
              <Tooltip>
                <TooltipTrigger asChild>
                  <span>{t('filtersBadgeTag', { value: title })}</span>
                </TooltipTrigger>
                <TooltipContent>{t('filtersBadgeTag', { value: title })}</TooltipContent>
              </Tooltip>
              <Tooltip>
                <TooltipTrigger asChild>
                  <X className="h-3.5 w-3.5" />
                </TooltipTrigger>
                <TooltipContent side="top">{t('removeFilter')}</TooltipContent>
              </Tooltip>
            </button>
          )
        })}
        {selectedCities.map((city) => {
          const cityLabel = t(`city.${city}`)
          return (
            <button
              key={city}
              type="button"
              onClick={() => onCityChange(city)}
              className="inline-flex cursor-pointer items-center gap-2 rounded-md border border-border bg-background px-3 py-1 text-xs text-foreground shadow-(--elevation-1) transition-all hover:shadow-(--elevation-2)"
            >
              <Tooltip>
                <TooltipTrigger asChild>
                  <span>{t('filtersBadgeCity', { value: cityLabel })}</span>
                </TooltipTrigger>
                <TooltipContent>{t('badgeTitleCity', { value: cityLabel })}</TooltipContent>
              </Tooltip>
              <Tooltip>
                <TooltipTrigger asChild>
                  <X className="h-3.5 w-3.5" />
                </TooltipTrigger>
                <TooltipContent side="top">{t('removeFilter')}</TooltipContent>
              </Tooltip>
            </button>
          )
        })}
        {selectedLanguages.map((lang) => {
          const langLabel = t(`language.${lang}`)
          return (
            <button
              key={lang}
              type="button"
              onClick={() => onLanguagesChange(selectedLanguages.filter((item) => item !== lang))}
              className="inline-flex cursor-pointer items-center gap-2 rounded-md border border-border bg-background px-3 py-1 text-xs text-foreground shadow-(--elevation-1) transition-all hover:shadow-(--elevation-2)"
            >
              <Tooltip>
                <TooltipTrigger asChild>
                  <span>{langLabel}</span>
                </TooltipTrigger>
                <TooltipContent>{t('languagesLabel')}: {langLabel}</TooltipContent>
              </Tooltip>
              <Tooltip>
                <TooltipTrigger asChild>
                  <X className="h-3.5 w-3.5" />
                </TooltipTrigger>
                <TooltipContent side="top">{t('removeFilter')}</TooltipContent>
              </Tooltip>
            </button>
          )
        })}
        {selectedAvailability ? (
          <button
            type="button"
            onClick={() => onAvailabilityChange('')}
            className="inline-flex cursor-pointer items-center gap-2 rounded-md border border-border bg-background px-3 py-1 text-xs text-foreground shadow-(--elevation-1) transition-all hover:shadow-(--elevation-2)"
          >
            <Tooltip>
              <TooltipTrigger asChild>
                <span>{t('filtersBadgeAvailability', {
                  value: selectedAvailability === 'seasonal'
                    ? t('availabilitySeasonal')
                    : t('availabilityYearRound'),
                })}</span>
              </TooltipTrigger>
              <TooltipContent>{t('filtersBadgeAvailability', {
                value: selectedAvailability === 'seasonal'
                  ? t('availabilitySeasonal')
                  : t('availabilityYearRound'),
              })}
              </TooltipContent>
            </Tooltip>
            <Tooltip>
              <TooltipTrigger asChild>
                <X className="h-3.5 w-3.5" />
              </TooltipTrigger>
              <TooltipContent side="top">{t('removeFilter')}</TooltipContent>
            </Tooltip>
          </button>
        ) : null}
        {selectedSeasons.map((season) => {
          const seasonLabel = t(`season.${season}`)
          return (
            <button
              key={season}
              type="button"
              onClick={() => onSeasonChange(season)}
              className="inline-flex cursor-pointer items-center gap-2 rounded-md border border-border bg-background px-3 py-1 text-xs text-foreground shadow-(--elevation-1) transition-all hover:shadow-(--elevation-2)"
            >
              <Tooltip>
                <TooltipTrigger asChild>
                  <span>{t('filtersBadgeSeason', { value: seasonLabel })}</span>
                </TooltipTrigger>
                <TooltipContent>{t('badgeTitleSeason', { value: seasonLabel })}</TooltipContent>
              </Tooltip>
              <Tooltip>
                <TooltipTrigger asChild>
                  <X className="h-3.5 w-3.5" />
                </TooltipTrigger>
                <TooltipContent side="top">{t('removeFilter')}</TooltipContent>
              </Tooltip>
            </button>
          )
        })}
        {selectedPersonCounts.map((count) => {
          const peopleLabel = t('filtersBadgePeople', { value: count === '3' ? '3+' : count })
          return (
            <button
              key={count}
              type="button"
              onClick={() => onPersonCountChange(count)}
              className="inline-flex cursor-pointer items-center gap-2 rounded-md border border-border bg-background px-3 py-1 text-xs text-foreground shadow-(--elevation-1) transition-all hover:shadow-(--elevation-2)"
            >
              <Tooltip>
                <TooltipTrigger asChild>
                  <span>{peopleLabel}</span>
                </TooltipTrigger>
                <TooltipContent>{t('badgeTitlePeople', { value: peopleLabel })}</TooltipContent>
              </Tooltip>
              <Tooltip>
                <TooltipTrigger asChild>
                  <X className="h-3.5 w-3.5" />
                </TooltipTrigger>
                <TooltipContent side="top">{t('removeFilter')}</TooltipContent>
              </Tooltip>
            </button>
          )
        })}
      </div>
    </TooltipProvider>
  )
}
