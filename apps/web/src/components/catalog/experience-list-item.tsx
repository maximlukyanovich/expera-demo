import {
  ShoppingBag, Star
} from 'lucide-react'
import { useTranslations } from 'next-intl'
import {
  GB,
  GE,
  RU,
} from 'country-flag-icons/react/3x2'
import type { ComponentType } from 'react'

import {
  cn,
  formatPriceDisplay,
} from '@/lib/utils'
import { pickI18nString } from '@/lib/i18n/pick-i18n'
import { experienceTitleWithCity } from '@/lib/experience/title-with-city'
import { formatDuration } from '@/lib/format-duration'
import {
  resolveDuration, resolvePrice, type PriceRange
} from '@/lib/experience-variants'
import { CroppedImage } from '@/components/ui/cropped-image'
import {
  personCountLabel, resolveUpperBound
} from '@/lib/experience/person-count'
import { Button } from '@/components/ui/button'

// Тип данных впечатления для list view
type ExperienceListItemData = {
  title: string
  title_i18n?: Record<string, unknown>
  short_description?: string
  short_description_i18n?: Record<string, unknown>
  cover_image_url?: string
  cover_image_position_y?: number | null
  city?: string
  city_locative_i18n?: Record<string, unknown>
  price_gel?: string | null
  promo_price_gel?: string | null
  average_rating?: number | string
  active_seasons?: string[]
  is_year_round?: boolean
  languages?: unknown
  categories?: Array<{
    title: string
    title_i18n?: Record<string, unknown>
    icon?: string
  }>
  tags?: Array<{
    title_ru: string
    title_i18n?: Record<string, unknown>
    icon?: string
  }>
  options?: Array<{
    person_count?: number | null
    person_count_is_upper_bound?: boolean | null
    id?: number | string
    duration_minutes?: number | null
    price_gel?: string
    promo_price_gel?: string | null
    is_available?: boolean
  }>
}

type Props = {
  data: ExperienceListItemData
  locale: string
  /** Активный фильтр цены: минимум считаем среди подходящих комбинаций. */
  priceRange?: PriceRange
  onBuyClick?: (e: React.MouseEvent) => void
  buyButtonLabel?: string
  personCountSelector?: React.ReactNode
  className?: string
}

export function ExperienceListItem({
  data,
  locale,
  priceRange,
  onBuyClick,
  buyButtonLabel,
  personCountSelector,
  className,
}: Props) {
  const t = useTranslations('catalog')
  const tExperience = useTranslations('experience')

  // Формируем данные. Город в заголовке — чтобы одноимённые услуги в разных
  // городах не читались как дубли одной и той же карточки.
  const title = experienceTitleWithCity(
    pickI18nString(data.title_i18n, locale, data.title),
    data.city_locative_i18n,
    locale
  )
  const description = data.short_description
    ? pickI18nString(data.short_description_i18n, locale, data.short_description)
    : undefined

  // Бейджи
  const cityLabel = data.city ? t(`city.${data.city}`) : undefined
  const ratingLabel = data.average_rating ? String(data.average_rating) : undefined
  const seasonLabel = data.is_year_round
    ? t('availabilityYearRound')
    : (data.active_seasons ?? [])
      .map((season) => t(`season.${season}`))
      .join(', ')
  const seasonTitle = seasonLabel ? t('badgeTitleSeason', { value: seasonLabel }) : undefined
  // Продолжительность живёт на комбинациях; «от», когда их несколько.
  const duration = resolveDuration(data.options)
  const durationLabel = duration
    ? (() => {
      const formatted = formatDuration(duration.value, {
        hoursShort: t('hoursShort'),
        minutesShort: t('minutesShort')
      })
      return duration.isFrom ? t('durationFrom', { value: formatted }) : formatted
    })()
    : undefined
  const languageMap: Record<string, { label: string; Icon: ComponentType<{ className?: string }> }> = {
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
  const languageCodes = Array.isArray(data.languages)
    ? data.languages.filter((lang): lang is string => typeof lang === 'string')
    : []

  const languageItems = languageCodes
    .map((lang) => languageMap[lang])
    .filter(Boolean)
  const personCountBadge = data.options && data.options.length > 0
    ? (() => {
      const counts = data.options
        .map((opt) => opt.person_count)
        .filter((count): count is number => typeof count === 'number')
        .sort((a, b) => a - b)

      // Ни одной комбинации с числом — размер группы обсуждается, диапазон был бы обманом.
      if (counts.length === 0) {
        return tExperience('peopleLabelAny')
      }

      const min = counts[0]
      const max = counts[counts.length - 1]
      if (min !== max) {
        return tExperience('peopleLabel', { value: `${min}-${max}` })
      }

      return personCountLabel(tExperience, min, resolveUpperBound(data.options, String(min)))
    })()
    : undefined

  const badges = [
    ratingLabel
      ? {
        iconComponent: Star,
        label: ratingLabel,
        title: t('badgeTitleRating', { value: ratingLabel }),
        isPrimary: true,
      }
      : null,
    cityLabel
      ? {
        label: cityLabel,
        title: t('badgeTitleCity', { value: cityLabel }),
        isPrimary: true,
      }
      : null,
    durationLabel
      ? {
        label: durationLabel,
        title: t('badgeTitleDuration', { value: durationLabel }),
        isPrimary: false,
      }
      : null,
    seasonLabel
      ? {
        label: seasonLabel,
        title: seasonTitle ?? seasonLabel,
        isPrimary: false,
      }
      : null,
    personCountBadge
      ? {
        label: personCountBadge,
        title: t('badgeTitlePeople', { value: personCountBadge }),
        isPrimary: false,
      }
      : null,
  ].filter(Boolean) as Array<{
    label: string
    title?: string
    isPrimary?: boolean
    iconComponent?: React.ComponentType<{ className?: string }>
  }>

  // Категории для details
  const categoryLabels = (data.categories ?? [])
    .map((cat) => {
      const categoryTitle = pickI18nString(cat.title_i18n, locale, cat.title)
      return cat.icon ? `${cat.icon} ${categoryTitle}` : categoryTitle
    })
    .filter(Boolean)
  const categoriesText = categoryLabels.join(', ')
  const tagLabels = (data.tags ?? [])
    .map((tag) => {
      const tagTitle = pickI18nString(tag.title_i18n, locale, tag.title_ru)
      return tag.icon ? `${tag.icon} ${tagTitle}` : tagTitle
    })
    .filter(Boolean)
  const tagsText = tagLabels.join(', ')

  const details: Array<{ label: string; value: string }> = []

  if (categoriesText) {
    details.push({
      label: t('categoriesLabel'),
      value: categoriesText,
    })
  }

  if (tagsText) {
    details.push({
      label: t('tagsLabel'),
      value: tagsText,
    })
  }

  // Цена
  const price = resolvePrice(data.options, priceRange)
  const priceValue = price ? String(price.value) : (data.promo_price_gel || data.price_gel)
  const priceAmount = priceValue ? `${formatPriceDisplay(priceValue)} ₾` : undefined
  const priceText = priceAmount
    ? (price?.isFrom ? t('priceFromValue', { value: priceAmount }) : priceAmount)
    : undefined
  const priceTitle = priceText ? t('badgeTitlePrice', { value: priceText }) : undefined
  return (
    <article
      className={cn(
        'group flex flex-col gap-4 overflow-hidden rounded-lg border border-border bg-card text-card-foreground',
        'shadow-(--elevation-1) transition-all duration-200 ease-out',
        'hover:-translate-y-0.5 hover:shadow-(--elevation-2)',
        'md:flex-row',
        className
      )}
    >
      <div className="relative aspect-16/10 w-full shrink-0 overflow-hidden md:aspect-4/3 md:w-56">
        <CroppedImage
          src={data.cover_image_url}
          alt={title}
          title={title}
          positionY={data.cover_image_position_y}
          className="transition-transform duration-300 ease-out group-hover:scale-[1.02]"
          sizes="(max-width: 768px) 100vw, 220px"
        />
      </div>
      <div className="flex flex-1 flex-col gap-3 p-4">
        {badges.length > 0 || languageItems.length > 0 ? (
          <div className="flex flex-wrap items-center gap-2">
            {badges.map((badge) => {
              const IconComponent = badge.iconComponent

              return (
                <span
                  key={`${badge.label}-${badge.title}`}
                  className={cn(
                    'inline-flex items-center rounded-sm px-2 py-0.5 text-xs gap-1',
                    badge.isPrimary
                      ? 'border border-primary/40 bg-primary font-semibold text-primary-foreground'
                      : 'border border-border bg-background text-muted-foreground'
                  )}
                  title={badge.title}
                >
                  {IconComponent ? <IconComponent className="h-3.5 w-3.5" /> : null}
                  {badge.label}
                </span>
              )
            })}
            {languageItems.map((language, index) => {
              const FlagIcon = language.Icon

              return (
                <span
                  key={`${language.label}-${index}`}
                  className="inline-flex items-center"
                  title={language.label}
                  aria-label={language.label}
                >
                  <FlagIcon className="h-3 w-4 rounded-xs" aria-hidden="true" />
                </span>
              )
            })}
          </div>
        ) : null}
        <div className="space-y-2">
          <h3 className="text-base font-semibold leading-snug tracking-tight md:text-lg">
            {title}
          </h3>
          {description ? (
            <p className="text-sm leading-6 text-muted-foreground">
              {description}
            </p>
          ) : null}
        </div>
        {details.length > 0 ? (
          <dl className="grid gap-1 text-xs text-muted-foreground">
            {details.map((item) => (
              <div key={item.label} className="flex flex-wrap gap-1">
                <dt className="font-medium text-foreground/80">{item.label}:</dt>
                <dd>{item.value}</dd>
              </div>
            ))}
          </dl>
        ) : null}
        {personCountSelector && (
          <div className="mt-auto">
            {personCountSelector}
          </div>
        )}
      </div>
      {(priceText || (onBuyClick && buyButtonLabel)) ? (
        <div className="flex shrink-0 flex-col items-end justify-between gap-3 p-4 md:w-50">
          {priceText ? (
            <div
              className="text-right text-lg font-semibold text-foreground"
              title={priceTitle}
            >
              {priceText}
            </div>
          ) : null}
          {onBuyClick && buyButtonLabel ? (
            <Button
              onClick={onBuyClick}
              title={buyButtonLabel}
              data-testid="buy-gift"
              className="min-w-40 gap-2"
              size="sm"
            >
              <ShoppingBag className="h-4 w-4" />
              <span className="hidden sm:inline">{buyButtonLabel}</span>
            </Button>
          ) : null}
        </div>
      ) : null}
    </article>
  )
}
