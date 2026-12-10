'use client'

import Image from 'next/image'
import {
  useEffect, useMemo, useRef, useState
} from 'react'
import { Download } from 'lucide-react'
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
import { InfoNotice } from '@/components/ui/info-notice'
import {
  Dialog,
  DialogClose,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { StickyAside } from '@/components/ui/sticky-aside'
import { ZoomPanFit } from '@/components/ui/zoom-pan-fit'
import { ApiError } from '@/lib/api/api-error'
import {
  buildAgreementDownloadUrl,
  buildAgreementViewUrl,
  getDemoSignedPdfFilename,
  getDemoSignedPdfUrl,
  useAgreement,
  useSignAgreement,
} from '@/lib/api/use-agreement'
import { scrollElementIntoView } from '@/lib/scroll'
import type { Locale } from '@/i18n/routing'

import { AgreementDocument } from './agreement-document'
import {
  LanguageToggle, type ViewLanguage
} from './language-toggle'
import { SignedState } from './signed-state'
import {
  SignForm, type SignFormHandle, type SignFormState
} from './sign-form'

type Props = {
  locale: Locale
  token: string
}

function stripBase64Prefix(dataUrl: string): string {
  const idx = dataUrl.indexOf(',')
  return idx >= 0 ? dataUrl.slice(idx + 1) : dataUrl
}

const BLANK_PLACEHOLDER = '\\_\\_\\_\\_\\_'

// Необязательные фрагменты §1, которые бэкенд для draft всегда отдаёт целиком:
// маркер вида `{{company_name}}` — непустая строка, поэтому серверный
// `{% if %}` срабатывает всегда. Убираем фрагмент здесь, пока поле пустое.
// Формулировки различаются по языкам («brand» / «бренд» / «ბრენდი»,
// «represented by» / «в лице» / «წარმომადგენელი:»), поэтому паттерны
// описывают структуру, а не конкретные слова.
/** ` (brand "{{company_name}}")` — скобка целиком, вместе с ведущим пробелом. */
const COMPANY_FRAGMENT = /\s*\([^()]*\{\{company_name\}\}[^()]*\)/g
/** `, represented by {{partner_name}}, {{partner_position}}` — клаузула о подписанте. */
const SIGNATORY_FRAGMENT = /,\s*[^,{}]*\{\{partner_name\}\}(?:,\s*\{\{partner_position\}\})?/g
/** `, {{partner_position}}` — должность отдельно, когда подписант указан, а должность нет. */
const POSITION_FRAGMENT = /,\s*\{\{partner_position\}\}/g

type LiveValues = {
  legalName: string
  taxId: string
  partnerName: string
  companyName: string
  partnerPosition: string
}

/** Подставляет live-значения в шаблон, который вернул бэкенд для draft.
 *
 *  Обязательные поля (юр. наименование, идентификационный номер) до заполнения
 *  показываются прочерком, необязательные (бренд, подписант, должность) —
 *  вырезаются вместе с обрамляющим текстом, чтобы не оставалось пустых скобок
 *  и висящих «в лице». */
function applyLiveValues(content: string, values: LiveValues): string {
  if (!content) return ''

  const legalName = values.legalName.trim()
  const taxId = values.taxId.trim()
  const partnerName = values.partnerName.trim()
  const companyName = values.companyName.trim()
  const partnerPosition = values.partnerPosition.trim()

  let next = content
    .replaceAll('{{partner_legal_name}}', legalName || BLANK_PLACEHOLDER)
    .replaceAll('{{partner_tax_id}}', taxId || BLANK_PLACEHOLDER)

  if (companyName) {
    next = next.replaceAll('{{company_name}}', companyName)
  } else {
    next = next.replace(COMPANY_FRAGMENT, '').replaceAll('{{company_name}}', '')
  }

  if (partnerName) {
    next = next.replaceAll('{{partner_name}}', partnerName)
    next = partnerPosition
      ? next.replaceAll('{{partner_position}}', partnerPosition)
      : next.replace(POSITION_FRAGMENT, '').replaceAll('{{partner_position}}', '')
  } else {
    next = next
      .replace(SIGNATORY_FRAGMENT, '')
      .replaceAll('{{partner_name}}', '')
      .replaceAll('{{partner_position}}', '')
  }

  return next
}

/** Возвращает true, если строка содержит хотя бы один не-ASCII буквенный
 *  символ (кириллицу, грузинский и т.п.). Используется для не-блокирующего
 *  предупреждения «введите данные на латинице». */
function hasNonLatinLetters(value: string): boolean {
  return /[^\x00-\x7F]/.test(value)
}

/** Дата в формате dd.mm.yyyy HH:MM (как в сертификатах). */
function formatSignedAt(value: string): string {
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value
  const dd = String(date.getDate()).padStart(2, '0')
  const mm = String(date.getMonth() + 1).padStart(2, '0')
  const yyyy = date.getFullYear()
  const hh = String(date.getHours()).padStart(2, '0')
  const min = String(date.getMinutes()).padStart(2, '0')
  return `${dd}.${mm}.${yyyy} ${hh}:${min}`
}

const SECONDARY_LABELS: Record<ViewLanguage, {
  platformLabel: string
  partnerLabel: string
  signatureLabel: string
  signedHint: string
  taxIdLabel: string
}> = {
  en: {
    platformLabel: 'Platform:',
    partnerLabel: 'Partner:',
    signatureLabel: 'Signature:',
    signedHint: 'Signed electronically',
    taxIdLabel: 'Identification number',
  },
  ru: {
    platformLabel: 'Платформа:',
    partnerLabel: 'Партнёр:',
    signatureLabel: 'Подпись:',
    signedHint: 'Подписано электронно',
    taxIdLabel: 'Идентификационный номер',
  },
  ka: {
    platformLabel: 'პლატფორმა:',
    partnerLabel: 'პარტნიორი:',
    signatureLabel: 'ხელმოწერა:',
    signedHint: 'ელექტრონულად ხელმოწერილი',
    taxIdLabel: 'საიდენტიფიკაციო ნომერი',
  },
}

export function PartnerSignContent({
  locale, token
}: Props) {
  const t = useTranslations('partner.signPage')

  const detail = useAgreement(token)
  const signMutation = useSignAgreement(token)
  const formRef = useRef<SignFormHandle | null>(null)

  // Изначально выбираем язык просмотра по локали сайта (партнёр чаще
  // всего хочет видеть знакомый язык). Юридически договор всё равно
  // оформлен на EN — об этом говорит дисклеймер сверху, и в превью/PDF
  // финальный текст всегда английский.
  const [
    viewLanguage,
    setViewLanguage,
  ] = useState<ViewLanguage>(() => {
    if (locale === 'ru') return 'ru'
    if (locale === 'ka') return 'ka'
    return 'en'
  })

  // Live состояние формы — для inline-превью.
  const [
    liveLegalName,
    setLiveLegalName
  ] = useState('')
  const [
    liveTaxId,
    setLiveTaxId
  ] = useState('')
  const [
    livePartnerName,
    setLivePartnerName
  ] = useState('')
  const [
    liveCompanyName,
    setLiveCompanyName
  ] = useState('')
  const [
    livePartnerPosition,
    setLivePartnerPosition
  ] = useState('')
  const [
    liveSignature,
    setLiveSignature
  ] = useState<string | null>(null)
  const [
    previewOpen,
    setPreviewOpen
  ] = useState(false)
  const [
    confirmOpen,
    setConfirmOpen,
  ] = useState(false)
  const [
    showNonLatinWarning,
    setShowNonLatinWarning,
  ] = useState(false)
  const pendingSignStateRef = useRef<SignFormState | null>(null)

  // Мобильная навигация «документ ⇄ форма»: на узком экране договор и форма идут
  // одной колонкой, и форма оказывается за несколькими экранами прокрутки.
  // Узел формы держим в state, а не в ref: он появляется только после загрузки
  // договора, и эффекту нужно пересобраться именно в этот момент.
  const documentRef = useRef<HTMLDivElement>(null)
  const [
    formRegion,
    setFormRegion
  ] = useState<HTMLDivElement | null>(null)
  const [
    formInView,
    setFormInView
  ] = useState(false)

  useEffect(() => {
    if (!formRegion) {
      return
    }
    // threshold 0: кнопка переключается, как только в кадр попадает верх формы —
    // то есть первое же поле, как и просили.
    const observer = new IntersectionObserver(
      ([entry]) => setFormInView(entry.isIntersecting),
      { threshold: 0 },
    )
    observer.observe(formRegion)
    return () => observer.disconnect()
  }, [formRegion])

  const disclaimer: Record<ViewLanguage, string> = {
    en: t('disclaimer.en'),
    ru: t('disclaimer.ru'),
    ka: t('disclaimer.ka'),
  }
  const languageLabels: Record<ViewLanguage, string> = {
    en: t('language.en'),
    ru: t('language.ru'),
    ka: t('language.ka'),
  }

  const formInitial = useMemo(() => ({
    legalName: detail.data?.partner_legal_name ?? '',
    taxId: detail.data?.partner_tax_id ?? '',
    legalAddress: detail.data?.partner_legal_address ?? '',
    partnerName: detail.data?.partner_name ?? '',
    companyName: detail.data?.company_name ?? '',
    partnerPosition: detail.data?.partner_position ?? '',
    email: detail.data?.email ?? '',
  }), [detail.data])

  if (detail.isLoading) {
    return (
      <div className="rounded-[var(--radius-lg)] border border-border p-8 text-sm text-muted-foreground">
        {t('loading')}
      </div>
    )
  }

  if (detail.isError) {
    const status = detail.error instanceof ApiError ? detail.error.status : 0
    const message = status === 404 ? t('errors.invalidToken') : t('errors.generic')
    return (
      <div className="rounded-[var(--radius-lg)] border border-destructive/40 bg-destructive/5 p-6 text-sm text-destructive">
        {message}
      </div>
    )
  }

  if (!detail.data) {
    return null
  }

  const data = detail.data
  const isSigned = data.status === 'signed'
  // На демо подписанный PDF живёт в браузере (blob-URL), на сервере его нет.
  const demoPdfUrl = getDemoSignedPdfUrl(data)
  const viewUrl = demoPdfUrl ?? buildAgreementViewUrl(token)
  const downloadUrl = demoPdfUrl ?? buildAgreementDownloadUrl(token)
  // Пустой download у серверной ссылки: имя приходит в Content-Disposition.
  const downloadName = getDemoSignedPdfFilename(demoPdfUrl) ?? ''
  const labels = SECONDARY_LABELS[viewLanguage]

  // Имя/компания для основного блока: после signing — финальные snapshot-значения,
  // иначе — ровно то, что сейчас в инпуте формы (без fallback на data.*, иначе
  // очищенный пользователем инпут не очищает текст).
  const displayLegalName = isSigned ? (data.partner_legal_name || '') : liveLegalName
  const displayTaxId = isSigned ? (data.partner_tax_id || '') : liveTaxId
  const displayPartnerName = isSigned ? (data.partner_name || '') : livePartnerName
  const displayCompanyName = isSigned ? (data.company_name || '') : liveCompanyName
  const displayPartnerPosition = isSigned
    ? (data.partner_position || '')
    : livePartnerPosition

  // Live-обновление текста договора:
  // для draft бэкенд возвращает контент с literal-маркерами
  // `{{partner_legal_name}}` / `{{company_name}}` и т.п., и фронт подставляет
  // туда актуальные значения формы. Для signed — текст уже зафиксирован.
  const liveValues = {
    legalName: displayLegalName,
    taxId: displayTaxId,
    partnerName: displayPartnerName,
    companyName: displayCompanyName,
    partnerPosition: displayPartnerPosition,
  }
  const documentContent: Record<ViewLanguage, string> = {
    en: applyLiveValues(data.content?.en ?? '', liveValues),
    ru: applyLiveValues(data.content?.ru ?? '', liveValues),
    ka: applyLiveValues(data.content?.ka ?? '', liveValues),
  }

  // Подписи в основном блоке:
  // - оператор виден только после подписания;
  // - партнёр: после signing — из API, до signing — пусто (live в превью).
  const mainOperatorSignatureUrl = isSigned ? (data.operator_signature_url || null) : null
  const mainPartnerSignatureUrl = isSigned ? (data.partner_signature_url || null) : null

  // В превью: оператор всегда виден; партнёр — то, что нарисовано сейчас.
  const previewOperatorSignatureUrl = data.operator_signature_url || null
  const previewPartnerSignatureUrl = liveSignature

  // Превью всегда показывает финальный (английский) вариант.
  const previewLanguage: ViewLanguage = 'en'
  const previewLabels = SECONDARY_LABELS[previewLanguage]

  const submitSign = async (state: SignFormState) => {
    if (!state.signatureDataUrl) return
    try {
      await signMutation.mutateAsync({
        partner_legal_name: state.legalName,
        partner_tax_id: state.taxId,
        partner_legal_address: state.legalAddress,
        partner_name: state.partnerName,
        company_name: state.companyName,
        partner_position: state.partnerPosition,
        email: state.email,
        commission_percent: data.commission_percent,
        signature_base64: stripBase64Prefix(state.signatureDataUrl),
        agreed: state.agreed,
      })
      toast.success(t('toasts.signed'))
      setPreviewOpen(false)
    } catch (error) {
      const status = error instanceof ApiError ? error.status : 0
      const message = status === 409
        ? t('errors.alreadySigned')
        : (error instanceof Error ? error.message : t('errors.generic'))
      toast.error(message)
    }
  }

  const handleSign = (state: SignFormState) => {
    pendingSignStateRef.current = state
    setShowNonLatinWarning(
      [
        state.legalName,
        state.companyName,
        state.partnerName,
        state.partnerPosition,
      ].some(hasNonLatinLetters)
    )
    setConfirmOpen(true)
  }

  const handleConfirmSign = async () => {
    const state = pendingSignStateRef.current
    setConfirmOpen(false)
    if (!state) return
    pendingSignStateRef.current = null
    await submitSign(state)
  }

  const handlePreview = () => {
    const state = formRef.current?.collectAndValidate()
    if (!state) return
    setPreviewOpen(true)
  }

  return (
    <>
      {/* Мобильный sticky-бар — только до lg. Переключатель языка нужен и после
          подписания (подписанный договор тоже читают), а кнопка перехода к форме —
          нет: формы там уже не существует. */}
      <div className="lg:hidden sticky top-(--app-header-height) z-30 -mx-4 mb-4 flex items-center justify-between gap-3 border-b border-border bg-background/95 px-4 py-2 backdrop-blur supports-backdrop-filter:bg-background/80">
        <LanguageToggle
          value={viewLanguage}
          onChange={setViewLanguage}
          labels={languageLabels}
          ariaLabel={t('language.ariaLabel')}
        />

        {/* Прыжок к форме и обратно: договор занимает несколько экранов, и без
            этого партнёр ищет поля прокруткой вслепую. Подпись зависит от того,
            видно ли форму сейчас. */}
        {!isSigned && (
          <Button
            type="button"
            variant="outline"
            size="sm"
            className="shrink-0 cursor-pointer"
            onClick={() => {
              const target = formInView ? documentRef.current : formRegion
              if (target) {
                scrollElementIntoView(target, { block: 'start' })
              }
            }}
          >
            {formInView ? t('jumpToDocument') : t('jumpToForm')}
          </Button>
        )}
      </div>

      <div className="grid gap-6 lg:grid-cols-[1fr_400px]">
        <div ref={documentRef} className="scroll-mt-28">
          <AgreementDocument
            content={documentContent}
            language={viewLanguage}
            disclaimer={disclaimer}
            showDisclaimer={!isSigned}
            headerCitySlug={data.header_city || ''}
            headerDate={data.header_date || ''}
            signatureBlock={(
              <SignatureFooter
                labels={labels}
                platformName={data.platform_name || ''}
                operatorLegalName={data.operator_legal_name || ''}
                operatorTaxId={data.operator_tax_id || ''}
                operatorSignatureUrl={mainOperatorSignatureUrl}
                partnerLegalName={displayLegalName}
                partnerTaxId={displayTaxId}
                partnerName={displayPartnerName}
                partnerCompany={displayCompanyName}
                partnerPosition={displayPartnerPosition}
                partnerSignatureUrl={mainPartnerSignatureUrl}
                isSigned={isSigned}
                signedAt={data.signed_at ?? null}
              />
            )}
          />
        </div>

        {/* Залипает, только если помещается во вьюпорт: длинная форма едет
            вместе со страницей (иначе её низ был бы недостижим), короткое
            signed-состояние остаётся на виду. */}
        <StickyAside className="space-y-5">
          {/* Десктопный переключатель + PDF-кнопки. На мобиле скрыт — для языка
              есть отдельный sticky выше; PDF-кнопки на мобиле остаются ниже,
              рядом с формой/SignedState. */}
          <div className="hidden lg:flex flex-wrap items-center justify-between gap-3">
            <LanguageToggle
              value={viewLanguage}
              onChange={setViewLanguage}
              labels={languageLabels}
              ariaLabel={t('language.ariaLabel')}
            />

            {isSigned && (
              <div className="flex flex-wrap items-center gap-2">
                <Button asChild type="button" variant="outline" size="sm" className="gap-2">
                  <a href={viewUrl} target="_blank" rel="noreferrer" aria-label={t('signed.viewBtn')}>
                    <Image src="/svg/pdf.svg" alt="" width={16} height={16} className="size-4" />
                    {t('signed.viewBtn')}
                  </a>
                </Button>
                <Button asChild type="button" variant="outline" size="sm" className="gap-2">
                  <a href={downloadUrl} download={downloadName} aria-label={t('signed.downloadBtn')}>
                    <Download className="size-4" aria-hidden />
                    {t('signed.downloadBtn')}
                  </a>
                </Button>
              </div>
            )}
          </div>

          {/* PDF-кнопки на мобиле — над SignedState, как было раньше. */}
          {isSigned && (
            <div className="flex flex-wrap items-center gap-2 lg:hidden">
              <Button asChild type="button" variant="outline" size="sm" className="gap-2">
                <a href={viewUrl} target="_blank" rel="noreferrer" aria-label={t('signed.viewBtn')}>
                  <Image src="/svg/pdf.svg" alt="" width={16} height={16} className="size-4" />
                  {t('signed.viewBtn')}
                </a>
              </Button>
              <Button asChild type="button" variant="outline" size="sm" className="gap-2">
                <a href={downloadUrl} download={downloadName} aria-label={t('signed.downloadBtn')}>
                  <Download className="size-4" aria-hidden />
                  {t('signed.downloadBtn')}
                </a>
              </Button>
            </div>
          )}

          {/* Наблюдатель нужен только ради кнопки перехода, а её в подписанном
              состоянии нет — тогда и следить не за чем. */}
          <div ref={isSigned ? null : setFormRegion} className="scroll-mt-28 space-y-5">
            {isSigned ? (
              <>
                <SignedState
                  signedAt={data.signed_at ?? null}
                  labels={{
                    statusLabel: t('signed.statusLabel'),
                    statusValue: t('signed.statusValue'),
                    signedAtLabel: t('signed.signedAtLabel'),
                    description: t('signed.description'),
                  }}
                />
                {demoPdfUrl ? (
                  <InfoNotice variant="warning">{t('demoSignedHint')}</InfoNotice>
                ) : null}
              </>
            ) : (
              <SignForm
                ref={formRef}
                initial={formInitial}
                busy={signMutation.isPending}
                isSigning={signMutation.isPending}
                onSign={handleSign}
                onPreview={handlePreview}
                onLegalNameChange={setLiveLegalName}
                onTaxIdChange={setLiveTaxId}
                onPartnerNameChange={setLivePartnerName}
                onCompanyNameChange={setLiveCompanyName}
                onPartnerPositionChange={setLivePartnerPosition}
                onSignatureChange={setLiveSignature}
                labels={{
                  legalName: t('form.legalName'),
                  legalNameHint: t('form.legalNameHint'),
                  taxId: t('form.taxId'),
                  taxIdHint: t('form.taxIdHint'),
                  legalAddress: t('form.legalAddress'),
                  legalAddressHint: t('form.legalAddressHint'),
                  partnerName: t('form.partnerName'),
                  partnerNameHint: t('form.partnerNameHint'),
                  companyName: t('form.companyName'),
                  partnerPosition: t('form.partnerPosition'),
                  email: t('form.email'),
                  emailTooltip: t('form.emailTooltip'),
                  emailTooltipAria: t('form.emailTooltipAria'),
                  invalidEmail: t('form.invalidEmail'),
                  signatureLabel: t('form.signature'),
                  signatureHint: t('form.signatureHint'),
                  signatureRequired: t('form.signatureRequired'),
                  clearSignature: t('form.clearSignature'),
                  agree: t('form.agree'),
                  agreeRequired: t('form.agreeRequired'),
                  requiredField: t('form.requiredField'),
                  previewBtn: t('form.previewBtn'),
                  signBtn: t('form.signBtn'),
                }}
              />
            )}
          </div>
        </StickyAside>
      </div>

      <Dialog open={previewOpen} onOpenChange={setPreviewOpen}>
        <DialogContent className="max-w-none w-[min(96vw,56rem)] max-h-[92vh] overflow-hidden grid grid-rows-[auto_auto_minmax(0,1fr)_auto]">
          <DialogHeader>
            <DialogTitle>{t('previewDialog.title')}</DialogTitle>
          </DialogHeader>
          <DialogDescription className="sr-only">{t('previewDialog.title')}</DialogDescription>

          <div className="flex min-h-0 min-w-0 flex-col gap-4 py-2">
            <ZoomPanFit
              enabled={previewOpen}
              className="min-h-0 min-w-0 flex-1 w-full overflow-hidden"
            >
              <div style={{ width: 1080 }}>
                <AgreementDocument
                  content={documentContent}
                  language={previewLanguage}
                  disclaimer={disclaimer}
                  showDisclaimer={false}
                  headerCitySlug={data.header_city || ''}
                  headerDate={data.header_date || ''}
                  signatureBlock={(
                    <SignatureFooter
                      labels={previewLabels}
                      platformName={data.platform_name || ''}
                      operatorLegalName={data.operator_legal_name || ''}
                      operatorTaxId={data.operator_tax_id || ''}
                      operatorSignatureUrl={previewOperatorSignatureUrl}
                      partnerLegalName={displayLegalName}
                      partnerTaxId={displayTaxId}
                      partnerName={displayPartnerName}
                      partnerCompany={displayCompanyName}
                      partnerPosition={displayPartnerPosition}
                      partnerSignatureUrl={previewPartnerSignatureUrl}
                      isSigned={false}
                      signedAt={null}
                      forceTwoColumns
                    />
                  )}
                />
              </div>
            </ZoomPanFit>
          </div>

          <DialogClose asChild>
            <Button variant="outline" className="w-full">
              {t('previewDialog.close')}
            </Button>
          </DialogClose>
        </DialogContent>
      </Dialog>

      <AlertDialog open={confirmOpen} onOpenChange={setConfirmOpen}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>{t('confirmDialog.title')}</AlertDialogTitle>
            <AlertDialogDescription>{t('confirmDialog.description')}</AlertDialogDescription>
          </AlertDialogHeader>
          {showNonLatinWarning && (
            <div className="rounded-[var(--radius-sm)] border border-[#fde68a] bg-[#fffbeb] px-4 py-3 text-sm text-[#92400e]">
              {t('confirmDialog.nonLatinWarning')}
            </div>
          )}
          <AlertDialogFooter>
            <AlertDialogCancel>{t('confirmDialog.cancel')}</AlertDialogCancel>
            <AlertDialogAction onClick={handleConfirmSign}>
              {t('confirmDialog.confirm')}
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </>
  )
}

type FooterLabels = (typeof SECONDARY_LABELS)[ViewLanguage]

type FooterProps = {
  labels: FooterLabels
  platformName: string
  operatorLegalName: string
  operatorTaxId: string
  operatorSignatureUrl: string | null
  partnerLegalName: string
  partnerTaxId: string
  partnerName: string
  partnerCompany: string
  partnerPosition: string
  partnerSignatureUrl: string | null
  isSigned: boolean
  signedAt: string | null | undefined
  /** Если true — две колонки всегда (для превью с фиксированной шириной). */
  forceTwoColumns?: boolean
}

function SignatureFooter({
  labels,
  platformName,
  operatorLegalName,
  operatorTaxId,
  operatorSignatureUrl,
  partnerLegalName,
  partnerTaxId,
  partnerName,
  partnerCompany,
  partnerPosition,
  partnerSignatureUrl,
  isSigned,
  signedAt,
  forceTwoColumns = false,
}: FooterProps) {
  // Зеркало блока подписей в PDF (`agreements/pdf/agreement.html`): сторона —
  // юридическое наименование, подписант — отдельной строкой и только если он
  // указан и не повторяет сторону (у ИП подписывает сам партнёр).
  const partyName = partnerLegalName || partnerCompany || partnerName
  const signatoryName = partnerName && partnerName !== partyName ? partnerName : undefined
  const gridClass = forceTwoColumns
    ? 'mt-8 grid grid-cols-2 items-stretch gap-6 border-t border-[#d4d4d8] pt-6'
    : 'mt-8 grid items-stretch gap-6 border-t border-[#d4d4d8] pt-6 sm:grid-cols-2'
  return (
    <div className={gridClass}>
      <SignatureCell
        roleLabel={labels.platformLabel}
        primaryName={platformName}
        secondaryName={operatorLegalName}
        signatureUrl={operatorSignatureUrl}
        signatureLabel={labels.signatureLabel}
        identifiers={operatorTaxId ? <div>{labels.taxIdLabel}: {operatorTaxId}</div> : null}
      />
      <SignatureCell
        roleLabel={labels.partnerLabel}
        primaryName={partyName}
        secondaryName={signatoryName}
        signatureUrl={partnerSignatureUrl}
        signatureLabel={labels.signatureLabel}
        identifiers={(partnerPosition || partnerTaxId) ? (
          <>
            {partnerPosition && <div>{partnerPosition}</div>}
            {partnerTaxId && <div>{labels.taxIdLabel}: {partnerTaxId}</div>}
          </>
        ) : null}
      />
      {isSigned && signedAt && (
        <p className="col-span-full text-center text-xs text-[#52525b]">
          {labels.signedHint} · {formatSignedAt(signedAt)}
        </p>
      )}
    </div>
  )
}

type CellProps = {
  roleLabel: string
  primaryName: string
  secondaryName?: string
  signatureUrl: string | null
  signatureLabel: string
  identifiers?: React.ReactNode
}

function SignatureCell({
  roleLabel,
  primaryName,
  secondaryName,
  signatureUrl,
  signatureLabel,
  identifiers,
}: CellProps) {
  return (
    <div className="flex h-full flex-col">
      <div className="text-xs font-semibold uppercase tracking-wide text-[#71717a]">
        {roleLabel}
      </div>
      <div className="mt-1 text-sm font-medium text-[#0a0a0b]">
        {primaryName || '—'}
      </div>
      {secondaryName && <div className="text-xs text-[#52525b]">{secondaryName}</div>}
      {identifiers && (
        <div className="mt-2 text-[11px] leading-relaxed text-[#52525b]">
          {identifiers}
        </div>
      )}
      {/* mt-auto прижимает блок подписи к низу — выравнивание линий между колонками. */}
      <div className="mt-auto flex h-24 items-end border-b border-[#a1a1aa] pb-1 pt-3">
        {signatureUrl ? (
          // eslint-disable-next-line @next/next/no-img-element
          <img
            src={signatureUrl}
            alt=""
            className="max-h-20 max-w-full object-contain"
          />
        ) : null}
      </div>
      <div className="mt-1 text-[10px] uppercase tracking-wide text-[#71717a]">
        {signatureLabel}
      </div>
    </div>
  )
}
