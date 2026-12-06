'use client'

import {
  useCallback,
  useEffect,
  useMemo,
  useRef,
  useState,
} from 'react'
import dynamic from 'next/dynamic'
import { useTranslations } from 'next-intl'
import {
  LayoutGrid,
  List,
  ArrowUpDown,
  Filter,
  RotateCcw,
} from 'lucide-react'
import { toast } from 'sonner'

import { trackEvent } from '@/components/analytics/track-event'
import { personCountLabel } from '@/lib/experience/person-count'
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from '@/components/ui/tooltip'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { CatalogFilters } from '@/components/catalog/catalog-filters'
import { FiltersOverlayPanel } from '@/components/catalog/mobile-filters-drawer'
import { FiltersBadges } from '@/components/catalog/filters-badges'
import { CatalogResults } from '@/components/catalog/catalog-results'
import { StickyFiltersShell } from '@/components/filters/sticky-filters-shell'
import { useOutsideTap } from '@/lib/hooks/use-outside-tap'
import {
  useCategories,
  useExperiences,
} from '@/lib/api/use-catalog'
import { getExperiences } from '@/lib/api/gifts-api'
import { pickI18nString } from '@/lib/i18n/pick-i18n'
import { experienceTitleWithCity } from '@/lib/experience/title-with-city'
import { CycleToggle } from '@/components/ui/toggles'
import { Button } from '@/components/ui/button'
import { Container } from '@/components/layout'
import {
  useCertificate,
  useSelectCertificateExperience,
} from '@/lib/api/use-certificates'
import { ServiceSelectionConfirmModal } from '@/components/certificates/service-selection-confirm-modal'
import type {
  CategoryDetailResponse,
  CategoryListResponse,
  ExperienceListResponse,
} from '@/lib/api/gifts-api'
import {
  searchParamsToQueryParams,
  useRouter,
} from '@/i18n/navigation'
import { useCatalogFilters } from '@/components/catalog/use-catalog-filters'

const CatalogBuyDialog = dynamic(
  () => import('@/components/catalog/catalog-buy-dialog').then((m) => m.CatalogBuyDialog),
  { ssr: false }
)

type Props = {
  locale: string
  /** Зарезервировано: хук читает selectFor из URL напрямую */
  selectFor?: string
  category?: string
  initialCategories?: CategoryListResponse
  initialCategory?: CategoryDetailResponse | null
  initialExperiences?: ExperienceListResponse
}

export function CatalogContent({
  locale,
  category,
  initialCategories,
  initialCategory: _initialCategory,
  initialExperiences,
}: Props) {
  const router = useRouter()
  const t = useTranslations('catalog')
  const tExperience = useTranslations('experience')
  const suggestionsHref = `/${locale}/suggestions`

  const [
    selectedSelection,
    setSelectedSelection,
  ] = useState<{
    item: ExperienceListResponse['results'][number]
    optionId?: string | null
  } | null>(null)
  const [
    selectedOptionBySlug,
    setSelectedOptionBySlug,
  ] = useState<Record<string, string>>({})
  const [
    isConfirmOpen,
    setIsConfirmOpen,
  ] = useState(false)

  const [
    buyOptionDialogItem,
    setBuyOptionDialogItem,
  ] = useState<ExperienceListResponse['results'][number] | null>(null)
  const [
    viewMode,
    setViewMode,
  ] = useState<'grid' | 'list'>(() => {
    if (typeof window === 'undefined') {
      return 'grid'
    }

    const stored = window.localStorage.getItem('catalogViewMode')
    return stored === 'list' ? 'list' : 'grid'
  })
  const [
    desktopViewMode,
    setDesktopViewMode,
  ] = useState<'grid' | 'list'>(viewMode)
  const [
    isMobile,
    setIsMobile,
  ] = useState(false)
  const [
    isFiltersOpen,
    setIsFiltersOpen,
  ] = useState(false)
  const filtersPanelRef = useRef<HTMLDivElement | null>(null)
  const filtersControlsRef = useRef<HTMLDivElement | null>(null)
  const filterButtonRef = useRef<HTMLButtonElement | null>(null)

  const {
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
  } = useCatalogFilters({
    category,
    locale,
  })


  const categoriesQuery = useCategories({
    initialData: initialCategories,
  })

  const experiencesQuery = useExperiences(
    {
      categories: currentCategories,
      tags: currentFilters.tags,
      search: currentFilters.search || undefined,
      priceMin: currentFilters.priceMin || undefined,
      priceMax: currentFilters.priceMax || undefined,
      cities: currentFilters.cities,
      languages: currentFilters.languages,
      personCounts: currentFilters.personCounts,
      availability: currentFilters.availability || undefined,
      seasons: currentFilters.seasons,
      ordering: currentFilters.ordering || undefined,
      page: 1,
    },
    {
      initialData: shouldUseInitialData && currentPage === 1 ? initialExperiences : undefined,
    }
  )

  const categories = useMemo(
    () => categoriesQuery.data?.results ?? [],
    [categoriesQuery.data?.results]
  )

  const [
    aggregatedItems,
    setAggregatedItems
  ] = useState(
    initialExperiences?.results ?? []
  )
  const [
    aggregatedCount,
    setAggregatedCount
  ] = useState(
    initialExperiences?.count
  )
  const [
    isLoadingMore,
    setIsLoadingMore
  ] = useState(false)

  const items = aggregatedItems
  const totalCount = aggregatedCount
  const isSelectionModeActive = isSelectionMode

  useEffect(() => {
    if (currentPage !== 1) {
      if (initialExperiences) {
        setAggregatedItems(initialExperiences.results ?? [])
        setAggregatedCount(initialExperiences.count)
      }
      return
    }

    if (experiencesQuery.data) {
      setAggregatedItems(experiencesQuery.data.results ?? [])
      setAggregatedCount(experiencesQuery.data.count)
    }
  }, [
    currentPage,
    experiencesQuery.data,
    initialExperiences,
  ])

  // Находим текущую категорию для заголовка
  const currentCategoryData = useMemo(() => {
    if (!currentCategorySlug) return null
    return categories.find(c => c.slug === currentCategorySlug)
  }, [
    currentCategorySlug,
    categories,
  ])

  // Динамический заголовок — обновляется мгновенно при смене категории
  const pageTitle = useMemo(() => {
    if (currentCategoryData) {
      return pickI18nString(currentCategoryData.title_i18n, locale, currentCategoryData.title)
    }
    if (currentCategorySlug) {
      // Фоллбек: показываем slug, пока не подгрузились категории
      return currentCategorySlug
    }
    if (currentSelectFor) {
      return undefined // Режим выбора — без заголовка
    }
    return t('title') // "Каталог"
  }, [
    currentCategoryData,
    currentCategorySlug,
    currentSelectFor,
    locale,
    t,
  ])

  const certificateQuery = useCertificate(currentSelectFor ?? '', {
    enabled: isSelectionModeActive,
  })

  const certificateBalance = certificateQuery.data
    ? parseFloat(certificateQuery.data.balance_gel)
    : 0

  const selectMutation = useSelectCertificateExperience(currentSelectFor ?? '')

  const description = currentSelectFor ? t('descriptionSelect') : t('description')

  const resolveOption = useCallback((item: ExperienceListResponse['results'][number]) => {
    const options = Array.isArray(item.options) ? [...item.options] : []
    if (options.length === 0) {
      return {
        option: undefined,
        price: parseFloat(item.price_gel),
        priceText: item.price_gel,
        options: [] as typeof options,
      }
    }

    options.sort((a, b) => Number(a.person_count) - Number(b.person_count))

    const selectedId = selectedOptionBySlug[item.slug]
    let option = selectedId
      ? options.find((entry) => entry.id === selectedId)
      : undefined

    if (!option) {
      if (isSelectionModeActive) {
        const affordable = options.find(
          (entry) => entry.is_available && parseFloat(entry.price_gel) <= certificateBalance
        )
        if (affordable) {
          option = affordable
        }
      }

      if (!option) {
        option = options.find((entry) => entry.is_available) ?? options[0]
      }
    }

    return {
      option,
      price: parseFloat(option.price_gel),
      priceText: option.price_gel,
      options,
    }
  }, [
    certificateBalance,
    isSelectionModeActive,
    selectedOptionBySlug,
  ])

  const handleViewModeChange = useCallback((mode: 'grid' | 'list') => {
    setViewMode(mode)
    if (!isMobile) {
      setDesktopViewMode(mode)
    }
    // При переключении в grid-режим сбрасываем выбранное количество человек
    if (mode === 'grid') {
      setSelectedOptionBySlug({})
    }
  }, [isMobile])

  const handleToggleFilters = useCallback(() => {
    setIsFiltersOpen((prev) => !prev)
  }, [])

  const handleCloseFilters = useCallback(() => {
    setIsFiltersOpen(false)
  }, [])

  useOutsideTap({
    enabled: isFiltersOpen,
    ignoreRefs: [
      filtersPanelRef,
      filterButtonRef,
    ],
    onOutsideTap: handleCloseFilters,
  })

  useEffect(() => {
    if (!isFiltersOpen) {
      return
    }

    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        setIsFiltersOpen(false)
      }
    }

    window.addEventListener('keydown', handleKeyDown)

    return () => {
      window.removeEventListener('keydown', handleKeyDown)
    }
  }, [isFiltersOpen])

  useEffect(() => {
    if (typeof window === 'undefined') {
      return
    }

    const media = window.matchMedia('(max-width: 767px)')

    const applyResponsiveView = () => {
      const nextIsMobile = media.matches
      setIsMobile(nextIsMobile)

      if (nextIsMobile) {
        if (viewMode !== 'grid') {
          setDesktopViewMode(viewMode)
        }
        setViewMode('grid')
        return
      }

      if (desktopViewMode === 'list' && viewMode !== 'list') {
        setViewMode('list')
      }
    }

    applyResponsiveView()
    media.addEventListener('change', applyResponsiveView)

    return () => {
      media.removeEventListener('change', applyResponsiveView)
    }
  }, [
    desktopViewMode,
    viewMode,
  ])

  useEffect(() => {
    if (typeof window === 'undefined') {
      return
    }

    if (isMobile) {
      return
    }

    window.localStorage.setItem('catalogViewMode', viewMode)
  }, [
    isMobile,
    viewMode,
  ])

  const canLoadMore = typeof totalCount === 'number'
    ? items.length < totalCount
    : false

  const handleLoadMore = useCallback(async () => {
    if (!canLoadMore || isLoadingMore) {
      return
    }

    const nextPage = currentPage + 1

    try {
      setIsLoadingMore(true)
      const nextData = await getExperiences({
        categories: currentFilters.categories,
        tags: currentFilters.tags,
        search: currentFilters.search || undefined,
        priceMin: currentFilters.priceMin || undefined,
        priceMax: currentFilters.priceMax || undefined,
        cities: currentFilters.cities,
        languages: currentFilters.languages,
        personCounts: currentFilters.personCounts,
        availability: currentFilters.availability || undefined,
        seasons: currentFilters.seasons,
        ordering: currentFilters.ordering || undefined,
        page: nextPage,
      })

      setAggregatedItems((prev) => [
        ...prev,
        ...(nextData.results ?? []),
      ])
      setAggregatedCount(nextData.count)

      updateFilters(
        {
          page: nextPage,
        },
        {
          showImmediateLoading: false,
        }
      )
    } catch (error) {
      const message = error instanceof Error ? error.message : t('errorDefault')
      toast.error(t('errorTitle'), {
        description: message,
      })
    } finally {
      setIsLoadingMore(false)
    }
  }, [
    canLoadMore,
    currentFilters.availability,
    currentFilters.categories,
    currentFilters.cities,
    currentFilters.languages,
    currentFilters.ordering,
    currentFilters.personCounts,
    currentFilters.priceMax,
    currentFilters.priceMin,
    currentFilters.search,
    currentFilters.seasons,
    currentFilters.tags,
    currentPage,
    isLoadingMore,
    t,
    updateFilters,
  ])

  // Показываем skeleton только при первой загрузке БЕЗ данных
  const showCategoriesSkeleton = categoriesQuery.isLoading && categories.length === 0

  // КРИТИЧНО: Заголовок, фильтры, описание — всегда видны!
  // Скелетон — только когда показывать нечего: при смене фильтров (URL ещё не
  // догнал цель) и пока для текущего набора нет данных. Фоновый рефетч —
  // возврат на вкладку, восстановление сети — список не прячет: там под рукой
  // актуальные данные, и подмена их скелетоном выглядела бы как перезагрузка
  // каталога на ровном месте.
  const showExperiencesSkeleton = isImmediateFiltersPending
    || (experiencesQuery.isFetching && !experiencesQuery.data)

  const openConfirmModal = (
    item: ExperienceListResponse['results'][number],
    optionId?: string | null
  ) => {
    if (!isSelectionModeActive) {
      return
    }
    setSelectedSelection({
      item,
      optionId,
    })
    setIsConfirmOpen(true)
  }

  const handleConfirmSelection = async (optionId?: string) => {
    if (!selectedSelection || !currentSelectFor) {
      setIsConfirmOpen(false)
      return
    }

    try {
      await selectMutation.mutateAsync({
        experienceSlug: selectedSelection.item.slug,
        experienceOptionId: optionId ?? selectedSelection.optionId,
      })
      router.push(`/certificates/${currentSelectFor}`, {
        locale,
      })
    } catch (error) {
      const message = error instanceof Error ? error.message : t('errorDefault')
      toast.error(t('errorTitle'), {
        description: message,
      })
    }
  }

  const handleOptionSelect = useCallback((slug: string, optionId: string) => {
    setSelectedOptionBySlug((prev) => ({
      ...prev,
      [slug]: optionId
    }))
  }, [])

  const handleBuyItem = useCallback((item: ExperienceListResponse['results'][number]) => {
    const title = experienceTitleWithCity(
      pickI18nString(item.title_i18n, locale, item.title),
      item.city_locative_i18n,
      locale
    )
    const options = (item.options ?? [])
      .filter((option) => option.id !== undefined && option.id !== null)
      .slice()
      .sort((a, b) => Number(a.person_count) - Number(b.person_count))

    trackEvent('buy_as_gift_click', {
      source: 'catalog',
      experience_slug: item.slug,
      has_multiple_options: options.length > 1,
    })

    if (options.length <= 1) {
      const option = options.length === 1 ? options[0] : null
      const optionPrice = option?.promo_price_gel ?? option?.price_gel ?? null
      const itemPrice = item.promo_price_gel ?? item.price_gel ?? null
      const rawValue = optionPrice ?? itemPrice
      const value = rawValue !== null && rawValue !== undefined ? Number(rawValue) : Number.NaN

      trackEvent('begin_checkout', {
        source: 'catalog',
        experience_slug: item.slug,
        experience_option_id: option?.id ?? null,
        person_count: option?.person_count ?? null,
        currency: 'GEL',
        value: Number.isFinite(value) ? value : undefined,
        items: [
          {
            item_id: item.slug,
            item_name: title,
            price: Number.isFinite(value) ? value : undefined,
            person_count: option?.person_count ?? null,
          },
        ],
      })

      const params = new URLSearchParams({ experience: item.slug })
      if (options.length === 1) {
        params.set('option', String(options[0].id))
      }
      router.push({
        pathname: '/checkout',
        query: searchParamsToQueryParams(params),
      }, {
        locale,
      })
      return
    }

    // Несколько опций — открываем диалог выбора
    setBuyOptionDialogItem(item)
  }, [
    locale,
    router
  ])

  // Фильтр цены отбирает услуги по комбинациям, поэтому и «цена от» на карточке
  // должна считаться среди подходящих под него, а не среди всех.
  const activePriceRange = useMemo(() => ({
    min: currentPriceMin ? Number(currentPriceMin) : null,
    max: currentPriceMax ? Number(currentPriceMax) : null,
  }), [
    currentPriceMax,
    currentPriceMin
  ])

  return (
    <>
      {/* Заголовок - обновляется мгновенно */}
      {pageTitle && (
        <h1 className="mb-4 text-3xl font-bold tracking-tight sm:text-4xl">
          {pageTitle}
        </h1>
      )}

      <p className="mb-8 text-lg text-muted-foreground md:text-xl">
        {description}
      </p>

      {!isMobile && (<div className="mb-4">
        <CatalogFilters
          locale={locale}
          categories={categories}
          tags={availableTags}
          selectedCategories={currentCategories}
          selectedTags={currentTags}
          showSkeleton={showCategoriesSkeleton}
          searchValue={currentSearch}
          priceMinValue={currentPriceMin}
          priceMaxValue={currentPriceMax}
          selectedCities={currentCities}
          selectedLanguages={currentLanguages}
          selectedPersonCounts={currentPersonCounts}
          selectedAvailability={currentAvailability}
          selectedSeasons={currentSeasons}
          showBadges={false}
          onToggleCategory={handleToggleCategory}
          onSearchChange={handleSearchChange}
          onPriceMinChange={handlePriceMinChange}
          onPriceMaxChange={handlePriceMaxChange}
          onCityChange={handleCityChange}
          onLanguagesChange={handleLanguagesChange}
          onPersonCountChange={handlePersonCountChange}
          onTagChange={handleTagChange}
          onAvailabilityChange={handleAvailabilityChange}
          onSeasonChange={handleSeasonChange}
        />
      </div>)}

      <StickyFiltersShell
        isOpen={isFiltersOpen}
        onBackdropClick={handleCloseFilters}
        topBar={(
          <Container>
            <div ref={filtersControlsRef} className="flex h-14 items-center justify-end gap-3 md:justify-between">
              <div className="hidden flex-col gap-1 text-sm text-muted-foreground md:flex">
                {typeof totalCount === 'number' ? (
                  <span>
                    {t('resultsCount', {
                      shown: items.length,
                      total: totalCount,
                    })}
                  </span>
                ) : null}
              </div>
              <TooltipProvider>
                <div className="ml-auto flex items-center gap-3 md:ml-0">
                  <div className="flex items-center gap-2">
                    <Tooltip>
                      <TooltipTrigger asChild>
                        <div className="flex items-center gap-1">
                          <span className="sr-only">{t('sortLabel')}</span>
                          <ArrowUpDown className="h-4 w-4 text-muted-foreground" />
                        </div>
                      </TooltipTrigger>
                      <TooltipContent>
                        {t('sortLabel')}:{' '}
                        {currentOrdering === 'price'
                          ? `${t('sortByPrice')} ↑`
                          : currentOrdering === '-price'
                            ? `${t('sortByPrice')} ↓`
                            : currentOrdering === '-reviews_count'
                              ? t('sortByRating')
                              : t('sortByNew')}
                      </TooltipContent>
                    </Tooltip>
                    <Select value={currentOrdering || '-created_at'} onValueChange={handleOrderingChange}>
                      <SelectTrigger size="sm" className="w-45">
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="-created_at">{t('sortByNew')}</SelectItem>
                        <SelectItem value="price">{t('sortByPrice')} ↑</SelectItem>
                        <SelectItem value="-price">{t('sortByPrice')} ↓</SelectItem>
                        <SelectItem value="-reviews_count">{t('sortByRating')}</SelectItem>
                      </SelectContent>
                    </Select>
                  </div>
                  <div className="inline-flex overflow-visible">
                    <Tooltip>
                      <TooltipTrigger asChild>
                        <Button
                          ref={filterButtonRef}
                          variant="outline"
                          size="sm"
                          className={`relative z-20 ${
                            hasActiveFilters
                              ? 'rounded-l-md rounded-r-none'
                              : 'rounded-md'
                          }`}
                          aria-label={t('filtersToggle')}
                          onClick={handleToggleFilters}
                        >
                          <Filter className="h-4 w-4" />
                          <span className="sr-only">{t('filtersToggle')}</span>
                          {activeFiltersCount > 0 && (
                            <span className="pointer-events-none absolute -right-1 -top-1 z-20 flex h-5 w-5 items-center justify-center rounded-full bg-brand text-xs font-semibold text-brand-foreground">
                              {activeFiltersCount}
                            </span>
                          )}
                        </Button>
                      </TooltipTrigger>
                      <TooltipContent>
                        {t('filtersToggle')}
                      </TooltipContent>
                    </Tooltip>
                    {hasActiveFilters ? (
                      <Tooltip>
                        <TooltipTrigger asChild>
                          <Button
                            variant="outline"
                            size="sm"
                            className="rounded-l-none rounded-r-md border-l-0"
                            aria-label={t('filtersReset')}
                            onClick={handleResetFilters}
                          >
                            <RotateCcw className="h-4 w-4" />
                          </Button>
                        </TooltipTrigger>
                        <TooltipContent>
                          {t('filtersReset')}
                        </TooltipContent>
                      </Tooltip>
                    ) : null}
                  </div>
                  <Tooltip>
                    <TooltipTrigger asChild>
                      <div className="hidden md:block">
                        <span className="sr-only">{t('viewLabel')}</span>
                        <CycleToggle
                          value={viewMode}
                          onValueChange={handleViewModeChange}
                          display="icon"
                          size="sm"
                          options={[
                            {
                              value: 'grid',
                              icon: <LayoutGrid className="h-4 w-4" />,
                              ariaLabel: t('viewGrid'),
                            },
                            {
                              value: 'list',
                              icon: <List className="h-4 w-4" />,
                              ariaLabel: t('viewList'),
                            },
                          ]}
                        />
                      </div>
                    </TooltipTrigger>
                    <TooltipContent>
                      {t('viewLabel')}: {viewMode === 'grid' ? t('viewGrid') : t('viewList')}
                    </TooltipContent>
                  </Tooltip>
                </div>
              </TooltipProvider>
            </div>
          </Container>
        )}
        panel={(
          <Container className="px-1 md:px-4 py-1 md:py-2">
            <div ref={filtersPanelRef}>
              <FiltersOverlayPanel
                locale={locale}
                categories={categories}
                tags={availableTags}
                selectedCategories={currentCategories}
                selectedTags={currentTags}
                searchValue={currentSearch}
                priceMinValue={currentPriceMin}
                priceMaxValue={currentPriceMax}
                selectedCities={currentCities}
                selectedLanguages={currentLanguages}
                selectedPersonCounts={currentPersonCounts}
                selectedAvailability={currentAvailability}
                selectedSeasons={currentSeasons}
                isLoading={showExperiencesSkeleton}
                hasActiveFilters={hasActiveFilters}
                onClose={handleCloseFilters}
                onToggleCategory={handleToggleCategory}
                onSelectAll={handleSelectAll}
                onSearchChange={handleSearchChange}
                onPriceMinChange={handlePriceMinChange}
                onPriceMaxChange={handlePriceMaxChange}
                onCityChange={handleCityChange}
                onLanguagesChange={handleLanguagesChange}
                onPersonCountChange={handlePersonCountChange}
                onTagChange={handleTagChange}
                onAvailabilityChange={handleAvailabilityChange}
                onSeasonChange={handleSeasonChange}
                onReset={handleResetFilters}
              />
            </div>
          </Container>
        )}
      />

      {/* Бейджи активных фильтров */}
      {hasActiveFilters && (
        <Container className="mt-2">
          <FiltersBadges
            locale={locale}
            categories={categories}
            tags={availableTags}
            selectedCategories={currentCategories}
            selectedTags={currentTags}
            searchValue={currentSearch}
            priceMinValue={currentPriceMin}
            priceMaxValue={currentPriceMax}
            selectedCities={currentCities}
            selectedLanguages={currentLanguages}
            selectedPersonCounts={currentPersonCounts}
            selectedAvailability={currentAvailability}
            selectedSeasons={currentSeasons}
            onToggleCategory={handleToggleCategory}
            onSearchChange={handleSearchChange}
            onPriceMinChange={handlePriceMinChange}
            onPriceMaxChange={handlePriceMaxChange}
            onCityChange={handleCityChange}
            onLanguagesChange={handleLanguagesChange}
            onPersonCountChange={handlePersonCountChange}
            onTagChange={handleTagChange}
            onAvailabilityChange={handleAvailabilityChange}
            onSeasonChange={handleSeasonChange}
          />
        </Container>)}

      {/* СПИСОК РЕЗУЛЬТАТОВ */}
      <CatalogResults
        items={items}
        isLoading={showExperiencesSkeleton}
        isMobile={isMobile}
        isLoadingMore={isLoadingMore}
        canLoadMore={canLoadMore}
        viewMode={viewMode}
        isSelectionMode={isSelectionModeActive}
        currentSelectFor={currentSelectFor}
        locale={locale}
        priceRange={activePriceRange}
        certificateBalance={certificateBalance}
        hasCertificateData={!!certificateQuery.data}
        suggestionsHref={suggestionsHref}
        onOpenConfirm={openConfirmModal}
        onOptionSelect={handleOptionSelect}
        onBuyItem={handleBuyItem}
        onLoadMore={handleLoadMore}
        resolveOption={resolveOption}
      />


      {/* Попап выбора количества человек (buyAsGift) — загружается лениво */}
      {buyOptionDialogItem ? (
        <CatalogBuyDialog
          item={buyOptionDialogItem}
          locale={locale}
          onClose={() => setBuyOptionDialogItem(null)}
        />
      ) : null}

      {selectedSelection && certificateQuery.data ? (
        <ServiceSelectionConfirmModal
          isOpen={isConfirmOpen}
          onClose={() => setIsConfirmOpen(false)}
          onConfirm={handleConfirmSelection}
          serviceName={pickI18nString(
            selectedSelection.item.title_i18n,
            locale,
            selectedSelection.item.title
          )}
          servicePrice={(() => {
            const selectedOption = selectedSelection.item.options?.find(
              (option) => option.id === selectedSelection.optionId
            )
            return selectedOption
              ? parseFloat(selectedOption.price_gel)
              : parseFloat(selectedSelection.item.price_gel)
          })()}
          personCountLabel={(() => {
            const selectedOption = selectedSelection.item.options?.find(
              (option) => option.id === selectedSelection.optionId
            )
            return selectedOption
              ? personCountLabel(
                tExperience,
                selectedOption.person_count,
                selectedOption.person_count_is_upper_bound
              )
              : undefined
          })()}
          currentBalance={parseFloat(certificateQuery.data.balance_gel)}
          isLoading={selectMutation.isPending}
          options={selectedSelection.item.options || []}
          selectedOptionId={selectedSelection.optionId}
        />
      ) : null}
    </>
  )
}
