'use client'

import {
  useCallback,
  useMemo,
  useState,
} from 'react'
import { useSearchParams } from 'next/navigation'

import { useTags } from '@/lib/api/use-catalog'
import { useImmediateNavigationPending } from '@/lib/hooks/use-immediate-navigation-pending'
import type { TagListItem } from '@/lib/api/gifts-api'
import {
  searchParamsToQueryParams,
  useRouter,
} from '@/i18n/navigation'

type TagRef = TagListItem

type UpdateFiltersArg = {
  categories?: string[]
  tags?: string[]
  search?: string
  priceMin?: string
  priceMax?: string
  cities?: string[]
  languages?: string[]
  personCounts?: string[]
  availability?: string
  seasons?: string[]
  ordering?: string
  page?: number
}

type UpdateFiltersOptions = {
  showImmediateLoading?: boolean
}

export type CatalogFiltersState = {
  categories: string[]
  tags: string[]
  search: string
  priceMin: string
  priceMax: string
  cities: string[]
  languages: string[]
  personCounts: string[]
  availability: string
  seasons: string[]
  ordering: string
}

type Props = {
  /** Legacy одиночная категория из page.tsx */
  category?: string
  locale: string
}

export type UseCatalogFiltersResult = {
  // Сырые строковые значения URL-параметров (для UI фильтров)
  currentSearch: string
  currentPriceMin: string
  currentPriceMax: string
  currentCategories: string[]
  currentTags: string[]
  currentCities: string[]
  currentLanguages: string[]
  currentPersonCounts: string[]
  currentAvailability: string
  currentSeasons: string[]
  currentOrdering: string
  currentPage: number
  currentSelectFor: string
  currentCategorySlug: string | undefined
  // Объект для React Query useExperiences
  currentFilters: CatalogFiltersState
  // Теги из API (нужны CatalogFilters и FiltersOverlayPanel)
  availableTags: TagRef[]
  // Производные флаги
  shouldUseInitialData: boolean
  hasActiveFilters: boolean
  activeFiltersCount: number
  isSelectionMode: boolean
  isImmediateFiltersPending: boolean
  // Низкоуровневый апдейтер (нужен для handleLoadMore в оркестраторе)
  updateFilters: (next: UpdateFiltersArg, options?: UpdateFiltersOptions) => void
  // Обработчики фильтров
  handleToggleCategory: (slug: string) => void
  handleSelectAll: () => void
  handleResetFilters: () => void
  handleSearchChange: (value: string) => void
  handlePriceMinChange: (value: string) => void
  handlePriceMaxChange: (value: string) => void
  handleCityChange: (value: string) => void
  handleTagChange: (value: string) => void
  handleLanguagesChange: (values: string[]) => void
  handlePersonCountChange: (value: string) => void
  handleSeasonChange: (value: string) => void
  handleAvailabilityChange: (value: string) => void
  handleOrderingChange: (value: string) => void
}

export function useCatalogFilters({
  category,
  locale,
}: Props): UseCatalogFiltersResult {
  const router = useRouter()
  const searchParams = useSearchParams()

  // Читаем все фильтры из URL
  const legacyCategory = searchParams.get('category') ?? category
  const currentSelectFor = searchParams.get('selectFor') ?? ''
  const categoriesParam = searchParams.get('categories')
  const tagsParam = searchParams.get('tags') ?? ''
  const currentSearch = searchParams.get('search') ?? ''
  const currentPriceMin = searchParams.get('price_min') ?? ''
  const currentPriceMax = searchParams.get('price_max') ?? ''
  const cityParam = searchParams.get('city') ?? ''
  const languagesParam = searchParams.get('languages') ?? ''
  const personCountParam = searchParams.get('person_count') ?? ''
  const availabilityParam = searchParams.get('availability') ?? ''
  const seasonsParam = searchParams.get('seasons') ?? ''
  const pageParam = searchParams.get('page') ?? ''
  const currentOrdering = searchParams.get('ordering') ?? ''

  const currentCategories = useMemo(() => {
    if (categoriesParam) {
      return categoriesParam.split(',').filter(Boolean)
    }
    if (legacyCategory) {
      return [legacyCategory]
    }
    return []
  }, [
    categoriesParam,
    legacyCategory,
  ])

  const currentLanguages = useMemo(() => {
    if (!languagesParam) {
      return []
    }
    return languagesParam.split(',').filter(Boolean)
  }, [languagesParam])

  const currentCities = useMemo(() => {
    if (!cityParam) {
      return []
    }
    return cityParam.split(',').filter(Boolean)
  }, [cityParam])

  const currentPersonCounts = useMemo(() => {
    if (!personCountParam) {
      return []
    }
    return personCountParam.split(',').filter(Boolean)
  }, [personCountParam])

  const currentAvailability = availabilityParam

  const currentSeasons = useMemo(() => {
    if (!seasonsParam || currentAvailability === 'year_round') {
      return []
    }
    return seasonsParam.split(',').filter(Boolean)
  }, [
    currentAvailability,
    seasonsParam,
  ])

  const currentPage = useMemo(() => {
    const parsed = Number(pageParam)
    if (!Number.isFinite(parsed) || parsed <= 1) {
      return 1
    }
    return Math.floor(parsed)
  }, [pageParam])

  const tagsQuery = useTags()
  const availableTags = useMemo(
    () => tagsQuery.data?.results ?? [],
    [tagsQuery.data?.results]
  )

  const currentTags = useMemo(() => {
    if (!tagsParam) {
      return []
    }
    const available = new Set(availableTags.map((item: TagRef) => item.slug))
    return tagsParam.split(',').filter((slug) => slug && available.has(slug))
  }, [
    availableTags,
    tagsParam,
  ])

  const currentFilters: CatalogFiltersState = useMemo(() => ({
    categories: currentCategories,
    tags: currentTags,
    search: currentSearch.trim(),
    priceMin: currentPriceMin,
    priceMax: currentPriceMax,
    cities: currentCities,
    languages: currentLanguages,
    personCounts: currentPersonCounts,
    availability: currentAvailability,
    seasons: currentSeasons,
    ordering: currentOrdering,
  }), [
    currentCategories,
    currentTags,
    currentSearch,
    currentPriceMin,
    currentPriceMax,
    currentCities,
    currentLanguages,
    currentPersonCounts,
    currentAvailability,
    currentSeasons,
    currentOrdering,
  ])

  // Запоминаем фильтры при монте — для определения, использовать ли initialData
  const [initialFilters] = useState(currentFilters)

  const shouldUseInitialData = useMemo(() => {
    const i = initialFilters
    return (
      i.search === currentFilters.search &&
      i.priceMin === currentFilters.priceMin &&
      i.priceMax === currentFilters.priceMax &&
      i.categories.join(',') === currentFilters.categories.join(',') &&
      i.tags.join(',') === currentFilters.tags.join(',') &&
      i.cities.join(',') === currentFilters.cities.join(',') &&
      i.languages.join(',') === currentFilters.languages.join(',') &&
      i.personCounts.join(',') === currentFilters.personCounts.join(',') &&
      i.availability === currentFilters.availability &&
      i.seasons.join(',') === currentFilters.seasons.join(',') &&
      i.ordering === currentFilters.ordering
    )
  }, [
    currentFilters,
    initialFilters,
  ])

  const hasActiveFilters =
    currentCategories.length > 0 ||
    currentTags.length > 0 ||
    currentSearch.length > 0 ||
    currentPriceMin.length > 0 ||
    currentPriceMax.length > 0 ||
    currentCities.length > 0 ||
    currentLanguages.length > 0 ||
    currentPersonCounts.length > 0 ||
    currentAvailability.length > 0 ||
    currentSeasons.length > 0

  const activeFiltersCount =
    currentCategories.length +
    currentTags.length +
    currentCities.length +
    currentLanguages.length +
    currentPersonCounts.length +
    (currentSearch ? 1 : 0) +
    (currentPriceMin ? 1 : 0) +
    (currentPriceMax ? 1 : 0) +
    (currentAvailability ? 1 : 0) +
    currentSeasons.length

  const isSelectionMode = !!currentSelectFor

  const currentCategorySlug = currentCategories.length === 1
    ? currentCategories[0]
    : undefined

  const currentQuery = searchParams.toString()
  const currentUrl = `/${locale}/catalog${currentQuery ? `?${currentQuery}` : ''}`

  const {
    isPending: isImmediateFiltersPending,
    markPending: markImmediateFiltersPending,
    clearPending: clearImmediateFiltersPending,
  } = useImmediateNavigationPending({
    currentUrl,
  })

  // Client-side навигация БЕЗ перезагрузки страницы
  const updateFilters = useCallback((
    next: UpdateFiltersArg,
    options?: UpdateFiltersOptions,
  ) => {
    const showImmediateLoading = options?.showImmediateLoading ?? true
    const params = new URLSearchParams(searchParams)
    const merged = {
      categories: next.categories ?? currentFilters.categories,
      tags: next.tags ?? currentFilters.tags,
      search: next.search ?? currentFilters.search,
      priceMin: next.priceMin ?? currentFilters.priceMin,
      priceMax: next.priceMax ?? currentFilters.priceMax,
      cities: next.cities ?? currentFilters.cities,
      languages: next.languages ?? currentFilters.languages,
      personCounts: next.personCounts ?? currentFilters.personCounts,
      availability: next.availability ?? currentFilters.availability,
      seasons: next.seasons ?? currentFilters.seasons,
      ordering: next.ordering !== undefined ? next.ordering : currentFilters.ordering,
      page: next.page ?? currentPage,
    }

    let normalizedAvailability = merged.availability
    const normalizedSeasons = normalizedAvailability === 'year_round'
      ? []
      : merged.seasons

    if (normalizedSeasons.length > 0 && normalizedAvailability !== 'seasonal') {
      normalizedAvailability = 'seasonal'
    }

    const normalized = {
      ...merged,
      availability: normalizedAvailability,
      seasons: normalizedSeasons,
    }

    if (normalized.categories.length === 0) {
      params.delete('category')
      params.delete('categories')
    } else if (normalized.categories.length === 1) {
      params.set('category', normalized.categories[0])
      params.delete('categories')
    } else {
      params.set('categories', normalized.categories.join(','))
      params.delete('category')
    }

    if (normalized.tags.length > 0) {
      params.set('tags', normalized.tags.join(','))
    } else {
      params.delete('tags')
    }

    if (normalized.search) {
      params.set('search', normalized.search)
    } else {
      params.delete('search')
    }

    if (normalized.priceMin) {
      params.set('price_min', normalized.priceMin)
    } else {
      params.delete('price_min')
    }

    if (normalized.priceMax) {
      params.set('price_max', normalized.priceMax)
    } else {
      params.delete('price_max')
    }

    if (normalized.cities.length > 0) {
      params.set('city', normalized.cities.join(','))
    } else {
      params.delete('city')
    }

    if (normalized.languages.length > 0) {
      params.set('languages', normalized.languages.join(','))
    } else {
      params.delete('languages')
    }

    if (normalized.personCounts.length > 0) {
      params.set('person_count', normalized.personCounts.join(','))
    } else {
      params.delete('person_count')
    }

    if (normalized.availability) {
      params.set('availability', normalized.availability)
    } else {
      params.delete('availability')
    }

    if (normalized.seasons.length > 0) {
      params.set('seasons', normalized.seasons.join(','))
    } else {
      params.delete('seasons')
    }

    if (normalized.ordering) {
      params.set('ordering', normalized.ordering)
    } else {
      params.delete('ordering')
    }

    if (normalized.page && normalized.page > 1) {
      params.set('page', String(normalized.page))
    } else {
      params.delete('page')
    }

    if (currentSelectFor) {
      params.set('selectFor', currentSelectFor)
    } else {
      params.delete('selectFor')
    }

    const query = params.toString()
    const nextUrl = `/${locale}/catalog${query ? `?${query}` : ''}`
    if (nextUrl === currentUrl) {
      return
    }

    if (showImmediateLoading) {
      markImmediateFiltersPending(nextUrl)
    } else {
      // Сбрасываем устаревший pending, чтобы не застрял после смены URL
      clearImmediateFiltersPending()
    }

    const nextQuery = searchParamsToQueryParams(params)
    const href = Object.keys(nextQuery).length > 0
      ? {
        pathname: '/catalog',
        query: nextQuery,
      }
      : '/catalog'

    router.push(href, {
      locale,
      scroll: false,
    })
  }, [
    clearImmediateFiltersPending,
    currentFilters,
    currentPage,
    currentSelectFor,
    currentUrl,
    locale,
    markImmediateFiltersPending,
    router,
    searchParams,
  ])

  const handleToggleCategory = useCallback((slug: string) => {
    const isActive = currentCategories.includes(slug)
    const nextCategories = isActive
      ? currentCategories.filter((item) => item !== slug)
      : [
        ...currentCategories,
        slug
      ]
    updateFilters({
      categories: nextCategories,
      page: 1
    })
  }, [
    currentCategories,
    updateFilters,
  ])

  const handleSelectAll = useCallback(() => {
    updateFilters({
      categories: [],
      tags: [],
      page: 1
    })
  }, [updateFilters])

  const handleSearchChange = useCallback((value: string) => {
    if (value === currentSearch) {
      return
    }
    updateFilters({
      search: value,
      page: 1
    })
  }, [
    currentSearch,
    updateFilters,
  ])

  const handlePriceMinChange = useCallback((value: string) => {
    if (value === currentPriceMin) {
      return
    }
    updateFilters({
      priceMin: value,
      page: 1
    })
  }, [
    currentPriceMin,
    updateFilters,
  ])

  const handlePriceMaxChange = useCallback((value: string) => {
    if (value === currentPriceMax) {
      return
    }
    updateFilters({
      priceMax: value,
      page: 1
    })
  }, [
    currentPriceMax,
    updateFilters,
  ])

  const handleCityChange = useCallback((value: string) => {
    if (value === '') {
      updateFilters({
        cities: [],
        page: 1
      })
      return
    }
    const next = currentCities.includes(value)
      ? currentCities.filter((item) => item !== value)
      : [
        ...currentCities,
        value
      ]
    updateFilters({
      cities: next,
      page: 1
    })
  }, [
    currentCities,
    updateFilters,
  ])

  const handleTagChange = useCallback((value: string) => {
    if (value === '') {
      updateFilters({
        tags: [],
        page: 1
      })
      return
    }
    const next = currentTags.includes(value)
      ? currentTags.filter((item) => item !== value)
      : [
        ...currentTags,
        value
      ]
    updateFilters({
      tags: next,
      page: 1
    })
  }, [
    currentTags,
    updateFilters,
  ])

  const handleLanguagesChange = useCallback((value: string[]) => {
    updateFilters({
      languages: value,
      page: 1
    })
  }, [updateFilters])

  const handleAvailabilityChange = useCallback((value: string) => {
    if (value === '') {
      updateFilters({
        availability: '',
        seasons: [],
        page: 1
      })
      return
    }
    updateFilters({
      availability: value,
      seasons: value === 'year_round' ? [] : currentSeasons,
      page: 1,
    })
  }, [
    currentSeasons,
    updateFilters,
  ])

  const handleSeasonChange = useCallback((value: string) => {
    if (value === '') {
      updateFilters({
        seasons: [],
        page: 1
      })
      return
    }
    const next = currentSeasons.includes(value)
      ? currentSeasons.filter((item) => item !== value)
      : [
        ...currentSeasons,
        value
      ]
    let nextAvailability = currentAvailability
    if (next.length > 0) {
      nextAvailability = 'seasonal'
    } else if (currentAvailability === 'year_round') {
      nextAvailability = ''
    }
    updateFilters({
      seasons: next,
      availability: nextAvailability,
      page: 1
    })
  }, [
    currentAvailability,
    currentSeasons,
    updateFilters,
  ])

  const handlePersonCountChange = useCallback((value: string) => {
    if (value === '') {
      updateFilters({
        personCounts: [],
        page: 1
      })
      return
    }
    const next = currentPersonCounts.includes(value)
      ? currentPersonCounts.filter((item) => item !== value)
      : [
        ...currentPersonCounts,
        value
      ]
    updateFilters({
      personCounts: next,
      page: 1
    })
  }, [
    currentPersonCounts,
    updateFilters,
  ])

  const handleResetFilters = useCallback(() => {
    updateFilters({
      categories: [],
      tags: [],
      search: '',
      priceMin: '',
      priceMax: '',
      cities: [],
      languages: [],
      personCounts: [],
      availability: '',
      seasons: [],
      ordering: '',
      page: 1,
    })
  }, [updateFilters])

  const handleOrderingChange = useCallback((value: string) => {
    updateFilters({
      ordering: value === '-created_at' ? '' : value,
      page: 1
    })
  }, [updateFilters])

  return {
    currentSearch,
    currentPriceMin,
    currentPriceMax,
    currentCategories,
    currentTags,
    currentCities,
    currentLanguages,
    currentPersonCounts,
    currentAvailability,
    currentSeasons,
    currentOrdering,
    currentPage,
    currentSelectFor,
    currentCategorySlug,
    currentFilters,
    availableTags,
    shouldUseInitialData,
    hasActiveFilters,
    activeFiltersCount,
    isSelectionMode,
    isImmediateFiltersPending,
    updateFilters,
    handleToggleCategory,
    handleSelectAll,
    handleResetFilters,
    handleSearchChange,
    handlePriceMinChange,
    handlePriceMaxChange,
    handleCityChange,
    handleTagChange,
    handleLanguagesChange,
    handlePersonCountChange,
    handleSeasonChange,
    handleAvailabilityChange,
    handleOrderingChange,
  }
}
