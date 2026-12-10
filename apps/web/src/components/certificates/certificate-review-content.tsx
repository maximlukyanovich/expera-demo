'use client'

import {
  useMemo,
  useState,
} from 'react'
import Link from 'next/link'
import { useTranslations } from 'next-intl'
import { toast } from 'sonner'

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
import { Button } from '@/components/ui/button'
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from '@/components/ui/cards'
import { Breadcrumbs } from '@/components/ui/breadcrumbs'
import { useBreadcrumbItems } from '@/components/ui/use-breadcrumb-items'
import { FilterButton } from '@/components/ui/filter-button'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { VariantSnapshotLine } from '@/components/catalog/variant-snapshot-line'
import { pickI18nString } from '@/lib/i18n/pick-i18n'
import { AppLink } from '@/components/ui/app-link'
import { CroppedImage } from '@/components/ui/cropped-image'
import { useCertificate } from '@/lib/api/use-certificates'
import { InfoNotice } from '@/components/ui/info-notice'
import { useSubmitReview } from '@/lib/api/use-reviews'
import { useFormatDate } from '@/lib/hooks/use-format-date'
import { RequiredAsterisk } from '@/components/ui/required-asterisk'
import { Input } from '@/components/ui/input'
import { Textarea } from '@/components/ui/textarea'

type Props = {
  locale: string
  publicId: string
}

type SubmitState = {
  activationId: string
  authorName: string
  reviewerEmail: string
  rating: string
  comment: string
}

const DEFAULT_SUBMIT_STATE: SubmitState = {
  activationId: '',
  authorName: '',
  reviewerEmail: '',
  rating: '',
  comment: '',
}

export function CertificateReviewContent({
  locale,
  publicId,
}: Props) {
  const t = useTranslations('reviewForm')
  const tCertificate = useTranslations('certificate')
  const breadcrumbs = useBreadcrumbItems()

  const certificateQuery = useCertificate(publicId)
  const submitMutation = useSubmitReview(publicId)

  const [
    submitState,
    setSubmitState,
  ] = useState<SubmitState>(DEFAULT_SUBMIT_STATE)
  const [
    submitErrors,
    setSubmitErrors,
  ] = useState<Record<string, string>>({})
  const [
    isConfirmOpen,
    setIsConfirmOpen,
  ] = useState(false)
  const [
    isSuccess,
    setIsSuccess,
  ] = useState(false)
  // Демо-стенд отзыв не сохраняет — вместо «появится после модерации» говорим об этом.
  const [
    isDemoNotPersisted,
    setIsDemoNotPersisted,
  ] = useState(false)

  const certificateUrl = useMemo(() => `/${locale}/certificates/${publicId}`, [
    locale,
    publicId,
  ])

  // Тот же формат, что на странице сертификата: «9 декабря 2026».
  const formatLocalized = useFormatDate(locale)
  const formatActivationDate = (dateValue?: string | null) => (
    dateValue ? formatLocalized(dateValue, 'd MMMM yyyy') : ''
  )

  const redeemedActivations = useMemo(() => {
    return (certificateQuery.data?.activations ?? []).filter((activation) => activation.status === 'redeemed')
  }, [certificateQuery.data?.activations])

  const reviewAvailableActivations = useMemo(() => {
    return redeemedActivations.filter((activation) => activation.is_review_available)
  }, [redeemedActivations])

  // Одна оказанная услуга (ваучер) — показываем инфо-блок вместо выбора и
  // подставляем её id. Несколько (multi-activation) — оставляем селект.
  const singleActivation = redeemedActivations.length === 1 ? redeemedActivations[0] : null
  const resolvedActivationId = singleActivation ? singleActivation.id : submitState.activationId

  const handleSubmitChange = (field: keyof SubmitState, value: string) => {
    setSubmitState((prev) => ({
      ...prev,
      [field]: value,
    }))
  }

  const validateSubmit = () => {
    const nextErrors: Record<string, string> = {}

    if (!submitState.authorName.trim()) {
      nextErrors.authorName = t('errors.required')
    }

    if (!resolvedActivationId) {
      nextErrors.activationId = t('errors.serviceRequired')
    }

    const ratingValue = Number.parseInt(submitState.rating, 10)
    if (Number.isNaN(ratingValue) || ratingValue < 1 || ratingValue > 5) {
      nextErrors.rating = t('errors.ratingRequired')
    }

    setSubmitErrors(nextErrors)
    return Object.keys(nextErrors).length === 0
  }

  const handleSubmit = (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault()

    if (!validateSubmit()) {
      return
    }

    setIsConfirmOpen(true)
  }

  const handleConfirmSubmit = async () => {
    const ratingValue = Number.parseInt(submitState.rating, 10)

    try {
      const result = await submitMutation.mutateAsync({
        certificate_public_id: publicId,
        activation_id: resolvedActivationId,
        author_name: submitState.authorName.trim(),
        reviewer_email: submitState.reviewerEmail.trim() || undefined,
        rating: ratingValue,
        comment: submitState.comment.trim() || undefined,
      })

      setIsConfirmOpen(false)
      setIsSuccess(true)
      setIsDemoNotPersisted(Boolean(result.demo_not_persisted))
      setSubmitState(DEFAULT_SUBMIT_STATE)
      setSubmitErrors({})

      toast.success(t('successTitle'), {
        description: result.demo_not_persisted ? undefined : t('successDescription'),
      })
    } catch (error) {
      setIsConfirmOpen(false)
      const message = error instanceof Error ? error.message : t('errorDescription')
      toast.error(t('errorTitle'), {
        description: message,
      })
    }
  }

  return (
    <div className="space-y-6">
      <Breadcrumbs
        items={[
          breadcrumbs.home(locale),
          {
            label: breadcrumbs.certificate().label,
            href: certificateUrl,
          },
          {
            label: t('title'),
          },
        ]}
      />

      <Card>
        <CardHeader>
          <CardTitle>{t('title')}</CardTitle>
          <p className="text-sm text-muted-foreground">{t('description')}</p>
          {redeemedActivations.length === 0 ? (
            <p className="text-sm text-muted-foreground">{t('noDeliveredServices')}</p>
          ) : null}
          {redeemedActivations.length > 0 && reviewAvailableActivations.length === 0 ? (
            <p className="text-sm text-muted-foreground">{t('noAvailableServices')}</p>
          ) : null}
        </CardHeader>
        <CardContent>
          {isSuccess ? (
            <div className="space-y-4">
              {isDemoNotPersisted ? (
                <InfoNotice variant="warning">{t('demoNotSavedHint')}</InfoNotice>
              ) : (
                <p className="text-sm text-muted-foreground">{t('pendingHint')}</p>
              )}
              <Button asChild variant="outline">
                <Link href={certificateUrl} title={tCertificate('title')}>
                  {t('backToCertificate')}
                </Link>
              </Button>
            </div>
          ) : (
            <form onSubmit={handleSubmit} className="space-y-4">
              {singleActivation ? (
                <div className="space-y-2 text-sm font-medium text-foreground">
                  <p>{t('serviceHeading')}</p>
                  <div className="flex items-start gap-3 rounded-[var(--radius-md)] border border-border bg-muted/30 p-3 font-normal">
                    {singleActivation.experience.cover_image_url ? (
                      <div className="relative h-[64px] w-[86px] shrink-0 overflow-hidden rounded-[var(--radius-sm)]">
                        <CroppedImage
                          src={singleActivation.experience.cover_image_url}
                          alt={pickI18nString(
                            singleActivation.experience.title_i18n,
                            locale,
                            singleActivation.experience.title
                          )}
                          positionY={singleActivation.experience.cover_image_position_y}
                          sizes="86px"
                          fallbackSrc={null}
                        />
                      </div>
                    ) : null}
                    <div className="flex flex-1 flex-col gap-2 sm:flex-row sm:items-start sm:justify-between">
                      <div className="space-y-0.5">
                        <p className="font-medium text-foreground">
                          {pickI18nString(
                            singleActivation.experience.title_i18n,
                            locale,
                            singleActivation.experience.title
                          )}
                        </p>
                        <VariantSnapshotLine
                          snapshot={singleActivation.variant_snapshot}
                          withPersonCount
                          className="text-sm text-muted-foreground"
                        />
                        {singleActivation.redeemed_at ? (
                          <p className="text-xs text-muted-foreground">
                            {t('serviceDeliveredAt', { date: formatActivationDate(singleActivation.redeemed_at) })}
                          </p>
                        ) : null}
                      </div>
                      <AppLink
                        href={`/catalog/${singleActivation.experience.slug}`}
                        newTab
                        variant="brand"
                        className="shrink-0 text-sm font-medium"
                        title={tCertificate('servicePage')}
                      >
                        {tCertificate('servicePage')}
                      </AppLink>
                    </div>
                  </div>
                </div>
              ) : (
                <label className="space-y-2 text-sm font-medium text-foreground block">
                  <p>{t('serviceLabel')}<RequiredAsterisk /></p>
                  <Select
                    value={submitState.activationId}
                    onValueChange={(value) => handleSubmitChange('activationId', value)}
                    disabled={redeemedActivations.length === 0}
                  >
                    <SelectTrigger className="w-full" aria-invalid={Boolean(submitErrors.activationId)}>
                      <SelectValue placeholder={t('servicePlaceholder')} />
                    </SelectTrigger>
                    <SelectContent>
                      {redeemedActivations.map((activation) => (
                        <SelectItem
                          key={activation.id}
                          value={activation.id}
                          disabled={!activation.is_review_available}
                        >
                          {pickI18nString(
                            activation.experience.title_i18n,
                            locale,
                            activation.experience.title
                          )}
                          {activation.redeemed_at ? ` — ${t('serviceDeliveredAt', { date: formatActivationDate(activation.redeemed_at) })}` : ''}
                          {!activation.is_review_available
                            ? ` — ${t('serviceAlreadyReviewed')}`
                            : ''}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                  {submitErrors.activationId ? (
                    <span className="text-xs text-destructive">{submitErrors.activationId}</span>
                  ) : null}
                </label>
              )}

              <label className="space-y-2 text-sm font-medium text-foreground block">
                <p>{t('authorLabel')}<RequiredAsterisk /></p>
                <Input
                  type="text"
                  name="authorName"
                  value={submitState.authorName}
                  onChange={(event) => handleSubmitChange('authorName', event.target.value)}
                  aria-invalid={Boolean(submitErrors.authorName)}
                  placeholder={t('authorPlaceholder')}
                />
                {submitErrors.authorName ? (
                  <span className="text-xs text-destructive">{submitErrors.authorName}</span>
                ) : null}
              </label>

              <label className="space-y-2 text-sm font-medium text-foreground block">
                <p>{t('emailLabel')}</p>
                <Input
                  type="email"
                  name="reviewerEmail"
                  value={submitState.reviewerEmail}
                  onChange={(event) => handleSubmitChange('reviewerEmail', event.target.value)}
                  placeholder={t('emailPlaceholder')}
                />
              </label>

              <div className="space-y-2 text-sm font-medium text-foreground block">
                <p>{t('ratingLabel')}<RequiredAsterisk /></p>
                <div
                  role="radiogroup"
                  aria-label={t('ratingLabel')}
                  className="flex flex-wrap gap-2"
                >
                  {[
                    1,
                    2,
                    3,
                    4,
                    5,
                  ].map((value) => {
                    const stringValue = String(value)

                    return (
                      <FilterButton
                        key={value}
                        onClick={() => handleSubmitChange('rating', stringValue)}
                        isActive={submitState.rating === stringValue}
                        ariaLabel={`${t('ratingLabel')}: ${stringValue}`}
                      >
                        {stringValue}
                      </FilterButton>
                    )
                  })}
                </div>
                {submitErrors.rating ? (
                  <span className="text-xs text-destructive">{submitErrors.rating}</span>
                ) : null}
              </div>

              <label className="space-y-2 text-sm font-medium text-foreground block">
                <p>{t('commentLabel')}</p>
                <Textarea
                  name="comment"
                  value={submitState.comment}
                  onChange={(event) => handleSubmitChange('comment', event.target.value)}
                  placeholder={t('commentPlaceholder')}
                />
              </label>

              <div className="flex flex-wrap gap-3">
                <Button
                  type="submit"
                  className="bg-brand text-brand-foreground hover:bg-brand/90"
                  disabled={submitMutation.isPending || reviewAvailableActivations.length === 0}
                >
                  {submitMutation.isPending ? t('submitting') : t('submit')}
                </Button>
                <Button asChild variant="outline" type="button" disabled={submitMutation.isPending}>
                  <Link href={certificateUrl} title={t('cancel')}>
                    {t('cancel')}
                  </Link>
                </Button>
              </div>
            </form>
          )}
        </CardContent>
      </Card>

      <AlertDialog open={isConfirmOpen} onOpenChange={setIsConfirmOpen}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>{t('confirmTitle')}</AlertDialogTitle>
            <AlertDialogDescription>{t('confirmDescription')}</AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel disabled={submitMutation.isPending}>{t('confirmCancel')}</AlertDialogCancel>
            <AlertDialogAction
              disabled={submitMutation.isPending}
              onClick={handleConfirmSubmit}
            >
              {submitMutation.isPending ? t('submitting') : t('confirmAction')}
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  )
}
