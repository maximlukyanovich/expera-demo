'use client'

import { useTranslations } from 'next-intl'
import { QRCodeSVG } from 'qrcode.react'
import {
  format,
  parseISO,
} from 'date-fns'
import {
  enUS, ka, ru
} from 'date-fns/locale'
import { useCallback } from 'react'

import { BrandLogo } from '@/components/brand/brand-logo'
import { SITE_NAME } from '@/lib/constants'
import { CroppedImage } from '@/components/ui/cropped-image'
import { cn } from '@/lib/utils'

// ─── Утилита: фильтруем описания с адресами / телефонами / URL ────────────────
export function isSafePrintDescription(value: string): boolean {
  const normalizedValue = value.trim()
  if (!normalizedValue) {
    return false
  }

  const riskyPattern =
    /(https?:\/\/|www\.|@|\+?\d[\d\s()\-]{7,}|\b(street|st\.|avenue|ave\.|building|apt\.?|address|latitude|longitude|coordinates|улица|проспект|пр-т|дом|квартира|координаты|адрес)\b)/i

  return !riskyPattern.test(normalizedValue)
}

// ─── Типы ─────────────────────────────────────────────────────────────────────
export type CertificateCardProps = {
  locale: string
  className?: string
  /** URL обложки услуги; если не задан — заглушка */
  coverImageUrl?: string | null
  /** Вертикальное выравнивание кадрирования обложки, 0…100. */
  coverPositionY?: number | null
  /** i18n-разрешённый заголовок услуги */
  experienceTitle: string
  /** Краткое описание услуги (уже проверенное через isSafePrintDescription) */
  experienceDescription?: string | null
  /** Имя получателя (отображается курсивом) */
  recipientName?: string
  /** Сообщение от дарителя */
  senderMessage?: string
  /** Номинал сертификата, строка вида "300.00" */
  amountGel: string
  /** Количество человек (1 — стандарт, строка не показывается) */
  personCount?: number
  /**
   * Оси варианта кроме количества человек — продолжительность и раздел партнёра.
   * Порядок и подписи обязаны совпадать с backend-PDF (`certificates/pdf.py`),
   * см. TECHDEBT T6: рендеры раздельные, содержимое — нет.
   */
  variantRows?: Array<{ label: string; value: string }>
  /** Остаток (если отличается от amountGel — показываем отдельной строкой) */
  balanceGel?: string | null
  /** ISO-дата выпуска; если не задана — строка не отображается */
  issuedAt?: string
  /** ISO-дата истечения; если задана — показываем «Действителен до {дата}»
   *  вместо обобщённого «12 месяцев» (на предпросмотре checkout даты ещё нет) */
  expiresAt?: string
  /** URL для QR-кода; если не задан — показываем skeleton */
  certificateUrl?: string
  /** Короткий номер сертификата (например, "A1B2C3D4") — показывается в деталях */
  shortCode?: string
}

type CertificatePrintDensity = 0 | 1 | 2

function getCertificatePrintDensity(senderMessage?: string): CertificatePrintDensity {
  const normalized = (senderMessage ?? '').trim()
  const length = normalized.length
  if (length >= 221) {
    return 2
  }
  if (length >= 141) {
    return 1
  }
  return 0
}

// ─── Компонент ────────────────────────────────────────────────────────────────
export function CertificateCard({
  locale,
  className,
  coverImageUrl,
  coverPositionY,
  experienceTitle,
  experienceDescription,
  recipientName,
  senderMessage,
  amountGel,
  personCount = 1,
  variantRows = [],
  balanceGel,
  issuedAt,
  expiresAt,
  certificateUrl,
  shortCode,
}: CertificateCardProps) {
  const t = useTranslations('certificate')
  const tExperience = useTranslations('experience')

  const printDensity = getCertificatePrintDensity(senderMessage)

  const dateLocale = locale === 'en' ? enUS : locale === 'ka' ? ka : ru

  const formatDate = useCallback(
    (value: string) => {
      const isDateOnly = /^\d{4}-\d{2}-\d{2}$/.test(value)
      const parsed = isDateOnly ? parseISO(value) : new Date(value)
      return format(parsed, 'd MMMM yyyy', { locale: dateLocale })
    },
    [dateLocale],
  )

  const formatGel = useCallback(
    (value: string) => {
      const parsed = Number.parseFloat(value)
      if (Number.isNaN(parsed)) {
        return `${value} ₾`
      }
      return `${new Intl.NumberFormat(locale, {
        minimumFractionDigits: 0,
        maximumFractionDigits: 2,
      }).format(parsed)} ₾`
    },
    [locale],
  )


  const showBalance =
    balanceGel !== null &&
    balanceGel !== undefined &&
    Number.parseFloat(balanceGel) !== Number.parseFloat(amountGel)

  return (
    <div className="certificate-card-light">
      <article
        className={cn(
          // w=794px + min-h=1122px — «чистый» A4 при 96dpi (210×297mm × 96/25.4).
          // A4 здесь — минимум: если контент не помещается, карточка растёт, но не скрывает контент.
          // max-w-full — чтобы на узких экранах просмотра карточка ужималась, а не торчала.
          'certificate-print-card flex w-[794px] min-h-[1122px] max-w-full flex-col bg-card',
          className,
        )}
        data-density={printDensity}
      >

        {/* Фото услуги: edge-to-edge — внешние отступы обрежет принтер.
            Пропорция 210:85 синхронизирована с .hero в PDF-шаблоне (85mm из 210mm A4). */}
        <div className="certificate-print-hero relative aspect-[210/85] w-full shrink-0 overflow-hidden">
          <CroppedImage
            src={coverImageUrl}
            alt={experienceTitle ?? t('print.heroAlt')}
            positionY={coverPositionY}
            priority
            sizes="(max-width: 768px) 100vw, 1120px"
          />
        </div>

        <div className="certificate-print-body relative flex flex-1 flex-col space-y-6 px-8 py-8 md:px-12 md:py-10">

          {/* Номер сертификата — абсолютно в правом верхнем углу контент-блока */}
          <span className="certificate-print-short-code absolute right-6 top-3 text-lg italic text-muted-foreground md:right-10 md:top-4">
            {shortCode ?? 'EX-123456'}
          </span>

          {/* Заголовок: Expera + «Подарочный сертификат» + название услуги */}
          <div className="certificate-print-header space-y-3 text-center">
            <div className="flex items-center justify-center gap-2 text-base font-semibold tracking-widest text-foreground uppercase">
              <BrandLogo showName={false} iconClassName="h-5 w-5" />
              <span>{SITE_NAME}</span>
            </div>

            <div className="relative flex items-center gap-4 py-1">
              <span className="h-px flex-1 bg-border" />
              <h2 className="certificate-print-script shrink-0 text-balance text-3xl text-foreground md:text-4xl">
                {t('print.title')}
              </h2>
              <span className="h-px flex-1 bg-border" />
            </div>

            {experienceTitle ? (
              <p className="certificate-print-experience-title text-lg font-bold text-foreground md:text-xl">
                {experienceTitle}<sup className="ml-0.5 text-xs text-muted-foreground">*</sup>
              </p>
            ) : null}

            {experienceDescription ? (
              <p className="certificate-print-experience-desc text-sm text-muted-foreground md:text-base">
                {experienceDescription}
              </p>
            ) : null}
          </div>

          {/* Имя получателя */}
          {recipientName ? (
            <div className="text-center">
              <span className="certificate-print-recipient-name certificate-print-script border-b-2 border-border/70 px-8 pb-1 text-3xl text-foreground">
                {recipientName}
              </span>
            </div>
          ) : null}

          {/* Сообщение от дарителя */}
          {senderMessage ? (
            <div className="certificate-print-message-box rounded-[var(--radius-md)] border border-border bg-muted/30 px-6 py-4 text-center">
              <p className="certificate-print-message-text certificate-print-script whitespace-pre-line wrap-break-word text-xl text-foreground">
                {senderMessage}
              </p>
            </div>
          ) : null}

          {/* Детали сертификата */}
          <dl className="certificate-print-details grid gap-1.5 border-t border-border/60 pt-4 text-sm md:text-base">
            <div className="flex items-baseline justify-between gap-3 border-b border-border/40 pb-2">
              <dt className="font-semibold text-foreground">{t('servicePrice')}</dt>
              <dd className="text-foreground">{formatGel(amountGel)}</dd>
            </div>

            {personCount > 1 ? (
              <div className="flex items-baseline justify-between gap-3 border-b border-border/40 pb-2">
                <dt className="font-semibold text-foreground">{t('peopleCount')}</dt>
                <dd className="text-foreground">
                  {tExperience('peopleLabel', { value: personCount })}
                </dd>
              </div>
            ) : null}

            {variantRows.map((row) => (
              <div
                key={row.label}
                className="flex items-baseline justify-between gap-3 border-b border-border/40 pb-2"
              >
                <dt className="font-semibold text-foreground">{row.label}</dt>
                <dd className="text-foreground">{row.value}</dd>
              </div>
            ))}

            {showBalance ? (
              <div className="flex items-baseline justify-between gap-3 border-b border-border/40 pb-2">
                <dt className="font-semibold text-foreground">{t('balanceRemaining')}</dt>
                <dd className="text-foreground">{formatGel(balanceGel!)}</dd>
              </div>
            ) : null}

            {issuedAt && expiresAt ? (
              // Единая строка «Действителен   <дата> — <дата>» (одинаково в PDF и карточке).
              <div className="flex items-baseline justify-between gap-3 border-b border-border/40 pb-2">
                <dt className="font-semibold text-foreground">{t('print.validity')}</dt>
                <dd className="text-foreground">{`${formatDate(issuedAt)} — ${formatDate(expiresAt)}`}</dd>
              </div>
            ) : issuedAt ? (
              <div className="flex items-baseline justify-between gap-3 border-b border-border/40 pb-2">
                <dt className="font-semibold text-foreground">{t('print.validFrom')}</dt>
                <dd className="text-foreground">{formatDate(issuedAt)}</dd>
              </div>
            ) : (
              <div className="flex items-baseline justify-between gap-3 border-b border-border/40 pb-2">
                <dt className="font-semibold text-foreground">{t('print.validity')}</dt>
                <dd className="text-foreground">{t('print.validityValue')}</dd>
              </div>
            )}
          </dl>

          {/* QR + инструкции — прижимаем к низу A4 через mt-auto, выравниваем по центру */}
          <div className="certificate-print-footer mt-auto flex items-center gap-10 pt-4 sm:flex-row">
            <div className="certificate-print-qr-box flex w-fit flex-col items-center gap-2 rounded-[var(--radius-md)] border border-border bg-background p-3">
              {certificateUrl ? (
                <QRCodeSVG
                  value={certificateUrl}
                  size={140}
                  includeMargin={false}
                  level="M"
                />
              ) : (
                <div className="h-[140px] w-[140px] animate-pulse rounded-[var(--radius-sm)] bg-muted" />
              )}
              <p className="certificate-print-qr-hint text-center text-xs text-muted-foreground">
                {t('print.qrHint')}
              </p>
            </div>

            <div className="flex-1 text-xs text-muted-foreground md:text-sm">
              <p className="mb-2">{t('print.footnote')}</p>
              <ol className="list-decimal space-y-1 pl-5">
                <li>{t('print.steps.1')}</li>
                <li>{t('print.steps.2')}</li>
                <li>{t('print.steps.3')}</li>
              </ol>
            </div>
          </div>

        </div>
      </article>
    </div>
  )
}
