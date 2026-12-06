'use client'

import {
  X, RotateCcw, Loader2
} from 'lucide-react'
import { useTranslations } from 'next-intl'

import { Button } from '@/components/ui/button'
import { FilterButton } from '@/components/ui/filter-button'
import { SearchField } from '@/components/ui/search-field'
import { pickI18nString } from '@/lib/i18n/pick-i18n'
import type {
  CategoryListResponse,
  TagListItem,
} from '@/lib/api/gifts-api'

type Props = {
  locale: string
  categories: Array<CategoryListResponse['results'][number] & { icon?: string }>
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
  isLoading?: boolean
  hasActiveFilters: boolean
  onClose: () => void
  onToggleCategory: (slug: string) => void
  onSelectAll: () => void
  onSearchChange: (value: string) => void
  onPriceMinChange: (value: string) => void
  onPriceMaxChange: (value: string) => void
  onCityChange: (value: string) => void
  onLanguagesChange: (value: string[]) => void
  onPersonCountChange: (value: string) => void
  onTagChange: (value: string) => void
  onAvailabilityChange: (value: string) => void
  onSeasonChange: (value: string) => void
  onReset: () => void
}

export function FiltersOverlayPanel({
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
  isLoading = false,
  hasActiveFilters,
  onClose,
  onToggleCategory,
  onSelectAll,
  onSearchChange,
  onPriceMinChange,
  onPriceMaxChange,
  onCityChange,
  onLanguagesChange,
  onPersonCountChange,
  onTagChange,
  onAvailabilityChange,
  onSeasonChange,
  onReset,
}: Props) {
  const t = useTranslations('catalog')
  const tActions = useTranslations('actions')

  const cityOptions = [
    {
      value: 'tbilisi',
      label: t('city.tbilisi'),
    },
    {
      value: 'batumi',
      label: t('city.batumi'),
    },
  ]

  const languageOptions = [
    {
      value: 'ru',
      label: t('language.ru'),
    },
    {
      value: 'en',
      label: t('language.en'),
    },
    {
      value: 'ka',
      label: t('language.ka'),
    },
  ]

  const personOptions = [
    {
      value: '1',
      label: t('peopleCount', { value: 1 }),
    },
    {
      value: '2',
      label: t('peopleCount', { value: 2 }),
    },
    {
      value: '3',
      label: t('peopleCount', { value: '3+' }),
    },
  ]

  const availabilityOptions = [
    {
      value: 'year_round',
      label: t('availabilityYearRound'),
    },
    {
      value: 'seasonal',
      label: t('availabilitySeasonal'),
    },
  ]

  const seasonOptions = [
    {
      value: 'winter',
      label: t('season.winter'),
    },
    {
      value: 'spring',
      label: t('season.spring'),
    },
    {
      value: 'summer',
      label: t('season.summer'),
    },
    {
      value: 'autumn',
      label: t('season.autumn'),
    },
  ]

  return (
    <div className="relative z-90 rounded-xl border border-border bg-background shadow-(--elevation-3) max-h-[calc(100vh-var(--app-header-height)-var(--selection-banner-height,0px)-6rem)] flex flex-col">
      <div className="border-b border-border/60 px-4 py-3 shrink-0">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <span className="text-lg font-semibold tracking-tight">
              {t('filtersToggle')}
            </span>
            {isLoading ? (
              <Loader2 className="h-4 w-4 animate-spin text-muted-foreground" aria-hidden="true" />
            ) : null}
          </div>
          <div className="flex items-center gap-2">
            {hasActiveFilters && (
              <Button
                variant="ghost"
                size="sm"
                onClick={onReset}
                className="gap-2"
              >
                <RotateCcw className="h-4 w-4" />
                {tActions('reset')}
              </Button>
            )}
            <Button
              variant="ghost"
              size="sm"
              onClick={onClose}
              className="gap-2"
              aria-label={tActions('close')}
              title={tActions('close')}
            >
              <X className="h-4 w-4" />
            </Button>
          </div>
        </div>
      </div>

      <div className="overflow-y-auto flex-1 min-h-0">
        <div className="grid gap-6 p-4 md:grid-cols-2 items-start">
          <div className="col-span-2 flex flex-col sm:flex-row justify-between gap-3">
            <SearchField
              value={searchValue}
              onChange={onSearchChange}
              label={t('searchLabel')}
              placeholder={t('searchPlaceholder')}
              containerClassName="flex-1 grow-3"
            />

            <div className="grid gap-2 flex-1 grow-2">
              <span className="text-sm font-medium text-foreground">{t('priceLabel')}</span>
              <div className="flex gap-2">
                <input
                  type="number"
                  inputMode="numeric"
                  min={0}
                  value={priceMinValue}
                  onChange={(e) => onPriceMinChange(e.target.value)}
                  placeholder={t('priceFrom')}
                  className="h-10 w-1/2 rounded-md border border-border bg-background px-3 text-sm text-foreground shadow-(--elevation-1) transition-all focus:outline-none focus:ring-2 focus:ring-ring"
                />
                <input
                  type="number"
                  inputMode="numeric"
                  min={0}
                  value={priceMaxValue}
                  onChange={(e) => onPriceMaxChange(e.target.value)}
                  placeholder={t('priceTo')}
                  className="h-10 w-1/2 rounded-md border border-border bg-background px-3 text-sm text-foreground shadow-(--elevation-1) transition-all focus:outline-none focus:ring-2 focus:ring-ring"
                />
              </div>
            </div>
          </div>

          <div className="grid gap-2 md:col-span-2">
            <span className="text-sm font-medium text-foreground">{t('categoriesLabel')}</span>
            <div className="flex flex-wrap gap-2">
              <FilterButton
                onClick={onSelectAll}
                isActive={selectedCategories.length === 0}
              >
                {t('categoriesAll')}
              </FilterButton>
              {categories.map((c) => {
                const label = pickI18nString(c.title_i18n, locale, c.title)
                const isActive = selectedCategories.includes(c.slug)
                return (
                  <FilterButton
                    key={c.slug}
                    onClick={() => onToggleCategory(c.slug)}
                    isActive={isActive}
                  >
                    {label}
                  </FilterButton>
                )
              })}
            </div>
          </div>

          {tags.length > 0 && (
            <div className="grid gap-2 md:col-span-2">
              <span className="text-sm font-medium text-foreground">{t('tagsLabel')}</span>
              <div className="flex flex-wrap gap-2">
                <FilterButton
                  onClick={() => onTagChange('')}
                  isActive={selectedTags.length === 0}
                >
                  {t('filtersAll')}
                </FilterButton>
                {tags.map((tag) => {
                  const label = pickI18nString(tag.title_i18n, locale, tag.title_ru)
                  const isActive = selectedTags.includes(tag.slug)
                  return (
                    <FilterButton
                      key={tag.slug}
                      onClick={() => onTagChange(tag.slug)}
                      isActive={isActive}
                    >
                      {label}
                    </FilterButton>
                  )
                })}
              </div>
            </div>
          )}

          <div className="grid gap-2">
            <span className="text-sm font-medium text-foreground">{t('cityLabel')}</span>
            <div className="flex flex-wrap gap-2">
              <FilterButton
                onClick={() => onCityChange('')}
                isActive={selectedCities.length === 0}
              >
                {t('filtersAll')}
              </FilterButton>
              {cityOptions.map((option) => (
                <FilterButton
                  key={option.value}
                  onClick={() => onCityChange(option.value)}
                  isActive={selectedCities.includes(option.value)}
                >
                  {option.label}
                </FilterButton>
              ))}
            </div>
          </div>

          <div className="grid gap-2">
            <span className="text-sm font-medium text-foreground">{t('languagesLabel')}</span>
            <div className="flex flex-wrap gap-2">
              <FilterButton
                onClick={() => onLanguagesChange([])}
                isActive={selectedLanguages.length === 0}
              >
                {t('filtersAll')}
              </FilterButton>
              {languageOptions.map((option) => {
                const isActive = selectedLanguages.includes(option.value)
                return (
                  <FilterButton
                    key={option.value}
                    onClick={() => {
                      const next = isActive
                        ? selectedLanguages.filter((lang) => lang !== option.value)
                        : [
                          ...selectedLanguages,
                          option.value
                        ]
                      onLanguagesChange(next)
                    }}
                    isActive={isActive}
                  >
                    {option.label}
                  </FilterButton>
                )
              })}
            </div>
          </div>

          <div className="grid gap-2">
            <span className="text-sm font-medium text-foreground">{t('peopleLabel')}</span>
            <div className="flex flex-wrap gap-2">
              <FilterButton
                onClick={() => onPersonCountChange('')}
                isActive={selectedPersonCounts.length === 0}
              >
                {t('filtersAll')}
              </FilterButton>
              {personOptions.map((option) => (
                <FilterButton
                  key={option.value}
                  onClick={() => onPersonCountChange(option.value)}
                  isActive={selectedPersonCounts.includes(option.value)}
                >
                  {option.label}
                </FilterButton>
              ))}
            </div>
          </div>

          <div className="grid gap-2">
            <span className="text-sm font-medium text-foreground">{t('availabilityLabel')}</span>
            <div className="flex flex-wrap gap-2">
              <FilterButton
                onClick={() => onAvailabilityChange('')}
                isActive={selectedAvailability.length === 0}
              >
                {t('filtersAll')}
              </FilterButton>
              {availabilityOptions.map((option) => (
                <FilterButton
                  key={option.value}
                  onClick={() => onAvailabilityChange(option.value)}
                  isActive={selectedAvailability === option.value}
                >
                  {option.label}
                </FilterButton>
              ))}
            </div>
          </div>

          <div className="grid gap-2">
            <span className="text-sm font-medium text-foreground">{t('seasonsLabel')}</span>
            <div className="flex flex-wrap gap-2">
              <FilterButton
                onClick={() => onSeasonChange('')}
                isActive={selectedSeasons.length === 0}
              >
                {t('filtersAll')}
              </FilterButton>
              {seasonOptions.map((option) => (
                <FilterButton
                  key={option.value}
                  onClick={() => onSeasonChange(option.value)}
                  isActive={selectedSeasons.includes(option.value)}
                >
                  {option.label}
                </FilterButton>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
