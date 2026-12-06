'use client'

import {
  useEffect,
  useMemo,
  useState,
} from 'react'
import { useTranslations } from 'next-intl'
import {
  ExternalLink,
  Info,
  ShoppingBag,
} from 'lucide-react'
import { toast } from 'sonner'
import {
  GB,
  GE,
  RU,
} from 'country-flag-icons/react/3x2'
import type { ComponentType } from 'react'
import { useSearchParams } from 'next/navigation'

import { trackEvent } from '@/components/analytics/track-event'
import { Button } from '@/components/ui/button'
import { ExperienceMediaGallery } from '@/components/catalog/experience-media-gallery'
import { EXPERIENCE_PLACEHOLDER_SRC } from '@/lib/images/experience-cover'
import { ExperienceDetailSkeleton } from '@/components/catalog/experience-detail-skeleton'
import { CopyButton } from '@/components/ui/copy-button'
import { InfoNotice } from '@/components/ui/info-notice'
import { CollapseSection } from '@/components/ui/collapse-section'
import { Breadcrumbs } from '@/components/ui/breadcrumbs'
import { useBreadcrumbItems } from '@/components/ui/use-breadcrumb-items'
import { ServiceSelectionConfirmModal } from '@/components/certificates/service-selection-confirm-modal'
import { formatPriceDisplay } from '@/lib/utils'
import { useExperience } from '@/lib/api/use-catalog'
import {
  useCertificate,
  useSelectCertificateExperience,
} from '@/lib/api/use-certificates'
import { shouldShowSkeleton } from '@/lib/api/hydration'
import { pickI18nString } from '@/lib/i18n/pick-i18n'
import { personCountLabel } from '@/lib/experience/person-count'
import { formatDuration } from '@/lib/format-duration'
import { resolveDuration } from '@/lib/experience-variants'
import { ExperienceVariantPanel } from '@/components/catalog/experience-variant-picker'
import { useVariantSelection } from '@/components/catalog/use-variant-selection'
import { buildCheckoutParams } from '@/lib/checkout-url'
import type { ExperienceDetailResponse } from '@/lib/api/gifts-api'
import { useSelectionMode } from '@/components/selection-mode/selection-mode-context'
import {
  searchParamsToQueryParams,
  useRouter
} from '@/i18n/navigation'

type Props = {
  slug: string
  locale: string
  initialData?: ExperienceDetailResponse
}

export function ExperienceDetailContent({
  slug,
  locale,
  initialData,
}: Props) {
  const searchParams = useSearchParams()
  const selectFor = searchParams.get('selectFor') ?? undefined
  const t = useTranslations('experience')
  const tCatalog = useTranslations('catalog')
  const tSelection = useTranslations('selection.banner')
  const router = useRouter()
  const breadcrumbItems = useBreadcrumbItems()
  const { setHoveredService } = useSelectionMode()

  const [
    isConfirmModalOpen,
    setIsConfirmModalOpen
  ] = useState(false)

  const [
    isLocationMapOpen,
    setIsLocationMapOpen
  ] = useState(false)

  const experienceQuery = useExperience(slug, {
    initialData,
  })

  const certificateQuery = useCertificate(selectFor ?? '', {
    enabled: !!selectFor,
  })

  const selectMutation = useSelectCertificateExperience(selectFor ?? '')

  const showSkeleton = shouldShowSkeleton(
    experienceQuery.isLoading,
    experienceQuery.data
  )

  const item = experienceQuery.data ?? initialData
  const certificate = certificateQuery.data
  const basePrice = item ? parseFloat(item.price_gel) : 0

  const title = item
    ? pickI18nString(item.title_i18n, locale, item.title)
    : ''
  const shortDescription = item
    ? pickI18nString(
      item.short_description_i18n,
      locale,
      item.short_description ?? ''
    )
    : ''
  const cityLabel = item ? t(`city.${item.city}`) : ''
  const ratingLabel = item?.average_rating
    ? `${item.average_rating} · ${item.reviews_count}`
    : undefined

  const detailedDescription = item
    ? pickI18nString(
      item.detailed_description_i18n,
      locale,
      item.detailed_description ?? ''
    )
    : ''

  const locationDescription = item
    ? pickI18nString(
      item.location_description_i18n,
      locale,
      item.location_description ?? ''
    )
    : ''

  const locationNote = item
    ? pickI18nString(
      (item as typeof item & { location_note_i18n?: Record<string, string | null> }).location_note_i18n,
      locale,
      (item as typeof item & { location_note?: string | null }).location_note ?? ''
    )
    : ''

  const meetingPointAddress = item
    ? pickI18nString(
      (item as typeof item & {
        meeting_point_address_i18n?: Record<string, string | null>
        meeting_point_address?: string | null
      }).meeting_point_address_i18n,
      locale,
      (item as typeof item & {
        meeting_point_address?: string | null
      }).meeting_point_address ?? ''
    ).trim()
    : ''

  const meetingPoint = item
    ? pickI18nString(
      (item as typeof item & {
        meeting_point_i18n?: Record<string, string | null>
      }).meeting_point_i18n,
      locale,
      item.meeting_point ?? ''
    ).trim()
    : ''
  const activityArea = item
    ? pickI18nString(
      (item as typeof item & {
        activity_area_i18n?: Record<string, string | null>
      }).activity_area_i18n,
      locale,
      item.activity_area ?? ''
    ).trim()
    : ''
  const meetingPlaceIsVenue = item?.meeting_place_is_venue ?? false
  const meetingPointLat = item?.meeting_point_lat
  const meetingPointLng = item?.meeting_point_lng
  const hasMap = typeof meetingPointLat === 'number' && typeof meetingPointLng === 'number'

  const mapUrl = hasMap
    ? (() => {
      const lat = meetingPointLat
      const lng = meetingPointLng
      const delta = 0.05
      const bbox = `${lng - delta},${lat - delta},${lng + delta},${lat + delta}`
      return `https://www.openstreetmap.org/export/embed.html?bbox=${bbox}&marker=${lat},${lng}`
    })()
    : ''
  const mapLink = hasMap
    ? `https://www.google.com/maps?q=${meetingPointLat},${meetingPointLng}`
    : null

  const includesList = useMemo(() => {
    if (!item) return []
    const includes = item.includes_i18n as Record<string, string[]> | undefined
    const localized = includes?.[locale] ?? includes?.ru ?? []
    return Array.isArray(localized) ? localized : []
  }, [
    item,
    locale,
  ])

  const languageBadges = useMemo(() => {
    const languages = Array.isArray(item?.languages) ? item.languages : []
    if (languages.length === 0) return []
    const map: Record<string, { label: string; Icon: ComponentType<{ className?: string }> }> = {
      ru: {
        label: t('language.ru'),
        Icon: RU,
      },
      en: {
        label: t('language.en'),
        Icon: GB,
      },
      ka: {
        label: t('language.ka'),
        Icon: GE,
      },
    }
    return languages.map((lang) => {
      const language = map[lang]
      if (!language) {
        return {
          code: lang,
          label: lang,
          Icon: null,
        }
      }

      return {
        code: lang,
        ...language,
      }
    })
  }, [
    item,
    t,
  ])

  const seasonLabels = useMemo(() => {
    if (!item) {
      return []
    }

    if (item.is_year_round) {
      return [tCatalog('availabilityYearRound')]
    }

    return (item.active_seasons ?? []).map((season) => tCatalog(`season.${season}`))
  }, [
    item,
    tCatalog,
  ])

  const mediaPhotos = useMemo(() => {
    if (!item?.media?.length) return []
    return item.media.filter((m) => m.media_type === 'photo' && m.file_url)
  }, [item])

  const mediaVideos = useMemo(() => {
    if (!item?.media?.length) return []
    return item.media.filter((m) => m.media_type === 'video' && m.file_url)
  }, [item])

  const galleryItems = useMemo(() => {
    if (!item) return []
    const unique = new Set<string>()
    const items: Array<{ src: string; alt: string; positionY?: number | null }> = []

    const addItem = (src?: string | null, alt?: string, positionY?: number | null) => {
      if (!src || unique.has(src)) return
      unique.add(src)
      items.push({
        src,
        alt: alt?.trim() ? alt : title,
        positionY,
      })
    }

    // Обложка вставляется первой, если флаг cover_in_gallery=true.
    // Её выравнивание — эффективное: когда обложка не задана и подставилось
    // первое фото, бэкенд отдаёт выравнивание именно того фото, поэтому дедуп
    // ниже схлопывает одинаковый src без расхождения в кадрировании.
    if (item.cover_in_gallery !== false) {
      addItem(item.cover_image_url || undefined, title, item.cover_image_position_y)
    }

    mediaPhotos.forEach((photo) => {
      const alt = pickI18nString(
        photo.alt_text_i18n ?? {},
        locale,
        title
      )
      addItem(photo.file_url, alt, photo.image_position_y)
    })

    return items
  }, [
    item,
    locale,
    mediaPhotos,
    title,
  ])

  const categoryLabels = useMemo(() => {
    if (!item) return []

    const uniqueLabels = new Set<string>()

    const categoriesWithIcon = (item.categories ?? []) as Array<{
      title: string
      title_i18n?: Record<string, unknown>
      icon?: string
    }>

    const primaryCategoryWithIcon = item.primary_category as {
      title: string
      title_i18n?: Record<string, unknown>
      icon?: string
    } | null

    categoriesWithIcon.forEach((category) => {
      const label = pickI18nString(category.title_i18n, locale, category.title)
      if (label) {
        uniqueLabels.add(category.icon ? `${category.icon} ${label}` : label)
      }
    })

    if (primaryCategoryWithIcon) {
      const primaryLabel = pickI18nString(
        primaryCategoryWithIcon.title_i18n,
        locale,
        primaryCategoryWithIcon.title
      )
      if (primaryLabel) {
        uniqueLabels.add(
          primaryCategoryWithIcon.icon
            ? `${primaryCategoryWithIcon.icon} ${primaryLabel}`
            : primaryLabel
        )
      }
    }

    item.subcategories?.forEach((subcategory) => {
      const label = pickI18nString(subcategory.title_i18n, locale, subcategory.title)
      if (label) {
        uniqueLabels.add(label)
      }
    })

    return Array.from(uniqueLabels)
  }, [
    item,
    locale,
  ])

  const tagLabels = useMemo(() => {
    if (!item) return []

    const uniqueLabels = new Set<string>()

    const tags = ((item as { tags?: Array<{
      title_ru: string
      title_i18n?: Record<string, unknown>
      icon?: string
    }> }).tags ?? [])

    tags.forEach((tag) => {
      const label = pickI18nString(tag.title_i18n, locale, tag.title_ru)
      if (!label) {
        return
      }

      uniqueLabels.add(tag.icon ? `${tag.icon} ${label}` : label)
    })

    return Array.from(uniqueLabels)
  }, [
    item,
    locale,
  ])

  const reviews = useMemo(() => item?.reviews ?? [], [item])

  const dateFormatter = useMemo(() => {
    const localeMap: Record<string, string> = {
      ru: 'ru-RU',
      en: 'en-US',
      ka: 'ka-GE',
    }
    return new Intl.DateTimeFormat(localeMap[locale] ?? locale)
  }, [locale])

  const isSelectionMode = !!selectFor
  const certificateBalance = certificate ? parseFloat(certificate.balance_gel) : 0
  // В режиме выбора услуги по сертификату комбинации дороже остатка недоступны.
  const variant = useVariantSelection({
    options: item?.options,
    optionGroups: item?.option_groups,
    maxAffordable: isSelectionMode && certificate ? certificateBalance : null,
  })

  // Продолжительность живёт на комбинациях; «от» — когда их несколько.
  const duration = useMemo(() => resolveDuration(item?.options), [item])
  const durationText = duration
    ? (() => {
      const formatted = formatDuration(duration.value, {
        hoursShort: t('hoursShort'),
        minutesShort: t('minutesShort'),
      })
      return duration.isFrom ? tCatalog('durationFrom', { value: formatted }) : formatted
    })()
    : null

  const selectedOption = variant.selectedOption
  const selectedPrice = variant.totalPrice ?? basePrice
  const selectedPriceText = variant.totalPrice !== null
    ? formatPriceDisplay(String(variant.totalPrice))
    : item?.price_gel
  // Зачёркнутая цена: у выбранной комбинации, а без выбора — базовая акционная.
  const strikePrice = selectedOption?.promo_price_gel
    ? formatPriceDisplay(selectedOption.price_gel)
    : (!selectedOption && item?.promo_price_gel ? formatPriceDisplay(item.price_gel) : null)

  const canAfford = isSelectionMode
    ? certificate
      ? certificateBalance >= selectedPrice
      : false
    : true

  useEffect(() => {
    if (!isSelectionMode || !item) {
      setHoveredService(undefined)
      return
    }

    setHoveredService({
      name: title,
      price: selectedPrice,
    })

    return () => setHoveredService(undefined)
  }, [
    isSelectionMode,
    item,
    selectedPrice,
    setHoveredService,
    title,
  ])

  useEffect(() => {
    if (showSkeleton || !item) return

    trackEvent('view_item', {
      source: 'experience_detail',
      experience_slug: item.slug,
      currency: 'GEL',
      value: Number.isFinite(selectedPrice) ? selectedPrice : undefined,
      items: [
        {
          item_id: item.slug,
          item_name: title,
          price: Number.isFinite(selectedPrice) ? selectedPrice : undefined,
          person_count: selectedOption?.person_count ?? null,
        },
      ],
    })
  }, [
    item,
    selectedOption?.person_count,
    selectedPrice,
    showSkeleton,
    title,
  ])


  if (showSkeleton || !item) {
    return <ExperienceDetailSkeleton />
  }

  const handleSelectService = () => {
    if (!isSelectionMode) return
    setIsConfirmModalOpen(true)
  }

  const handleConfirmSelection = async (optionId?: string) => {
    if (!selectFor) {
      setIsConfirmModalOpen(false)
      return
    }

    try {
      await selectMutation.mutateAsync({
        experienceSlug: item.slug,
        experienceOptionId: optionId ?? selectedOption?.id ?? null,
      })
      router.push(`/certificates/${selectFor}`, {
        locale,
      })
    } catch (error) {
      const message =
        error instanceof Error ? error.message : tCatalog('errorDefault')
      toast.error(tCatalog('errorTitle'), {
        description: message,
      })
    }
  }

  return (
    <>
      {/* Хлебные крошки */}
      <Breadcrumbs
        items={[
          breadcrumbItems.home(locale),
          breadcrumbItems.catalog(locale, selectFor),
          { label: title },
        ]}
      />

      <h1 className="mb-3 text-3xl font-semibold tracking-tight sm:text-4xl">
        {title}
      </h1>
      {shortDescription && (
        <p className="mb-6 text-lg text-muted-foreground md:text-xl">
          {shortDescription}
        </p>
      )}

      <div className="flex flex-col gap-8 lg:grid lg:grid-cols-[1.2fr_0.8fr]">
        {/* Галерея - order-1 на мобильных, в левую колонку на десктопе */}
        <div className="order-1 min-w-0 lg:order-0">
          <ExperienceMediaGallery
            items={galleryItems.length > 0 ? galleryItems : [
              {
                src: EXPERIENCE_PLACEHOLDER_SRC,
                alt: title
              },
            ]}
            isPlaceholder={galleryItems.length === 0}
            title={title}
            className="min-w-0"
            labels={{
              open: t('galleryOpen'),
              prev: t('galleryPrev'),
              next: t('galleryNext'),
              counter: (current, total) => t('galleryCounter', {
                current,
                total,
              }),
            }}
          />
        </div>

        {/* Блок с ценой - order-2 на мобильных, в правую колонку на десктопе */}
        <div className="order-2 space-y-4 lg:order-0 lg:row-span-2">
          <div
            className={`rounded-lg border p-4 shadow-(--elevation-1) ${
              isSelectionMode
                ? 'border-brand bg-brand/5'
                : 'border-border bg-card'
            }`}
          >
            <ExperienceVariantPanel
              heading={t('priceLabel')}
              totalPrice={variant.totalPrice}
              strikePrice={strikePrice}
              fallbackPriceText={selectedPriceText ?? null}
              summary={variant.summary}
              note={t('note')}
              groups={variant.groups}
              onSelect={variant.select}
              testIdPrefix="detail-variant"
            >
              {item.discount_percent ? (
                <div className="mt-2 text-sm text-muted-foreground">
                  {t('discountLabel', { value: item.discount_percent })}
                </div>
              ) : null}
              {item.promo_valid_until ? (
                <div className="mt-1 text-sm text-muted-foreground">
                  {t('promoValidUntilLabel')}:{' '}
                  {dateFormatter.format(new Date(item.promo_valid_until))}
                </div>
              ) : null}
            </ExperienceVariantPanel>

            {isSelectionMode && (
              <>
                {certificate && (
                  <div className="mt-4 space-y-2 border-t border-border pt-4">
                    <div className="flex items-center justify-between text-sm">
                      <span className="text-muted-foreground">
                        {tSelection('balance')}
                      </span>
                      <span className="font-semibold">₾{certificate.balance_gel}</span>
                    </div>
                    <div className="flex items-center justify-between text-sm">
                      <span className="text-muted-foreground">{tSelection('remainder')}</span>
                      <span
                        className={`font-semibold ${
                          canAfford
                            ? 'text-green-600 dark:text-green-400'
                            : 'text-destructive'
                        }`}
                      >
                        ₾{(certificateBalance - selectedPrice).toFixed(2)}
                      </span>
                    </div>
                  </div>
                )}

                <Button
                  onClick={handleSelectService}
                  disabled={!canAfford || certificateQuery.isLoading}
                  className="mt-4 w-full"
                >
                  {tCatalog('choose')}
                </Button>

                {!canAfford && (
                  <p className="mt-2 text-center text-sm text-destructive">
                    {tSelection('insufficient')}
                  </p>
                )}
              </>
            )}
          </div>

          {!isSelectionMode && (
            <Button
              onClick={() => {
                const params = new URLSearchParams(
                  buildCheckoutParams(slug, selectedOption, item.option_groups)
                )

                trackEvent('begin_checkout', {
                  source: 'experience_detail',
                  experience_slug: slug,
                  experience_option_id: variant.selectedOptionId,
                  person_count: selectedOption?.person_count ?? null,
                  duration_minutes: selectedOption?.duration_minutes ?? null,
                  variant_value: selectedOption?.group_value_id ?? null,
                  currency: 'GEL',
                  value: Number.isFinite(selectedPrice) ? selectedPrice : undefined,
                  items: [
                    {
                      item_id: slug,
                      item_name: title,
                      price: Number.isFinite(selectedPrice) ? selectedPrice : undefined,
                      person_count: selectedOption?.person_count ?? null,
                    },
                  ],
                })

                router.push({
                  pathname: '/checkout',
                  query: searchParamsToQueryParams(params),
                }, {
                  locale,
                })
              }}
              title={tCatalog('buyAsGift')}
              className="w-full gap-2"
              size="lg"
              data-testid="buy-gift"
            >
              <ShoppingBag className="h-5 w-5" />
              {tCatalog('buyAsGift')}
            </Button>
          )}
        </div>

        {/* Детали, видео и остальные секции - order-3 на мобильных, в левую колонку на десктопе */}
        <div className="order-3 space-y-4 min-w-0 lg:order-0">
          {mediaVideos.length > 0 && (
            <section className="rounded-lg border border-border bg-card p-4">
              <h2 className="mb-3 text-lg font-semibold">{t('mediaTitle')}</h2>
              <div className="grid gap-3 sm:grid-cols-2">
                {mediaVideos.map((video) => (
                  <video
                    key={video.id}
                    controls
                    className="w-full rounded-md border border-border bg-background"
                  >
                    <source src={video.file_url} />
                  </video>
                ))}
              </div>
            </section>
          )}

          <div className="rounded-lg border border-border bg-card p-4 text-card-foreground shadow-(--elevation-1)">
            <h2 className="mb-2 text-lg font-semibold">{t('details')}</h2>
            <div className="mt-2 grid gap-2 text-sm">
              {/* Продавец услуги: Оператор продаёт сертификат как раскрытый агент
                  Партнёра, поэтому исполнителя показываем до покупки. */}
              {item.partner_legal_name ? (
                <div>
                  <span className="text-muted-foreground">{t('providerLabel')}:</span>{' '}
                  {item.partner_legal_name}
                </div>
              ) : null}
              <div>
                <span className="text-muted-foreground">{t('cityLabel')}:</span>{' '}
                {cityLabel}
              </div>
              {categoryLabels.length > 0 && (
                <div>
                  <span className="text-muted-foreground">{t('categoriesLabel')}:</span>{' '}
                  {categoryLabels.join(', ')}
                </div>
              )}
              {tagLabels.length > 0 && (
                <div>
                  <span className="text-muted-foreground">{tCatalog('tagsLabel')}:</span>{' '}
                  {tagLabels.join(', ')}
                </div>
              )}
              {duration ? (
                <div>
                  <span className="text-muted-foreground">
                    {t('durationLabel')}:
                  </span>{' '}
                  {durationText}
                </div>
              ) : null}
              {ratingLabel && (
                <div>
                  <span className="text-muted-foreground">{t('ratingLabel')}:</span>{' '}
                  {ratingLabel}
                </div>
              )}
            </div>
          </div>
        </div>
      </div>

      <div className="mt-10 grid gap-6">
        {detailedDescription && (
          <section className="rounded-lg border border-border bg-card p-5">
            <h2 className="mb-2 text-lg font-semibold">{t('processTitle')}</h2>
            <p className="whitespace-pre-wrap text-sm text-muted-foreground">{detailedDescription}</p>
          </section>
        )}

        {(meetingPointAddress || meetingPoint || activityArea || locationDescription || hasMap) && (
          <section className="rounded-lg border border-border bg-card p-5">
            <h2 className="mb-2 text-lg font-semibold">{t('locationTitle')}</h2>
            <div className="grid gap-3 text-sm text-muted-foreground">
              {meetingPointAddress ? (
                <div>
                  <div className="flex items-center gap-2">
                    <p className="text-sm text-foreground">
                      {!meetingPlaceIsVenue && (
                        <span className="text-muted-foreground">{t('meetingPointAddressTitle')}:{' '}</span>
                      )}
                      {meetingPointAddress}
                    </p>
                    <CopyButton
                      text={meetingPointAddress}
                      ariaLabel={t('copyAddress')}
                      successMessage={t('copied')}
                      errorMessage={t('copyFailed')}
                    />
                    {hasMap ? (
                      <Button
                        type="button"
                        variant="outline"
                        size="xs"
                        aria-expanded={isLocationMapOpen}
                        onClick={() => setIsLocationMapOpen((prev) => !prev)}
                      >
                        {isLocationMapOpen ? t('hideMap') : t('showMap')}
                      </Button>
                    ) : null}
                  </div>

                  {meetingPoint ? (
                    <p className="mt-1 text-sm text-muted-foreground">{meetingPoint}</p>
                  ) : null}

                  {hasMap ? (
                    <CollapseSection open={isLocationMapOpen}>
                      <div className="pt-2">
                        <div className="overflow-hidden rounded-md border border-border bg-background">
                          <iframe
                            title={t('locationMapTitle')}
                            src={mapUrl}
                            className="h-52 w-full lg:h-75"
                            loading="lazy"
                            referrerPolicy="no-referrer-when-downgrade"
                          />
                          <div className="flex items-center justify-between border-t border-border px-3 py-2 text-xs text-muted-foreground">
                            <div className="flex flex-col">
                              <span>{t('mapPointNote')}</span>
                              <span>{t('locationApproxNote')}</span>
                            </div>
                            {mapLink ? (
                              <Button
                                asChild
                                variant="link"
                                size="xs"
                                className="h-auto px-0 text-xs"
                              >
                                <a
                                  href={mapLink}
                                  target="_blank"
                                  rel="noopener noreferrer"
                                  title={t('mapAction')}
                                >
                                  {t('mapAction')}
                                  <ExternalLink className="size-3.5" />
                                </a>
                              </Button>
                            ) : null}
                          </div>
                        </div>
                      </div>
                    </CollapseSection>
                  ) : null}
                </div>
              ) : null}
              {!meetingPointAddress && meetingPoint ? (
                <div>
                  <div className="flex items-center gap-2">
                    <p className="text-sm text-foreground">
                      <span className="text-muted-foreground">{t('meetingPointTitle')}:</span>{' '}
                      {meetingPoint}
                    </p>
                    <CopyButton
                      text={meetingPoint}
                      ariaLabel={t('copyAddress')}
                      successMessage={t('copied')}
                      errorMessage={t('copyFailed')}
                    />
                    {hasMap ? (
                      <Button
                        type="button"
                        variant="outline"
                        size="xs"
                        aria-expanded={isLocationMapOpen}
                        onClick={() => setIsLocationMapOpen((prev) => !prev)}
                      >
                        {isLocationMapOpen ? t('hideMap') : t('showMap')}
                      </Button>
                    ) : null}
                  </div>

                  {hasMap ? (
                    <CollapseSection open={isLocationMapOpen}>
                      <div className="pt-2">
                        <div className="overflow-hidden rounded-md border border-border bg-background">
                          <iframe
                            title={t('locationMapTitle')}
                            src={mapUrl}
                            className="h-52 w-full lg:h-75"
                            loading="lazy"
                            referrerPolicy="no-referrer-when-downgrade"
                          />
                          <div className="flex items-center justify-between border-t border-border px-3 py-2 text-xs text-muted-foreground">
                            <div className="flex flex-col">
                              <span>{t('mapPointNote')}</span>
                              <span>{t('locationApproxNote')}</span>
                            </div>
                            {mapLink ? (
                              <Button
                                asChild
                                variant="link"
                                size="xs"
                                className="h-auto px-0 text-xs"
                              >
                                <a
                                  href={mapLink}
                                  target="_blank"
                                  rel="noopener noreferrer"
                                  title={t('mapAction')}
                                >
                                  {t('mapAction')}
                                  <ExternalLink className="size-3.5" />
                                </a>
                              </Button>
                            ) : null}
                          </div>
                        </div>
                      </div>
                    </CollapseSection>
                  ) : null}
                </div>
              ) : null}
              {activityArea && !meetingPlaceIsVenue ? (
                <div className="flex items-center gap-2">
                  <p className="text-sm text-foreground">
                    <span className="text-muted-foreground">{t('activityAreaTitle')}:</span>{' '}
                    {activityArea}
                  </p>
                  <CopyButton
                    text={activityArea}
                    ariaLabel={t('copyAddress')}
                    successMessage={t('copied')}
                    errorMessage={t('copyFailed')}
                  />
                </div>
              ) : null}
              {hasMap && !meetingPointAddress && !meetingPoint ? (
                <div className="overflow-hidden rounded-md border border-border bg-background">
                  <iframe
                    title={t('locationMapTitle')}
                    src={mapUrl}
                    className="h-52 w-full lg:h-75"
                    loading="lazy"
                    referrerPolicy="no-referrer-when-downgrade"
                  />
                  <div className="flex items-center justify-between border-t border-border px-3 py-2 text-xs text-muted-foreground">
                    <div className="flex flex-col">
                      <span>{t('mapPointNote')}</span>
                      <span>{t('locationApproxNote')}</span>
                    </div>
                    {mapLink ? (
                      <Button
                        asChild
                        variant="link"
                        size="xs"
                        className="h-auto px-0 text-xs"
                      >
                        <a
                          href={mapLink}
                          target="_blank"
                          rel="noopener noreferrer"
                          title={t('mapAction')}
                        >
                          {t('mapAction')}
                          <ExternalLink className="size-3.5" />
                        </a>
                      </Button>
                    ) : null}
                  </div>
                </div>
              ) : null}
              {locationDescription && !meetingPlaceIsVenue ? (
                <p>{locationDescription}</p>
              ) : null}
              <InfoNotice icon={<Info className="size-4" />} variant="info">
                {locationNote || t('locationClarifyWithPartner')}
              </InfoNotice>
            </div>
          </section>
        )}

        {includesList.length > 0 && (
          <section className="rounded-lg border border-border bg-card p-5">
            <h2 className="mb-3 text-lg font-semibold">{t('includesTitle')}</h2>
            <ul className="grid gap-2 text-sm text-muted-foreground">
              {includesList.map((entry, index) => (
                <li key={`${entry}-${index}`} className="flex gap-2">
                  <span className="mt-1 h-1.5 w-1.5 rounded-full bg-foreground/60" />
                  <span>{entry}</span>
                </li>
              ))}
            </ul>
          </section>
        )}
        {seasonLabels.length > 0 && (
          <section className="rounded-lg border border-border bg-card p-5">
            <h2 className="mb-3 text-lg font-semibold">{t('availabilityTitle')}</h2>
            <div className="flex flex-wrap gap-2 text-sm text-muted-foreground">
              {seasonLabels.map((label) => (
                <span
                  key={label}
                  className="inline-flex items-center rounded-full border border-border px-3 py-1"
                >
                  {label}
                </span>
              ))}
            </div>
          </section>
        )}

        {languageBadges.length > 0 && (
          <section className="rounded-lg border border-border bg-card p-5">
            <h2 className="mb-3 text-lg font-semibold">{t('languagesTitle')}</h2>
            <div className="flex flex-wrap gap-2">
              {languageBadges.map((language) => (
                <span
                  key={language.code}
                  className="inline-flex items-center rounded-full border border-border px-3 py-1 text-xs text-muted-foreground"
                  title={language.label}
                >
                  {language.Icon ? (
                    <language.Icon className="mr-1 h-3 w-4 rounded-xs" aria-hidden="true" />
                  ) : null}
                  {language.label}
                </span>
              ))}
            </div>
          </section>
        )}

        {/* Контакты партнёра скрываем до активации сертификата */}

        <section className="rounded-lg border border-border bg-card p-5">
          <h2 className="mb-3 text-lg font-semibold">{t('reviewsTitle')}</h2>
          {reviews.length === 0 ? (
            <p className="text-sm text-muted-foreground">{t('reviewsEmpty')}</p>
          ) : (
            <div className="grid gap-4">
              {reviews.map((review) => (
                <div key={review.id} className="rounded-md border border-border p-4">
                  <div className="flex items-center justify-between text-sm">
                    <span className="font-semibold text-foreground">
                      {review.author_name}
                    </span>
                    <span className="text-muted-foreground">{dateFormatter.format(new Date(review.created_at))}</span>
                  </div>
                  <div className="mt-1 text-sm text-muted-foreground">
                    {t('reviewRating', { value: review.rating })}
                  </div>
                  {review.comment && (
                    <p className="mt-2 text-sm text-muted-foreground">{review.comment}</p>
                  )}
                </div>
              ))}
            </div>
          )}
        </section>
      </div>

      {/* Модальное окно подтверждения */}
      {certificate && (
        <ServiceSelectionConfirmModal
          isOpen={isConfirmModalOpen}
          onClose={() => setIsConfirmModalOpen(false)}
          onConfirm={handleConfirmSelection}
          serviceName={title}
          servicePrice={selectedPrice}
          personCountLabel={selectedOption
            ? personCountLabel(
              t,
              selectedOption.person_count,
              selectedOption.person_count_is_upper_bound
            )
            : undefined}
          currentBalance={certificateBalance}
          isLoading={selectMutation.isPending}
          options={item.options ?? []}
          optionGroups={item.option_groups ?? []}
          selectedOptionId={variant.selectedOptionId}
        />
      )}

    </>
  )
}
