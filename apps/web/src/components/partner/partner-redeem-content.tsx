'use client'

import {
  useMemo,
  useState,
} from 'react'
import Link from 'next/link'
import { useTranslations } from 'next-intl'

import {
  Alert,
  AlertDescription,
  AlertTitle,
} from '@/components/ui/alert'
import { VariantSnapshotLine } from '@/components/catalog/variant-snapshot-line'
import { AppLink } from '@/components/ui/app-link'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/cards'
import { ApiError } from '@/lib/api/api-error'
import { type PartnerLookupResponse } from '@/lib/api/gifts-api'
import { usePartnerLookup } from '@/lib/api/use-partner'
import { ExperienceThumbnail } from '@/components/ui/experience-thumbnail'
import { pickI18nString } from '@/lib/i18n/pick-i18n'

type Props = {
  locale: string
}

function mapPartnerLookupError(error: unknown): string {
  if (!(error instanceof ApiError)) {
    return 'unknown'
  }

  const payload = (error.payload ?? {}) as {
    error?: {
      code?: string
    }
  }

  return payload.error?.code ?? 'unknown'
}

export function PartnerRedeemContent({ locale }: Props) {
  const t = useTranslations('partner')
  const tCatalog = useTranslations('catalog')
  const [
    redemptionCode,
    setRedemptionCode
  ] = useState('')
  const [
    lookupResult,
    setLookupResult
  ] = useState<PartnerLookupResponse | null>(null)
  const [
    lookupErrorCode,
    setLookupErrorCode
  ] = useState<string | null>(null)
  const [
    lastLookupAt,
    setLastLookupAt
  ] = useState<number>(0)

  const lookupMutation = usePartnerLookup()

  const serviceTitle = useMemo(() => {
    if (!lookupResult) {
      return ''
    }

    return pickI18nString(
      lookupResult.service.title_i18n,
      locale,
      lookupResult.service.title
    )
  }, [
    locale,
    lookupResult
  ])

  const serviceCoverImage = useMemo(() => {
    if (!lookupResult) {
      return ''
    }

    return lookupResult.service.cover_image_url ?? ''
  }, [lookupResult])

  const serviceCoverPositionY = useMemo(
    () => lookupResult?.service.cover_image_position_y ?? null,
    [lookupResult]
  )

  const serviceShortDescription = useMemo(() => {
    if (!lookupResult) {
      return ''
    }

    const service = lookupResult.service as {
      short_description?: string | null
      short_description_i18n?: Record<string, string | null>
    }

    return pickI18nString(
      service.short_description_i18n,
      locale,
      service.short_description || serviceTitle
    )
  }, [
    locale,
    lookupResult,
    serviceTitle
  ])

  const cityLabel = useMemo(() => {
    if (!lookupResult) {
      return ''
    }

    try {
      return tCatalog(`city.${lookupResult.city}`)
    } catch {
      return lookupResult.city
    }
  }, [
    lookupResult,
    tCatalog
  ])

  const canSubmit = redemptionCode.trim().length > 0 && !lookupMutation.isPending

  const handleLookup = async (event?: React.FormEvent<HTMLFormElement>) => {
    event?.preventDefault()

    const now = Date.now()
    if (now - lastLookupAt < 500) {
      return
    }
    setLastLookupAt(now)

    setLookupErrorCode(null)

    try {
      const result = await lookupMutation.mutateAsync(redemptionCode.trim())
      setLookupResult(result)
    } catch (error) {
      setLookupResult(null)
      setLookupErrorCode(mapPartnerLookupError(error))
    }
  }

  return (
    <div className="space-y-6">
      {/* Без CardHeader: заголовок и описание уже выводит Section страницы. */}
      <Card>
        <CardContent className="space-y-4 pt-6">
          {/* Именно <form>: код — единственное поле, поэтому Enter в нём
              отправляет запрос нативно, без обработчика клавиш. */}
          <form className="space-y-4" onSubmit={handleLookup}>
            <div className="space-y-2">
              <label htmlFor="partner-redemption-code" className="text-sm font-medium text-foreground">
                {t('redeemPage.codeLabel')}
              </label>
              <Input
                id="partner-redemption-code"
                value={redemptionCode}
                onChange={(event) => setRedemptionCode(event.target.value.replace(/\s+/gu, ''))}
                placeholder={t('redeemPage.codePlaceholder')}
                autoComplete="off"
              />
            </div>

            <Button
              type="submit"
              disabled={!canSubmit}
              className="w-full sm:w-auto"
            >
              {lookupMutation.isPending ? t('redeemPage.checking') : t('redeemPage.checkAction')}
            </Button>
          </form>

          {lookupErrorCode ? (
            <Alert variant="destructive">
              <AlertTitle>{t('redeemPage.errorTitle')}</AlertTitle>
              <AlertDescription>
                {t(`errors.${lookupErrorCode}`)}
              </AlertDescription>
            </Alert>
          ) : null}
        </CardContent>
      </Card>

      {lookupResult ? (
        <Card>
          <CardHeader>
            <CardTitle>{serviceTitle}</CardTitle>
            <CardDescription>{t('redeemPage.summaryDescription')}</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4 text-sm">
            <div className="flex flex-wrap items-center gap-3">
              <Badge variant="secondary">{t(`status.${lookupResult.status}`)}</Badge>
              <span className="text-muted-foreground">{t('redeemPage.city')}: {cityLabel}</span>
              <span className="text-muted-foreground">{t('redeemPage.price')}: {lookupResult.price_total} ₾</span>
              {/* Формат из снапшота: партнёр должен видеть, какой вариант продан. */}
              <VariantSnapshotLine
                snapshot={lookupResult.variant_snapshot}
                withPersonCount
                className="text-muted-foreground"
              />
            </div>

            <div className="flex flex-wrap items-center gap-3 rounded-md border border-border/70 bg-background/40 p-3">
              <ExperienceThumbnail
                src={serviceCoverImage}
                alt={serviceTitle}
                positionY={serviceCoverPositionY}
                size="sm"
              />

              <div className="min-w-0 flex-1">
                <p className="truncate text-sm font-medium text-foreground">{serviceTitle}</p>
                <p className="mt-0.5 line-clamp-2 text-xs text-muted-foreground">{serviceShortDescription}</p>
              </div>

              <AppLink
                href={`/catalog/${lookupResult.service.slug}`}
                newTab
                variant="brand"
                className="text-sm font-medium"
                title={t('redeemPage.serviceLink')}
              >
                {t('redeemPage.serviceLink')}
              </AppLink>
            </div>

            <Button asChild>
              <Link href={lookupResult.tokenized_url}>
                {t('redeemPage.openBookingPage')}
              </Link>
            </Button>
          </CardContent>
        </Card>
      ) : null}
    </div>
  )
}
