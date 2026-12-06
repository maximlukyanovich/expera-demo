'use client'

import {
  useEffect, useMemo, useRef, useState
} from 'react'
import { useSearchParams } from 'next/navigation'
import { useTranslations } from 'next-intl'
import { toast } from 'sonner'

import {
  Alert,
  AlertDescription,
  AlertTitle,
} from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { DateTimePicker } from '@/components/ui/date-time-picker'
import { InfoNotice } from '@/components/ui/info-notice'
import { Input } from '@/components/ui/input'
import { RequiredAsterisk } from '@/components/ui/required-asterisk'
import { Textarea } from '@/components/ui/textarea'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import {
  TurnstileWidget,
  type TurnstileWidgetHandle,
} from '@/components/ui/turnstile-widget'
import {
  usePathname, useRouter
} from '@/i18n/navigation'
import { useFormValidationUX } from '@/lib/forms/use-form-validation-ux'
import { isValidEmail } from '@/lib/forms/validators'
import { scrollAndFocus } from '@/lib/scroll'

type Props = {
  locale: string
}

type FormState = {
  name: string
  email: string
  type: string
  message: string
  // Refund
  certificatePublicId: string
  purchaseEmail: string
  purchaseDate: string
  purchaseAmount: string
  refundReasonCategory: string
  // Partners
  companyName: string
  companyWebsite: string
  companyPhone: string
  companyCity: string
  serviceCategory: string
}

type SubmitStatus = 'idle' | 'loading' | 'success' | 'error'

const VALID_TYPES = new Set([
  'hello',
  'support',
  'refund',
  'partners',
])

const EMPTY_FORM: FormState = {
  name: '',
  email: '',
  type: '',
  message: '',
  certificatePublicId: '',
  purchaseEmail: '',
  purchaseDate: '',
  purchaseAmount: '',
  refundReasonCategory: '',
  companyName: '',
  companyWebsite: '',
  companyPhone: '',
  companyCity: '',
  serviceCategory: '',
}

function normalizeEndpoint(value: string) {
  const trimmed = value.trim()
  if (!trimmed) {
    return trimmed
  }

  // Next.js часто делает 308-редирект при завершающем '/', поэтому используем URL без него.
  return trimmed.replace(/\/+$/u, '')
}

function joinStringArray(value: unknown) {
  if (!Array.isArray(value)) {
    return null
  }

  const parts = value.filter((item): item is string => typeof item === 'string')
  return parts.length ? parts.join(' ') : null
}

async function parseServerError(response: Response) {
  const contentType = response.headers.get('content-type') ?? ''

  const fallback = {
    message: null as string | null,
    fieldErrors: {} as Record<string, string>,
  }

  if (!contentType.includes('application/json')) {
    try {
      const text = await response.text()
      return {
        ...fallback,
        message: text?.trim() ? text.trim() : null,
      }
    } catch {
      return fallback
    }
  }

  let data: unknown
  try {
    data = await response.json()
  } catch {
    return fallback
  }

  if (!data || typeof data !== 'object' || Array.isArray(data)) {
    return {
      ...fallback,
      message: typeof data === 'string' && data.trim() ? data.trim() : null,
    }
  }

  const record = data as Record<string, unknown>
  const fieldErrors: Record<string, string> = {}

  for (const [
    key,
    value
  ] of Object.entries(record)) {
    if (key === 'detail' || key === 'message') {
      continue
    }

    const listMessage = joinStringArray(value)
    if (listMessage) {
      fieldErrors[key] = listMessage
      continue
    }

    if (typeof value === 'string' && value.trim()) {
      fieldErrors[key] = value.trim()
    }
  }

  const detail = typeof record.detail === 'string' && record.detail.trim() ? record.detail.trim() : null
  const message =
    detail ??
    joinStringArray(record.message) ??
    (typeof record.message === 'string' && record.message.trim() ? record.message.trim() : null) ??
    Object.values(fieldErrors)[0] ??
    null

  return {
    message,
    fieldErrors,
  }
}

export function ContactForm({ locale }: Props) {
  const t = useTranslations('contacts')
  const tForm = useTranslations('contacts.form')
  const tRefund = useTranslations('contacts.form.refund')
  const tPartners = useTranslations('contacts.form.partners')
  const searchParams = useSearchParams()
  const router = useRouter()
  const pathname = usePathname()
  const endpoint = normalizeEndpoint(
    process.env.NEXT_PUBLIC_CONTACT_FORM_ENDPOINT ?? '/api/contact/submit'
  )

  const [
    form,
    setForm
  ] = useState<FormState>(() => {
    const initialType = searchParams.get('type') ?? ''
    // Префилл номера сертификата из deep-link кнопки «Запросить возврат» (?cert=EX-...).
    const initialCert = searchParams.get('cert') ?? ''
    return {
      ...EMPTY_FORM,
      type: VALID_TYPES.has(initialType) ? initialType : '',
      certificatePublicId: initialCert,
    }
  })
  const [
    errors,
    setErrors
  ] = useState<Record<string, string>>({})
  const [
    status,
    setStatus
  ] = useState<SubmitStatus>('idle')
  const [
    captchaToken,
    setCaptchaToken
  ] = useState<string | null>(null)
  const turnstileRef = useRef<TurnstileWidgetHandle>(null)

  const {
    submitValidationError,
    clearSubmitValidationError,
    submitError,
    setSubmitError,
    registerErrorNode,
    onInvalidSubmit,
  } = useFormValidationUX()

  // Deep-link на форму (например, кнопка «Запросить возврат» → ?type=refund): при заходе
  // плавно скроллим к разделу формы по существующему якорю #contact-form. Делаем это в JS,
  // а не хэш-ссылкой: контент формы клиентский, и на cross-page переходе якорь на момент
  // первичной загрузки ещё не смонтирован. Уважаем prefers-reduced-motion.
  useEffect(() => {
    if (!VALID_TYPES.has(searchParams.get('type') ?? '')) {
      return
    }
    const el = document.getElementById('contact-form')
    if (!el) {
      return
    }
    // Откладываем на два кадра: при клиентской навигации Next сбрасывает скролл наверх уже
    // после эффектов дочерних компонентов. rAF после пейнта гарантирует скролл к форме ПОСЛЕ
    // сброса — страница открывается сверху и плавно уезжает вниз к форме.
    let innerRaf = 0
    const outerRaf = requestAnimationFrame(() => {
      innerRaf = requestAnimationFrame(() => {
        // Фокус на первом поле — как и при клике по якорной ссылке на странице.
        scrollAndFocus(el, { block: 'start' })
      })
    })
    return () => {
      cancelAnimationFrame(outerRaf)
      cancelAnimationFrame(innerRaf)
    }
  }, [searchParams])

  const typeOptions = useMemo(
    () => (t.raw('form.types') as Array<{ value: string; label: string }>),
    [t]
  )

  const refundReasonOptions = useMemo(
    () => (tRefund.raw('reasons') as Array<{ value: string; label: string }>),
    [tRefund]
  )

  const handleChange = (field: keyof FormState, value: string) => {
    clearSubmitValidationError()
    setForm((prev) => ({
      ...prev,
      [field]: value,
    }))
  }

  const validate = () => {
    const nextErrors: Record<string, string> = {}
    const fieldOrder: string[] = [
      'name',
      'email',
      'type',
    ]
    const fieldIdByName: Record<string, string> = {
      name: 'contacts-name',
      email: 'contacts-email',
      type: 'contacts-type',
    }

    if (!form.name.trim()) {
      nextErrors.name = tForm('errors.required')
    }

    if (!form.email.trim()) {
      nextErrors.email = tForm('errors.required')
    } else if (!isValidEmail(form.email)) {
      nextErrors.email = tForm('errors.email')
    }

    if (!form.type) {
      nextErrors.type = tForm('errors.required')
    }

    if (form.type === 'refund') {
      if (!form.certificatePublicId.trim()) {
        nextErrors.certificate_public_id = tForm('errors.required')
      }
      if (!form.purchaseEmail.trim()) {
        nextErrors.purchase_email = tForm('errors.required')
      } else if (!isValidEmail(form.purchaseEmail)) {
        nextErrors.purchase_email = tForm('errors.email')
      }
      // Причина обращения и подтверждение способа возврата не блокируют отправку:
      // при законном отказе в течение 14 дней потребитель не обязан объяснять
      // причину, а требовать галочку как условие подачи запроса нельзя.
      // Обязательны только данные, идентифицирующие платёж.
      fieldOrder.push(
        'certificate_public_id',
        'purchase_email'
      )
      Object.assign(fieldIdByName, {
        certificate_public_id: 'contacts-certificate-id',
        purchase_email: 'contacts-purchase-email',
      })
    }

    if (form.type === 'partners') {
      if (!form.companyName.trim()) {
        nextErrors.company_name = tForm('errors.required')
      }
      fieldOrder.push('company_name')
      fieldIdByName.company_name = 'contacts-company-name'
    }

    if (!form.message.trim()) {
      nextErrors.message = tForm('errors.required')
    }
    fieldOrder.push('message')
    fieldIdByName.message = 'contacts-message'

    setErrors(nextErrors)

    if (Object.keys(nextErrors).length > 0) {
      onInvalidSubmit({
        fieldErrors: nextErrors,
        summaryMessage: tForm('errors.formHasErrors'),
        fieldOrder,
        fieldIdByName,
      })
    }

    return Object.keys(nextErrors).length === 0
  }

  const buildPayload = () => {
    const payload: Record<string, unknown> = {
      name: form.name.trim(),
      email: form.email.trim(),
      type: form.type,
      message: form.message.trim(),
      locale,
      captcha_token: captchaToken ?? '',
    }

    if (form.type === 'refund') {
      const certificateId = form.certificatePublicId.trim()
      const purchaseEmail = form.purchaseEmail.trim()
      const purchaseDate = form.purchaseDate.trim()
      const purchaseAmount = form.purchaseAmount.trim()

      if (certificateId) payload.certificate_public_id = certificateId
      if (purchaseEmail) payload.purchase_email = purchaseEmail
      if (purchaseDate) payload.purchase_date = purchaseDate
      if (purchaseAmount) payload.purchase_amount_gel = purchaseAmount
      if (form.refundReasonCategory) payload.refund_reason_category = form.refundReasonCategory
    }

    if (form.type === 'partners') {
      const companyName = form.companyName.trim()
      const companyWebsite = form.companyWebsite.trim()
      const companyPhone = form.companyPhone.trim()
      const companyCity = form.companyCity.trim()
      const serviceCategory = form.serviceCategory.trim()

      if (companyName) payload.company_name = companyName
      if (companyWebsite) payload.company_website = companyWebsite
      if (companyPhone) payload.company_phone = companyPhone
      if (companyCity) payload.company_city = companyCity
      if (serviceCategory) payload.service_category = serviceCategory
    }

    return payload
  }

  const handleSubmit = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    clearSubmitValidationError()
    setSubmitError(null)
    setErrors({})
    setStatus('idle')

    if (!validate()) {
      return
    }

    setStatus('loading')

    try {
      if (!endpoint) {
        throw new Error('missing-endpoint')
      }

      const response = await fetch(endpoint, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(buildPayload()),
      })

      if (!response.ok) {
        const parsed = await parseServerError(response)

        if (Object.keys(parsed.fieldErrors).length > 0) {
          setErrors(parsed.fieldErrors)
        }

        setStatus('error')
        setSubmitError(parsed.message ?? tForm('errorDescription'))
        // Turnstile-токен одноразовый — после неуспеха его надо пересобрать,
        // чтобы повторный сабмит не уходил со «сгоревшим» токеном.
        turnstileRef.current?.reset()
        setCaptchaToken(null)
        return
      }

      toast.success(tForm('successTitle'), {
        description: tForm('successDescription'),
      })

      setStatus('idle')
      setForm(EMPTY_FORM)
      turnstileRef.current?.reset()
      setCaptchaToken(null)

      // Сброс ?type=... из URL, чтобы повторная загрузка не проставляла тип автоматически.
      if (searchParams.has('type')) {
        router.replace(pathname, { scroll: false })
      }
    } catch (error) {
      setStatus('error')
      if (error instanceof Error && error.message === 'missing-endpoint') {
        setSubmitError(tForm('errors.endpointMissing'))
      } else {
        setSubmitError(tForm('errorDescription'))
      }
      turnstileRef.current?.reset()
      setCaptchaToken(null)
    }
  }

  return (
    <div id="contact-form" className="space-y-6 scroll-mt-24">
      <div>
        <h2 className="text-lg font-semibold text-foreground">
          {tForm('title')}
        </h2>
        <p className="mt-1 text-sm text-muted-foreground">
          {tForm('description')}
        </p>
      </div>

      <form className="space-y-4" onSubmit={handleSubmit}>
        <div className="grid gap-4 sm:grid-cols-2">
          <label className="block space-y-1 text-sm font-medium text-foreground">
            <span>
              {tForm('nameLabel')}
              <RequiredAsterisk />
            </span>
            <Input
              id="contacts-name"
              value={form.name}
              onChange={(event) => handleChange('name', event.target.value)}
              aria-invalid={Boolean(errors.name)}
              placeholder={tForm('namePlaceholder')}
            />
            {errors.name ? (
              <span className="block text-xs text-destructive">{errors.name}</span>
            ) : null}
          </label>

          <label className="block space-y-1 text-sm font-medium text-foreground">
            <span>
              {tForm('emailLabel')}
              <RequiredAsterisk />
            </span>
            <Input
              id="contacts-email"
              value={form.email}
              onChange={(event) => handleChange('email', event.target.value)}
              aria-invalid={Boolean(errors.email)}
              placeholder={tForm('emailPlaceholder')}
              type="email"
              inputMode="email"
            />
            {errors.email ? (
              <span className="block text-xs text-destructive">{errors.email}</span>
            ) : null}
          </label>
        </div>

        <label className="block space-y-1 text-sm font-medium text-foreground">
          <span>
            {tForm('typeLabel')}
            <RequiredAsterisk />
          </span>
          <Select value={form.type} onValueChange={(value) => handleChange('type', value)}>
            <SelectTrigger id="contacts-type" className="w-full" aria-invalid={Boolean(errors.type)}>
              <SelectValue placeholder={tForm('typePlaceholder')} />
            </SelectTrigger>
            <SelectContent>
              {typeOptions.map((option) => (
                <SelectItem key={option.value} value={option.value}>
                  {option.label}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
          {errors.type ? (
            <span className="block text-xs text-destructive">{errors.type}</span>
          ) : null}
        </label>

        {form.type === 'refund' ? (
          <div className="space-y-4">
            <h3 className="border-b border-border/60 pb-2 text-sm font-semibold text-foreground">
              {tRefund('sectionTitle')}
            </h3>

            <div className="grid gap-4 sm:grid-cols-2">
              <label className="block space-y-1 text-sm font-medium text-foreground">
                <span>
                  {tRefund('certificateIdLabel')}
                  <RequiredAsterisk />
                </span>
                <Input
                  id="contacts-certificate-id"
                  value={form.certificatePublicId}
                  onChange={(event) => handleChange('certificatePublicId', event.target.value)}
                  aria-invalid={Boolean(errors.certificate_public_id)}
                  placeholder={tRefund('certificateIdPlaceholder')}
                />
                {errors.certificate_public_id ? (
                  <span className="block text-xs text-destructive">{errors.certificate_public_id}</span>
                ) : null}
              </label>

              <label className="block space-y-1 text-sm font-medium text-foreground">
                <span>
                  {tRefund('purchaseEmailLabel')}
                  <RequiredAsterisk />
                </span>
                <Input
                  id="contacts-purchase-email"
                  value={form.purchaseEmail}
                  onChange={(event) => handleChange('purchaseEmail', event.target.value)}
                  aria-invalid={Boolean(errors.purchase_email)}
                  placeholder={tRefund('purchaseEmailPlaceholder')}
                  type="email"
                  inputMode="email"
                />
                {errors.purchase_email ? (
                  <span className="block text-xs text-destructive">{errors.purchase_email}</span>
                ) : null}
              </label>

              <label className="block space-y-1 text-sm font-medium text-foreground">
                <span>{tRefund('purchaseDateLabel')}</span>
                <DateTimePicker
                  value={form.purchaseDate ? new Date(`${form.purchaseDate}T00:00:00`) : null}
                  onChange={(date) => {
                    if (!date) {
                      handleChange('purchaseDate', '')
                      return
                    }
                    const y = date.getFullYear()
                    const m = String(date.getMonth() + 1).padStart(2, '0')
                    const d = String(date.getDate()).padStart(2, '0')
                    handleChange('purchaseDate', `${y}-${m}-${d}`)
                  }}
                  locale={locale}
                  placeholder={tRefund('purchaseDatePlaceholder')}
                  aria-invalid={Boolean(errors.purchase_date)}
                  hideTime
                  hideLabels
                />
                {errors.purchase_date ? (
                  <span className="block text-xs text-destructive">{errors.purchase_date}</span>
                ) : null}
              </label>

              <label className="block space-y-1 text-sm font-medium text-foreground">
                <span>{tRefund('purchaseAmountLabel')}</span>
                <Input
                  id="contacts-purchase-amount"
                  value={form.purchaseAmount}
                  onChange={(event) => handleChange('purchaseAmount', event.target.value)}
                  aria-invalid={Boolean(errors.purchase_amount_gel)}
                  placeholder={tRefund('purchaseAmountPlaceholder')}
                  inputMode="decimal"
                  type="number"
                  step="0.01"
                  min="0"
                />
                {errors.purchase_amount_gel ? (
                  <span className="block text-xs text-destructive">{errors.purchase_amount_gel}</span>
                ) : null}
              </label>
            </div>

            <label className="block space-y-1 text-sm font-medium text-foreground">
              <span>{tRefund('reasonLabel')}</span>
              <Select
                value={form.refundReasonCategory}
                onValueChange={(value) => handleChange('refundReasonCategory', value)}
              >
                <SelectTrigger
                  id="contacts-refund-reason"
                  className="w-full"
                  aria-invalid={Boolean(errors.refund_reason_category)}
                >
                  <SelectValue placeholder={tRefund('reasonPlaceholder')} />
                </SelectTrigger>
                <SelectContent>
                  {refundReasonOptions.map((option) => (
                    <SelectItem key={option.value} value={option.value}>
                      {option.label}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
              <span className="block text-xs font-normal text-muted-foreground">
                {tRefund('reasonHint')}
              </span>
              {errors.refund_reason_category ? (
                <span className="block text-xs text-destructive">{errors.refund_reason_category}</span>
              ) : null}
            </label>

            {/* Способ возврата — пояснение, а не согласие: подтверждать его галочкой
                как условие подачи запроса нельзя, это законное право потребителя. */}
            <p className="text-xs text-muted-foreground">{tRefund('methodNote')}</p>
          </div>
        ) : null}

        {form.type === 'partners' ? (
          <div className="space-y-4">
            <h3 className="border-b border-border/60 pb-2 text-sm font-semibold text-foreground">
              {tPartners('sectionTitle')}
            </h3>

            <div className="grid gap-4 sm:grid-cols-2">
              <label className="block space-y-1 text-sm font-medium text-foreground sm:col-span-2">
                <span>
                  {tPartners('companyNameLabel')}
                  <RequiredAsterisk />
                </span>
                <Input
                  id="contacts-company-name"
                  value={form.companyName}
                  onChange={(event) => handleChange('companyName', event.target.value)}
                  aria-invalid={Boolean(errors.company_name)}
                  placeholder={tPartners('companyNamePlaceholder')}
                />
                {errors.company_name ? (
                  <span className="block text-xs text-destructive">{errors.company_name}</span>
                ) : null}
              </label>

              <label className="block space-y-1 text-sm font-medium text-foreground">
                <span>{tPartners('websiteLabel')}</span>
                <Input
                  id="contacts-company-website"
                  value={form.companyWebsite}
                  onChange={(event) => handleChange('companyWebsite', event.target.value)}
                  placeholder={tPartners('websitePlaceholder')}
                />
              </label>

              <label className="block space-y-1 text-sm font-medium text-foreground">
                <span>{tPartners('phoneLabel')}</span>
                <Input
                  id="contacts-company-phone"
                  value={form.companyPhone}
                  onChange={(event) => handleChange('companyPhone', event.target.value)}
                  placeholder={tPartners('phonePlaceholder')}
                  inputMode="tel"
                  type="tel"
                />
              </label>

              <label className="block space-y-1 text-sm font-medium text-foreground">
                <span>{tPartners('cityLabel')}</span>
                <Input
                  id="contacts-company-city"
                  value={form.companyCity}
                  onChange={(event) => handleChange('companyCity', event.target.value)}
                  placeholder={tPartners('cityPlaceholder')}
                />
              </label>

              <label className="block space-y-1 text-sm font-medium text-foreground">
                <span>{tPartners('serviceCategoryLabel')}</span>
                <Input
                  id="contacts-service-category"
                  value={form.serviceCategory}
                  onChange={(event) => handleChange('serviceCategory', event.target.value)}
                  placeholder={tPartners('serviceCategoryPlaceholder')}
                />
              </label>
            </div>
          </div>
        ) : null}

        <label className="block space-y-1 text-sm font-medium text-foreground">
          <span>
            {tForm('messageLabel')}
            <RequiredAsterisk />
          </span>
          <Textarea
            id="contacts-message"
            value={form.message}
            onChange={(event) => handleChange('message', event.target.value)}
            aria-invalid={Boolean(errors.message)}
            placeholder={tForm('messagePlaceholder')}
            className="min-h-35"
          />
          {errors.message ? (
            <span className="block text-xs text-destructive">{errors.message}</span>
          ) : null}
        </label>

        <TurnstileWidget
          ref={turnstileRef}
          onTokenChange={setCaptchaToken}
          action="contact-form"
        />

        <div className="flex flex-wrap items-center gap-3">
          <Button type="submit" disabled={status === 'loading'}>
            {status === 'loading' ? tForm('submitting') : tForm('submit')}
          </Button>
          <p className="text-xs text-muted-foreground">
            {tForm('note')}
          </p>
        </div>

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

      {status === 'error' ? (
        <Alert ref={registerErrorNode} variant="destructive">
          <AlertTitle>{tForm('errorTitle')}</AlertTitle>
          <AlertDescription>
            {submitError ?? tForm('errorDescription')}
          </AlertDescription>
        </Alert>
      ) : null}
    </div>
  )
}
