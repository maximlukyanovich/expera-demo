'use client'

import {
  useEffect,
  useState,
} from 'react'
import { useTranslations } from 'next-intl'

import type {
  CategoryListResponse,
  TagListItem,
} from '@/lib/api/gifts-api'
import { FiltersBadges } from '@/components/catalog/filters-badges'
import { Input } from '@/components/ui/input'
import { SearchField } from '@/components/ui/search-field'

type Props = {
  locale: string
  categories: Array<CategoryListResponse['results'][number]>
  tags: TagListItem[]
  selectedCategories: string[]
  selectedTags: string[]
  showSkeleton: boolean
  searchValue: string
  priceMinValue: string
  priceMaxValue: string
  selectedCities: string[]
  selectedLanguages: string[]
  selectedPersonCounts: string[]
  selectedAvailability: string
  selectedSeasons: string[]
  showBadges?: boolean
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
}

export function CatalogFilters({
  locale,
  categories,
  tags,
  selectedCategories,
  selectedTags,
  showSkeleton,
  searchValue,
  priceMinValue,
  priceMaxValue,
  selectedCities,
  selectedLanguages,
  selectedPersonCounts,
  selectedAvailability,
  selectedSeasons,
  showBadges = true,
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
}: Props) {
  const t = useTranslations('catalog')
  const [
    searchDraft,
    setSearchDraft,
  ] = useState(searchValue)
  const [
    priceMinDraft,
    setPriceMinDraft,
  ] = useState(priceMinValue)
  const [
    priceMaxDraft,
    setPriceMaxDraft,
  ] = useState(priceMaxValue)

  useEffect(() => {
    setSearchDraft(searchValue)
  }, [searchValue])

  useEffect(() => {
    setPriceMinDraft(priceMinValue)
  }, [priceMinValue])

  useEffect(() => {
    setPriceMaxDraft(priceMaxValue)
  }, [priceMaxValue])

  useEffect(() => {
    const timer = setTimeout(() => {
      onSearchChange(searchDraft.trim())
    }, 300)

    return () => clearTimeout(timer)
  }, [
    searchDraft,
    onSearchChange,
  ])

  useEffect(() => {
    const timer = setTimeout(() => {
      const nextMin = priceMinDraft.trim()
      const minValue = Number(nextMin)
      const maxValue = Number(priceMaxDraft.trim())

      if (nextMin && priceMaxDraft.trim() && !Number.isNaN(minValue) && !Number.isNaN(maxValue) && minValue > maxValue) {
        const normalized = nextMin
        setPriceMaxDraft(normalized)
        onPriceMaxChange(normalized)
      }

      onPriceMinChange(nextMin)
    }, 300)

    return () => clearTimeout(timer)
  }, [
    priceMinDraft,
    priceMaxDraft,
    onPriceMinChange,
    onPriceMaxChange,
  ])

  useEffect(() => {
    const timer = setTimeout(() => {
      const nextMax = priceMaxDraft.trim()
      const minValue = Number(priceMinDraft.trim())
      const maxValue = Number(nextMax)

      if (nextMax && priceMinDraft.trim() && !Number.isNaN(minValue) && !Number.isNaN(maxValue) && maxValue < minValue) {
        const normalized = nextMax
        setPriceMinDraft(normalized)
        onPriceMinChange(normalized)
      }

      onPriceMaxChange(nextMax)
    }, 300)

    return () => clearTimeout(timer)
  }, [
    priceMaxDraft,
    priceMinDraft,
    onPriceMaxChange,
    onPriceMinChange,
  ])


  if (showSkeleton) {
    return (
      <div className="mb-8 grid gap-4">
        <div className="grid gap-3 md:grid-cols-[1.2fr,0.8fr]">
          <div className="h-10 w-full animate-pulse rounded-md bg-muted" />
          <div className="h-10 w-full animate-pulse rounded-md bg-muted" />
        </div>
        <div className="flex flex-wrap gap-2">
          {Array.from({ length: 6 }).map((_, i) => (
            <div
              key={i}
              className="h-8 w-24 animate-pulse rounded-md bg-muted"
            />
          ))}
        </div>
      </div>
    )
  }

  return (
    <div className="grid gap-4">
      <div className="grid gap-4 md:grid-cols-[1.2fr,0.8fr]">
        <div className="flex flex-col sm:flex-row justify-between gap-3">
          <SearchField
            value={searchDraft}
            onChange={setSearchDraft}
            label={t('searchLabel')}
            placeholder={t('searchPlaceholder')}
            containerClassName="w-full flex-1 grow-3"
          />
          <div className="grid gap-2 flex-1 grow-2">
            <span className="text-sm font-medium text-foreground">{t('priceLabel')}</span>
            <div className="flex gap-2">
              <Input
                type="number"
                inputMode="numeric"
                min={0}
                value={priceMinDraft}
                onChange={(event) => setPriceMinDraft(event.target.value)}
                placeholder={t('priceFrom')}
                className="w-1/2"
              />
              <Input
                type="number"
                inputMode="numeric"
                min={0}
                value={priceMaxDraft}
                onChange={(event) => setPriceMaxDraft(event.target.value)}
                placeholder={t('priceTo')}
                className="w-1/2"
              />
            </div>
          </div>
        </div>
      </div>

      {showBadges && (
        <FiltersBadges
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
          onToggleCategory={onToggleCategory}
          onSearchChange={onSearchChange}
          onPriceMinChange={onPriceMinChange}
          onPriceMaxChange={onPriceMaxChange}
          onCityChange={onCityChange}
          onLanguagesChange={onLanguagesChange}
          onPersonCountChange={onPersonCountChange}
          onTagChange={onTagChange}
          onAvailabilityChange={onAvailabilityChange}
          onSeasonChange={onSeasonChange}
        />
      )}
    </div>
  )
}
