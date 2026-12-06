'use client'

import {
  useCallback,
  useEffect,
  useImperativeHandle,
  useState,
} from 'react'
import { Loader2 } from 'lucide-react'

import { Button } from '@/components/ui/button'
import { Checkbox } from '@/components/ui/checkbox'
import { InfoTooltip } from '@/components/ui/info-tooltip'
import { Input } from '@/components/ui/input'
import { useFormValidationUX } from '@/lib/forms/use-form-validation-ux'
import { isValidEmail } from '@/lib/forms/validators'
import { cn } from '@/lib/utils'

import { SignaturePad } from './signature-pad'

export type SignFormState = {
  legalName: string
  taxId: string
  legalAddress: string
  partnerName: string
  companyName: string
  partnerPosition: string
  email: string
  agreed: boolean
  signatureDataUrl: string | null
}

export type SignFormHandle = {
  /** Валидирует форму и возвращает state, если всё ок; иначе null + подсветка ошибок и скролл. */
  collectAndValidate: () => SignFormState | null
}

type Props = {
  initial: {
    legalName: string
    taxId: string
    legalAddress: string
    partnerName: string
    companyName: string
    partnerPosition: string
    email: string
  }
  busy: boolean
  isSigning: boolean
  onSign: (state: SignFormState) => void
  onPreview?: () => void
  onLegalNameChange?: (value: string) => void
  onTaxIdChange?: (value: string) => void
  onPartnerNameChange?: (value: string) => void
  onCompanyNameChange?: (value: string) => void
  onPartnerPositionChange?: (value: string) => void
  onSignatureChange?: (dataUrl: string | null) => void
  ref?: React.Ref<SignFormHandle>
  labels: {
    legalName: string
    legalNameHint: string
    taxId: string
    taxIdHint: string
    legalAddress: string
    legalAddressHint: string
    partnerName: string
    partnerNameHint: string
    companyName: string
    partnerPosition: string
    email: string
    emailTooltip: string
    emailTooltipAria: string
    invalidEmail: string
    signatureLabel: string
    signatureHint: string
    signatureRequired: string
    clearSignature: string
    agree: string
    agreeRequired: string
    requiredField: string
    previewBtn: string
    signBtn: string
  }
}

type ErrorKey = 'legalName' | 'taxId' | 'legalAddress' | 'email' | 'signature' | 'agreed'

const REQUIRED_BORDER = 'border-destructive focus-visible:ring-destructive/40'

// Порядок обхода при неуспешном сабмите — сверху вниз по форме. Подпись и
// согласие — не поля ввода, поэтому их контейнеры адресуются по своим id.
const FIELD_ORDER: ErrorKey[] = [
  'legalName',
  'taxId',
  'legalAddress',
  'email',
  'signature',
  'agreed',
]
const FIELD_ID_BY_NAME: Record<string, string> = {
  legalName: 'agreement-legal-name',
  taxId: 'agreement-tax-id',
  legalAddress: 'agreement-legal-address',
  email: 'agreement-email',
  signature: 'agreement-signature',
  agreed: 'agreement-agreed',
}

export function SignForm({
  initial,
  busy,
  isSigning,
  onSign,
  onPreview,
  onLegalNameChange,
  onTaxIdChange,
  onPartnerNameChange,
  onCompanyNameChange,
  onPartnerPositionChange,
  onSignatureChange,
  labels,
  ref,
}: Props) {
  const [
    legalName,
    setLegalName
  ] = useState(initial.legalName)
  const [
    taxId,
    setTaxId
  ] = useState(initial.taxId)
  const [
    legalAddress,
    setLegalAddress
  ] = useState(initial.legalAddress)
  const [
    partnerName,
    setPartnerName
  ] = useState(initial.partnerName)
  const [
    companyName,
    setCompanyName
  ] = useState(initial.companyName)
  const [
    partnerPosition,
    setPartnerPosition
  ] = useState(initial.partnerPosition)
  const [
    email,
    setEmail
  ] = useState(initial.email)
  const [
    agreed,
    setAgreed
  ] = useState(false)
  const [
    signatureDataUrl,
    setSignatureDataUrl
  ] = useState<string | null>(null)
  const [
    errors,
    setErrors
  ] = useState<Partial<Record<ErrorKey, string>>>({})

  const { focusFirstInvalidField } = useFormValidationUX()

  // Поднимаем актуальные значения наверх для inline-превью.
  useEffect(() => {
    onLegalNameChange?.(legalName)
  }, [
    legalName,
    onLegalNameChange
  ])
  useEffect(() => {
    onTaxIdChange?.(taxId)
  }, [
    taxId,
    onTaxIdChange
  ])
  useEffect(() => {
    onPartnerNameChange?.(partnerName)
  }, [
    partnerName,
    onPartnerNameChange
  ])
  useEffect(() => {
    onCompanyNameChange?.(companyName)
  }, [
    companyName,
    onCompanyNameChange
  ])
  useEffect(() => {
    onPartnerPositionChange?.(partnerPosition)
  }, [
    partnerPosition,
    onPartnerPositionChange
  ])
  useEffect(() => {
    onSignatureChange?.(signatureDataUrl)
  }, [
    signatureDataUrl,
    onSignatureChange
  ])

  // Хелпер для сброса ошибки конкретного поля, вызывается прямо из onChange.
  const clearError = (key: ErrorKey) => {
    setErrors((prev) => {
      if (!prev[key]) return prev
      const next = { ...prev }
      delete next[key]
      return next
    })
  }

  const validateAndScroll = useCallback((): SignFormState | null => {
    const state: SignFormState = {
      legalName: legalName.trim(),
      taxId: taxId.trim(),
      legalAddress: legalAddress.trim(),
      partnerName: partnerName.trim(),
      companyName: companyName.trim(),
      partnerPosition: partnerPosition.trim(),
      email: email.trim(),
      agreed,
      signatureDataUrl,
    }
    const next: Partial<Record<ErrorKey, string>> = {}
    if (!state.legalName) next.legalName = labels.requiredField
    if (!state.taxId) next.taxId = labels.requiredField
    if (!state.legalAddress) next.legalAddress = labels.requiredField
    // Email — рабочий канал: копия договора и уведомления о бронированиях.
    if (!state.email) next.email = labels.requiredField
    else if (!isValidEmail(state.email)) next.email = labels.invalidEmail
    if (!state.signatureDataUrl) next.signature = labels.signatureRequired
    if (!state.agreed) next.agreed = labels.agreeRequired
    setErrors(next)

    if (Object.keys(next).length > 0) {
      focusFirstInvalidField(next, {
        fieldOrder: FIELD_ORDER,
        fieldIdByName: FIELD_ID_BY_NAME,
      })
      return null
    }

    return state
  }, [
    legalName,
    taxId,
    legalAddress,
    partnerName,
    companyName,
    partnerPosition,
    email,
    agreed,
    signatureDataUrl,
    labels.requiredField,
    labels.invalidEmail,
    labels.signatureRequired,
    labels.agreeRequired,
    focusFirstInvalidField,
  ])

  useImperativeHandle(ref, () => ({
    collectAndValidate: validateAndScroll,
  }), [validateAndScroll])

  const handleSubmit = (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    if (busy) return
    const state = validateAndScroll()
    if (state) onSign(state)
  }

  const handlePreviewClick = () => {
    if (busy) return
    onPreview?.()
  }

  return (
    <form className="space-y-5" onSubmit={handleSubmit} noValidate>
      <div className="space-y-2">
        <label htmlFor="agreement-legal-name" className="text-sm font-medium">
          {labels.legalName} <span className="text-destructive">*</span>
        </label>
        <Input
          id="agreement-legal-name"
          value={legalName}
          onChange={(event) => {
            setLegalName(event.target.value)
            if (event.target.value.trim()) clearError('legalName')
          }}
          autoComplete="organization"
          disabled={busy}
          aria-invalid={Boolean(errors.legalName) || undefined}
          aria-describedby={errors.legalName ? 'agreement-legal-name-error' : undefined}
          className={cn(errors.legalName && REQUIRED_BORDER)}
        />
        <p className="text-xs text-muted-foreground">{labels.legalNameHint}</p>
        {errors.legalName && (
          <p id="agreement-legal-name-error" className="text-xs text-destructive">
            {errors.legalName}
          </p>
        )}
      </div>

      <div className="space-y-2">
        <label htmlFor="agreement-company" className="text-sm font-medium">
          {labels.companyName}
        </label>
        <Input
          id="agreement-company"
          value={companyName}
          onChange={(event) => setCompanyName(event.target.value)}
          autoComplete="organization"
          disabled={busy}
        />
      </div>

      <div className="space-y-2">
        <label htmlFor="agreement-tax-id" className="text-sm font-medium">
          {labels.taxId} <span className="text-destructive">*</span>
        </label>
        <Input
          id="agreement-tax-id"
          value={taxId}
          onChange={(event) => {
            setTaxId(event.target.value)
            if (event.target.value.trim()) clearError('taxId')
          }}
          inputMode="numeric"
          autoComplete="off"
          disabled={busy}
          aria-invalid={Boolean(errors.taxId) || undefined}
          aria-describedby={errors.taxId ? 'agreement-tax-id-error' : undefined}
          className={cn(errors.taxId && REQUIRED_BORDER)}
        />
        <p className="text-xs text-muted-foreground">{labels.taxIdHint}</p>
        {errors.taxId && (
          <p id="agreement-tax-id-error" className="text-xs text-destructive">
            {errors.taxId}
          </p>
        )}
      </div>

      <div className="space-y-2">
        <label htmlFor="agreement-legal-address" className="text-sm font-medium">
          {labels.legalAddress} <span className="text-destructive">*</span>
        </label>
        <Input
          id="agreement-legal-address"
          value={legalAddress}
          onChange={(event) => {
            setLegalAddress(event.target.value)
            if (event.target.value.trim()) clearError('legalAddress')
          }}
          autoComplete="street-address"
          disabled={busy}
          aria-invalid={Boolean(errors.legalAddress) || undefined}
          aria-describedby={errors.legalAddress ? 'agreement-legal-address-error' : undefined}
          className={cn(errors.legalAddress && REQUIRED_BORDER)}
        />
        <p className="text-xs text-muted-foreground">{labels.legalAddressHint}</p>
        {errors.legalAddress && (
          <p id="agreement-legal-address-error" className="text-xs text-destructive">
            {errors.legalAddress}
          </p>
        )}
      </div>

      <div className="space-y-2">
        <label htmlFor="agreement-partner-name" className="text-sm font-medium">
          {labels.partnerName}
        </label>
        <Input
          id="agreement-partner-name"
          value={partnerName}
          onChange={(event) => setPartnerName(event.target.value)}
          autoComplete="name"
          disabled={busy}
        />
        <p className="text-xs text-muted-foreground">{labels.partnerNameHint}</p>
      </div>

      <div className="space-y-2">
        <label htmlFor="agreement-position" className="text-sm font-medium">
          {labels.partnerPosition}
        </label>
        <Input
          id="agreement-position"
          value={partnerPosition}
          onChange={(event) => setPartnerPosition(event.target.value)}
          autoComplete="organization-title"
          disabled={busy}
        />
      </div>

      <div className="space-y-2">
        <label htmlFor="agreement-email" className="inline-flex items-center gap-1.5 text-sm font-medium">
          {labels.email} <span className="text-destructive">*</span>
          <InfoTooltip
            content={labels.emailTooltip}
            ariaLabel={labels.emailTooltipAria}
          />
        </label>
        <Input
          id="agreement-email"
          type="email"
          value={email}
          onChange={(event) => {
            setEmail(event.target.value)
            if (event.target.value.trim()) clearError('email')
          }}
          autoComplete="email"
          disabled={busy}
          aria-invalid={Boolean(errors.email) || undefined}
          aria-describedby={errors.email ? 'agreement-email-error' : undefined}
          className={cn(errors.email && REQUIRED_BORDER)}
        />
        {errors.email && (
          <p id="agreement-email-error" className="text-xs text-destructive">
            {errors.email}
          </p>
        )}
      </div>

      <div id="agreement-signature" className="space-y-2 scroll-mt-24">
        <div className="text-sm font-medium">
          {labels.signatureLabel} <span className="text-destructive">*</span>
        </div>
        <p className="text-xs text-muted-foreground">{labels.signatureHint}</p>
        <SignaturePad
          onChange={(value) => {
            setSignatureDataUrl(value)
            if (value) clearError('signature')
          }}
          clearLabel={labels.clearSignature}
          ariaLabel={labels.signatureLabel}
          canvasFrameClassName={cn(errors.signature && 'border-destructive ring-1 ring-destructive')}
        />
        {errors.signature && (
          <p className="text-xs text-destructive">{errors.signature}</p>
        )}
      </div>

      <div id="agreement-agreed" className="space-y-1 scroll-mt-24">
        <Checkbox
          checked={agreed}
          onChange={(value) => {
            setAgreed(value)
            if (value) clearError('agreed')
          }}
          disabled={busy}
          label={(
            <>
              {labels.agree} <span className="text-destructive">*</span>
            </>
          )}
          labelClassName="items-start"
          className={cn(errors.agreed && REQUIRED_BORDER)}
        />
        {errors.agreed && (
          <p className="text-xs text-destructive">{errors.agreed}</p>
        )}
      </div>

      <div className="flex flex-col gap-3 sm:flex-row sm:justify-end">
        {onPreview && (
          <Button
            type="button"
            variant="outline"
            onClick={handlePreviewClick}
            className="cursor-pointer"
          >
            {labels.previewBtn}
          </Button>
        )}
        <Button type="submit" disabled={isSigning} className="cursor-pointer gap-2">
          {isSigning && <Loader2 className="size-4 animate-spin" aria-hidden="true" />}
          {labels.signBtn}
        </Button>
      </div>
    </form>
  )
}
