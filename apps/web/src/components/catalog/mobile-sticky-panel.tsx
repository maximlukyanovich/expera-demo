'use client'

import {
  useCallback,
  useState,
} from 'react'
import { Filter } from 'lucide-react'
import { useTranslations } from 'next-intl'

import type {
  CategoryListResponse,
  TagListItem,
} from '@/lib/api/gifts-api'
import { Button } from '@/components/ui/button'

import { FiltersOverlayPanel } from './mobile-filters-drawer'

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
  sortBy: string
  hasActiveFilters: boolean
  activeFiltersCount: number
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
  onSortByChange: (value: string) => void
  onReset: () => void
}

export function MobileStickyPanel({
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
  sortBy,
  hasActiveFilters,
  activeFiltersCount,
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
  onSortByChange,
  onReset,
}: Props) {
  const t = useTranslations('catalog')
  const [
    isFiltersOpen,
    setIsFiltersOpen,
  ] = useState(false)

  const handleToggleFilters = useCallback(() => {
    setIsFiltersOpen((prev) => !prev)
  }, [])

  const handleCloseFilters = useCallback(() => {
    setIsFiltersOpen(false)
  }, [])

  const sortOptions = [
    {
      value: '-created_at',
      label: t('sortByNew')
    },
    {
      value: 'price',
      label: t('sortByPriceAsc')
    },
    {
      value: '-price',
      label: t('sortByPriceDesc')
    },
    {
      value: '-reviews_count',
      label: t('sortByRating')
    },
  ]

  return (
    <div className="sticky top-(--app-header-height) z-20 border-b border-border/60 bg-background px-4 py-3 shadow-(--elevation-1) md:hidden">
      <div className="flex items-center gap-3">
        <select
          value={sortBy}
          onChange={(e) => onSortByChange(e.target.value)}
          className="h-9 flex-1 rounded-md border border-border bg-background px-3 text-sm text-foreground shadow-(--elevation-1) transition-all focus:outline-none focus:ring-2 focus:ring-ring"
        >
          {sortOptions.map((option) => (
            <option key={option.value} value={option.value}>
              {option.label}
            </option>
          ))}
        </select>

        <Button
          variant="outline"
          size="sm"
          className="relative"
          aria-label={t('filtersToggle')}
          onClick={handleToggleFilters}
        >
          <Filter className="h-4 w-4" />
          <span className="sr-only">{t('filtersToggle')}</span>
          {activeFiltersCount > 0 && (
            <span className="absolute -right-1 -top-1 flex h-5 w-5 items-center justify-center rounded-full bg-brand text-xs font-semibold text-brand-foreground">
              {activeFiltersCount}
            </span>
          )}
        </Button>
      </div>

      <div
        className={`fixed left-0 right-0 top-[calc(var(--app-header-height)+3.5rem)] z-40 transition-all duration-200 ${isFiltersOpen ? 'translate-y-0 opacity-100' : '-translate-y-2 opacity-0 pointer-events-none'}`}
      >
        <div className="px-4">
          <FiltersOverlayPanel
            locale={locale}
            categories={categories}
            tags={tags}
            selectedCategories={selectedCategories}
            selectedTags={selectedTags}
            searchValue={searchValue}
            priceMinValue={priceMinValue}
            priceMaxValue={priceMaxValue}
            selectedCities={selectedCities}
            selectedLanguages={selectedLanguages}
            selectedPersonCounts={selectedPersonCounts}
            selectedAvailability={selectedAvailability}
            selectedSeasons={selectedSeasons}
            hasActiveFilters={hasActiveFilters}
            onClose={handleCloseFilters}
            onToggleCategory={onToggleCategory}
            onSelectAll={onSelectAll}
            onSearchChange={onSearchChange}
            onPriceMinChange={onPriceMinChange}
            onPriceMaxChange={onPriceMaxChange}
            onCityChange={onCityChange}
            onLanguagesChange={onLanguagesChange}
            onPersonCountChange={onPersonCountChange}
            onTagChange={onTagChange}
            onAvailabilityChange={onAvailabilityChange}
            onSeasonChange={onSeasonChange}
            onReset={onReset}
          />
        </div>
      </div>
    </div>
  )
}
