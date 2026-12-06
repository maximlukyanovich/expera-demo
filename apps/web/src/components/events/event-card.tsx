import {
  ShoppingBag, Star
} from 'lucide-react'
import { useTranslations } from 'next-intl'

import {
  cn,
  formatPriceDisplay,
} from '@/lib/utils'
import { formatDuration } from '@/lib/format-duration'
import {
  resolveDuration, resolvePrice, type PriceRange
} from '@/lib/experience-variants'
import { pickI18nString } from '@/lib/i18n/pick-i18n'
import { experienceTitleWithCity } from '@/lib/experience/title-with-city'
import { CroppedImage } from '@/components/ui/cropped-image'
import { Button } from '@/components/ui/button'

// Тип данных впечатления для карточки
type EventCardData = {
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
  categories?: Array<{
    title: string
    title_i18n?: Record<string, unknown>
    slug?: string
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
  data: EventCardData
  locale: string
  /** Активный фильтр цены: минимум считаем среди подходящих комбинаций. */
  priceRange?: PriceRange
  onBuyClick?: (e: React.MouseEvent) => void
  buyButtonLabel?: string
  alwaysShowButton?: boolean
  className?: string
}

export function EventCard({
  data,
  locale,
  priceRange,
  onBuyClick,
  buyButtonLabel,
  alwaysShowButton = false,
  className,
}: Props) {
  const t = useTranslations('catalog')

  // Формируем данные для отображения. Город в заголовке — чтобы одноимённые
  // услуги в разных городах не читались как дубли одной и той же карточки.
  const title = experienceTitleWithCity(
    pickI18nString(data.title_i18n, locale, data.title),
    data.city_locative_i18n,
    locale
  )
  const description = data.short_description
    ? pickI18nString(data.short_description_i18n, locale, data.short_description)
    : undefined

  // Город
  const cityLabel = data.city ? t(`city.${data.city}`) : undefined
  const cityTitle = cityLabel ? t('badgeTitleCity', { value: cityLabel }) : undefined

  // Рейтинг
  const ratingLabel = data.average_rating ? String(data.average_rating) : undefined
  const ratingTitle = ratingLabel ? t('badgeTitleRating', { value: ratingLabel }) : undefined

  // Категории
  const categoryBadges = (data.categories ?? [])
    .map((cat) => {
      const label = pickI18nString(cat.title_i18n, locale, cat.title)
      return {
        label,
        title: t('badgeTitleCategory', { value: label }),
      }
    })
    .filter((badge) => Boolean(badge.label))

  // Цена: минимум по комбинациям, с «от», если их несколько. Одна цифра там,
  // где цен несколько, вводит в заблуждение.
  const price = resolvePrice(data.options, priceRange)
  const priceValue = price ? String(price.value) : (data.promo_price_gel || data.price_gel)
  const priceAmount = priceValue ? `${formatPriceDisplay(priceValue)} ₾` : undefined
  const priceText = priceAmount
    ? (price?.isFrom ? t('priceFromValue', { value: priceAmount }) : priceAmount)
    : undefined
  const priceTitle = priceText ? t('badgeTitlePrice', { value: priceText }) : undefined

  // Продолжительность живёт на комбинациях
  const duration = resolveDuration(data.options)
  const durationLabel = duration
    ? (() => {
      const formatted = formatDuration(duration.value, {
        hoursShort: t('hoursShort'),
        minutesShort: t('minutesShort'),
      })
      return duration.isFrom ? t('durationFrom', { value: formatted }) : formatted
    })()
    : undefined
  const durationTitle = durationLabel
    ? t('badgeTitleDuration', { value: durationLabel })
    : undefined

  // Формируем бейджи для верхнего левого угла (рейтинг + город + продолжительность)
  const topLeftBadges = [
    ratingLabel
      ? {
        iconComponent: Star,
        label: ratingLabel,
        title: ratingTitle,
        isPrimary: true,
      }
      : null,
    cityLabel
      ? {
        label: cityLabel,
        title: cityTitle,
        isPrimary: true,
      }
      : null,
    durationLabel
      ? {
        label: durationLabel,
        title: durationTitle,
        isPrimary: false,
      }
      : null,
  ].filter(Boolean) as Array<{
    label: string
    title?: string
    isPrimary?: boolean
    iconComponent?: React.ComponentType<{ className?: string }>
  }>

  // Формируем бейджи для нижнего левого угла (категории)
  const bottomLeftBadges = categoryBadges

  return (
    <article
      className={cn(
        'group flex h-full flex-col overflow-hidden rounded-lg border border-border bg-card text-card-foreground',
        'shadow-(--elevation-1) transition-all duration-200 ease-out',
        'hover:-translate-y-0.5 hover:shadow-(--elevation-2)',
        'mx-auto w-full max-w-120',
        className
      )}
    >
      <div className="relative aspect-16/10 w-full max-h-75 shrink-0 overflow-hidden">
        <div className="absolute inset-0 transition-transform duration-300 ease-out group-hover:scale-[1.03]" style={{
          transform: 'translateZ(0)',
          backfaceVisibility: 'hidden',
          willChange: 'transform'
        }}>
          <CroppedImage
            src={data.cover_image_url}
            alt={title}
            title={title}
            positionY={data.cover_image_position_y}
            sizes="(max-width: 640px) 100vw, (max-width: 1024px) 50vw, 33vw"
            priority={false}
          />
          <div className="absolute inset-x-0 -bottom-2 top-0 bg-linear-to-t from-black/55 via-black/20 to-transparent" />
        </div>

        {/* Верх слева: город + рейтинг */}
        {topLeftBadges.length > 0 ? (
          <div className="absolute left-3 top-3 flex flex-wrap gap-2">
            {topLeftBadges.map((badge) => {
              const IconComponent = badge.iconComponent

              return (
                <span
                  key={badge.label}
                  className={cn(
                    'inline-flex items-center rounded-sm gap-1',
                    badge.isPrimary
                      ? 'border border-primary/40 bg-primary px-2 py-0.5 text-xs font-semibold text-primary-foreground'
                      : 'border border-white/15 bg-black/35 px-2 py-0.5 text-xs font-medium text-white backdrop-blur'
                  )}
                  title={badge.title}
                >
                  {IconComponent ? <IconComponent className="h-3.5 w-3.5" /> : null}
                  {badge.label}
                </span>
              )
            })}
          </div>
        ) : null}

        {/* Верх справа: пока зарезервировано */}

        {/* Контейнер снизу для бейджей, цены и кнопки */}
        <div className={cn(
          'absolute inset-x-3 bottom-3 flex flex-col',
          // gap только если есть И контент (бейджи/цена) И кнопка
          // (bottomLeftBadges.length > 0 || priceText) && onBuyClick && buyButtonLabel ? 'gap-2' : '' // Сейчас отступ заложен в элемент кнопки
        )}>
          {/* Нижние бейджи и цена */}
          {(bottomLeftBadges.length > 0 || priceText) ? (
            <div className="flex items-end justify-between gap-2 transition-transform duration-200 group-hover:-translate-y-1">
              <div className="flex max-w-[70%] flex-wrap gap-2">
                {bottomLeftBadges.map((badge) => (
                  <span
                    key={badge.label}
                    className={cn(
                      'inline rounded-sm border border-white/15 max-w-full truncate',
                      'bg-black/35 px-2 py-0.5 text-xs font-medium text-white backdrop-blur'
                    )}
                    title={badge.title}
                  >
                    {badge.label}
                  </span>
                ))}
              </div>

              {priceText ? (
                <span
                  className={cn(
                    'inline-flex items-center rounded-sm border border-white/15 flex-nowrap shrink-0',
                    'bg-black/40 px-3 py-1.5 text-sm font-semibold text-white backdrop-blur'
                  )}
                  title={priceTitle}
                >
                  {priceText}
                </span>
              ) : null}
            </div>
          ) : null}

          {onBuyClick && buyButtonLabel ? (
            <div className={cn(
              'overflow-hidden transition-all duration-200',
              alwaysShowButton
                ? 'max-h-22 opacity-100'
                : 'max-h-0 opacity-0 md:group-hover:max-h-22 md:group-hover:opacity-100 max-md:max-h-22 max-md:opacity-100'
            )}>
              <Button
                onClick={onBuyClick}
                title={buyButtonLabel}
                data-testid="buy-gift"
                className="mt-2 w-full gap-2 border-white/20 bg-brand/90 text-white backdrop-blur-sm hover:bg-brand"
                size="sm"
              >
                <ShoppingBag className="h-4 w-4" />
                {buyButtonLabel}
              </Button>
            </div>
          ) : null}
        </div>
      </div>

      <div className="flex flex-1 flex-col gap-1.5 p-4">
        <h3 className="line-clamp-2 text-base font-semibold leading-snug tracking-tight">
          {title}
        </h3>
        {description ? (
          <p className="line-clamp-2 text-sm leading-6 text-muted-foreground">
            {description}
          </p>
        ) : null}
      </div>
    </article>
  )
}
