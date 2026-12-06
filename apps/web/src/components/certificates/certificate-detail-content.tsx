'use client'

import Image from 'next/image'
import { useTranslations } from 'next-intl'
import Link from 'next/link'
import {
  format,
  parseISO,
} from 'date-fns'
import {
  Share2,
  Copy,
  Info,
  AlertTriangle,
  CheckCircle2,
} from 'lucide-react'
import {
  enUS,
  ka,
  ru,
} from 'date-fns/locale'
import {
  useEffect,
  useState,
} from 'react'
import {
  useRouter,
  useSearchParams,
} from 'next/navigation'
import { QRCodeSVG } from 'qrcode.react'
import { toast } from 'sonner'

import {
  useCertificate, useActivateCertificate
} from '@/lib/api/use-certificates'
import { useExperience } from '@/lib/api/use-catalog'
import { shouldShowSkeleton } from '@/lib/api/hydration'
import { ExperienceThumbnail } from '@/components/ui/experience-thumbnail'
import { pickI18nString } from '@/lib/i18n/pick-i18n'
import type { CertificateResponse } from '@/lib/api/gifts-api'
import { CertificatePostActivationGuide } from '@/components/certificates/certificate-post-activation-guide'
import { VariantSnapshotLine } from '@/components/catalog/variant-snapshot-line'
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
import {
  Accordion,
  AccordionContent,
  AccordionItem,
  AccordionTrigger,
} from '@/components/ui/accordion'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { CopyButton } from '@/components/ui/copy-button'
import { InfoNotice } from '@/components/ui/info-notice'
import { InfoTooltip } from '@/components/ui/info-tooltip'
import { IconActionButton } from '@/components/ui/icon-action-button'
import { LocalePicker } from '@/components/locale-picker'
import { Breadcrumbs } from '@/components/ui/breadcrumbs'
import { useBreadcrumbItems } from '@/components/ui/use-breadcrumb-items'
import { ApiError } from '@/lib/api/api-error'

// Локализованная подпись статуса активации — общая для блока «Активации» (не-voucher)
// и секции «Детали активации» (voucher).
function getActivationStatusLabel(status: string | undefined, t: (key: string) => string): string {
  switch (status) {
    case 'booking_confirmed':
      return t('activationStatus.booking_confirmed')
    case 'booking_declined':
      return t('activationStatus.booking_declined')
    case 'no_show':
      return t('activationStatus.no_show')
    case 'redeemed':
      return t('activationStatus.redeemed')
    case 'cancelled':
      return t('activationStatus.cancelled')
    default:
      return t('activationStatus.activated')
  }
}

type Props = {
  publicId: string
  locale: string
  initialData?: CertificateResponse
}

export function CertificateDetailContent({
  publicId,
  locale,
  initialData,
}: Props) {
  const t = useTranslations('certificate')
  const tExperience = useTranslations('experience')
  const breadcrumbs = useBreadcrumbItems()
  const router = useRouter()
  const searchParams = useSearchParams()
  const [purchaseBanner] = useState<{ re: string; be: string; vf: string } | null>(() => {
    const {
      from, re = '', be = '', vf = ''
    } = Object.fromEntries(searchParams)
    if (from !== 'payment') return null
    return (re || be) ? {
      re,
      be,
      vf
    } : null
  })
  const [
    showSuccessModal,
    setShowSuccessModal
  ] = useState(false)
  const [
    showConfirmModal,
    setShowConfirmModal
  ] = useState(false)
  const [
    activationData,
    setActivationData
  ] = useState<{
    redemptionCode: string
    lockedPrice: string
  } | null>(null)
  const safeRouteLocale = locale === 'ru' || locale === 'en' || locale === 'ka' ? locale : 'ru'
  const safeCertificateLocale =
    initialData && 'locale' in initialData
      && (initialData.locale === 'ru' || initialData.locale === 'en' || initialData.locale === 'ka')
      ? initialData.locale
      : safeRouteLocale

  const initialShareLocale = safeCertificateLocale
  const [
    shareLocale,
    setShareLocale
  ] = useState<'ru' | 'en' | 'ka'>(initialShareLocale)

  // Снимок текущего времени (один раз за монтирование) для расчёта окна возврата —
  // чистый рендер (Date.now() напрямую в теле нарушает react-hooks/purity).
  const [nowMs] = useState(() => Date.now())

  const shareUrl = typeof window === 'undefined'
    ? ''
    : `${window.location.origin}/${shareLocale}/certificates/${publicId}`

  const certificateQuery = useCertificate(publicId, {
    initialData,
  })

  const activateMutation = useActivateCertificate(publicId)
  const certificateData = certificateQuery.data ?? initialData
  const giftedSlug = certificateData?.gifted_experience?.slug
  const selectedSlug = certificateData?.selected_experience?.slug
  const giftedExperienceQuery = useExperience(giftedSlug ?? '', {
    enabled: Boolean(giftedSlug),
  })
  const selectedExperienceQuery = useExperience(selectedSlug ?? '', {
    enabled: Boolean(selectedSlug),
  })

  useEffect(() => {
    const { from } = Object.fromEntries(searchParams)
    if (from !== 'payment') return
    router.replace(`/${locale}/certificates/${publicId}`)
  }, []) // eslint-disable-line react-hooks/exhaustive-deps

  const showSkeleton = shouldShowSkeleton(
    certificateQuery.isLoading,
    certificateQuery.data
  )

  if (showSkeleton) {
    return <CertificateDetailSkeleton />
  }

  if (!certificateQuery.data) {
    return null
  }

  const certificate = certificateQuery.data
  const giftedTitle = certificate.gifted_experience
    ? pickI18nString(
      certificate.gifted_experience.title_i18n,
      locale,
      certificate.gifted_experience.title
    )
    : null
  const selectedTitle = certificate.selected_experience
    ? pickI18nString(
      certificate.selected_experience.title_i18n,
      locale,
      certificate.selected_experience.title
    )
    : null
  const giftedDescription = giftedExperienceQuery.data?.short_description
    ? pickI18nString(
      giftedExperienceQuery.data.short_description_i18n,
      locale,
      giftedExperienceQuery.data.short_description
    )
    : undefined
  const selectedDescription = selectedExperienceQuery.data?.short_description
    ? pickI18nString(
      selectedExperienceQuery.data.short_description_i18n,
      locale,
      selectedExperienceQuery.data.short_description
    )
    : undefined

  const isExpired = certificate.is_expired
  const isNotYetValid = certificate.status === 'not_yet_valid'
  // Сертификат аннулирован после возврата средств (Phase 0.3): активация недоступна.
  const isRefunded = certificate.status === 'refunded'
  // Ваучер использован: остаток обнулён после погашения (в voucher-mode — единственная активация).
  const isDepleted = certificate.status === 'depleted'
  // «Активирован»: есть незавершённая активация (бронирование начато, но ещё не redeemed/no_show).
  // Отделяем от «Не активирован» (активаций нет) и «Использован» (depleted) — п.2 фидбэка.
  const isActivated =
    !isDepleted &&
    (certificate.activations ?? []).some(
      (activation) =>
        activation.status === 'activated' || activation.status === 'booking_confirmed'
    )
  // Voucher-mode: сертификат — ваучер на одну зафиксированную услугу по фиксированной цене
  // (без денежного остатка, смены услуги и повторных активаций). Гейтим UI по признаку из API.
  const voucherMode = certificate.voucher_mode
  // Voucher-mode: верхний статус гранулярный — отражает под-статус активации
  // (booking_confirmed), которого нет в balance/date-driven статусе из API.
  const hasConfirmedBooking = (certificate.activations ?? []).some(
    (activation) => activation.status === 'booking_confirmed'
  )
  const statusText = isRefunded
    ? t('refunded')
    : isExpired
      ? t('expired')
      : isNotYetValid
        ? t('notYetValid')
        : isDepleted
          ? t('depleted')
          : isActivated
            ? voucherMode && hasConfirmedBooking
              ? t('activationStatus.booking_confirmed')
              : t('activated')
            : t('active')
  const redeemedActivations = (certificate.activations ?? []).filter(
    (activation) => activation.status === 'redeemed'
  )
  const allActivations = certificate.activations ?? []
  const sortedActivations = [...allActivations].sort((left, right) => {
    return new Date(left.activated_at).getTime() - new Date(right.activated_at).getTime()
  })
  const hasPendingActivation = allActivations.some((activation) => {
    return activation.status === 'activated' || activation.status === 'booking_confirmed'
  })
  // В voucher-mode «подаренная» и «выбранная» услуга всегда совпадают — показываем один блок услуги,
  // якорём которого выступает gifted_experience (стабильна на всех этапах, включая погашение).
  const showSelectedServiceBlock =
    !voucherMode
    || Boolean(certificate.selected_experience)
    || hasPendingActivation
    || Boolean(certificate.gifted_experience)
  const currentActivation = sortedActivations.find((activation) => {
    return activation.status === 'activated' || activation.status === 'booking_confirmed'
  })
  // Voucher-mode: карточку услуги якорим на gifted_experience (стабильна на всех этапах —
  // selected_experience обнуляется бэкендом при активации). «Детали активации» показываем
  // по текущей активации, а если ваучер уже погашен — по последней.
  const voucherActivation = voucherMode
    ? (currentActivation ?? sortedActivations[sortedActivations.length - 1] ?? null)
    : null
  const voucherActivationCode = (
    voucherActivation as (typeof voucherActivation & { redemption_code?: string }) | null
  )?.redemption_code ?? ''
  const voucherActivationBookingDate = (
    voucherActivation as (typeof voucherActivation & { booking_date?: string | null }) | null
  )?.booking_date ?? null
  const voucherActivationStatus = voucherActivation?.status
  const voucherActivationRedeemedAt = (
    voucherActivation as (typeof voucherActivation & { redeemed_at?: string | null }) | null
  )?.redeemed_at ?? null
  const voucherActivationReviewAvailable = (
    voucherActivation as (typeof voucherActivation & { is_review_available?: boolean }) | null
  )?.is_review_available ?? false
  // Дата оказания услуги: согласованное время брони, иначе — фактическое погашение.
  const voucherServiceDate = voucherActivationBookingDate ?? voucherActivationRedeemedAt
  const isZeroBalance = parseFloat(certificate.balance_gel) === 0

  // Возврат — не self-service кнопкой: страница анонимна (её открывает Получатель), а возврат
  // положен только Покупателю на исходную карту. Показываем нейтральную информацию и путь через
  // поддержку; форма /contacts?type=refund требует purchase_email (п.13-14 фидбэка).
  // Grace-период: после истечения срока Покупатель может запросить возврат ещё 30 дней.
  // Grace-период возврата (дней после истечения) — настраивается через env, дефолт 30.
  // Должен совпадать со сроком в Политике возврата (/refund).
  const REFUND_GRACE_DAYS = Number(process.env.NEXT_PUBLIC_REFUND_GRACE_DAYS) || 30
  const expiresAtMs = certificate.expires_at ? new Date(certificate.expires_at).getTime() : null
  const isInGrace =
    isExpired
    && expiresAtMs !== null
    && nowMs < expiresAtMs + REFUND_GRACE_DAYS * 24 * 60 * 60 * 1000
  // Сертификат ещё можно активировать (для нейтральной подсказки про срок).
  const canStillActivate =
    !isExpired && !isRefunded && !isDepleted && !isNotYetValid && !hasPendingActivation
  const dateLocale = locale === 'en'
    ? enUS
    : locale === 'ka'
      ? ka
      : ru

  const formatDate = (dateString: string) => {
    const isDateOnly = /^\d{4}-\d{2}-\d{2}$/.test(dateString)
    const parsed = isDateOnly ? parseISO(dateString) : new Date(dateString)
    return format(parsed, 'd MMMM yyyy', { locale: dateLocale })
  }

  const formatDateTime = (dateString: string) => {
    return format(new Date(dateString), 'd MMMM yyyy HH:mm', { locale: dateLocale })
  }

  const handleActivate = async () => {
    try {
      const result = await activateMutation.mutateAsync()
      setActivationData({
        redemptionCode: result.redemption_code,
        lockedPrice: result.locked_price_gel,
      })
      setShowSuccessModal(true)
    } catch (error) {
      if (error instanceof ApiError) {
        toast.error(error.message)
        return
      }

      toast.error(t('activateError'))
    }
  }

  const handleCopyShareLink = async () => {
    if (!shareUrl) {
      return
    }

    try {
      await navigator.clipboard.writeText(shareUrl)
      toast.success(tExperience('copied'))
    } catch {
      toast.error(tExperience('copyFailed'))
    }
  }

  const handleShareCertificate = async () => {
    if (!shareUrl) {
      return
    }

    if (typeof navigator !== 'undefined' && typeof navigator.share === 'function') {
      try {
        await navigator.share({
          title: t('title'),
          url: shareUrl,
        })
        return
      } catch (error) {
        if (error instanceof DOMException && error.name === 'AbortError') {
          return
        }
      }
    }

    await handleCopyShareLink()
  }

  const handleDownloadPdf = () => {
    const pdfLocale = shareLocale || locale
    const url = `/api/certificates/${publicId}/pdf/?locale=${encodeURIComponent(pdfLocale)}`

    const link = document.createElement('a')
    link.href = url
    link.target = '_blank'
    link.rel = 'noopener noreferrer'
    document.body.appendChild(link)
    link.click()
    link.remove()
  }

  return (
    <div className="space-y-8">
      {purchaseBanner && (
        <Alert variant="success">
          <CheckCircle2 />
          <AlertTitle>{t('purchaseBannerTitle')}</AlertTitle>
          <AlertDescription>
            <p>{t('purchaseBannerCertificate', {
              recipientEmail: purchaseBanner.re,
              validFrom: purchaseBanner.vf ? formatDate(purchaseBanner.vf) : ''
            })}</p>
            <p>{t('purchaseBannerConfirmation', { buyerEmail: purchaseBanner.be })}</p>
          </AlertDescription>
        </Alert>
      )}
      <Breadcrumbs
        items={[
          breadcrumbs.home(locale),
          breadcrumbs.certificate(),
        ]}
      />

      {/* Статус и баланс */}
      <div className="grid gap-6 sm:grid-cols-2">
        <div className="rounded-[var(--radius-lg)] border border-border bg-card p-6 shadow-[var(--elevation-1)]">
          <h3 className="mb-4 text-lg font-semibold text-foreground">
            {t('status')}
          </h3>
          <p
            className={`text-2xl font-semibold ${
              isExpired || isRefunded
                ? 'text-destructive'
                : isNotYetValid || isDepleted
                  ? 'text-muted-foreground'
                  : 'text-brand'
            }`}
          >
            {statusText}
          </p>
          {certificate.valid_from ? (
            <p className="mt-1 text-sm text-muted-foreground">
              {t('validFromTo', {
                from: formatDate(certificate.valid_from),
                to: formatDate(certificate.expires_at),
              })}
            </p>
          ) : (
            <p className="mt-1 text-sm text-muted-foreground">
              {t('expiresAt')}: {formatDate(certificate.expires_at)}
            </p>
          )}
          {certificate.short_code ? (
            <p className="mt-2 text-sm text-muted-foreground">
              {t('shortCode')}: <span className="font-mono text-foreground">{certificate.short_code}</span>
            </p>
          ) : null}
        </div>

        <div className="rounded-[var(--radius-lg)] border border-border bg-card p-6 shadow-[var(--elevation-1)]">
          {voucherMode ? (
            <>
              {/* Ваучер: фиксированная цена одной услуги, а не расходуемый остаток кошелька. */}
              <h3 className="mb-4 text-lg font-semibold text-foreground">
                {t('voucherCardTitle')}
              </h3>
              <p className="text-2xl font-semibold text-foreground" data-testid="certificate-voucher-price">
                {certificate.initial_amount_gel} ₾
              </p>
              <p className="mt-1 text-sm text-muted-foreground">
                {t('voucherPriceHint')}
              </p>
            </>
          ) : (
            <>
              <h3 className="mb-4 text-lg font-semibold text-foreground">
                {t('balance')}
              </h3>
              <p className="text-2xl font-semibold text-foreground" data-testid="certificate-balance">
                {certificate.balance_gel} ₾
              </p>
              <p className="mt-1 text-sm text-muted-foreground">
                {t('initialAmount')}: {certificate.initial_amount_gel} ₾
              </p>
            </>
          )}
        </div>
      </div>

      <Accordion
        type="single"
        collapsible
        className="overflow-hidden rounded-[var(--radius-lg)] border border-border bg-card shadow-[var(--elevation-1)]"
      >
        <AccordionItem value="share-certificate" className="border-none">
          <AccordionTrigger className="group justify-start px-6 py-4 hover:no-underline">
            <span className="text-lg font-semibold text-foreground">{t('shareTitle')}</span>
            <div
              className="ml-auto mr-2 flex items-center gap-1"
              onClick={(e) => e.stopPropagation()}
            >
              <div className="flex items-center gap-1 group-data-[state=open]:hidden">
                <IconActionButton
                  as="div"
                  icon={<Copy />}
                  label={t('shareCopy')}
                  onClick={handleCopyShareLink}
                  withCheck={false}
                />
                <IconActionButton
                  as="div"
                  icon={<Share2 />}
                  label={t('shareAction')}
                  onClick={handleShareCertificate}
                  withCheck={false}
                />
                <IconActionButton
                  as="div"
                  icon={(
                    <Image
                      src="/svg/pdf.svg"
                      alt=""
                      width={16}
                      height={16}
                      className="size-4"
                    />
                  )}
                  label={t('pdf.action')}
                  onClick={handleDownloadPdf}
                />
              </div>
            </div>
          </AccordionTrigger>
          <AccordionContent className="px-6 pb-6">
            <div className="flex flex-col gap-5 lg:flex-row lg:items-start lg:justify-between">
              <div suppressHydrationWarning className="w-fit">
                {shareUrl ? (
                  <div className="rounded-sm border border-border p-2">
                    <QRCodeSVG value={shareUrl} size={144} includeMargin={false} />
                  </div>
                ) : (
                  <div className="h-36 w-36 animate-pulse rounded-[var(--radius-sm)] bg-muted" />
                )}
              </div>

              <div className="w-full space-y-3 lg:max-w-[560px]">
                <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
                  <p className="text-sm font-medium text-foreground">{t('shareLanguageLabel')}</p>
                  <LocalePicker
                    value={shareLocale}
                    onChange={(nextLocale) => setShareLocale(nextLocale as 'ru' | 'en' | 'ka')}
                  />
                </div>

                <p className="text-sm text-muted-foreground">
                  {t('shareHint')}
                </p>

                <div className="flex items-center gap-2">
                  <Input
                    type="text"
                    value={shareUrl}
                    readOnly
                    suppressHydrationWarning
                    onFocus={(event) => event.currentTarget.select()}
                    className="h-11"
                  />
                  <CopyButton
                    text={shareUrl}
                    ariaLabel={t('shareCopy')}
                    successMessage={tExperience('copied')}
                    errorMessage={tExperience('copyFailed')}
                    className="h-11 w-11 rounded-md"
                  />
                </div>

                <div className="flex flex-wrap items-center gap-2">
                  <Button
                    type="button"
                    variant="outline"
                    onClick={handleShareCertificate}
                    className="w-full gap-2 sm:w-auto"
                  >
                    <Share2 className="size-4" />
                    {t('shareAction')}
                  </Button>

                  <Button
                    type="button"
                    variant="outline"
                    onClick={handleDownloadPdf}
                    className="w-full gap-2 sm:w-auto"
                    title={t('pdf.action')}
                  >
                    <Image
                      src="/svg/pdf.svg"
                      alt=""
                      width={16}
                      height={16}
                      className="size-4"
                    />
                    {t('pdf.action')}
                  </Button>
                </div>
              </div>
            </div>
          </AccordionContent>
        </AccordionItem>
      </Accordion>

      {/* Подаренная услуга. В voucher-mode совпадает с «вашей услугой» — отдельный блок не показываем
          (поздравительный текст переносится в блок «Ваша услуга» ниже). */}
      {!voucherMode && certificate.gifted_experience && (
        <div className="rounded-[var(--radius-lg)] border border-border bg-card p-6 shadow-[var(--elevation-1)]">
          <div className="mb-4 flex flex-wrap items-center gap-x-3 gap-y-1">
            <h3 className="text-lg font-semibold text-foreground">
              {t('giftedExperience')}
            </h3>
            {certificate.gifted_experience_was_replaced
              && certificate.gifted_experience
              && sortedActivations[0]?.experience?.slug !== certificate.gifted_experience.slug
              && (
                <span className="text-sm text-muted-foreground">
                  {t('wasReplaced')}
                </span>
              )}
          </div>
          <div className="flex flex-col gap-4 sm:flex-row sm:items-start">
            <ExperienceThumbnail
              src={certificate.gifted_experience.cover_image_url}
              alt={giftedTitle ?? certificate.gifted_experience.title}
              positionY={certificate.gifted_experience.cover_image_position_y}
              className="sm:shrink-0"
            />
            <div className="flex flex-1 flex-col items-start gap-2 sm:flex-row sm:justify-between sm:gap-4">
              <div className="space-y-1">
                <p className="font-medium text-foreground">
                  {giftedTitle ?? certificate.gifted_experience.title}
                </p>
                <p className="text-sm text-muted-foreground">
                  {t('participantsCount', {
                    value: certificate.gifted_experience_person_count ?? 1,
                  })}
                </p>
                <VariantSnapshotLine
                  snapshot={certificate.gifted_experience_variant_snapshot}
                  className="text-sm text-muted-foreground"
                />
                {giftedDescription && (
                  <p className="text-sm text-muted-foreground line-clamp-2">
                    {giftedDescription}
                  </p>
                )}
              </div>
              <AppLink
                href={`/catalog/${certificate.gifted_experience.slug}`}
                newTab
                variant="brand"
                className="shrink-0 text-sm font-medium"
                title={t('servicePage')}
              >
                {t('servicePage')}
              </AppLink>
            </div>
          </div>

          {certificate.sender_message && (
            <div className="mt-5 border-t border-border/60 pt-5">
              <h3 className="mb-2 text-sm font-medium text-muted-foreground">
                {t('senderMessage')}
              </h3>
              <p className="text-foreground">{certificate.sender_message}</p>
            </div>
          )}
        </div>
      )}

      {/* Активации по сертификату. В voucher-mode этот блок скрыт — статус активации
          показывается компактно в секции «Детали активации» внутри блока услуги. */}
      {!voucherMode && allActivations.length > 0 && (
        <div className="rounded-[var(--radius-lg)] border border-border bg-card p-6 shadow-[var(--elevation-1)]">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
            <h3 className="text-lg font-semibold text-foreground">
              {t('activations')}
            </h3>
            {redeemedActivations.length > 0 ? (
              <Button
                asChild
                variant="outline"
                size="sm"
                title={t('leaveReview')}
              >
                <Link href={`/${locale}/certificates/${publicId}/review`}>
                  {t('leaveReview')}
                </Link>
              </Button>
            ) : null}
          </div>

          <div className="space-y-3">
            {sortedActivations.map((activation) => {
              const activationCode = (
                activation as typeof activation & { redemption_code?: string }
              ).redemption_code ?? ''
              const activationTitle = pickI18nString(
                activation.experience.title_i18n,
                locale,
                activation.experience.title
              )
              const isCurrentActivation = activation.status === 'activated' || activation.status === 'booking_confirmed'

              const activationStatusLabel = getActivationStatusLabel(activation.status, t)

              return (
                <div
                  key={activation.id}
                  className={`flex flex-wrap items-stretch gap-3 rounded-[var(--radius-md)] border p-3 ${isCurrentActivation ? 'border-brand/20 bg-brand/5' : 'border-border/70 bg-background/40'}`}
                >
                  <ExperienceThumbnail
                    src={activation.experience.cover_image_url}
                    alt={activationTitle}
                    positionY={activation.experience.cover_image_position_y}
                    size={isCurrentActivation ? 'md' : 'sm'}
                  />

                  <p className="min-w-0 flex-1 basis-[220px] text-sm font-medium text-foreground">
                    <span className={`block truncate ${isCurrentActivation ? 'text-base' : 'text-sm'}`}>{activationTitle}</span>
                    {/* Снапшот активации, а не живая опция: показываем то, что
                        было активировано, даже если каталог с тех пор изменился. */}
                    <VariantSnapshotLine
                      snapshot={activation.variant_snapshot}
                      withPersonCount
                      className="mt-0.5 block text-xs font-normal text-muted-foreground"
                    />
                    <span className="mt-0.5 block text-xs font-normal text-muted-foreground">
                      {t('activatedAt')}: {formatDate(activation.activated_at)}
                    </span>
                    <span className="mt-0.5 block text-xs font-normal text-muted-foreground">
                      {t('status')}: {activationStatusLabel}
                    </span>
                    {(activation as typeof activation & { booking_date?: string | null }).booking_date ? (
                      <span className="mt-0.5 block text-xs font-normal text-muted-foreground">
                        {t('bookingDate')}: <b>{formatDateTime((activation as typeof activation & { booking_date?: string | null }).booking_date!)}</b>
                      </span>
                    ) : null}
                    <span className="mt-1 flex items-center gap-2 text-xs">
                      <span className="font-normal text-muted-foreground">{t('redemptionCode')}:</span>
                      <span className="font-semibold text-brand whitespace-nowrap">{activationCode || '—'}</span>
                      {activationCode ? (
                        <CopyButton
                          text={activationCode}
                          ariaLabel={t('redemptionCode')}
                          successMessage={tExperience('copied')}
                          errorMessage={tExperience('copyFailed')}
                          className="h-6 w-6"
                        />
                      ) : null}
                    </span>
                  </p>

                  <div className="flex w-full items-center justify-end gap-3 pr-2 sm:ml-auto sm:w-auto">
                    <span className="text-base font-semibold text-foreground">
                      {activation.locked_price_gel} ₾
                    </span>
                    <AppLink
                      href={`/catalog/${activation.experience.slug}`}
                      newTab
                      variant="brand"
                      className="shrink-0 text-sm font-medium"
                      title={t('servicePage')}
                    >
                      {t('servicePage')}
                    </AppLink>
                  </div>
                </div>
              )
            })}
          </div>
        </div>
      )}

      {/* Услуга для активации (в voucher-mode — единственный блок услуги) */}
      {showSelectedServiceBlock && (
        <div className="rounded-[var(--radius-lg)] border border-border bg-card p-6 shadow-[var(--elevation-1)]">
          <h3 className="mb-4 text-lg font-semibold text-foreground">
            {voucherMode
              ? t('voucherService')
              : hasPendingActivation
                ? t('postActivation.title')
                : t('selectedExperience')}
          </h3>

          {voucherMode && certificate.gifted_experience ? (
            <div className="flex flex-col gap-4 sm:flex-row sm:items-start">
              <ExperienceThumbnail
                src={certificate.gifted_experience.cover_image_url}
                alt={giftedTitle ?? certificate.gifted_experience.title}
                positionY={certificate.gifted_experience.cover_image_position_y}
                className="sm:shrink-0"
              />
              <div className="flex flex-1 flex-col items-start gap-2 sm:flex-row sm:justify-between sm:gap-4">
                <div className="space-y-1">
                  <p className="font-medium text-foreground">
                    {giftedTitle ?? certificate.gifted_experience.title}
                  </p>
                  {(() => {
                    const count =
                      certificate.gifted_experience_person_count
                      ?? currentActivation?.experience_option?.person_count
                    return count ? (
                      <p className="text-sm text-muted-foreground">
                        {t('participantsCount', { value: count })}
                      </p>
                    ) : null
                  })()}
                  <VariantSnapshotLine
                    snapshot={certificate.gifted_experience_variant_snapshot}
                    className="text-sm text-muted-foreground"
                  />
                  {giftedDescription && (
                    <p className="text-sm text-muted-foreground line-clamp-2">
                      {giftedDescription}
                    </p>
                  )}
                </div>
                <AppLink
                  href={`/catalog/${certificate.gifted_experience.slug}`}
                  newTab
                  variant="brand"
                  className="shrink-0 text-sm font-medium"
                  title={t('servicePage')}
                >
                  {t('servicePage')}
                </AppLink>
              </div>
            </div>
          ) : hasPendingActivation && currentActivation ? (
            <CertificatePostActivationGuide
              activation={currentActivation}
              locale={locale}
              voucherMode={voucherMode}
            />
          ) : certificate.selected_experience ? (
            <div className="flex flex-col gap-4 sm:flex-row sm:items-start">
              <ExperienceThumbnail
                src={certificate.selected_experience.cover_image_url}
                alt={selectedTitle ?? certificate.selected_experience.title}
                positionY={certificate.selected_experience.cover_image_position_y}
                className="sm:shrink-0"
              />
              <div className="flex flex-1 flex-col items-start gap-2 sm:flex-row sm:justify-between sm:gap-4">
                <div className="space-y-1">
                  <p className="font-medium text-foreground">
                    {selectedTitle ?? certificate.selected_experience.title}
                  </p>
                  {/* Опция приоритетнее (снапшот выбранной), иначе — общее
                    selected_experience_person_count из сертификата. */}
                  {(() => {
                    const count =
                    certificate.selected_experience_option?.person_count
                    ?? certificate.selected_experience_person_count
                    return count ? (
                      <p className="text-sm text-muted-foreground">
                        {t('participantsCount', { value: count })}
                      </p>
                    ) : null
                  })()}
                  <VariantSnapshotLine
                    snapshot={certificate.selected_experience_variant_snapshot}
                    className="text-sm text-muted-foreground"
                  />
                  {selectedDescription && (
                    <p className="text-sm text-muted-foreground line-clamp-2">
                      {selectedDescription}
                    </p>
                  )}
                </div>
                <AppLink
                  href={`/catalog/${certificate.selected_experience.slug}`}
                  newTab
                  variant="brand"
                  className="shrink-0 text-sm font-medium"
                  title={t('servicePage')}
                >
                  {t('servicePage')}
                </AppLink>
              </div>
            </div>
          ) : (
            <p className="text-sm text-muted-foreground">
              {t('selectFirst')}
            </p>
          )}

          {/* Поздравительный текст: в voucher-mode показываем здесь (блок «Подаренная услуга» скрыт). */}
          {voucherMode && certificate.sender_message ? (
            <div className="mt-5 border-t border-border/60 pt-5">
              <h3 className="mb-2 text-sm font-medium text-muted-foreground">
                {t('senderMessage')}
              </h3>
              <p className="text-foreground">{certificate.sender_message}</p>
            </div>
          ) : null}

          {isNotYetValid && certificate.valid_from ? (
            <InfoNotice
              className="mt-4"
              icon={<AlertTriangle className="size-4" />}
              variant="warning"
            >
              {t('notYetValidHint', { from: formatDateTime(certificate.valid_from) })}
            </InfoNotice>
          ) : null}

          {isRefunded ? (
            <InfoNotice
              className="mt-4"
              icon={<AlertTriangle className="size-4" />}
              variant="warning"
            >
              {t('refundedHint')}
            </InfoNotice>
          ) : null}

          {/* Детали активации (voucher-mode): компактный статус вместо кнопки — дата, статус
              брони и код. Контакты/место/карта — ниже, в блоке «Что делать дальше». */}
          {voucherMode && voucherActivation ? (
            <div className="mt-5 border-t border-border/60 pt-5">
              <h3 className="mb-2 text-sm font-medium text-muted-foreground">
                {t('activationDetailsTitle')}
              </h3>
              <div className="space-y-1 text-sm text-foreground">
                <p>
                  <span className="text-muted-foreground">{t('activatedAt')}: </span>
                  {formatDate(voucherActivation.activated_at)}
                </p>
                <p>
                  <span className="text-muted-foreground">{t('status')}: </span>
                  {getActivationStatusLabel(voucherActivation.status, t)}
                </p>
                {voucherActivationStatus === 'redeemed' ? (
                  voucherServiceDate ? (
                    <p>
                      <span className="text-muted-foreground">{t('serviceDate')}: </span>
                      <b>{formatDateTime(voucherServiceDate)}</b>
                    </p>
                  ) : null
                ) : voucherActivationBookingDate ? (
                  <p>
                    <span className="text-muted-foreground">{t('bookingDate')}: </span>
                    <b>{formatDateTime(voucherActivationBookingDate)}</b>
                  </p>
                ) : null}
                {(() => {
                  // «Следующий шаг» — подсказка по текущему статусу активации.
                  // Для погашенного — ссылка на отзыв (новая вкладка), пока отзыв доступен.
                  // Иконка «i» ведёт плавным скроллом к блоку-гиду (#booking-guide),
                  // который виден в pending-состояниях (activated/booking_confirmed).
                  const guideHint = (
                    <InfoTooltip
                      className="relative -top-0.5"
                      anchorHref="#booking-guide"
                      ariaLabel={t('nextStep.guideHintAria')}
                    />
                  )
                  const value =
                    voucherActivationStatus === 'activated' ? (
                      <span className="inline-flex items-center gap-1">
                        <span>{t('nextStep.booking')}</span>
                        {guideHint}
                      </span>
                    ) : voucherActivationStatus === 'booking_confirmed' ? (
                      <span className="inline-flex items-center gap-1">
                        <span>{t('nextStep.receive')}</span>
                        {guideHint}
                      </span>
                    ) : voucherActivationStatus === 'redeemed' && voucherActivationReviewAvailable ? (
                      <AppLink
                        href={`/certificates/${publicId}/review`}
                        newTab
                        variant="brand"
                        className="font-medium"
                        title={t('leaveReview')}
                      >
                        {t('leaveReview')}
                      </AppLink>
                    ) : null
                  return value ? (
                    <p className="flex flex-wrap items-center gap-2">
                      <span className="text-muted-foreground">{t('nextStep.label')}:</span>
                      {value}
                    </p>
                  ) : null
                })()}
                <p className="flex flex-wrap items-center gap-2">
                  <span className="text-muted-foreground">{t('redemptionCode')}:</span>
                  <span className="font-semibold text-brand whitespace-nowrap">
                    {voucherActivationCode || '—'}
                  </span>
                  {voucherActivationCode ? (
                    <CopyButton
                      text={voucherActivationCode}
                      ariaLabel={t('redemptionCode')}
                      successMessage={tExperience('copied')}
                      errorMessage={tExperience('copyFailed')}
                      className="h-6 w-6"
                    />
                  ) : null}
                </p>
              </div>
            </div>
          ) : null}

          {/* В voucher-mode после погашения услуга обнуляется и менять её нельзя — не рендерим
              пустой блок действий (иначе остаётся висячая граница без кнопок). */}
          {!isExpired && !isNotYetValid && !isRefunded && !hasPendingActivation
            && (!voucherMode || Boolean(certificate.selected_experience)) && (
            <div className="mt-5 flex flex-col gap-3 border-t border-border/60 pt-5 sm:flex-row">
              {/* В voucher-mode услуга зафиксирована при покупке — кнопку смены/выбора услуги скрываем. */}
              {!voucherMode && (
                hasPendingActivation || isZeroBalance ? (
                  <Button
                    type="button"
                    size="lg"
                    disabled
                    title={certificate.selected_experience ? t('changeExperience') : t('selectExperience')}
                  >
                    {certificate.selected_experience ? t('changeExperience') : t('selectExperience')}
                  </Button>
                ) : (
                  <Button
                    asChild
                    size="lg"
                    title={certificate.selected_experience ? t('changeExperience') : t('selectExperience')}
                  >
                    <Link href={`/${locale}/catalog?selectFor=${publicId}`}>
                      {certificate.selected_experience ? t('changeExperience') : t('selectExperience')}
                    </Link>
                  </Button>
                )
              )}
              {certificate.selected_experience && (
                <Button
                  type="button"
                  onClick={() => setShowConfirmModal(true)}
                  disabled={activateMutation.isPending || hasPendingActivation}
                  size="lg"
                  className="bg-brand text-brand-foreground hover:bg-brand/90"
                >
                  {activateMutation.isPending ? t('activating') : t('activateCertificate')}
                </Button>
              )}
            </div>
          )}
        </div>
      )}

      {/* «Что делать дальше» в voucher-mode — отдельным блоком под услугой (контакты партнёра,
          место встречи, карта, no-show). В не-voucher этот гид живёт внутри блока услуги выше. */}
      {voucherMode && hasPendingActivation && currentActivation ? (
        <div id="booking-guide" className="scroll-mt-[calc(var(--app-header-height)+1rem)] rounded-[var(--radius-lg)] border border-border bg-card p-6 shadow-[var(--elevation-1)]">
          <h3 className="mb-4 text-lg font-semibold text-foreground">
            {t('postActivation.title')}
          </h3>
          <CertificatePostActivationGuide
            activation={currentActivation}
            locale={locale}
            voucherMode={voucherMode}
          />
        </div>
      ) : null}

      {/* Сноска со ссылкой на страницу «Как это работает» */}
      <p className="text-xs text-muted-foreground">
        {t('howItWorksNote')}{' '}
        <Link
          href={`/${locale}/how-it-works`}
          className="underline hover:text-foreground transition-colors"
        >
          {t('howItWorksLink')}
        </Link>
      </p>

      {/* Срок и возврат — нейтрально, без агрессивной refund-CTA. Возврат оформляет Покупатель
          через поддержку по данным исходной оплаты; после истечения действует 30-дневный grace. */}
      {!isRefunded && isExpired ? (
        <div className="space-y-4 rounded-[var(--radius-lg)] border border-border bg-card p-6 shadow-[var(--elevation-1)]">
          <InfoNotice icon={<Info className="size-4" />} variant="info">
            {isInGrace
              ? t('expiredGraceHint', { at: formatDate(certificate.expires_at) })
              : t('expiredAfterGraceHint', { at: formatDate(certificate.expires_at) })}
          </InfoNotice>
          <Button asChild variant="outline" size="sm">
            <Link href={`/${locale}/contacts`}>{t('contactSupport')}</Link>
          </Button>
        </div>
      ) : !isRefunded ? (
        <div className="space-y-2 text-xs text-muted-foreground">
          <p>
            {canStillActivate
              ? t('validityActivateNote', { at: formatDate(certificate.expires_at) })
              : t('validityNote', { at: formatDate(certificate.expires_at) })}
          </p>
          <Link
            href={`/${locale}/refund`}
            className="inline-block underline hover:text-foreground transition-colors"
          >
            {t('termsAndRefundLink')}
          </Link>
        </div>
      ) : null}

      <AlertDialog open={showConfirmModal} onOpenChange={setShowConfirmModal}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>{t('activateConfirmTitle')}</AlertDialogTitle>
            <AlertDialogDescription className="whitespace-pre-line">
              {t('activateConfirmDescription')}
            </AlertDialogDescription>
          </AlertDialogHeader>

          {/* Краткая сводка по активации — паттерн как в checkout-content
              (flex-col на mobile, flex-row на desktop), чтобы значения не
              ломали верстку на узких экранах. */}
          {certificate.selected_experience && (() => {
            const summaryTitle = selectedTitle ?? certificate.selected_experience.title
            const summaryCount =
              certificate.selected_experience_option?.person_count
              ?? certificate.selected_experience_person_count
            // Цена активации = зафиксированная при выборе услуги (её и спишет
            // бэкенд). Live-цену каталога берём только для legacy-сертификатов
            // без снапшота — иначе при росте цены партнёром сводка показала бы
            // одно, а списалось бы другое.
            const summaryPriceRaw =
              certificate.selected_experience_price_gel
              ?? certificate.selected_experience_option?.price_gel
              ?? certificate.selected_experience.price_gel
            const summaryPrice = summaryPriceRaw
              ? Number(summaryPriceRaw)
              : null
            return (
              <div className="rounded-md border border-border bg-muted/30 px-4 py-3 text-sm space-y-1 min-w-0">
                <div className="flex min-w-0 flex-col justify-between md:flex-row md:items-start">
                  <span className="text-muted-foreground">{t('activateSummaryExperience')}</span>
                  <span className="min-w-0 max-w-full wrap-break-word font-medium text-foreground md:max-w-[55%] md:text-right">
                    {summaryTitle}
                  </span>
                </div>
                {summaryCount ? (
                  <div className="flex min-w-0 flex-col justify-between md:flex-row md:items-start">
                    <span className="text-muted-foreground">{t('activateSummaryParticipants')}</span>
                    <span className="font-medium text-foreground">
                      {tExperience('peopleLabel', { value: summaryCount })}
                    </span>
                  </div>
                ) : null}
                {summaryPrice !== null && Number.isFinite(summaryPrice) ? (
                  <div className="flex min-w-0 flex-col justify-between md:flex-row md:items-start">
                    <span className="text-muted-foreground">{t('activateSummaryPrice')}</span>
                    <span className="font-semibold text-foreground">{summaryPrice.toFixed(2)} ₾</span>
                  </div>
                ) : null}
              </div>
            )
          })()}

          <AlertDialogFooter>
            <AlertDialogCancel disabled={activateMutation.isPending}>
              {t('activateConfirmCancel')}
            </AlertDialogCancel>
            <AlertDialogAction
              disabled={activateMutation.isPending}
              onClick={handleActivate}
            >
              {activateMutation.isPending ? t('activating') : t('activateConfirmAction')}
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>

      {/* Модальное окно успешной активации */}
      <ActivationSuccessModal
        open={showSuccessModal && Boolean(activationData)}
        redemptionCode={activationData?.redemptionCode ?? ''}
        lockedPrice={activationData?.lockedPrice ?? ''}
        onClose={() => setShowSuccessModal(false)}
        copySuccessMessage={tExperience('copied')}
        copyErrorMessage={tExperience('copyFailed')}
        t={t}
      />
    </div>
  )
}

function CertificateDetailSkeleton() {
  return (
    <div className="space-y-8">
      <div className="grid gap-6 sm:grid-cols-2">
        <div className="h-32 animate-pulse rounded-[var(--radius-lg)] bg-muted" />
        <div className="h-32 animate-pulse rounded-[var(--radius-lg)] bg-muted" />
      </div>
      <div className="h-28 animate-pulse rounded-[var(--radius-lg)] bg-muted" />
      <div className="h-40 animate-pulse rounded-[var(--radius-lg)] bg-muted" />
      <div className="h-36 animate-pulse rounded-[var(--radius-lg)] bg-muted" />
    </div>
  )
}

type ActivationSuccessModalProps = {
  open: boolean
  redemptionCode: string
  lockedPrice: string
  onClose: () => void
  copySuccessMessage: string
  copyErrorMessage: string
  t: (key: string) => string
}

function ActivationSuccessModal({
  open,
  redemptionCode,
  lockedPrice,
  onClose,
  copySuccessMessage,
  copyErrorMessage,
  t,
}: ActivationSuccessModalProps) {
  if (!redemptionCode || !lockedPrice) {
    return null
  }

  return (
    <AlertDialog open={open} onOpenChange={(nextOpen) => {
      if (!nextOpen) {
        onClose()
      }
    }}>
      <AlertDialogContent>
        <AlertDialogHeader>
          <AlertDialogTitle>🎉 {t('activateSuccessTitle')}</AlertDialogTitle>
          <AlertDialogDescription>{t('hintAfterActivation')}</AlertDialogDescription>
        </AlertDialogHeader>

        <div className="space-y-4">
          <div className="space-y-2">
            <p className="text-sm text-muted-foreground">{t('redemptionCode')}</p>
            <div className="flex items-center gap-2">
              <Input
                type="text"
                value={redemptionCode}
                readOnly
                onFocus={(event) => event.currentTarget.select()}
                className="h-11 font-mono text-lg font-semibold text-brand"
              />
              <CopyButton
                text={redemptionCode}
                ariaLabel={t('redemptionCode')}
                successMessage={copySuccessMessage}
                errorMessage={copyErrorMessage}
                className="h-11 w-11 rounded-md"
              />
            </div>
          </div>

          <div>
            <p className="mb-1 text-sm text-muted-foreground">{t('lockedPrice')}</p>
            <p className="text-xl font-semibold text-foreground">{lockedPrice} ₾</p>
          </div>
        </div>

        <AlertDialogFooter>
          <AlertDialogAction onClick={onClose} className="w-full bg-brand text-brand-foreground hover:bg-brand/90">
            {t('closeModal')}
          </AlertDialogAction>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  )
}
