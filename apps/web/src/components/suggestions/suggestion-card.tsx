'use client'

import { useTranslations } from 'next-intl'

import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/cards'
import type { SuggestionListItem } from '@/lib/api/gifts-api'
import { pickI18nString } from '@/lib/i18n/pick-i18n'
import {
  suggestionStatusBadgeClassName,
  suggestionStatusLabelKey,
} from '@/components/suggestions/suggestion-status-palette'

const CITY_BADGE_CLASS_NAME = 'border-primary/40 bg-primary text-primary-foreground'

type Props = {
  data: SuggestionListItem
  locale: string
  isVoting: boolean
  onVote: () => void
}

export function SuggestionCard({
  data,
  locale,
  isVoting,
  onVote,
}: Props) {
  const t = useTranslations('suggestions')
  const tCatalog = useTranslations('catalog')

  // Формируем данные
  const title = pickI18nString(data.title_i18n, locale, data.title)
  const shortDescription = pickI18nString(
    data.short_description_i18n,
    locale,
    data.short_description
  )
  const statusLabel = t(`statuses.${suggestionStatusLabelKey(data.status)}`)
  const categoryLabel = data.category
    ? pickI18nString(data.category.title_i18n, locale, data.category.title)
    : ''
  const cityLabel = data.city ? tCatalog(`city.${data.city.slug}`) : ''
  const isPopular = data.interest_level === 'MEDIUM' || data.interest_level === 'HIGH'
  const shouldShowInterestBadge = data.interest_level !== 'NEW'
  const interestLabel = t(`interestLevels.${data.interest_level}`)

  return (
    <Card className="flex h-full flex-col shadow-(--elevation-1)">
      <CardHeader className="space-y-2">
        <div className="flex w-full items-center gap-2 justify-between">
          {cityLabel ? (
            <Badge className={CITY_BADGE_CLASS_NAME} title={cityLabel}>
              {cityLabel}
            </Badge>
          ) : null}
          <Badge className={suggestionStatusBadgeClassName(data.status)}>
            {statusLabel}
          </Badge>
        </div>
        <CardTitle className="text-base">{title}</CardTitle>
        {shortDescription ? (
          <CardDescription>{shortDescription}</CardDescription>
        ) : null}
        <div className="flex flex-wrap gap-2">
          {categoryLabel ? (
            <Badge
              variant="outline"
              title={tCatalog('badgeTitleCategory', { value: categoryLabel })}
            >
              {categoryLabel}
            </Badge>
          ) : null}
        </div>
      </CardHeader>
      <CardContent className="flex flex-1 flex-col gap-3">
        {shouldShowInterestBadge ? (
          <div className="mt-auto flex items-center gap-2 text-sm text-muted-foreground">
            <span>{t('popularityLabel')}:</span>
            <Badge
              variant="secondary"
              className={isPopular ? 'bg-yellow-100 text-yellow-800' : ''}
            >
              {interestLabel}
            </Badge>
          </div>
        ) : null}
        <Button
          onClick={onVote}
          disabled={isVoting}
          size="sm"
          className="mt-auto w-full"
        >
          {isVoting ? t('voteLoading') : t('voteAction')}
        </Button>
      </CardContent>
    </Card>
  )
}
