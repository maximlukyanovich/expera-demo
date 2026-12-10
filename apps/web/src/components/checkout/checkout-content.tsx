'use client'

import {
  useEffect,
  useMemo,
  useRef,
  useState
} from 'react'
import {
  useSearchParams
} from 'next/navigation'
import {
  NextIntlClientProvider,
  useLocale,
  useMessages,
  useTranslations,
} from 'next-intl'
import {
  ShoppingBag, ChevronRight, Eye, AlertCircle, CheckCircle2
} from 'lucide-react'
import type { components } from '@gifts/types'
import {
  addMonths, formatISO
} from 'date-fns'

import { AppLink } from '@/components/ui/app-link'
import { CroppedImage } from '@/components/ui/cropped-image'
import { Button } from '@/components/ui/button'
import { Checkbox } from '@/components/ui/checkbox'
import { InfoNotice } from '@/components/ui/info-notice'
import { InfoTooltip } from '@/components/ui/info-tooltip'
import { Badge } from '@/components/ui/badge'
import { Input } from '@/components/ui/input'
import { Textarea } from '@/components/ui/textarea'
import { CollapseSection } from '@/components/ui/collapse-section'
import { DateTimePicker } from '@/components/ui/date-time-picker'
import { Breadcrumbs } from '@/components/ui/breadcrumbs'
import { useBreadcrumbItems } from '@/components/ui/use-breadcrumb-items'
import { ExperienceVariantPicker } from '@/components/catalog/experience-variant-picker'
import { CheckoutSellerDetails } from '@/components/checkout/seller-details'
import { useVariantSelection } from '@/components/catalog/use-variant-selection'
import {
  buildCheckoutParams,
  CHECKOUT_PARAM_DURATION,
} from '@/lib/checkout-url'
import {
  TurnstileWidget,
  type TurnstileWidgetHandle,
} from '@/components/ui/turnstile-widget'
import { ZoomPanFit } from '@/components/ui/zoom-pan-fit'
import { LocalePicker } from '@/components/locale-picker'
import {
  Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle, DialogClose
} from '@/components/ui/dialog'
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
import type { ExperienceDetailResponse } from '@/lib/api/gifts-api'
import {
  getPaymentsMode, purchaseCertificate, startCheckoutPayment
} from '@/lib/api/gifts-api'
import { pickI18nString } from '@/lib/i18n/pick-i18n'
import { experienceTitleWithCity } from '@/lib/experience/title-with-city'
import {
  CertificateCard, isSafePrintDescription
} from '@/components/certificates/certificate-card'
import { trackEvent } from '@/components/analytics/track-event'
import {
  searchParamsToQueryParams,
  useRouter
} from '@/i18n/navigation'
import { useDemoMode } from '@/lib/hooks/use-demo-mode'
import {
  readCheckoutRetry,
  saveCheckoutRetry,
} from '@/lib/checkout-retry'
import { isLocale } from '@/i18n/routing'
import { useFormValidationUX } from '@/lib/forms/use-form-validation-ux'

// ─── Типы ─────────────────────────────────────────────────────────────────────
type ExperienceOption = components['schemas']['ExperienceOption']
type LocaleEnum = components['schemas']['LocaleEnum']

type FormState = {
  buyerEmail: string
  sameRecipient: boolean
  recipientEmail: string
  recipientName: string
  senderMessage: string
  certificateLocale: LocaleEnum
  validFrom: Date | null
  earlyPerformanceConsent: boolean
}

type FormErrors = Partial<Record<keyof FormState, string>>

type SuccessData = {
  publicId: string
  buyerEmail: string
  recipientEmail: string
  validFrom: Date
}

type Props = {
  locale: LocaleEnum
  experience: ExperienceDetailResponse
  selectedOption: ExperienceOption | null
}

const SENDER_MESSAGE_MAX_LENGTH = 150

// Порядок обхода при неуспешном сабмите — сверху вниз по форме.
const FIELD_ORDER: Array<keyof FormErrors> = [
  'buyerEmail',
  'recipientEmail',
  'recipientName',
  'senderMessage',
]
const FIELD_ID_BY_NAME: Record<string, string> = {
  buyerEmail: 'buyerEmail',
  recipientEmail: 'recipientEmail',
  recipientName: 'recipientName',
  senderMessage: 'senderMessage',
}

// ─── Валидация email ──────────────────────────────────────────────────────────
function isValidEmail(value: string): boolean {
  return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value)
}

// ─── Компонент ────────────────────────────────────────────────────────────────
export function CheckoutContent({
  locale, experience, selectedOption: initialSelectedOption
}: Props) {
  const t = useTranslations('checkout')
  const tExperience = useTranslations('experience')
  const breadcrumbItems = useBreadcrumbItems()
  const router = useRouter()
  const searchParams = useSearchParams()

  const isDemoMode = useDemoMode()

  const [
    paymentsMode,
    setPaymentsMode
  ] = useState<'stub' | 'provider' | null>(null)


  useEffect(() => {
    let cancelled = false

    getPaymentsMode()
      .then((result) => {
        if (cancelled) {
          return
        }
        setPaymentsMode(result.mode)
      })
      .catch(() => {
        // Не блокируем checkout, если endpoint недоступен.
      })

    return () => {
      cancelled = true
    }
  }, [])

  const title = pickI18nString(
    experience.title_i18n as Record<string, string | null>,
    locale,
    experience.title
  )

  const groupSlugs = useMemo(
    () => (experience.option_groups ?? [])
      .map((group) => group.slug)
      .filter((slug): slug is string => Boolean(slug)),
    [experience.option_groups]
  )

  // Каскад выбора: состояние и деривация — в хуке, здесь только синхронизация с URL.
  const variant = useVariantSelection({
    options: experience.options,
    optionGroups: experience.option_groups,
    initialOptionId: initialSelectedOption ? String(initialSelectedOption.id) : null,
  })

  const selectedOption = variant.selectedOption

  const canonicalParams = useMemo(
    () => buildCheckoutParams(experience.slug, selectedOption, experience.option_groups),
    [
      experience.slug,
      experience.option_groups,
      selectedOption
    ]
  )

  // Ссылка описывает выбранную комбинацию по одной оси на параметр. Переписываем
  // только при расхождении, иначе router.replace зациклится сам на себя.
  useEffect(() => {
    if (!selectedOption) {
      return
    }

    const next = new URLSearchParams(searchParams.toString())
    let changed = false

    for (const [
      key,
      value
    ] of Object.entries(canonicalParams)) {
      if (next.get(key) !== value) {
        next.set(key, value)
        changed = true
      }
    }

    // Оси, которых у комбинации нет, из ссылки убираем: иначе `duration` от
    // прошлого выбора остался бы висеть.
    for (const key of [
      CHECKOUT_PARAM_DURATION,
      ...groupSlugs
    ]) {
      if (!(key in canonicalParams) && next.has(key)) {
        next.delete(key)
        changed = true
      }
    }

    if (!changed) {
      return
    }

    router.replace({
      pathname: '/checkout',
      query: searchParamsToQueryParams(next),
    }, {
      locale,
      scroll: false,
    })
  }, [
    canonicalParams,
    groupSlugs,
    locale,
    router,
    searchParams,
    selectedOption,
  ])

  function handleSelectOption(axisId: string, value: string) {
    variant.select(axisId, value)

    trackEvent('checkout_option_change', {
      experience_slug: experience.slug,
      experience_option_id: variant.selectedOptionId,
      person_count: selectedOption?.person_count ?? null,
      duration_minutes: selectedOption?.duration_minutes ?? null,
      variant_value: selectedOption?.group_value_id ?? null,
      currency: 'GEL',
      value: variant.totalPrice ?? undefined,
    })
  }

  // Цена выбранной комбинации; без выбора — базовая цена услуги.
  const price = variant.totalPrice ?? (experience.promo_price_gel
    ? parseFloat(experience.promo_price_gel)
    : parseFloat(experience.price_gel))

  const beginCheckoutTrackedRef = useRef<string | null>(null)

  useEffect(() => {
    // На случай прямого захода на /checkout без клика из каталога/услуги.
    // Отправляем один раз на experience.
    if (beginCheckoutTrackedRef.current === experience.slug) return
    beginCheckoutTrackedRef.current = experience.slug

    const value = Number.isFinite(price) ? price : undefined

    trackEvent('begin_checkout', {
      source: 'checkout_page',
      experience_slug: experience.slug,
      experience_option_id: selectedOption?.id ?? null,
      person_count: selectedOption?.person_count ?? null,
      currency: 'GEL',
      value,
      items: [
        {
          item_id: experience.slug,
          item_name: title,
          price: value,
          person_count: selectedOption?.person_count ?? null,
        },
      ],
    })
  }, [
    experience.slug,
    price,
    selectedOption?.id,
    selectedOption?.person_count,
    title,
  ])

  const [
    form,
    setForm
  ] = useState<FormState>({
    buyerEmail: '',
    sameRecipient: true,
    recipientEmail: '',
    recipientName: '',
    senderMessage: '',
    certificateLocale: locale,
    validFrom: null,
    earlyPerformanceConsent: false,
  })

  // Возврат после неудачной оплаты: подставляем данные, введённые до перехода
  // в банк (lib/checkout-retry). Только после монтирования — sessionStorage на
  // сервере нет, а начальное состояние должно совпасть с серверным рендером.
  // Снапшот здесь не удаляем: рефреш чекаута или повторный «Попробовать снова»
  // со страницы возврата должны снова найти данные. Его снимает успешная оплата
  // (страница возврата), а новая попытка перезаписывает.
  useEffect(() => {
    const snapshot = readCheckoutRetry(experience.slug)
    if (!snapshot) return

    const saved = snapshot.form
    const validFrom = saved.validFrom ? new Date(saved.validFrom) : null
    setForm((prev) => ({
      ...prev,
      buyerEmail: saved.buyerEmail,
      sameRecipient: saved.sameRecipient,
      recipientEmail: saved.recipientEmail,
      recipientName: saved.recipientName,
      senderMessage: saved.senderMessage,
      certificateLocale: isLocale(saved.certificateLocale) ? saved.certificateLocale : prev.certificateLocale,
      // Дата, которая успела пройти, превратилась бы в ошибку валидации — тогда «сразу».
      validFrom: validFrom && validFrom.getTime() > Date.now() ? validFrom : null,
    }))
  }, [experience.slug])

  // Чекбокс раннего оказания показывается, только когда дата начала действия
  // попадает в 14-дневное окно права отказа (или не указана — тогда действие
  // начинается сразу). Для более поздних дат согласие не имеет смысла.
  const showEarlyPerformanceConsent = !form.validFrom
    || form.validFrom.getTime() <= Date.now() + 14 * 24 * 60 * 60 * 1000
  const [
    errors,
    setErrors
  ] = useState<FormErrors>({})
  const {
    submitValidationError,
    setSubmitValidationError,
    submitError,
    setSubmitError,
    registerErrorNode,
    onInvalidSubmit,
  } = useFormValidationUX()
  const [
    submitting,
    setSubmitting
  ] = useState(false)
  const [
    success,
    setSuccess
  ] = useState<SuccessData | null>(null)
  const [
    previewOpen,
    setPreviewOpen
  ] = useState(false)
  const [
    confirmOpen,
    setConfirmOpen
  ] = useState(false)
  const [
    successRedirectCountdown,
    setSuccessRedirectCountdown
  ] = useState(10)
  const [
    captchaToken,
    setCaptchaToken
  ] = useState<string | null>(null)
  const turnstileRef = useRef<TurnstileWidgetHandle>(null)

  function formatUiDateTime(value: Date): string {
    try {
      return new Intl.DateTimeFormat(locale, {
        year: 'numeric',
        month: '2-digit',
        day: '2-digit',
        hour: '2-digit',
        minute: '2-digit',
      }).format(value)
    } catch {
      return value.toISOString()
    }
  }

  // ─── Изменение полей ────────────────────────────────────────────────────────
  function handleChange<K extends keyof FormState>(key: K, value: FormState[K]) {
    setForm((prev) => ({
      ...prev,
      [key]: value
    }))
    setErrors((prev) => ({
      ...prev,
      [key]: undefined
    }))
    setSubmitValidationError(null)
  }

  // ─── Валидация ──────────────────────────────────────────────────────────────
  function validate(): FormErrors {
    const errs: FormErrors = {}
    if (!form.buyerEmail.trim()) {
      errs.buyerEmail = t('validation.buyerEmailRequired')
    } else if (!isValidEmail(form.buyerEmail)) {
      errs.buyerEmail = t('validation.buyerEmailInvalid')
    }
    if (!form.sameRecipient) {
      if (!form.recipientEmail.trim()) {
        errs.recipientEmail = t('validation.recipientEmailRequired')
      } else if (!isValidEmail(form.recipientEmail)) {
        errs.recipientEmail = t('validation.recipientEmailInvalid')
      }
    }
    if (form.senderMessage.length > SENDER_MESSAGE_MAX_LENGTH) {
      errs.senderMessage = t('validation.senderMessageTooLong', { max: SENDER_MESSAGE_MAX_LENGTH })
    }
    return errs
  }

  useEffect(() => {
    if (!success) {
      setSuccessRedirectCountdown(10)
      return
    }

    const redirectTimer = window.setTimeout(() => {
      const qs = new URLSearchParams({
        from: 'payment',
        re: success.recipientEmail,
        be: success.buyerEmail,
        vf: success.validFrom.toISOString(),
      })
      router.push(`/certificates/${success.publicId}?${qs}`, {
        locale,
      })
    }, 10_000)

    const tickTimer = window.setInterval(() => {
      setSuccessRedirectCountdown((current) => {
        if (current <= 1) {
          window.clearInterval(tickTimer)
          return 0
        }
        return current - 1
      })
    }, 1_000)

    return () => {
      window.clearTimeout(redirectTimer)
      window.clearInterval(tickTimer)
    }
  }, [
    locale,
    router,
    success,
  ])

  // ─── Submit: валидация → открыть диалог подтверждения ──────────────────────
  function handleSubmit(e: React.FormEvent) {
    e.preventDefault()
    setSubmitError(null)
    setSubmitValidationError(null)

    const errs = validate()
    if (Object.keys(errs).length > 0) {
      setErrors(errs)
      onInvalidSubmit({
        fieldErrors: errs,
        summaryMessage: t('validation.formHasErrors'),
        fieldOrder: FIELD_ORDER,
        fieldIdByName: FIELD_ID_BY_NAME,
      })
      return
    }

    setConfirmOpen(true)

    trackEvent('checkout_submit', {
      experience_slug: experience.slug,
      experience_option_id: selectedOption?.id ?? null,
      person_count: selectedOption?.person_count ?? null,
      currency: 'GEL',
      value: Number.isFinite(price) ? price : undefined,
    })
  }

  // ─── Подтверждённая оплата ───────────────────────────────────────────────────
  async function handleConfirmedPay() {
    setConfirmOpen(false)
    setSubmitting(true)

    trackEvent('purchase_attempt', {
      experience_slug: experience.slug,
      experience_option_id: selectedOption?.id ?? null,
      person_count: selectedOption?.person_count ?? null,
      currency: 'GEL',
      value: Number.isFinite(price) ? price : undefined,
    })

    try {
      const resolvedRecipientEmail = form.sameRecipient ? form.buyerEmail : form.recipientEmail
      const resolvedValidFrom = form.validFrom ?? new Date()

      let resolvedPaymentsMode = paymentsMode
      if (!resolvedPaymentsMode) {
        try {
          const modeResult = await getPaymentsMode()
          resolvedPaymentsMode = modeResult.mode
          if (paymentsMode !== modeResult.mode) {
            setPaymentsMode(modeResult.mode)
          }
        } catch {
          // Если не удалось определить режим — fallback на старое поведение (payments/start сам вернёт mode).
        }
      }

      if (resolvedPaymentsMode === 'stub') {
        const purchaseResult = await purchaseCertificate({
          experience_slug: experience.slug,
          experience_option_id: selectedOption?.id ?? null,
          buyer_email: form.buyerEmail,
          recipient_same_as_buyer: form.sameRecipient,
          recipient_email: resolvedRecipientEmail,
          recipient_name: form.recipientName || '',
          sender_message: form.senderMessage || '',
          locale: form.certificateLocale,
          valid_from: form.validFrom ? formatISO(form.validFrom) : undefined,
          captcha_token: captchaToken ?? '',
        })

        setSuccess({
          publicId: String(purchaseResult.public_id),
          buyerEmail: form.buyerEmail,
          recipientEmail: resolvedRecipientEmail,
          validFrom: resolvedValidFrom,
        })
        return
      }

      const result = await startCheckoutPayment({
        experience_slug: experience.slug,
        experience_option_id: selectedOption?.id ?? null,
        buyer_email: form.buyerEmail,
        recipient_same_as_buyer: form.sameRecipient,
        recipient_email: resolvedRecipientEmail,
        recipient_name: form.recipientName || undefined,
        sender_message: form.senderMessage || undefined,
        locale: form.certificateLocale,
        valid_from: form.validFrom ? formatISO(form.validFrom) : undefined,
        early_performance_consent:
          showEarlyPerformanceConsent && form.earlyPerformanceConsent ? true : undefined,
        captcha_token: captchaToken ?? '',
      })

      if (result.mode === 'stub') {
        if (paymentsMode !== 'stub') {
          setPaymentsMode('stub')
        }
        setSuccess({
          publicId: String(result.certificate_public_id),
          buyerEmail: form.buyerEmail,
          recipientEmail: resolvedRecipientEmail,
          validFrom: resolvedValidFrom,
        })
        return
      }

      if (result.mode === 'provider' && result.redirect_url) {
        if (paymentsMode !== 'provider') {
          setPaymentsMode('provider')
        }
        saveCheckoutRetry({
          experienceSlug: experience.slug,
          query: searchParams.toString(),
          form: {
            buyerEmail: form.buyerEmail,
            sameRecipient: form.sameRecipient,
            recipientEmail: form.recipientEmail,
            recipientName: form.recipientName,
            senderMessage: form.senderMessage,
            certificateLocale: form.certificateLocale,
            validFrom: form.validFrom ? form.validFrom.toISOString() : null,
          },
        })
        window.location.assign(result.redirect_url)
        return
      }

      setSubmitError(t('errorDescription'))
      // Любая «недопрошедшая» ветка — токен Turnstile уже потрачен на siteverify,
      // следующая попытка должна получить новый.
      turnstileRef.current?.reset()
      setCaptchaToken(null)
    } catch {
      setSubmitError(t('errorDescription'))

      turnstileRef.current?.reset()
      setCaptchaToken(null)

      trackEvent('purchase_error', {
        experience_slug: experience.slug,
      })
    } finally {
      setSubmitting(false)
    }
  }

  // ─── Превью-данные ──────────────────────────────────────────────────────────
  // Предпросмотр рендерится в выбранном «языке сертификата» — название и описание
  // услуги берём в этом языке, а не в языке интерфейса (тексты карточки — через провайдер ниже).
  const previewCertTitle = experienceTitleWithCity(
    pickI18nString(
      experience.title_i18n as Record<string, string | null>,
      form.certificateLocale,
      experience.title
    ),
    experience.city_locative_i18n,
    form.certificateLocale
  )
  const rawPreviewCertDescription = experience.short_description
    ? pickI18nString(
      experience.short_description_i18n as Record<string, string> | undefined,
      form.certificateLocale,
      experience.short_description
    )
    : ''
  const previewCertDescription = rawPreviewCertDescription && isSafePrintDescription(rawPreviewCertDescription)
    ? rawPreviewCertDescription
    : null

  // ─── Render ─────────────────────────────────────────────────────────────────
  return (
    <>
      {/* Крошки как на странице услуги, плюс шаг оформления: покупатель приходит
          сюда из карточки и должен видеть путь назад к услуге и к каталогу. */}
      <Breadcrumbs
        items={[
          breadcrumbItems.home(locale),
          breadcrumbItems.catalog(locale),
          breadcrumbItems.experience(locale, experience.slug, title),
          breadcrumbItems.checkout(),
        ]}
      />

      {/* Заголовок */}
      <div className="mb-8">
        <h1 className="text-2xl font-bold md:text-3xl">{t('title')}</h1>
      </div>

      <div className="grid gap-8 lg:grid-cols-[1fr_420px]">
        {/* ── Форма ─────────────────────────────────────────────────────── */}
        <form id="checkout-form" onSubmit={handleSubmit} noValidate className="space-y-6">
          <div className="rounded-lg border border-border bg-card p-6 space-y-5">
            <h2 className="text-lg font-semibold">{t('formTitle')}</h2>

            {/* Email покупателя */}
            <div className="space-y-1.5">
              <label htmlFor="buyerEmail" className="block text-sm font-medium text-foreground">
                {t('buyerEmailLabel')} <span className="text-destructive">*</span>
              </label>
              <Input
                id="buyerEmail"
                type="email"
                name="buyerEmail"
                value={form.buyerEmail}
                onChange={(e) => handleChange('buyerEmail', e.target.value)}
                placeholder={t('buyerEmailPlaceholder')}
                aria-invalid={Boolean(errors.buyerEmail)}
                disabled={submitting}
                autoComplete="email"
              />
              {errors.buyerEmail ? (
                <p className="text-xs text-destructive">{errors.buyerEmail}</p>
              ) : (
                <p className="text-xs text-muted-foreground">{t('buyerEmailHint')}</p>
              )}
            </div>

            {/* Чекбокс: получатель = я */}
            <Checkbox
              label={t('recipientSameCheckbox')}
              checked={form.sameRecipient}
              onChange={(checked) => handleChange('sameRecipient', checked)}
              disabled={submitting}
            />

            {/* Email получателя — плавное раскрытие */}
            <CollapseSection open={!form.sameRecipient}>
              <div className="space-y-1.5 pt-1">
                <label htmlFor="recipientEmail" className="block text-sm font-medium text-foreground">
                  {t('recipientEmailLabel')} <span className="text-destructive">*</span>
                </label>
                <Input
                  id="recipientEmail"
                  type="email"
                  name="recipientEmail"
                  value={form.recipientEmail}
                  onChange={(e) => handleChange('recipientEmail', e.target.value)}
                  placeholder={t('recipientEmailPlaceholder')}
                  aria-invalid={Boolean(errors.recipientEmail)}
                  disabled={submitting}
                  autoComplete="email"
                />
                {errors.recipientEmail ? (
                  <p className="text-xs text-destructive">{errors.recipientEmail}</p>
                ) : (
                  <p className="text-xs text-muted-foreground">{t('recipientEmailHint')}</p>
                )}
              </div>
            </CollapseSection>

            {/* Имя получателя */}
            <div className="space-y-1.5">
              <div className="flex items-center gap-1.5">
                <label htmlFor="recipientName" className="text-sm font-medium text-foreground">
                  {t('recipientNameLabel')}
                </label>
                <InfoTooltip
                  content={t('recipientNameHint')}
                  ariaLabel={t('recipientNameHintAria')}
                />
              </div>
              <Input
                id="recipientName"
                type="text"
                name="recipientName"
                value={form.recipientName}
                onChange={(e) => handleChange('recipientName', e.target.value)}
                placeholder={t('recipientNamePlaceholder')}
                disabled={submitting}
                autoComplete="name"
              />
            </div>

            {/* Сообщение от дарителя */}
            <div className="space-y-1.5">
              <div className="flex items-center gap-1.5">
                <label htmlFor="senderMessage" className="text-sm font-medium text-foreground">
                  {t('senderMessageLabel')}
                </label>
                {/* Свободное поле — единственное место, куда покупатель может внести
                    данные особой категории о третьем лице (здоровье, вероисповедание).
                    Обрабатывать их у нас нет основания, поэтому оговорка нужна; держим
                    её под «i», чтобы не превращать покупку подарка в предупреждение. */}
                <InfoTooltip
                  content={t('senderMessageSensitiveHint')}
                  ariaLabel={t('senderMessageSensitiveHintAria')}
                />
              </div>
              <Textarea
                id="senderMessage"
                name="senderMessage"
                value={form.senderMessage}
                // Перенос строки ломает вёрстку карточки сертификата — и в
                // предпросмотре, и в PDF. Enter гасим, вставленный многострочный
                // текст схлопываем в одну строку: поле и так переносит по ширине.
                onKeyDown={(e) => {
                  if (e.key === 'Enter') {
                    e.preventDefault()
                  }
                }}
                onChange={(e) => handleChange(
                  'senderMessage',
                  e.target.value.replace(/\s*[\r\n]+\s*/g, ' ')
                )}
                placeholder={t('senderMessagePlaceholder')}
                disabled={submitting}
                rows={3}
                maxLength={SENDER_MESSAGE_MAX_LENGTH}
              />
              <div className="flex items-center justify-between gap-3">
                {errors.senderMessage ? (
                  <p className="text-xs text-destructive">{errors.senderMessage}</p>
                ) : (
                  <p className="text-xs text-muted-foreground">
                    {t('senderMessageMaxHint', { max: SENDER_MESSAGE_MAX_LENGTH })}
                  </p>
                )}
                <span className="shrink-0 text-xs tabular-nums text-muted-foreground">
                  {form.senderMessage.length}/{SENDER_MESSAGE_MAX_LENGTH}
                </span>
              </div>
            </div>

            {/* Язык сертификата */}
            <div className="space-y-1.5">
              <label className="block text-sm font-medium text-foreground">
                {t('certificateLanguageLabel')}
              </label>
              <LocalePicker
                value={form.certificateLocale}
                onChange={(nextLocale) => handleChange('certificateLocale', nextLocale as LocaleEnum)}
                disabled={submitting}
              />
              <p className="text-xs text-muted-foreground">{t('certificateLanguageHint')}</p>
            </div>

            {/* Дата и время отправки получателю */}
            <div className="space-y-1.5">
              <label className="block text-sm font-medium text-foreground">
                {t('validFromLabel')}
              </label>
              <DateTimePicker
                value={form.validFrom}
                onChange={(value) => handleChange('validFrom', value)}
                locale={locale}
                placeholder={t('selectDatePlaceholder')}
                minDate={new Date()}
              />
              <p className="text-xs text-muted-foreground">{t('validFromHint')}</p>
            </div>

            {/* Согласие на раннее оказание: право отказа действует 14 дней с
                покупки, и если дата начала попадает в это окно, услуга может
                быть оказана до его истечения. Без явного согласия покупателя
                право отказа не прекращается ранним оказанием (закон о правах
                потребителей), поэтому фиксируем согласие отдельной галочкой.
                Не предотмечена и покупку не блокирует. */}
            {showEarlyPerformanceConsent ? (
              <Checkbox
                checked={form.earlyPerformanceConsent}
                onChange={(value) => handleChange('earlyPerformanceConsent', value)}
                disabled={submitting}
                label={t('earlyPerformanceConsentLabel')}
                labelClassName="items-start"
                data-testid="checkout-early-performance"
              />
            ) : null}
          </div>

          {/* Примечание о доступе */}
          <p className="text-sm text-muted-foreground">{t('accessNote')}</p>

          <TurnstileWidget
            ref={turnstileRef}
            onTokenChange={setCaptchaToken}
            action="checkout"
          />
        </form>

        {/* ── Сводка заказа + кнопки управления ─────────────────────────────── */}
        <aside className="space-y-4">
          <div className="rounded-lg border border-border bg-card overflow-hidden">
            {/* Обложка (с общим плейсхолдером, если у услуги нет изображения) */}
            <div className="relative aspect-video w-full overflow-hidden">
              <CroppedImage
                src={experience.cover_image_url}
                alt={title}
                positionY={experience.cover_image_position_y}
                sizes="(max-width: 1024px) 100vw, 380px"
              />
            </div>

            <div className="p-5 space-y-4">
              <h2 className="font-semibold text-base text-muted-foreground">
                {t('orderSummaryTitle')}
              </h2>

              <div className="space-y-2 text-sm">
                <div className="font-semibold text-foreground text-base leading-snug">
                  {title}
                </div>

                <ExperienceVariantPicker
                  groups={variant.groups}
                  onSelect={handleSelectOption}
                  testIdPrefix="checkout-variant"
                />

                {variant.summary ? (
                  <div className="flex items-start justify-between gap-3 text-muted-foreground">
                    <span className="shrink-0">{tExperience('variantSummaryLabel')}</span>
                    <span className="text-right text-foreground">{variant.summary}</span>
                  </div>
                ) : null}

                {/* Данные продавца: раскрываем исполнителя до оплаты (Оператор —
                    раскрытый агент Партнёра). То же наименование пойдёт в инвойс. */}
                <CheckoutSellerDetails
                  legalName={experience.partner_legal_name}
                  taxId={experience.partner_tax_id}
                  legalAddress={experience.partner_legal_address}
                />

                <div className="flex items-center justify-between border-t border-border pt-3 mt-3">
                  <span className="font-medium text-foreground">{t('priceLabel')}</span>
                  <span className="text-xl font-bold text-foreground">
                    {price.toFixed(2)} {t('currency')}
                  </span>
                </div>

                <div className="flex items-center justify-between text-muted-foreground">
                  <span>{t('validityLabel')}</span>
                  <Badge variant="secondary">{t('validity')}</Badge>
                </div>
              </div>
            </div>
          </div>

          {/* Кнопки управления */}
          <div className="flex flex-col gap-3">
            <Button
              type="button"
              variant="outline"
              className="w-full gap-2"
              onClick={() => {
                setPreviewOpen(true)
                trackEvent('checkout_preview_open', {
                  experience_slug: experience.slug,
                  experience_option_id: selectedOption?.id ?? null,
                  person_count: selectedOption?.person_count ?? null,
                  currency: 'GEL',
                  value: Number.isFinite(price) ? price : undefined,
                })
              }}
            >
              <Eye className="h-4 w-4" />
              {t('previewButton')}
            </Button>

            <Button
              type="submit"
              form="checkout-form"
              size="lg"
              className="w-full gap-2"
              disabled={submitting}
              data-testid="checkout-submit"
            >
              <ShoppingBag className="h-5 w-5" />
              {submitting ? t('submitting') : `${t('submitButton')} — ${price.toFixed(2)} ₾`}
            </Button>

            {submitValidationError ? (
              <InfoNotice
                ref={registerErrorNode}
                role="alert"
                variant="destructive"
                className="md:hidden"
                icon={<AlertCircle className="h-4 w-4" />}
              >
                {submitValidationError}
              </InfoNotice>
            ) : null}

            {/* Оплата и принятие условий (инфо-блок под кнопкой).
                Обязательное до-оплатное раскрытие (услуга, цена, срок) показано
                в сводке заказа выше — здесь только способ оплаты и ссылки на
                оферту с политикой возврата. */}
            <InfoNotice variant="info" icon={<AlertCircle className="h-4 w-4" />}>
              <div className="space-y-2">
                {!(isDemoMode && paymentsMode === 'stub') && (
                  <p>
                    {paymentsMode === null
                      ? t('paymentNoticeLoading')
                      : paymentsMode === 'stub'
                        ? t('paymentNoticeStub')
                        : t('paymentNoticeProvider')}
                  </p>
                )}
                <p>
                  {t.rich('legalAcceptance', {
                    offer: (chunks) => <AppLink href="/offer" newTab>{chunks}</AppLink>,
                    refund: (chunks) => <AppLink href="/refund" newTab>{chunks}</AppLink>,
                  })}
                </p>
              </div>
            </InfoNotice>

            {/* Ошибки оплаты/API (в самом низу) */}
            {submitError && (
              <InfoNotice
                ref={registerErrorNode}
                role="alert"
                variant="destructive"
                icon={<AlertCircle className="h-4 w-4" />}
              >
                {submitError}
              </InfoNotice>
            )}
          </div>
        </aside>
      </div>
      {/* ── Диалог подтверждения оплаты ────────────────────────────────────── */}
      <AlertDialog open={confirmOpen} onOpenChange={setConfirmOpen}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>{t('confirmTitle')}</AlertDialogTitle>
            <AlertDialogDescription>
              {t('confirmDescription', { price: price.toFixed(2) })}
            </AlertDialogDescription>
          </AlertDialogHeader>

          {/* Краткая сводка */}
          <div className="rounded-md border border-border bg-muted/30 px-4 py-3 text-sm space-y-1 min-w-0">
            <div className="flex min-w-0 flex-col justify-between md:flex-row md:items-start">
              <span className="text-muted-foreground">{t('orderSummaryTitle')}</span>
              <span className="min-w-0 max-w-full wrap-break-word font-medium text-foreground md:max-w-[55%] md:text-right">{title}</span>
            </div>
            <div className="flex min-w-0 flex-col justify-between md:flex-row">
              <span className="text-muted-foreground">{t('priceLabel')}</span>
              <span className="font-semibold text-foreground">{price.toFixed(2)} ₾</span>
            </div>
            <div className="flex min-w-0 flex-col justify-between md:flex-row md:items-start">
              <span className="text-muted-foreground">{t('buyerEmailLabel')}</span>
              <span className="min-w-0 max-w-full break-all font-medium text-foreground md:max-w-[55%] md:text-right">{form.buyerEmail}</span>
            </div>
            {!form.sameRecipient && form.recipientEmail ? (
              <div className="flex min-w-0 flex-col justify-between md:flex-row md:items-start">
                <span className="text-muted-foreground">{t('recipientEmailLabel')}</span>
                <span className="min-w-0 max-w-full break-all font-medium text-foreground md:max-w-[55%] md:text-right">{form.recipientEmail}</span>
              </div>
            ) : null}
            {form.validFrom ? (
              <div className="flex justify-between">
                <span className="text-muted-foreground">{t('validFromLabel')}</span>
                <span className="font-medium text-foreground">{formatUiDateTime(form.validFrom)}</span>
              </div>
            ) : null}
          </div>

          <AlertDialogFooter>
            <AlertDialogCancel disabled={submitting}>{t('confirmCancel')}</AlertDialogCancel>
            <AlertDialogAction onClick={handleConfirmedPay} disabled={submitting} data-testid="checkout-confirm-pay">
              <ShoppingBag className="h-4 w-4 mr-1.5" />
              {t('confirmPay', { price: price.toFixed(2) })}
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
      {/* ── Попап успешной оплаты (не закрывается вручную) ─────────────── */}
      <Dialog open={Boolean(success)} onOpenChange={() => undefined}>
        <DialogContent
          className="max-w-sm text-center"
          onPointerDownOutside={(e) => e.preventDefault()}
          onEscapeKeyDown={(e) => e.preventDefault()}
          hideClose
          aria-describedby={undefined}
        >
          <div className="flex flex-col items-center gap-5 py-2">
            <div className="flex h-16 w-16 items-center justify-center rounded-full bg-green-100 dark:bg-green-900/30">
              <CheckCircle2 className="h-9 w-9 text-green-600 dark:text-green-400" />
            </div>
            <div className="space-y-2">
              <DialogHeader>
                <DialogTitle className="text-xl w-full text-center">{t('successTitle')}</DialogTitle>
              </DialogHeader>
              <p className="text-sm text-muted-foreground">
                {t('successDescription', {
                  recipientEmail: success?.recipientEmail ?? '',
                  buyerEmail: success?.buyerEmail ?? '',
                  validFrom: success ? formatUiDateTime(success.validFrom) : '',
                })}
              </p>
              <p className="text-xs text-muted-foreground">
                {t('successRedirectIn', { seconds: successRedirectCountdown })}
              </p>
            </div>
            <Button
              size="lg"
              className="w-full gap-2"
              onClick={() => {
                const qs = new URLSearchParams({
                  from: 'payment',
                  re: success?.recipientEmail ?? '',
                  be: success?.buyerEmail ?? '',
                  vf: success?.validFrom.toISOString() ?? '',
                })
                router.push(`/certificates/${success?.publicId ?? ''}?${qs}`, {
                  locale,
                })
              }}
            >
              {t('successGoToCertificate')}
              <ChevronRight className="h-4 w-4" />
            </Button>
          </div>
        </DialogContent>
      </Dialog>

      {/* ── Попап предпросмотра ─────────────────────────────────────────────── */}
      <Dialog open={previewOpen} onOpenChange={setPreviewOpen}>
        <DialogContent className="max-w-none w-[min(96vw,56rem)] max-h-[92vh] overflow-hidden grid grid-rows-[auto_auto_minmax(0,1fr)_auto]">
          <DialogHeader>
            <DialogTitle>{t('previewTitle')}</DialogTitle>
          </DialogHeader>
          <DialogDescription className="sr-only">{t('previewNotice')}</DialogDescription>

          <div className="flex min-h-0 min-w-0 flex-col gap-4 py-2">
            <CertificatePreviewZoom
              enabled={previewOpen}
              content={(
                // Превью — в языке сертификата (form.certificateLocale), не интерфейса.
                // «Живой» срок: от даты отправки (или «сейчас») до +12 месяцев,
                // как считает бэк (compute_certificate_expires_at).
                <CertificateLocaleProvider locale={form.certificateLocale}>
                  <CertificateCard
                    locale={form.certificateLocale}
                    coverImageUrl={experience.cover_image_url}
                    coverPositionY={experience.cover_image_position_y}
                    experienceTitle={previewCertTitle}
                    experienceDescription={previewCertDescription}
                    recipientName={form.recipientName || undefined}
                    senderMessage={form.senderMessage || undefined}
                    amountGel={price.toFixed(2)}
                    personCount={selectedOption?.person_count ?? 1}
                    variantRows={variant.variantRows}
                    issuedAt={formatISO(form.validFrom ?? new Date(), { representation: 'date' })}
                    expiresAt={formatISO(addMonths(form.validFrom ?? new Date(), 12), { representation: 'date' })}
                  />
                </CertificateLocaleProvider>
              )}
            />

            <p className="text-xs text-muted-foreground">{t('previewNotice')}</p>
          </div>

          <DialogClose asChild>
            <Button variant="outline" className="w-full">
              {t('previewClose')}
            </Button>
          </DialogClose>
        </DialogContent>
      </Dialog>
    </>
  )
}

function CertificatePreviewZoom({
  enabled,
  content,
}: {
  enabled: boolean
  content: React.ReactNode
}) {
  return (
    <ZoomPanFit
      enabled={enabled}
      className="min-h-0 min-w-0 flex-1 w-full overflow-hidden"
    >
      <div className="inline-block min-w-max align-top">{content}</div>
    </ZoomPanFit>
  )
}

// Загрузчики каталогов сообщений по локали — для предпросмотра в языке сертификата.
// Динамический импорт: чужая локаль грузится отдельным чанком только при выборе.
const PREVIEW_MESSAGE_LOADERS: Record<LocaleEnum, () => Promise<{ default: unknown }>> = {
  ru: () => import('../../../messages/ru.json'),
  en: () => import('../../../messages/en.json'),
  ka: () => import('../../../messages/ka.json'),
}

// Оборачивает предпросмотр в провайдер сообщений выбранного языка сертификата,
// чтобы тексты карточки (идут через useTranslations) рендерились в этом языке,
// а не в языке интерфейса. Для текущей локали сайта — без дополнительной загрузки.
function CertificateLocaleProvider({
  locale,
  children,
}: {
  locale: LocaleEnum
  children: React.ReactNode
}) {
  const siteLocale = useLocale()
  const siteMessages = useMessages()
  // Для локали сайта берём готовые сообщения из провайдера (без загрузки);
  // чужую локаль подгружаем асинхронно и держим в state, помеченной своей локалью.
  const [
    loaded,
    setLoaded,
  ] = useState<{ locale: LocaleEnum; messages: typeof siteMessages } | null>(null)

  useEffect(() => {
    if (locale === siteLocale) {
      return
    }
    let cancelled = false
    PREVIEW_MESSAGE_LOADERS[locale]?.()
      .then((mod) => {
        if (!cancelled) {
          setLoaded({
            locale,
            messages: mod.default as typeof siteMessages
          })
        }
      })
      .catch(() => {})
    return () => {
      cancelled = true
    }
  }, [
    locale,
    siteLocale,
  ])

  const messages = locale === siteLocale
    ? siteMessages
    : (loaded?.locale === locale ? loaded.messages : siteMessages)

  return (
    <NextIntlClientProvider locale={locale} messages={messages}>
      {children}
    </NextIntlClientProvider>
  )
}
