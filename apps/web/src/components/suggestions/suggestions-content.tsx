'use client'

import {
  useCallback,
  useEffect,
  useMemo,
  useId,
  useRef,
  useState,
  useTransition,
} from 'react'
import Link from 'next/link'
import { useTranslations } from 'next-intl'
import {
  useSearchParams,
} from 'next/navigation'
import {
  Swiper,
  SwiperSlide,
} from 'swiper/react'
import type { Swiper as SwiperInstance } from 'swiper/types'
import {
  ArrowUpDown,
  ChevronLeft,
  ChevronRight,
  Filter,
  Loader2,
  RotateCcw,
  X,
} from 'lucide-react'
import { toast } from 'sonner'
import 'swiper/css'

import { Button } from '@/components/ui/button'
import { Checkbox } from '@/components/ui/checkbox'
import {
  Alert,
  AlertDescription,
  AlertTitle,
} from '@/components/ui/alert'
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from '@/components/ui/alert-dialog'
import {
  Accordion,
  AccordionContent,
  AccordionItem,
  AccordionTrigger,
} from '@/components/ui/accordion'
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/cards'
import { FilterButton } from '@/components/ui/filter-button'
import { InfoNotice } from '@/components/ui/info-notice'
import { SearchField } from '@/components/ui/search-field'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from '@/components/ui/tooltip'
import { RequiredAsterisk } from '@/components/ui/required-asterisk'
import {
  TurnstileWidget,
  type TurnstileWidgetHandle,
} from '@/components/ui/turnstile-widget'
import { Breadcrumbs } from '@/components/ui/breadcrumbs'
import { useBreadcrumbItems } from '@/components/ui/use-breadcrumb-items'
import { StickyFiltersShell } from '@/components/filters/sticky-filters-shell'
import { useImmediateNavigationPending } from '@/lib/hooks/use-immediate-navigation-pending'
import { useOutsideTap } from '@/lib/hooks/use-outside-tap'
import { EventCard } from '@/components/events'
import { Container } from '@/components/layout'
import { SuggestionCard } from '@/components/suggestions/suggestion-card'
import {
  ADDED_SUGGESTIONS_INITIAL_PAGE_SIZE,
  ADDED_SUGGESTIONS_LOAD_MORE_PAGE_SIZE,
  SUGGESTIONS_LIST_PAGE_SIZE,
} from '@/components/suggestions/suggestions.constants'
import {
  useCategories,
  useCities,
} from '@/lib/api/use-catalog'
import {
  getSuggestions,
  type CategoryListResponse,
  type SuggestionListItem,
  type SuggestionListResponse
} from '@/lib/api/gifts-api'
import {
  useSuggestionsList,
  useSubmitSuggestion,
  useVoteSuggestion,
} from '@/lib/api/use-suggestions'
import { pickI18nString } from '@/lib/i18n/pick-i18n'
import { Input } from '@/components/ui/input'
import { Textarea } from '@/components/ui/textarea'
import { CollapseSection } from '@/components/ui/collapse-section'
import { useFormValidationUX } from '@/lib/forms/use-form-validation-ux'
import {
  searchParamsToQueryParams,
  useRouter
} from '@/i18n/navigation'

type Props = {
  locale: string
  initialSuggestions?: SuggestionListResponse
}

type SubmitState = {
  title: string
  description: string
  submitterEmail: string
  cityId: string
  categoryId: string | null
  useCustomCategory: boolean
  customCategoryText: string
}

const DEFAULT_SUBMIT_STATE: SubmitState = {
  title: '',
  description: '',
  submitterEmail: '',
  cityId: '',
  categoryId: null,
  useCustomCategory: false,
  customCategoryText: '',
}

export function SuggestionsContent({
  locale,
  initialSuggestions,
}: Props) {
  const t = useTranslations('suggestions')
  const tCatalog = useTranslations('catalog')
  const breadcrumbs = useBreadcrumbItems()
  const router = useRouter()
  const searchParams = useSearchParams()
  const submitBlockRef = useRef<HTMLDivElement | null>(null)
  const filtersPanelRef = useRef<HTMLDivElement | null>(null)
  const filterButtonRef = useRef<HTMLButtonElement | null>(null)

  const searchParamValue = searchParams.get('q') ?? ''
  const sortParam = searchParams.get('sort') ?? 'trending'

  const [
    searchValue,
    setSearchValue
  ] = useState(searchParamValue)
  const [
    debouncedSearch,
    setDebouncedSearch
  ] = useState(searchParamValue)
  const [
    isSubmitOpen,
    setIsSubmitOpen
  ] = useState(false)
  const [
    submitSuccess,
    setSubmitSuccess
  ] = useState(false)
  const [
    submitState,
    setSubmitState
  ] = useState<SubmitState>(DEFAULT_SUBMIT_STATE)
  const [
    submitErrors,
    setSubmitErrors
  ] = useState<Record<string, string>>({})

  const {
    submitValidationError,
    clearSubmitValidationError,
    registerErrorNode,
    onInvalidSubmit,
  } = useFormValidationUX()
  const [
    isSubmitConfirmOpen,
    setIsSubmitConfirmOpen,
  ] = useState(false)
  const [
    captchaToken,
    setCaptchaToken,
  ] = useState<string | null>(null)
  const turnstileRef = useRef<TurnstileWidgetHandle>(null)
  const [
    suggestionsPage,
    setSuggestionsPage,
  ] = useState(1)
  const [
    suggestionsItems,
    setSuggestionsItems,
  ] = useState<SuggestionListItem[]>(initialSuggestions?.results ?? [])
  const [
    suggestionsHasMore,
    setSuggestionsHasMore,
  ] = useState(Boolean(initialSuggestions?.next))
  const [
    canUseInitialSuggestions,
    setCanUseInitialSuggestions,
  ] = useState(Boolean(initialSuggestions))
  const hasInitializedListRef = useRef(false)

  const buildUrl = useCallback((params: URLSearchParams) => {
    const query = params.toString()
    return query ? `/${locale}/suggestions?${query}` : `/${locale}/suggestions`
  }, [locale])

  const currentUrl = useMemo(
    () => buildUrl(new URLSearchParams(searchParams.toString())),
    [
      buildUrl,
      searchParams,
    ]
  )

  const selectedCities = useMemo(
    () => (searchParams.get('city') ?? '').split(',').filter(Boolean),
    [searchParams]
  )
  const selectedCategories = useMemo(
    () => (searchParams.get('category') ?? '').split(',').filter(Boolean),
    [searchParams]
  )
  const selectedCitiesKey = useMemo(() => selectedCities.join(','), [selectedCities])
  const selectedCategoriesKey = useMemo(() => selectedCategories.join(','), [selectedCategories])
  const [
    isFiltersOpen,
    setIsFiltersOpen,
  ] = useState(false)
  const [
    isRouting,
    startTransition,
  ] = useTransition()

  const hasSearchFilter = searchParamValue.trim().length > 0
  const activeFiltersCount = selectedCities.length + selectedCategories.length + (hasSearchFilter ? 1 : 0)
  const hasActiveFilters = activeFiltersCount > 0

  useEffect(() => {
    setSearchValue(searchParamValue)
  }, [searchParamValue])

  useEffect(() => {
    const handle = window.setTimeout(() => {
      setDebouncedSearch(searchValue.trim())
    }, 300)

    return () => window.clearTimeout(handle)
  }, [searchValue])

  const categoriesQuery = useCategories()
  const citiesQuery = useCities()
  const categories = useMemo(
    () => categoriesQuery.data?.results ?? [],
    [categoriesQuery.data?.results]
  )
  const cities = useMemo(
    () => citiesQuery.data?.results ?? [],
    [citiesQuery.data?.results]
  )

  const suggestionsQuery = useSuggestionsList(
    {
      q: debouncedSearch || undefined,
      cities: selectedCities,
      categories: selectedCategories,
      sort: sortParam === 'new' ? 'new' : 'trending',
      page: suggestionsPage,
      pageSize: SUGGESTIONS_LIST_PAGE_SIZE,
    },
    {
      initialData: canUseInitialSuggestions && suggestionsPage === 1
        ? initialSuggestions
        : undefined,
    }
  )

  const voteMutation = useVoteSuggestion()
  const submitMutation = useSubmitSuggestion()

  const {
    isPending: isImmediateFiltersPending,
    markPending: markImmediateFiltersPending,
  } = useImmediateNavigationPending({
    currentUrl,
  })

  const pushSuggestionsUrl = useCallback((params: URLSearchParams) => {
    const nextUrl = buildUrl(params)
    if (nextUrl === currentUrl) {
      return
    }

    markImmediateFiltersPending(nextUrl)

    const nextQuery = searchParamsToQueryParams(params)
    const href = Object.keys(nextQuery).length > 0
      ? {
        pathname: '/suggestions',
        query: nextQuery,
      }
      : '/suggestions'

    startTransition(() => {
      router.push(href, {
        locale,
        scroll: false,
      })
    })
  }, [
    buildUrl,
    currentUrl,
    locale,
    markImmediateFiltersPending,
    router,
    startTransition,
  ])

  useEffect(() => {
    setCanUseInitialSuggestions(false)
  }, [])

  useEffect(() => {
    if (!hasInitializedListRef.current) {
      hasInitializedListRef.current = true
      return
    }

    setSuggestionsPage(1)
    setSuggestionsItems([])
    setSuggestionsHasMore(false)
  }, [
    debouncedSearch,
    sortParam,
    selectedCitiesKey,
    selectedCategoriesKey,
  ])

  useEffect(() => {
    if (!suggestionsQuery.data) {
      return
    }

    setSuggestionsHasMore(Boolean(suggestionsQuery.data.next))

    if (suggestionsPage === 1) {
      setSuggestionsItems(suggestionsQuery.data.results)
      return
    }

    setSuggestionsItems((prev) => {
      const nextById = new Map(prev.map((item) => [
        item.id,
        item,
      ]))
      suggestionsQuery.data.results.forEach((item) => {
        nextById.set(item.id, item)
      })
      return Array.from(nextById.values())
    })
  }, [
    suggestionsPage,
    suggestionsQuery.data,
  ])

  useEffect(() => {
    const params = new URLSearchParams(searchParams.toString())
    if (debouncedSearch) {
      params.set('q', debouncedSearch)
    } else {
      params.delete('q')
    }
    pushSuggestionsUrl(params)
  }, [
    debouncedSearch,
    pushSuggestionsUrl,
    searchParams,
  ])

  const suggestions = suggestionsItems

  const handleLoadMoreSuggestions = () => {
    if (suggestionsQuery.isFetching || !suggestionsHasMore) {
      return
    }

    setSuggestionsPage((prev) => prev + 1)
  }

  const handleToggleParam = (
    name: 'city' | 'category',
    value: string
  ) => {
    const params = new URLSearchParams(searchParams.toString())
    const currentValues = (params.get(name) ?? '').split(',').filter(Boolean)
    const nextValues = currentValues.includes(value)
      ? currentValues.filter((item) => item !== value)
      : [
        ...currentValues,
        value,
      ]

    if (nextValues.length > 0) {
      params.set(name, nextValues.join(','))
    } else {
      params.delete(name)
    }

    pushSuggestionsUrl(params)
  }

  const handleSortChange = (value: string) => {
    const params = new URLSearchParams(searchParams.toString())
    if (value && value !== 'trending') {
      params.set('sort', value)
    } else {
      params.delete('sort')
    }
    pushSuggestionsUrl(params)
  }

  const handleVote = async (suggestionId: string) => {
    try {
      await voteMutation.mutateAsync(suggestionId)
      toast.success(t('voteSuccess'))
    } catch (error) {
      const message = error instanceof Error ? error.message : t('voteError')
      toast.error(t('voteErrorTitle'), {
        description: message,
      })
    }
  }

  const handleSubmitChange = (field: keyof SubmitState, value: string | boolean) => {
    clearSubmitValidationError()
    setSubmitState((prev) => ({
      ...prev,
      [field]: value,
    }))
  }

  const handleSubmitCitySelect = (cityId: string) => {
    clearSubmitValidationError()
    setSubmitState((prev) => ({
      ...prev,
      cityId: prev.cityId === cityId ? '' : cityId,
    }))
  }

  const handleSubmitCategorySelect = (categoryId: string) => {
    setSubmitState((prev) => ({
      ...prev,
      categoryId: prev.categoryId === categoryId ? null : categoryId,
      useCustomCategory: false,
      customCategoryText: '',
    }))
  }

  const handleCustomCategoryModeChange = (checked: boolean) => {
    setSubmitState((prev) => ({
      ...prev,
      useCustomCategory: checked,
      categoryId: checked ? null : prev.categoryId,
      customCategoryText: checked ? prev.customCategoryText : '',
    }))
  }

  const validateSubmit = () => {
    const nextErrors: Record<string, string> = {}

    if (!submitState.title.trim()) {
      nextErrors.title = t('form.errors.required')
    }

    if (!submitState.description.trim()) {
      nextErrors.description = t('form.errors.required')
    }

    if (submitState.cityId === '') {
      nextErrors.cityId = t('form.errors.citiesRequired')
    }

    setSubmitErrors(nextErrors)

    if (Object.keys(nextErrors).length > 0) {
      onInvalidSubmit({
        fieldErrors: nextErrors,
        summaryMessage: t('form.errors.formHasErrors'),
        fieldOrder: [
          'title',
          'description',
          'cityId',
        ],
        fieldIdByName: {
          title: 'suggestions-submit-title',
          description: 'suggestions-submit-description',
          cityId: 'suggestions-submit-city',
        },
      })
    }

    return Object.keys(nextErrors).length === 0
  }

  const submitSuggestion = async () => {
    try {
      const response = await submitMutation.mutateAsync({
        title: submitState.title.trim(),
        description: submitState.description.trim(),
        submitter_email: submitState.submitterEmail.trim() || undefined,
        city_id: submitState.cityId,
        category_id: submitState.useCustomCategory ? undefined : (submitState.categoryId ?? undefined),
        custom_category: submitState.useCustomCategory
          ? submitState.customCategoryText.trim() || undefined
          : undefined,
        captcha_token: captchaToken ?? '',
      })

      setIsSubmitConfirmOpen(false)
      // Turnstile-токен одноразовый — сбрасываем виджет, чтобы повторная
      // отправка после успеха или дубликата получила свежий токен.
      turnstileRef.current?.reset()
      setCaptchaToken(null)

      if (response.created) {
        toast.success(t('form.successTitle'), {
          description: t('form.successDescription'),
        })
        setSubmitState(DEFAULT_SUBMIT_STATE)
        setSubmitErrors({})
        setSubmitSuccess(true)
        setIsSubmitOpen(false)
      } else {
        toast(t('form.duplicateTitle'), {
          description: t('form.duplicateDescription'),
        })
      }
    } catch (error) {
      setIsSubmitConfirmOpen(false)
      turnstileRef.current?.reset()
      setCaptchaToken(null)
      const message = error instanceof Error ? error.message : t('form.errorDescription')
      toast.error(t('form.errorTitle'), {
        description: message,
      })
    }
  }

  const handleSubmit = (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    clearSubmitValidationError()

    if (!validateSubmit()) {
      return
    }

    setIsSubmitConfirmOpen(true)
  }

  const cityOptions = useMemo(
    () => cities.map((city) => ({
      id: city.id,
      slug: city.slug,
      label: tCatalog(`city.${city.slug}`),
    })),
    [
      cities,
      tCatalog,
    ]
  )

  const openSubmitForm = useCallback(() => {
    setSubmitSuccess(false)
    setIsSubmitOpen(true)
    clearSubmitValidationError()

    window.requestAnimationFrame(() => {
      submitBlockRef.current?.scrollIntoView({
        behavior: 'smooth',
        block: 'start',
      })
    })
  }, [clearSubmitValidationError])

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

  const handleResetFilters = useCallback(() => {
    const params = new URLSearchParams(searchParams.toString())
    params.delete('q')
    params.delete('city')
    params.delete('category')
    setSearchValue('')
    setDebouncedSearch('')
    pushSuggestionsUrl(params)
    setIsFiltersOpen(false)
  }, [
    pushSuggestionsUrl,
    searchParams,
  ])

  const showSuggestionsSkeleton = suggestionsItems.length === 0 && (
    isRouting
    || isImmediateFiltersPending
    || (suggestionsQuery.isFetching && suggestionsPage === 1)
  )
  const isLoadingMoreSuggestions = suggestionsQuery.isFetching && suggestionsPage > 1

  return (
    <Container className="space-y-8">
      <header className="space-y-3">
        <Breadcrumbs
          items={[
            breadcrumbs.home(locale),
            breadcrumbs.suggestions(locale),
          ]}
        />
        <div className="space-y-2">
          <h1 className="text-3xl font-semibold tracking-tight md:text-4xl">
            {t('title')}
          </h1>
          <p className="max-w-2xl text-sm text-muted-foreground md:text-base">
            {t('subtitle')}
          </p>
        </div>
      </header>

      {/* Без табов: весь контент должен быть доступен для SSR и SEO. */}
      <section className="space-y-6">
        <SuggestionsFilters
          searchValue={searchValue}
          onSearchChange={setSearchValue}
          sortValue={sortParam}
          onSortChange={handleSortChange}
          isOpen={isFiltersOpen}
          isLoading={showSuggestionsSkeleton}
          hasActiveFilters={hasActiveFilters}
          activeFiltersCount={activeFiltersCount}
          filterButtonRef={filterButtonRef}
          filtersPanelRef={filtersPanelRef}
          onToggleFilters={handleToggleFilters}
          onCloseFilters={handleCloseFilters}
          onResetFilters={handleResetFilters}
          cityOptions={cityOptions}
          selectedCities={selectedCities}
          onToggleCity={(value) => handleToggleParam('city', value)}
          categories={categories}
          selectedCategories={selectedCategories}
          onToggleCategory={(value) => handleToggleParam('category', value)}
          locale={locale}
        />

        {showSuggestionsSkeleton ? (
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {Array.from({ length: 3 }).map((_, index) => (
              <Card
                key={index}
                className="animate-pulse border-border bg-muted/40"
              >
                <CardHeader className="space-y-2 pb-3">
                  <div className="h-4 w-2/3 rounded bg-muted" />
                  <div className="h-3 w-full rounded bg-muted" />
                  <div className="h-3 w-5/6 rounded bg-muted" />
                </CardHeader>
                <CardContent className="space-y-3 pt-0">
                  <div className="flex gap-2">
                    <div className="h-5 w-16 rounded-full bg-muted" />
                    <div className="h-5 w-20 rounded-full bg-muted" />
                  </div>
                  <div className="h-8 w-28 rounded-md bg-muted" />
                </CardContent>
              </Card>
            ))}
          </div>
        ) : suggestions.length === 0 ? (
          <Card className="border-none bg-transparent shadow-none">
            <CardHeader className="items-center text-center">
              <CardTitle className="text-lg">{t('listEmptyTitle')}</CardTitle>
              <CardDescription>{t('listEmptyDescription')}</CardDescription>
            </CardHeader>
            <CardContent className="flex justify-center">
              <Button
                className="bg-brand text-brand-foreground hover:bg-brand/90"
                onClick={openSubmitForm}
              >
                {t('listEmptyAction')}
              </Button>
            </CardContent>
          </Card>
        ) : (
          <div className="space-y-4">
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
              {suggestions.map((item) => (
                <SuggestionCard
                  key={item.id}
                  data={item}
                  locale={locale}
                  isVoting={voteMutation.isPending && voteMutation.variables === item.id}
                  onVote={() => handleVote(item.id)}
                />
              ))}
            </div>

            {suggestionsHasMore ? (
              <div className="flex justify-center">
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  onClick={handleLoadMoreSuggestions}
                  disabled={isLoadingMoreSuggestions}
                  className="gap-2"
                >
                  {isLoadingMoreSuggestions ? (
                    <>
                      <Loader2 className="h-4 w-4 animate-spin" />
                      {tCatalog('loadingMore')}
                    </>
                  ) : tCatalog('showMore')}
                </Button>
              </div>
            ) : null}
          </div>
        )}

        <AddedFromUsersBlock locale={locale} />

        {/* Форма вторичная: сначала показываем идеи, затем предлагаем отправить новую. */}
        <div ref={submitBlockRef} className="scroll-mt-24">
          {submitSuccess ? (
            <Alert className="mb-4">
              <AlertTitle>{t('form.successTitle')}</AlertTitle>
              <AlertDescription>{t('form.successHint')}</AlertDescription>
            </Alert>
          ) : null}

          <Card className="overflow-hidden">
            <Accordion
              type="single"
              collapsible
              value={isSubmitOpen ? 'submit' : ''}
              onValueChange={(value) => {
                setIsSubmitOpen(value === 'submit')
                if (value === 'submit') {
                  setSubmitSuccess(false)
                }
              }}
            >
              <AccordionItem value="submit" className="border-none">
                <AccordionTrigger className="px-6 py-4 hover:no-underline">
                  <div className="flex flex-1 items-center justify-between gap-4">
                    <div className="text-left">
                      <p className="text-base font-semibold text-foreground">
                        {t('submitCtaTitle')}
                      </p>
                      <p className="text-sm text-muted-foreground">
                        {t('submitCtaDescription')}
                      </p>
                    </div>
                    <span
                      className="ml-auto inline-flex h-8 items-center justify-center gap-1.5 rounded-md bg-primary px-3 text-sm font-medium text-primary-foreground"
                    >
                      {t('submitCtaAction')}
                    </span>
                  </div>
                </AccordionTrigger>
                <AccordionContent className="px-6 pb-6">
                  <form className="space-y-4" onSubmit={handleSubmit}>
                    <label className="space-y-2 text-sm font-medium text-foreground block">
                      <p>{t('form.titleLabel')}<RequiredAsterisk /></p>
                      <Input
                        id="suggestions-submit-title"
                        name='title'
                        value={submitState.title}
                        onChange={(event) => handleSubmitChange('title', event.target.value)}
                        aria-invalid={Boolean(submitErrors.title)}
                        placeholder={t('form.titlePlaceholder')}
                      />
                      {submitErrors.title ? (
                        <span className="text-xs text-destructive">{submitErrors.title}</span>
                      ) : null}
                    </label>

                    <label className="space-y-2 text-sm font-medium text-foreground block">
                      <p>{t('form.descriptionLabel')}<RequiredAsterisk /></p>
                      <Textarea
                        id="suggestions-submit-description"
                        name='description'
                        value={submitState.description}
                        onChange={(event) => handleSubmitChange('description', event.target.value)}
                        aria-invalid={Boolean(submitErrors.description)}
                        placeholder={t('form.descriptionPlaceholder')}
                      />
                      {submitErrors.description ? (
                        <span className="text-xs text-destructive">{submitErrors.description}</span>
                      ) : null}
                    </label>

                    <label className="space-y-2 text-sm font-medium text-foreground block">
                      <p>{t('form.emailLabel')}</p>
                      <Input
                        type="email"
                        name="submitterEmail"
                        value={submitState.submitterEmail}
                        onChange={(event) => handleSubmitChange('submitterEmail', event.target.value)}
                        placeholder={t('form.emailPlaceholder')}
                      />
                    </label>

                    <div id="suggestions-submit-city" className="space-y-2">
                      <p className="text-sm font-semibold text-foreground">
                        {t('form.cityLabel')}<RequiredAsterisk />
                      </p>
                      <div className="flex flex-wrap gap-2">
                        {cityOptions.map((city) => (
                          <FilterButton
                            key={city.id}
                            onClick={() => handleSubmitCitySelect(city.id)}
                            isActive={submitState.cityId === city.id}
                          >
                            {city.label}
                          </FilterButton>
                        ))}
                      </div>
                      {submitErrors.cityId ? (
                        <span className="text-xs text-destructive">{submitErrors.cityId}</span>
                      ) : null}
                    </div>

                    <div className="space-y-2">
                      <p className="text-sm font-semibold text-foreground">
                        {t('form.categoryLabel')}
                      </p>
                      <div className="flex flex-wrap gap-2">
                        {categories.map((category) => {
                          const label = pickI18nString(
                            category.title_i18n,
                            locale,
                            category.title
                          )

                          return (
                            <FilterButton
                              key={category.slug}
                              onClick={() => handleSubmitCategorySelect(category.id)}
                              isActive={submitState.categoryId === category.id}
                            >
                              {label}
                            </FilterButton>
                          )
                        })}
                      </div>
                    </div>

                    <Checkbox
                      name="allow-other"
                      checked={submitState.useCustomCategory}
                      onChange={handleCustomCategoryModeChange}
                      label={t('form.allowOtherLabel')}
                    />

                    <CollapseSection open={submitState.useCustomCategory}>
                      <label className="space-y-2 text-sm font-medium text-foreground block pt-1">
                        <p>{t('form.otherLabel')}</p>
                        <Input
                          type='text'
                          name='otherText'
                          value={submitState.customCategoryText}
                          onChange={(event) => handleSubmitChange('customCategoryText', event.target.value)}
                          placeholder={t('form.otherPlaceholder')}
                        />
                      </label>
                    </CollapseSection>

                    <TurnstileWidget
                      ref={turnstileRef}
                      onTokenChange={setCaptchaToken}
                      action="suggestion-submit"
                    />

                    <Button
                      type="submit"
                      className="w-full bg-brand text-brand-foreground hover:bg-brand/90"
                      disabled={submitMutation.isPending}
                    >
                      {submitMutation.isPending ? t('form.submitting') : t('form.submit')}
                    </Button>

                    {submitValidationError ? (
                      <InfoNotice
                        ref={registerErrorNode}
                        role="alert"
                        variant="destructive"
                        className="md:hidden"
                      >
                        {submitValidationError}
                      </InfoNotice>
                    ) : null}
                  </form>

                  <AlertDialog
                    open={isSubmitConfirmOpen}
                    onOpenChange={setIsSubmitConfirmOpen}
                  >
                    <AlertDialogContent>
                      <AlertDialogHeader>
                        <AlertDialogTitle>{t('form.confirmTitle')}</AlertDialogTitle>
                        <AlertDialogDescription>{t('form.confirmDescription')}</AlertDialogDescription>
                      </AlertDialogHeader>
                      <AlertDialogFooter>
                        <AlertDialogCancel disabled={submitMutation.isPending}>
                          {t('form.confirmCancel')}
                        </AlertDialogCancel>
                        <AlertDialogAction
                          disabled={submitMutation.isPending}
                          onClick={submitSuggestion}
                        >
                          {submitMutation.isPending ? t('form.submitting') : t('form.confirmAction')}
                        </AlertDialogAction>
                      </AlertDialogFooter>
                    </AlertDialogContent>
                  </AlertDialog>
                </AccordionContent>
              </AccordionItem>
            </Accordion>
          </Card>
        </div>
      </section>
    </Container>
  )
}

type SuggestionsFiltersProps = {
  searchValue: string
  onSearchChange: (value: string) => void
  sortValue: string
  onSortChange: (value: string) => void
  isOpen: boolean
  isLoading: boolean
  hasActiveFilters: boolean
  activeFiltersCount: number
  filterButtonRef: React.RefObject<HTMLButtonElement | null>
  filtersPanelRef: React.RefObject<HTMLDivElement | null>
  onToggleFilters: () => void
  onCloseFilters: () => void
  onResetFilters: () => void
  cityOptions: Array<{ id: string; slug: string; label: string }>
  selectedCities: string[]
  onToggleCity: (value: string) => void
  categories: Array<CategoryListResponse['results'][number]>
  selectedCategories: string[]
  onToggleCategory: (value: string) => void
  locale: string
}

function SuggestionsFilters({
  searchValue,
  onSearchChange,
  sortValue,
  onSortChange,
  isOpen,
  isLoading,
  hasActiveFilters,
  activeFiltersCount,
  filterButtonRef,
  filtersPanelRef,
  onToggleFilters,
  onCloseFilters,
  onResetFilters,
  cityOptions,
  selectedCities,
  onToggleCity,
  categories,
  selectedCategories,
  onToggleCategory,
  locale,
}: SuggestionsFiltersProps) {
  const t = useTranslations('suggestions')
  const tActions = useTranslations('actions')

  return (
    <StickyFiltersShell
      isOpen={isOpen}
      onBackdropClick={onCloseFilters}
      topBar={(
        <Container>
          <div className="flex h-14 items-center gap-3">
            <SearchField
              name="search"
              value={searchValue}
              onChange={onSearchChange}
              label={t('searchLabel')}
              placeholder={t('searchPlaceholder')}
              layout="inline"
              containerClassName="hidden min-w-0 md:flex md:flex-1 md:grow"
            />

            <TooltipProvider>
              <div className="ml-auto flex shrink-0 items-center gap-3">
                <div className="flex items-center gap-2">
                  <Tooltip>
                    <TooltipTrigger asChild>
                      <div className="flex items-center gap-1">
                        <span className="sr-only">{t('sortLabel')}</span>
                        <ArrowUpDown className="h-4 w-4 text-muted-foreground" />
                      </div>
                    </TooltipTrigger>
                    <TooltipContent>{t('sortLabel')}</TooltipContent>
                  </Tooltip>

                  <Select value={sortValue} onValueChange={onSortChange}>
                    <SelectTrigger size="sm" className="w-40 bg-background/60 backdrop-blur">
                      <SelectValue placeholder={t('sortLabel')} />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="trending">{t('sortTrending')}</SelectItem>
                      <SelectItem value="new">{t('sortNew')}</SelectItem>
                    </SelectContent>
                  </Select>
                </div>

                <div className="inline-flex overflow-visible rounded-md border border-border/70 bg-background/60 backdrop-blur">
                  <Tooltip>
                    <TooltipTrigger asChild>
                      <Button
                        ref={filterButtonRef}
                        variant="ghost"
                        size="sm"
                        className={hasActiveFilters ? 'relative z-20 rounded-l-md rounded-r-none' : 'relative z-20 rounded-md'}
                        aria-label={t('filtersToggle')}
                        onClick={onToggleFilters}
                      >
                        <Filter className="h-4 w-4" />
                        <span className="sr-only">{t('filtersToggle')}</span>
                        {activeFiltersCount > 0 ? (
                          <span className="pointer-events-none absolute -right-1 -top-1 z-20 flex h-5 w-5 items-center justify-center rounded-full bg-brand text-xs font-semibold text-brand-foreground">
                            {activeFiltersCount}
                          </span>
                        ) : null}
                      </Button>
                    </TooltipTrigger>
                    <TooltipContent>{t('filtersToggle')}</TooltipContent>
                  </Tooltip>
                  {hasActiveFilters ? (
                    <Tooltip>
                      <TooltipTrigger asChild>
                        <Button
                          variant="ghost"
                          size="sm"
                          className="rounded-r-md rounded-l-none border-l border-border/60"
                          aria-label={t('filtersReset')}
                          onClick={onResetFilters}
                        >
                          <RotateCcw className="h-4 w-4" />
                        </Button>
                      </TooltipTrigger>
                      <TooltipContent>{t('filtersReset')}</TooltipContent>
                    </Tooltip>
                  ) : null}
                </div>
              </div>
            </TooltipProvider>
          </div>

        </Container>
      )}
      panel={(
        <Container className="px-1 py-1 md:px-4 md:py-2">
          <div ref={filtersPanelRef}>
            <Card className="relative z-90 flex max-h-[calc(100vh-var(--app-header-height)-var(--selection-banner-height,0px)-6rem)] flex-col rounded-xl border border-border bg-background shadow-(--elevation-3)">
              <div className="shrink-0 border-b border-border/60 px-4 py-3">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <span className="text-lg font-semibold tracking-tight">{t('filtersToggle')}</span>
                    {isLoading ? (
                      <Loader2 className="h-4 w-4 animate-spin text-muted-foreground" aria-hidden="true" />
                    ) : null}
                  </div>
                  <div className="flex items-center gap-2">
                    {hasActiveFilters ? (
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={onResetFilters}
                        className="gap-2"
                      >
                        <RotateCcw className="h-4 w-4" />
                        {tActions('reset')}
                      </Button>
                    ) : null}
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={onCloseFilters}
                      className="gap-2"
                      aria-label={tActions('close')}
                      title={tActions('close')}
                    >
                      <X className="h-4 w-4" />
                    </Button>
                  </div>
                </div>
              </div>

              <CardContent className="min-h-0 flex-1 overflow-y-auto p-4">
                <div className="grid gap-6 md:grid-cols-2">
                  <SearchField
                    name="search"
                    value={searchValue}
                    onChange={onSearchChange}
                    label={t('searchLabel')}
                    placeholder={t('searchPlaceholder')}
                    containerClassName="md:col-span-2"
                    labelClassName="font-semibold"
                  />

                  <div className="space-y-2">
                    <p className="text-sm font-semibold text-foreground">{t('citiesLabel')}</p>
                    <div className="flex flex-wrap gap-2">
                      {cityOptions.map((city) => (
                        <FilterButton
                          key={city.id}
                          onClick={() => onToggleCity(city.slug)}
                          isActive={selectedCities.includes(city.slug)}
                        >
                          {city.label}
                        </FilterButton>
                      ))}
                    </div>
                  </div>

                  <div className="space-y-2">
                    <p className="text-sm font-semibold text-foreground">{t('categoriesLabel')}</p>
                    <div className="flex flex-wrap gap-2">
                      {categories.map((category) => {
                        const label = pickI18nString(
                          category.title_i18n,
                          locale,
                          category.title
                        )

                        return (
                          <FilterButton
                            key={category.slug}
                            onClick={() => onToggleCategory(category.slug)}
                            isActive={selectedCategories.includes(category.slug)}
                          >
                            {label}
                          </FilterButton>
                        )
                      })}
                    </div>
                  </div>
                </div>
              </CardContent>
            </Card>
          </div>
        </Container>
      )}
    />
  )
}

type AddedFromUsersBlockProps = {
  locale: string
}

function AddedFromUsersBlock({
  locale,
}: AddedFromUsersBlockProps) {
  const t = useTranslations('suggestions')
  const skeletonPrefix = useId()
  const [
    swiper,
    setSwiper,
  ] = useState<SwiperInstance | null>(null)
  const [
    isAtStart,
    setIsAtStart,
  ] = useState(true)
  const [
    isAtEnd,
    setIsAtEnd,
  ] = useState(false)
  const initialPageSize = ADDED_SUGGESTIONS_INITIAL_PAGE_SIZE
  const loadMorePageSize = ADDED_SUGGESTIONS_LOAD_MORE_PAGE_SIZE
  const [
    items,
    setItems
  ] = useState<SuggestionListItem[]>([])
  const [
    nextPage,
    setNextPage
  ] = useState(1)
  const [
    isInitialLoading,
    setIsInitialLoading
  ] = useState(true)
  const [
    isLoadingMore,
    setIsLoadingMore
  ] = useState(false)
  const [
    hasMore,
    setHasMore
  ] = useState(false)

  const syncSwiperState = useCallback((instance: SwiperInstance | null) => {
    if (!instance) {
      return
    }

    instance.update()
    instance.updateSlides()
    instance.updateProgress()
    instance.updateSlidesClasses()

    setIsAtStart(instance.isBeginning)
    setIsAtEnd(instance.isEnd)
  }, [])

  useEffect(() => {
    let isCancelled = false

    const loadFirstPage = async () => {
      setIsInitialLoading(true)
      try {
        const firstResponse = await getSuggestions({
          status: 'added',
          sort: 'new',
          page: 1,
          pageSize: loadMorePageSize,
        })

        if (isCancelled) {
          return
        }

        let combinedItems = firstResponse.results
        let hasMoreNext = Boolean(firstResponse.next)
        let calculatedNextPage = 2

        if (firstResponse.next && combinedItems.length < initialPageSize) {
          const secondResponse = await getSuggestions({
            status: 'added',
            sort: 'new',
            page: 2,
            pageSize: loadMorePageSize,
          })

          if (isCancelled) {
            return
          }

          combinedItems = [
            ...combinedItems,
            ...secondResponse.results,
          ]
          hasMoreNext = Boolean(secondResponse.next)
          calculatedNextPage = 3
        }

        const initialVisibleItems = combinedItems.slice(0, initialPageSize)
        const hasPrefetchedOverflow = combinedItems.length > initialPageSize

        setItems(initialVisibleItems)
        setNextPage(hasPrefetchedOverflow ? calculatedNextPage - 1 : calculatedNextPage)
        setHasMore(hasMoreNext || hasPrefetchedOverflow)
      } catch {
        if (!isCancelled) {
          toast.error(t('addedError'))
        }
      } finally {
        if (!isCancelled) {
          setIsInitialLoading(false)
        }
      }
    }

    void loadFirstPage()

    return () => {
      isCancelled = true
    }
  }, [
    initialPageSize,
    loadMorePageSize,
    t,
  ])

  const handleLoadMore = async () => {
    if (isLoadingMore || !hasMore) {
      return
    }

    setIsLoadingMore(true)
    try {
      const response = await getSuggestions({
        status: 'added',
        sort: 'new',
        page: nextPage,
        pageSize: loadMorePageSize,
      })

      setItems((prev) => {
        const nextById = new Map(prev.map((item) => [
          item.id,
          item,
        ]))

        response.results.forEach((item) => {
          nextById.set(item.id, item)
        })

        return Array.from(nextById.values())
      })
      setNextPage((prev) => prev + 1)
      setHasMore(Boolean(response.next))
    } catch {
      toast.error(t('addedError'))
    } finally {
      setIsLoadingMore(false)
    }
  }

  const visibleItems = items.filter((item) => Boolean(item.experience_card))

  useEffect(() => {
    syncSwiperState(swiper)
  }, [
    hasMore,
    swiper,
    syncSwiperState,
    visibleItems.length,
  ])

  if (isInitialLoading) {
    return (
      <section className="space-y-3">
        <div className="space-y-1">
          <h2 className="text-lg font-semibold tracking-tight">{t('addedTitle')}</h2>
        </div>

        <div className="flex gap-4 overflow-x-auto pb-2 pr-2">
          {Array.from({ length: initialPageSize }).map((_, index) => (
            <div
              key={`${skeletonPrefix}-${index}`}
              className="w-[75vw] max-w-88 shrink-0 animate-pulse rounded-lg border border-border bg-muted/40 p-4 sm:w-80 lg:w-[min(20rem,33.333%)]"
            >
              <div className="h-40 w-full rounded-md bg-muted" />
              <div className="mt-4 h-4 w-2/3 rounded bg-muted" />
              <div className="mt-2 h-3 w-full rounded bg-muted" />
            </div>
          ))}
        </div>
      </section>
    )
  }

  if (visibleItems.length === 0) {
    return null
  }

  return (
    <section className="space-y-3">
      <div className="flex items-center justify-between gap-3">
        <p className="text-sm text-muted-foreground">{t('addedDescription')}</p>

        <div className="flex items-center gap-2">
          <Button
            type="button"
            variant="outline"
            size="icon-sm"
            onClick={() => swiper?.slidePrev()}
            disabled={!swiper || isAtStart}
            aria-label={t('carouselPrev')}
            className="shrink-0"
          >
            <ChevronLeft className="h-4 w-4" />
          </Button>
          <Button
            type="button"
            variant="outline"
            size="icon-sm"
            onClick={() => swiper?.slideNext()}
            disabled={!swiper || isAtEnd}
            aria-label={t('carouselNext')}
            className="shrink-0"
          >
            <ChevronRight className="h-4 w-4" />
          </Button>
        </div>
      </div>

      <Swiper
        onSwiper={(instance) => {
          setSwiper(instance)
          syncSwiperState(instance)
        }}
        onSlideChange={(instance) => {
          setIsAtStart(instance.isBeginning)
          setIsAtEnd(instance.isEnd)
        }}
        spaceBetween={16}
        slidesPerView={1.1}
        breakpoints={{
          640: { slidesPerView: 2 },
          800: { slidesPerView: 3 },
        }}
        className="pb-2! [&_.swiper-wrapper]:items-stretch"
      >
        {visibleItems.map((item) => (
          <SwiperSlide key={item.id} className="h-auto! flex!">
            <AddedSuggestionSlide item={item} locale={locale} />
          </SwiperSlide>
        ))}

        {hasMore ? (
          <SwiperSlide className="h-auto! flex!">
            <div className="flex w-full h-full min-h-40 items-center justify-center rounded-lg border border-border bg-card p-4">
              <Button
                type="button"
                variant="outline"
                size="sm"
                onClick={handleLoadMore}
                disabled={isLoadingMore}
                className="gap-2"
              >
                {isLoadingMore ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin" />
                    {t('addedLoading')}
                  </>
                ) : t('addedLoadMore')}
              </Button>
            </div>
          </SwiperSlide>
        ) : null}
      </Swiper>
    </section>
  )
}

type AddedSuggestionSlideProps = {
  item: SuggestionListItem
  locale: string
}

function AddedSuggestionSlide({
  item, locale
}: AddedSuggestionSlideProps) {
  const experienceCard = item.experience_card
  if (!experienceCard) {
    return null
  }

  const title = pickI18nString(experienceCard.title_i18n, locale, experienceCard.title)
  const experienceHref = `/${locale}/catalog/${experienceCard.slug}`

  const content = (
    <EventCard
      data={experienceCard}
      locale={locale}
    />
  )

  return (
    <div className="h-full w-full">
      <Link href={experienceHref} className="block h-full" title={title}>
        <div className="h-full">
          {content}
        </div>
      </Link>
    </div>
  )
}
