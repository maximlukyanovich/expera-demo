'use client'

import {
  useEffect,
  useMemo,
  useState,
} from 'react'
import { format } from 'date-fns'
import {
  enUS,
  ka,
  ru,
} from 'date-fns/locale'
import { useTranslations } from 'next-intl'

import {
  Alert,
  AlertDescription,
  AlertTitle,
} from '@/components/ui/alert'
import { AppLink } from '@/components/ui/app-link'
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
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/cards'
import { DateTimePicker } from '@/components/ui/date-time-picker'
import { Textarea } from '@/components/ui/textarea'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { RequiredAsterisk } from '@/components/ui/required-asterisk'
import { ApiError } from '@/lib/api/api-error'
import {
  type PartnerActionName,
  type PartnerActivationResponse,
  type PartnerNoShowReason,
} from '@/lib/api/gifts-api'
import {
  usePartnerActivation,
  usePartnerConfirmBooking,
  usePartnerDeclineBooking,
  usePartnerNoShow,
  usePartnerNoShowReasons,
  usePartnerRedeem,
  usePartnerRescheduleBooking,
} from '@/lib/api/use-partner'
import { VariantSnapshotLine } from '@/components/catalog/variant-snapshot-line'
import { ExperienceThumbnail } from '@/components/ui/experience-thumbnail'
import { pickI18nString } from '@/lib/i18n/pick-i18n'
import { useFormValidationUX } from '@/lib/forms/use-form-validation-ux'

type Props = {
  locale: string
  activationId: string
  token: string
}

function resolveDateLocale(locale: string) {
  if (locale === 'en') {
    return enUS
  }
  if (locale === 'ka') {
    return ka
  }
  return ru
}

function getErrorCode(error: unknown): string {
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

function findLastActionAt(activation: PartnerActivationResponse): string | null {
  return (
    activation.no_show_at
    ?? activation.redeemed_at
    ?? activation.booking_declined_at
    ?? activation.booking_confirmed_at
    ?? null
  )
}

export function PartnerActivationContent({
  locale,
  activationId,
  token,
}: Props) {
  const t = useTranslations('partner')
  const tCatalog = useTranslations('catalog')
  const dateLocale = resolveDateLocale(locale)

  const activationQuery = usePartnerActivation(activationId, token, {
    enabled: token.length > 0,
  })
  const noShowReasonsQuery = usePartnerNoShowReasons({
    enabled: token.length > 0,
  })

  const confirmBookingMutation = usePartnerConfirmBooking(activationId, token)
  const rescheduleBookingMutation = usePartnerRescheduleBooking(activationId, token)
  const declineBookingMutation = usePartnerDeclineBooking(activationId, token)
  const redeemMutation = usePartnerRedeem(activationId, token)
  const noShowMutation = usePartnerNoShow(activationId, token)

  const [
    actionErrorCode,
    setActionErrorCode
  ] = useState<string | null>(null)
  const [
    confirmAction,
    setConfirmAction
  ] = useState<'confirm_booking' | 'redeem' | 'reschedule_booking' | null>(null)
  const [
    bookingDate,
    setBookingDate,
  ] = useState<Date | null>(null)

  const [
    confirmBookingErrors,
    setConfirmBookingErrors,
  ] = useState<Record<string, string>>({})

  const {
    focusFirstInvalidField, registerErrorNode, scrollToVisibleError
  } = useFormValidationUX()

  // Ошибка действия приходит с сервера и рендерится внизу карточки — сама по
  // себе она может остаться за пределами экрана, поэтому подводим к ней.
  useEffect(() => {
    if (!actionErrorCode) {
      return
    }
    scrollToVisibleError()
  }, [
    actionErrorCode,
    scrollToVisibleError,
  ])
  const [
    declineModalOpen,
    setDeclineModalOpen
  ] = useState(false)
  const [
    declineReason,
    setDeclineReason
  ] = useState('')
  const [
    noShowModalOpen,
    setNoShowModalOpen
  ] = useState(false)
  const [
    noShowReasonId,
    setNoShowReasonId
  ] = useState<string>('')
  const [
    noShowComment,
    setNoShowComment
  ] = useState('')

  const activation = activationQuery.data
  const reasons = noShowReasonsQuery.data ?? []

  const serviceTitle = useMemo(() => {
    if (!activation) {
      return ''
    }

    return pickI18nString(
      activation.service.title_i18n,
      locale,
      activation.service.title
    )
  }, [
    activation,
    locale
  ])

  const serviceCoverImage = useMemo(() => {
    if (!activation) {
      return ''
    }

    return activation.service.cover_image_url ?? ''
  }, [activation])

  const serviceCoverPositionY = useMemo(
    () => activation?.service.cover_image_position_y ?? null,
    [activation]
  )

  const serviceShortDescription = useMemo(() => {
    if (!activation) {
      return ''
    }

    const service = activation.service as {
      short_description?: string | null
      short_description_i18n?: Record<string, string | null>
    }

    return pickI18nString(
      service.short_description_i18n,
      locale,
      service.short_description || serviceTitle
    )
  }, [
    activation,
    locale,
    serviceTitle
  ])

  const cityLabel = useMemo(() => {
    if (!activation) {
      return ''
    }

    try {
      return tCatalog(`city.${activation.city}`)
    } catch {
      return activation.city
    }
  }, [
    activation,
    tCatalog
  ])

  const lastActionAt = activation ? findLastActionAt(activation) : null
  const allowedActions = activation?.allowed_actions ?? []
  const hasAction = (actionName: PartnerActionName) => allowedActions.includes(actionName)

  const isAnyMutationPending =
    confirmBookingMutation.isPending
    || rescheduleBookingMutation.isPending
    || declineBookingMutation.isPending
    || redeemMutation.isPending
    || noShowMutation.isPending

  const formatDateValue = (dateValue?: string | null) => {
    if (!dateValue) {
      return t('activationPage.notAvailable')
    }

    return format(new Date(dateValue), 'd MMMM yyyy, HH:mm', { locale: dateLocale })
  }

  const runConfirmAction = async () => {
    setActionErrorCode(null)

    try {
      if (confirmAction === 'confirm_booking') {
        const iso = bookingDate ? bookingDate.toISOString() : null
        await confirmBookingMutation.mutateAsync(iso)
      }
      if (confirmAction === 'reschedule_booking') {
        await rescheduleBookingMutation.mutateAsync(bookingDate!.toISOString())
      }
      if (confirmAction === 'redeem') {
        await redeemMutation.mutateAsync()
      }
      setConfirmAction(null)
      setBookingDate(null)
    } catch (error) {
      setActionErrorCode(getErrorCode(error))
    }
  }

  const handleConfirmActionClick = (event: React.MouseEvent) => {
    if ((confirmAction === 'confirm_booking' || confirmAction === 'reschedule_booking') && !bookingDate) {
      event.preventDefault()

      const nextErrors = {
        bookingDate: t('activationPage.bookingDateRequired'),
      }
      setConfirmBookingErrors(nextErrors)
      focusFirstInvalidField(nextErrors, {
        fieldOrder: ['bookingDate'],
        fieldIdByName: {
          bookingDate: 'partner-booking-date',
        },
      })
      return
    }

    setConfirmBookingErrors({})
    void runConfirmAction()
  }

  const runDecline = async () => {
    setActionErrorCode(null)

    try {
      await declineBookingMutation.mutateAsync(declineReason)
      setDeclineModalOpen(false)
      setDeclineReason('')
    } catch (error) {
      setActionErrorCode(getErrorCode(error))
    }
  }

  const runNoShow = async () => {
    if (!noShowReasonId) {
      setActionErrorCode('reason_required')
      return
    }

    setActionErrorCode(null)

    try {
      await noShowMutation.mutateAsync({
        reasonId: Number(noShowReasonId),
        comment: noShowComment,
      })
      setNoShowModalOpen(false)
      setNoShowReasonId('')
      setNoShowComment('')
    } catch (error) {
      setActionErrorCode(getErrorCode(error))
    }
  }

  const selectedReason: PartnerNoShowReason | undefined = reasons.find(
    (reason) => String(reason.id) === noShowReasonId
  )
  const requiresComment = Boolean(selectedReason && (selectedReason.requires_comment || selectedReason.code === 'other'))

  if (!token) {
    return (
      <Alert variant="destructive">
        <AlertTitle>{t('activationPage.invalidTokenTitle')}</AlertTitle>
        <AlertDescription>{t('activationPage.invalidTokenDescription')}</AlertDescription>
      </Alert>
    )
  }

  if (activationQuery.isLoading && !activation) {
    return (
      <div className="space-y-4">
        <div className="h-28 animate-pulse rounded-lg bg-muted" />
        <div className="h-36 animate-pulse rounded-lg bg-muted" />
      </div>
    )
  }

  if (activationQuery.isError || !activation) {
    return (
      <Alert variant="destructive">
        <AlertTitle>{t('activationPage.loadErrorTitle')}</AlertTitle>
        <AlertDescription>{t('activationPage.loadErrorDescription')}</AlertDescription>
      </Alert>
    )
  }

  return (
    <div className="space-y-6">
      <Card>
        <CardHeader>
          <CardTitle>{serviceTitle}</CardTitle>
          <CardDescription>{t('activationPage.summaryDescription')}</CardDescription>
        </CardHeader>
        <CardContent className="space-y-4 text-sm">
          <div className="flex flex-wrap items-center gap-3">
            <Badge variant="secondary">{t(`status.${activation.status}`)}</Badge>
            <span className="text-muted-foreground">{t('activationPage.city')}: {cityLabel}</span>
            <span className="text-muted-foreground">{t('activationPage.price')}: {activation.price_total} ₾</span>
            {/* Из снапшота активации, а не из живой опции: партнёр обязан оказать
                проданное, даже если сам переименовал формат после продажи. */}
            <VariantSnapshotLine
              snapshot={activation.variant_snapshot}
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
              href={`/catalog/${activation.service.slug}`}
              newTab
              variant="brand"
              className="text-sm font-medium"
              title={t('activationPage.serviceLink')}
            >
              {t('activationPage.serviceLink')}
            </AppLink>
          </div>

          <div className="space-y-1 text-muted-foreground">
            <p>{t('activationPage.activatedAt')}: {formatDateValue(activation.activated_at)} ({t('activationPage.softOverdue', { days: activation.soft.overdue_days })})</p>
            {activation.booking_date ? (
              <p className="font-medium text-foreground">{t('activationPage.bookingDate')}: {formatDateValue(activation.booking_date)}</p>
            ) : null}
            {lastActionAt ? (
              <p>{t('activationPage.lastActionAt')}: {formatDateValue(lastActionAt)}</p>
            ) : null}
          </div>
        </CardContent>
      </Card>

      {actionErrorCode ? (
        <Alert ref={registerErrorNode} variant="destructive">
          <AlertTitle>{t('activationPage.actionErrorTitle')}</AlertTitle>
          <AlertDescription>{t(`errors.${actionErrorCode}`)}</AlertDescription>
        </Alert>
      ) : null}

      <Card>
        <CardHeader>
          <CardTitle>{t('activationPage.actionsTitle')}</CardTitle>
          <CardDescription>{t('activationPage.actionsDescription')}</CardDescription>
        </CardHeader>
        <CardContent className="flex flex-wrap gap-3">
          {hasAction('confirm_booking') ? (
            <Button disabled={isAnyMutationPending} onClick={() => setConfirmAction('confirm_booking')}>
              {t('activationPage.confirmBooking')}
            </Button>
          ) : null}

          {hasAction('decline_booking') ? (
            <Button variant="outline" disabled={isAnyMutationPending} onClick={() => setDeclineModalOpen(true)}>
              {t('activationPage.declineBooking')}
            </Button>
          ) : null}

          {hasAction('redeem') ? (
            <Button
              className="bg-brand text-brand-foreground hover:bg-brand/90"
              disabled={isAnyMutationPending} onClick={() => setConfirmAction('redeem')}
            >
              {t('activationPage.redeem')}
            </Button>
          ) : null}

          {hasAction('reschedule_booking') ? (
            <Button
              disabled={isAnyMutationPending}
              onClick={() => {
                setBookingDate(activation.booking_date ? new Date(activation.booking_date) : null)
                setConfirmAction('reschedule_booking')
              }}
            >
              {t('activationPage.rescheduleBooking')}
            </Button>
          ) : null}

          {hasAction('no_show') ? (
            <Button variant="outline" disabled={isAnyMutationPending} onClick={() => setNoShowModalOpen(true)}>
              {t('activationPage.noShow')}
            </Button>
          ) : null}

          {/* Grace-first: перенос — мягкая альтернатива no-show (ваучер не сгорает). */}
          {hasAction('no_show') ? (
            <p className="basis-full text-sm text-muted-foreground">
              {t('activationPage.noShowGraceHint')}
            </p>
          ) : null}

          {allowedActions.length === 0 ? (
            <p className="text-sm text-muted-foreground">{t('activationPage.readonlyMessage')}</p>
          ) : null}
        </CardContent>
      </Card>

      <AlertDialog open={confirmAction !== null} onOpenChange={(open) => {
        if (!open) {
          setConfirmAction(null)
          setBookingDate(null)
          setConfirmBookingErrors({})
        }
      }}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>
              {confirmAction === 'confirm_booking'
                ? t('activationPage.confirmBookingDialogTitle')
                : confirmAction === 'reschedule_booking'
                  ? t('activationPage.rescheduleBookingDialogTitle')
                  : t('activationPage.redeemDialogTitle')}
            </AlertDialogTitle>
            <AlertDialogDescription>
              {confirmAction === 'confirm_booking'
                ? t('activationPage.confirmBookingDialogDescription')
                : confirmAction === 'reschedule_booking'
                  ? t('activationPage.rescheduleBookingDialogDescription')
                  : t('activationPage.redeemDialogDescription')}
            </AlertDialogDescription>
          </AlertDialogHeader>
          {confirmAction === 'confirm_booking' || confirmAction === 'reschedule_booking' ? (
            <div id="partner-booking-date" className="space-y-2">
              <p className="text-sm font-medium text-foreground">
                {t('activationPage.bookingDateLabel')}
                <RequiredAsterisk />
              </p>
              <DateTimePicker
                value={bookingDate}
                onChange={(next) => {
                  setBookingDate(next)
                  setConfirmBookingErrors((prev) => (prev.bookingDate ? {} : prev))
                }}
                aria-invalid={Boolean(confirmBookingErrors.bookingDate)}
                locale={locale}
                placeholder={t('activationPage.bookingDatePlaceholder')}
                minDate={new Date()}
              />

              {confirmBookingErrors.bookingDate ? (
                <p className="text-xs text-destructive">{confirmBookingErrors.bookingDate}</p>
              ) : null}
            </div>
          ) : null}
          <AlertDialogFooter>
            <AlertDialogCancel disabled={isAnyMutationPending}>{t('activationPage.cancel')}</AlertDialogCancel>
            <AlertDialogAction
              disabled={isAnyMutationPending}
              onClick={handleConfirmActionClick}
            >
              {isAnyMutationPending ? t('activationPage.saving') : t('activationPage.confirm')}
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>

      <Dialog open={declineModalOpen} onOpenChange={setDeclineModalOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>{t('activationPage.declineDialogTitle')}</DialogTitle>
            <DialogDescription>{t('activationPage.declineDialogDescription')}</DialogDescription>
          </DialogHeader>
          <div className="space-y-2">
            <label htmlFor="decline-reason" className="text-sm font-medium text-foreground">
              {t('activationPage.declineReasonLabel')}
            </label>
            <Textarea
              id="decline-reason"
              value={declineReason}
              onChange={(event) => setDeclineReason(event.target.value)}
              placeholder={t('activationPage.declineReasonPlaceholder')}
            />
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setDeclineModalOpen(false)} disabled={isAnyMutationPending}>
              {t('activationPage.cancel')}
            </Button>
            <Button onClick={runDecline} disabled={isAnyMutationPending}>
              {isAnyMutationPending ? t('activationPage.saving') : t('activationPage.declineBooking')}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      <Dialog open={noShowModalOpen} onOpenChange={setNoShowModalOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>{t('activationPage.noShowDialogTitle')}</DialogTitle>
            <DialogDescription>{t('activationPage.noShowDialogDescription')}</DialogDescription>
          </DialogHeader>

          <div className="space-y-2">
            <label className="text-sm font-medium text-foreground">{t('activationPage.noShowReasonLabel')}<RequiredAsterisk /></label>
            <Select value={noShowReasonId} onValueChange={setNoShowReasonId}>
              <SelectTrigger className="w-full">
                <SelectValue placeholder={t('activationPage.noShowReasonPlaceholder')} />
              </SelectTrigger>
              <SelectContent>
                {reasons.map((reason) => (
                  <SelectItem key={reason.id} value={String(reason.id)}>
                    {pickI18nString(reason.title_i18n, locale, reason.code)}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>

          <div className="space-y-2">
            <label htmlFor="no-show-comment" className="text-sm font-medium text-foreground">
              {t('activationPage.noShowCommentLabel')}
              {requiresComment ? <RequiredAsterisk /> : null}
            </label>
            <Textarea
              id="no-show-comment"
              value={noShowComment}
              onChange={(event) => setNoShowComment(event.target.value)}
              placeholder={t('activationPage.noShowCommentPlaceholder')}
            />
            {requiresComment ? (
              <p className="text-xs text-muted-foreground">{t('activationPage.noShowCommentRequired')}</p>
            ) : null}
          </div>

          <DialogFooter>
            <Button variant="outline" onClick={() => setNoShowModalOpen(false)} disabled={isAnyMutationPending}>
              {t('activationPage.cancel')}
            </Button>
            <Button onClick={runNoShow} disabled={isAnyMutationPending || noShowReasonsQuery.isLoading}>
              {isAnyMutationPending ? t('activationPage.saving') : t('activationPage.noShow')}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  )
}
